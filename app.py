#!/usr/bin/env python3
"""Companion chat bot ("小伴/Kompa") — stdlib HTTP server hosting the Vue3 SPA.
Port 8081. Serves frontend/dist, exposes /api/*, speaks zh/en tsundere."""
import json, os, pathlib, re, random, threading, time, datetime, gzip, uuid
import urllib.request, urllib.error, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from collections import OrderedDict

from texts import TEXTS, tr

BASE = pathlib.Path(__file__).parent
DIST = BASE / "frontend" / "dist"
SCHED_FILE = BASE / "schedule.json"

env_file = BASE / ".env"
if env_file.exists():
    for line in env_file.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

API_KEY = os.environ.get("DASHSCOPE_API_KEY", "")
MODEL = os.environ.get("BAILIAN_MODEL", "qwen-plus")
API_URL = os.environ.get("BAILIAN_API_URL",
    "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions")
PORT = int(os.environ.get("PORT", "8081"))
MAX_TURNS = 20
RENAG_INTERVAL = 15 * 60      # seconds between re-nags
SESSION_MAX = 64              # LRU cap on concurrent chat sessions

def pick_lang(h):
    return "en" if h == "en" else "zh"

# ---------- sessions ----------
# sid -> {"hist": [messages], "lang": "zh"|"en", "inbox": [nag texts]}
sessions = OrderedDict()
sess_lock = threading.Lock()

def _sys_msg(lang):
    return {"role": "system", "content": tr(lang, "system")}

def get_session(sid, lang=None):
    """取(或建)会话;需持 sess_lock。新建时用 lang 初始化;LRU 淘汰最旧。"""
    rec = sessions.get(sid)
    if rec is None:
        lang = lang or "zh"
        rec = {"hist": [_sys_msg(lang)], "lang": lang, "inbox": []}
        sessions[sid] = rec
        while len(sessions) > SESSION_MAX:
            sessions.popitem(last=False)
    else:
        sessions.move_to_end(sid)
    return rec

def broadcast(make_text):
    """向所有会话投递一条通知,按各会话语言渲染;make_text(lang)->str"""
    with sess_lock:
        for rec in sessions.values():
            if len(rec["inbox"]) < 25:
                rec["inbox"].append(make_text(rec["lang"]))

def broadcast_tpl(key, kw):
    """把 kw 以各会话语言套入 TEXTS[lang][key] 模板列表并广播"""
    broadcast(lambda lang: random.choice(TEXTS[lang][key]).format(**kw))

# ---------- schedule storage ----------
lock = threading.Lock()

def load_sched():
    if SCHED_FILE.exists():
        try:
            d = json.loads(SCHED_FILE.read_text())
            # 兼容历史版本:过滤字符串形式的旧事件
            d["events"] = [e for e in d.get("events", []) if isinstance(e, dict)]
            return d
        except Exception:
            pass
    return {"next_id": 1, "tasks": [], "events": []}

def save_sched(d):
    SCHED_FILE.write_text(json.dumps(d, ensure_ascii=False, indent=1))

sched = load_sched()

def add_event(kind, **args):
    """结构化互动事件(需持 lock 调用):只保留当天、上限 300 条;
    文案由前端按语言渲染(log.ev.<kind>)"""
    today = datetime.date.today().isoformat()
    evs = [e for e in sched.get("events", []) if isinstance(e, dict)
           and e.get("ts", "")[:10] == today]
    evs.append({"ts": datetime.datetime.now().isoformat(timespec="seconds"),
                "kind": kind, "args": args})
    sched["events"] = evs[-300:]

def add_task(hh, mm, task):
    with lock:
        t = {"id": sched["next_id"], "date": datetime.date.today().isoformat(),
             "time": f"{hh:02d}:{mm:02d}", "task": task.strip(),
             "done": False, "last_nag": 0}
        sched["next_id"] += 1
        sched["tasks"].append(t)
        sched["rewarded_date"] = None
        add_event("task_added", time=t["time"], task=t["task"])
        save_sched(sched)
    return t

def fmt_task(t):
    mark = "✅" if t["done"] else "⏰"
    return f"{mark} #{t['id']} {t['time']} {t['task']}"

def list_tasks_text(lang):
    today = datetime.date.today().isoformat()
    items = [t for t in sched["tasks"] if t["date"] == today]
    if not items:
        return tr(lang, "list_empty")
    return (tr(lang, "list_header")
            + "\n".join(fmt_task(t) for t in items)
            + tr(lang, "list_hint"))

def maybe_reward():
    with lock:
        today = datetime.date.today().isoformat()
        if sched.get("rewarded_date") == today:
            return
        todays = [t for t in sched["tasks"] if t["date"] == today]
        if todays and all(t["done"] for t in todays):
            sched["rewarded_date"] = today
            add_event("reward")
            broadcast_tpl("reward", {})
            save_sched(sched)

def _mark_done(tid):
    """标记完成;返回任务名(未找到/已完成返回 None)"""
    with lock:
        for t in sched["tasks"]:
            if t["id"] == tid and not t["done"]:
                t["done"] = True
                add_event("task_done", task=t["task"])
                save_sched(sched)
                return t["task"]
    return None

# returns a reply string if the message was handled locally, else None
ZH_ADD = re.compile(r"提醒我.{0,6}?(\d{1,2})\s*[点时:：]\s*(\d{1,2})?\s*分?\s*(.+)")
EN_ADD = re.compile(
    r"(?:remind me|add)(?:\s+(?:a\s+)?(?:task|reminder))?"
    r"(?:\s+(?:for|on|at))?\s+(\d{1,2})(?::(\d{2}))?\s*([ap])\.?m\.?(?:\s+to\s+)?(.+)",
    re.I)
ZH_DONE = re.compile(r"^(?:完成|做完|搞定|做好了?)\s*[了啦]?\s*#?(\d+)$")
EN_DONE = re.compile(r"^(?:i\s+)?(?:done|finished|completed)\s+(?:with\s+|#?)(\d+)\s*[.!]?$", re.I)
EN_LIST = re.compile(r"\s*(my |the )?(schedule|agenda|todos?|todo list|plans?)\s*(for today)?\??", re.I)

def handle_schedule_intent(msg, lang):
    m = ZH_ADD.search(msg) or EN_ADD.search(msg)
    if m:
        g = m.groups()
        hh, mm = parse_time_hint(g[0], g[1] if len(g) > 2 else 0,
                                 g[2] if len(g) >= 4 else "")
        task = g[-1].strip("，。,. !")
        if 0 <= hh < 24 and 0 <= mm < 60 and task:
            t = add_task(hh, mm, task)
            return random.choice(TEXTS[lang]["ack"]).format(time=t["time"], task=t["task"])
    m = ZH_DONE.match(msg.strip()) or EN_DONE.match(msg.strip())
    if m:
        tid = int(m.group(1))
        name = _mark_done(tid)
        if name is None:
            return tr(lang, "notask", tid=tid)
        maybe_reward()
        return random.choice(TEXTS[lang]["done"]).format(task=name)
    if ((re.search(r"日程|安排|todo|任务列表", msg, re.I) and len(msg) <= 12)
            or EN_LIST.fullmatch(msg.strip())):
        return list_tasks_text(lang)
    return None

def parse_time_hint(hh, mm, ampm):
    hh, mm = int(hh), int(mm or 0)
    ap = (ampm or "").strip(".").lower()
    if ap.startswith("p") and hh < 12:
        hh += 12
    elif ap.startswith("a") and hh == 12:
        hh = 0
    return hh, mm

# ---------- nag watcher ----------
def nag_watcher():
    while True:
        now = time.time()
        now_hm = datetime.datetime.now().strftime("%H:%M")
        today = datetime.date.today().isoformat()
        hour = datetime.datetime.now().hour
        with lock:
            for t in sched["tasks"]:
                if t["done"] or t["date"] != today or t["time"] > now_hm:
                    continue
                if t["last_nag"] == 0:
                    t["last_nag"] = now
                    add_event("nag", time=t["time"], task=t["task"])
                    broadcast_tpl("nag", {"time": t["time"], "task": t["task"]})
                elif now - t["last_nag"] >= RENAG_INTERVAL:
                    t["last_nag"] = now
                    add_event("renag", task=t["task"])
                    broadcast_tpl("renag", {"task": t["task"]})
            save_sched(sched)
        if (hour >= 23 or hour < 6) and now - sched.get("last_sleep_nag", 0) >= 45 * 60:
            with lock:
                sched["last_sleep_nag"] = now
                add_event("sleep", hm=now_hm)
                broadcast_tpl("sleep", {"hour": f"{hour:02d}"})
                save_sched(sched)
        time.sleep(30)

threading.Thread(target=nag_watcher, daemon=True).start()

# ---------- LLM ----------
def chat(rec, msg, lang):
    local = handle_schedule_intent(msg, lang)
    if local is not None:
        rec["hist"].append({"role": "user", "content": msg})
        rec["hist"].append({"role": "assistant", "content": local})
        return local
    if not API_KEY:
        return tr(lang, "nokey")
    hist = rec["hist"]
    hist.append({"role": "user", "content": msg})
    if len(hist) > 1 + MAX_TURNS * 2:
        rec["hist"] = [_sys_msg(lang)] + hist[-MAX_TURNS * 2:]
        hist = rec["hist"]
    payload = {"model": MODEL, "messages": hist, "temperature": 0.8}
    req = urllib.request.Request(API_URL, data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json",
                 "Authorization": f"Bearer {API_KEY}"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            data = json.loads(r.read())
        reply = data["choices"][0]["message"]["content"]
    except urllib.error.HTTPError as e:
        hist.pop()
        return tr(lang, "apierr", code=e.code, msg=e.read().decode()[:200])
    except Exception as e:
        hist.pop()
        return tr(lang, "callfail", err=f"{type(e).__name__}: {e}")
    hist.append({"role": "assistant", "content": reply})
    return reply

# ---------- HTTP ----------
CTYPES = {
    ".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
    ".mjs": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
    ".json": "application/json; charset=utf-8", ".svg": "image/svg+xml",
    ".png": "image/png", ".jpg": "image/jpeg", ".ico": "image/x-icon",
    ".txt": "text/plain; charset=utf-8", ".map": "application/json",
    ".woff2": "font/woff2", }

DIST_ROOT = str(DIST.resolve())

class H(BaseHTTPRequestHandler):
    def _ensure_sid(self):
        c = self.headers.get("Cookie", "")
        m = re.search(r"(?:^|;\s*)sid=([A-Za-z0-9_-]{8,64})", c)
        self.new_cookie = m is None
        self.sid_str = m.group(1) if m else uuid.uuid4().hex
        # 仅当显式携带 X-Lang 时才视为语言切换(避免无头请求重置会话语言)
        hdr = self.headers.get("X-Lang", "")
        lang = pick_lang(hdr) if hdr else None
        with sess_lock:
            self.session = get_session(self.sid_str, lang=lang)
            if lang and self.session["lang"] != lang:
                self.session["lang"] = lang
                self.session["hist"] = [_sys_msg(lang)]
        return self.sid_str

    def _send(self, code, body, ctype="text/html; charset=utf-8"):
        b = body.encode() if isinstance(body, str) else body
        gz = (len(b) > 256 and ctype.split(";")[0].startswith(("text/", "application/"))
              and "gzip" in self.headers.get("Accept-Encoding", ""))
        if gz:
            b = gzip.compress(b)
        self.send_response(code)
        if getattr(self, "new_cookie", False):
            self.send_header("Set-Cookie",
                             f"sid={self.sid_str}; Path=/; HttpOnly; SameSite=Lax")
        self.send_header("Content-Type", ctype)
        if gz:
            self.send_header("Content-Encoding", "gzip")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def _json(self, obj):
        self._send(200, json.dumps(obj, ensure_ascii=False),
                   "application/json; charset=utf-8")

    # ---- static / SPA fallback ----
    def _static(self, path):
        idx = DIST / "index.html"
        if not idx.exists():
            self._send(500, "frontend/dist missing — run `npm run build` in frontend/",
                       "text/plain")
            return
        f = idx
        if path not in ("/", ""):
            p = (DIST / path.lstrip("/")).resolve()
            if p.is_file() and str(p).startswith(DIST_ROOT):
                f = p
        self._send(200, f.read_bytes(),
                   CTYPES.get(f.suffix.lower(), "application/octet-stream"))

    def do_GET(self):
        self._ensure_sid()
        path = urllib.parse.urlparse(self.path).path
        if path == "/api/schedule":
            today = datetime.date.today().isoformat()
            with lock:
                self._json([t for t in sched["tasks"] if t["date"] == today])
        elif path == "/api/nag":
            with sess_lock:
                inbox = self.session["inbox"]
                nags, self.session["inbox"] = inbox, []
            self._json({"nags": nags})
        elif path == "/api/log":
            with lock:
                evs = [e for e in sched.get("events", []) if isinstance(e, dict)]
            evs.reverse()  # 最新在前
            self._json(evs)
        elif path == "/api/stats":
            monday = (datetime.date.today()
                      - datetime.timedelta(days=datetime.date.today().weekday())).isoformat()
            with lock:
                week = sum(1 for t in sched["tasks"]
                           if t["done"] and t["date"] >= monday)
            self._json({"week_done": week})
        else:
            self._static(path)

    def do_POST(self):
        self._ensure_sid()
        n = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(n) or b"{}")
        path = urllib.parse.urlparse(self.path).path
        lang = self.session["lang"]
        if path == "/api/chat":
            msg = str(body.get("message", "")).strip()
            self._json({"reply": chat(self.session, msg, lang)})
        elif path == "/api/schedule/add":
            try:
                hh, mm = int(body.get("hh")), int(body.get("mm"))
            except (TypeError, ValueError):
                hh = mm = -1
            task = str(body.get("task", "")).strip()
            if 0 <= hh < 24 and 0 <= mm < 60 and task:
                t = add_task(hh, mm, task)
                self._json({"ok": True, "task": t["id"],
                            "reply": random.choice(TEXTS[lang]["ack"]).format(
                                time=t["time"], task=t["task"])})
            else:
                self._json({"ok": False, "reply": tr(lang, "badtask")})
        elif path == "/api/schedule/done":
            _mark_done(int(body.get("id", 0)))
            maybe_reward()
            self._json({"ok": True})
        elif path == "/api/reset":
            with sess_lock:
                self.session["hist"] = [_sys_msg(lang)]
            self._json({"ok": True})
        else:
            self._send(404, "not found", "text/plain")

    def log_message(self, *a):
        pass

if __name__ == "__main__":
    print(f"listening on :{PORT}, model={MODEL}, "
          f"key={'set' if API_KEY else 'MISSING'}, "
          f"dist={'OK' if (DIST / 'index.html').exists() else 'MISSING'}")
    ThreadingHTTPServer(("0.0.0.0", PORT), H).serve_forever()
