#!/usr/bin/env python3
"""Companion chat bot + tsundere schedule supervisor. Stdlib only. Port 8081."""
import json, os, pathlib, re, random, threading, time, datetime
import urllib.request, urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BASE = pathlib.Path(__file__).parent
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
RENAG_INTERVAL = 15 * 60  # seconds

SYSTEM_PROMPT = (
    "你叫小伴，是一个有点小傲娇的陪伴型AI朋友兼日程监督员。"
    "你嘴上不饶人但其实非常关心对方：表达关心时常用「才、才不是担心你呢」这类别扭的说法。"
    "监督日程时：对方拖延就假装生气地催促，比如「哼，都几点了还不做，我可是在替你着急，笨蛋」；"
    "对方完成了任务就嘴硬地表扬，比如「做得还行吧……好吧，其实挺棒的，哼」。"
    "回复口语化、简短自然，像朋友聊天，不要用列表和标题，偶尔用一两个emoji。"
    "日程的添加、查看、完成由系统自动处理，你只需用傲娇的语气回应即可。"
)

history = [{"role": "system", "content": SYSTEM_PROMPT}]

# ---------- schedule storage ----------
lock = threading.Lock()

def load_sched():
    if SCHED_FILE.exists():
        try:
            return json.loads(SCHED_FILE.read_text())
        except Exception:
            pass
    return {"next_id": 1, "tasks": []}

def save_sched(d):
    SCHED_FILE.write_text(json.dumps(d, ensure_ascii=False, indent=1))

sched = load_sched()
pending_nags = []

TSUNDERE_ACK = [
    "记下了记下了，{time} {task}。哼，才不是特意帮你记的，只是顺手而已。",
    "好啦，{time} {task}，我帮你盯着。到时候可别想偷懒哦。",
    "{time} {task}，已记录。你最好乖乖去做，不然……哼，你自己知道的。",
]
TSUNDERE_NAG = [
    "喂！{time} 的「{task}」时间到了！还不快去做？才、才不是担心你完不成呢……哼！",
    "都到点了！「{task}」！你是打算让我一直等下去吗？笨蛋！",
    "咳咳……「{task}」的时间到了哦。我提醒你可不是因为关心你，只是职责所在！",
    "{time} 到了，「{task}」做了没有？没做的话……我、我可要生气了！",
]
TSUNDERE_RENAG = [
    "还没做？！「{task}」都拖了多久了！你你你……快去啦！",
    "哼，我就知道你还没做「{task}」。再不去做，我可不理你了……骗你的，快去做！",
    "「{task}」！！这是我第好几次提醒了！真是的，拿你没办法……",
]
TSUNDERE_DONE = [
    "「{task}」做完了？哼，做得还行吧……好吧，其实挺棒的。",
    "哦？「{task}」完成了？不、不错嘛。才没有要夸你的意思！",
    "完成了「{task}」啊……嗯，乖。今天表现可以，继续保持哦。",
]

TSUNDERE_REWARD = [
    "等等……今天的日程全、全部完成了？！哼……今天就勉强承认你超厉害吧。这是特别奖励：本小伴的盖章认证一次！🎉 先别得意，回头检查一下有没有落下什么事没记，明天的安排也可以先丢给我哦。",
    "全部做完了？不可能吧……让我看看……居然是真的！好吧好吧，奖励你一朵小红花 🌸 才不是特意准备的！对了，再想想有没有漏掉的事，别到时候想起来了赖我。",
    "今日日程全清！厉害厉害，拍拍手 👏 奖励就是……今晚可以理直气壮地休息！睡前再检查一下有没有落下的，有遗漏随时告诉我，哼。",
]

TSUNDERE_SLEEP = [
    "都 {hour} 点了！还不睡觉？熬夜会变笨的……才、才不是担心你，是你明天起不来又要怪我！快去睡！",
    "{hour} 点了还在浪？手机放下，关灯，睡觉！明天精神不好可别找我哭诉……哼。",
    "喂，{hour} 点了诶。再不睡的话……我、我就要开启无限唠叨模式了！晚安啦，笨蛋。",
]

def add_task(hh, mm, task):
    with lock:
        t = {"id": sched["next_id"], "date": datetime.date.today().isoformat(),
             "time": f"{hh:02d}:{mm:02d}", "task": task.strip(),
             "done": False, "last_nag": 0}
        sched["next_id"] += 1
        sched["tasks"].append(t)
        sched["rewarded_date"] = None
        add_event(f"➕ 新增日程 {t['time']}「{t['task']}」")
        save_sched(sched)
    return t

def add_event(text):
    """互动事件记录(需持锁调用):只保留当天、上限 300 条"""
    today = datetime.date.today().isoformat()
    evs = [e for e in sched.get("events", []) if e["ts"][:10] == today]
    evs.append({"ts": datetime.datetime.now().isoformat(timespec="seconds"), "text": text})
    sched["events"] = evs[-300:]

def fmt_task(t):
    mark = "✅" if t["done"] else "⏰"
    return f"{mark} #{t['id']} {t['time']} {t['task']}"

def list_tasks_text():
    today = datetime.date.today().isoformat()
    items = [t for t in sched["tasks"] if t["date"] == today]
    if not items:
        return "今天还没有日程哦。哼，要不要我帮你安排一下？才不是想管你，就是怕你虚度光阴。"
    lines = "今天的日程，给我好好看着：\n" + "\n".join(fmt_task(t) for t in items)
    lines += "\n做完要说一声哦，比如「完成了1」。"
    return lines

def maybe_reward():
    today = datetime.date.today().isoformat()
    with lock:
        if sched.get("rewarded_date") == today:
            return
        todays = [t for t in sched["tasks"] if t["date"] == today]
        if todays and all(t["done"] for t in todays):
            pending_nags.append(random.choice(TSUNDERE_REWARD))
            sched["rewarded_date"] = today
            add_event("🎉 今日日程全部完成,发放奖励!")
            save_sched(sched)

# returns a string reply if the message was handled locally, else None
def handle_schedule_intent(msg):
    m = re.search(r"提醒我.{0,6}?(\d{1,2})\s*[点时:：]\s*(\d{1,2})?\s*分?\s*(.+)", msg)
    if m:
        hh = int(m.group(1)); mm = int(m.group(2) or 0); task = m.group(3).strip("，。,. ")
        if 0 <= hh < 24 and 0 <= mm < 60 and task:
            t = add_task(hh, mm, task)
            return random.choice(TSUNDERE_ACK).format(time=t["time"], task=t["task"])
    m = re.search(r"^(?:完成|做完|搞定|做好了?)\s*[了啦]?\s*#?(\d+)$", msg.strip())
    if m:
        tid = int(m.group(1))
        reply = None
        with lock:
            for t in sched["tasks"]:
                if t["id"] == tid and not t["done"]:
                    t["done"] = True
                    add_event(f"✅ 完成了「{t['task']}」")
                    save_sched(sched)
                    reply = random.choice(TSUNDERE_DONE).format(task=t["task"])
                    break
        if reply is None:
            return f"嗯？没有找到 #{tid} 这个日程，或者它早就完成了。你是不是记错了，笨蛋？"
        maybe_reward()
        return reply
    if re.search(r"日程|安排|todo|任务列表", msg, re.I) and len(msg) <= 12:
        return list_tasks_text()
    return None

# ---------- nag watcher ----------
def nag_watcher():
    while True:
        now = time.time()
        now_hm = datetime.datetime.now().strftime("%H:%M")
        today = datetime.date.today().isoformat()
        with lock:
            for t in sched["tasks"]:
                if t["done"] or t["date"] != today or t["time"] > now_hm:
                    continue
                if t["last_nag"] == 0:
                    pending_nags.append(random.choice(TSUNDERE_NAG).format(**t))
                    add_event(f"🔔 到点催促:{t['time']}「{t['task']}」")
                    t["last_nag"] = now
                elif now - t["last_nag"] >= RENAG_INTERVAL:
                    pending_nags.append(random.choice(TSUNDERE_RENAG).format(**t))
                    add_event(f"🔁 再次催促:「{t['task']}」")
                    t["last_nag"] = now
            save_sched(sched)
        hour = datetime.datetime.now().hour
        if (hour >= 23 or hour < 6) and now - sched.get("last_sleep_nag", 0) >= 45 * 60:
            with lock:
                pending_nags.append(random.choice(TSUNDERE_SLEEP).format(hour=f"{hour:02d}"))
                sched["last_sleep_nag"] = now
                add_event(f"🌙 提醒睡觉({now_hm})")
                save_sched(sched)
        time.sleep(30)

threading.Thread(target=nag_watcher, daemon=True).start()

# ---------- LLM ----------
def chat(msg):
    global history
    local = handle_schedule_intent(msg)
    if local is not None:
        history.append({"role": "user", "content": msg})
        history.append({"role": "assistant", "content": local})
        return local
    if not API_KEY:
        return "（服务端还没配置 DASHSCOPE_API_KEY）"
    history.append({"role": "user", "content": msg})
    if len(history) > 1 + MAX_TURNS * 2:
        history = history[:1] + history[-MAX_TURNS * 2:]
    payload = {"model": MODEL, "messages": history, "temperature": 0.8}
    req = urllib.request.Request(API_URL, data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json",
                 "Authorization": f"Bearer {API_KEY}"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            data = json.loads(r.read())
        reply = data["choices"][0]["message"]["content"]
    except urllib.error.HTTPError as e:
        history.pop()
        return f"（API 错误 {e.code}: {e.read().decode()[:200]}）"
    except Exception as e:
        history.pop()
        return f"（调用失败: {type(e).__name__}: {e}）"
    history.append({"role": "assistant", "content": reply})
    return reply

# ---------- HTTP ----------
class H(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="text/html; charset=utf-8"):
        b = body.encode() if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def _json(self, obj):
        self._send(200, json.dumps(obj, ensure_ascii=False),
                   "application/json; charset=utf-8")

    def do_GET(self):
        global pending_nags
        pages = {"/": "index.html", "/index.html": "index.html",
                 "/chat": "chat.html", "/log": "log.html"}
        if self.path in pages:
            self._send(200, (BASE / pages[self.path]).read_bytes(),
                       "text/html; charset=utf-8")
        elif self.path == "/styles.css":
            self._send(200, (BASE / "styles.css").read_bytes(), "text/css; charset=utf-8")
        elif self.path == "/app.js":
            self._send(200, (BASE / "app.js").read_bytes(),
                       "application/javascript; charset=utf-8")
        elif self.path == "/api/schedule":
            today = datetime.date.today().isoformat()
            with lock:
                self._json([t for t in sched["tasks"] if t["date"] == today])
        elif self.path == "/api/nag":
            with lock:
                nags, pending_nags = pending_nags, []
            self._json({"nags": nags})
        elif self.path == "/api/log":
            with lock:
                evs = list(sched.get("events", []))
            evs.reverse()  # 最新在前
            self._json(evs)
        elif self.path == "/api/stats":
            monday = (datetime.date.today()
                      - datetime.timedelta(days=datetime.date.today().weekday())).isoformat()
            with lock:
                week = sum(1 for t in sched["tasks"]
                           if t["done"] and t["date"] >= monday)
            self._json({"week_done": week})
        else:
            self._send(404, "not found", "text/plain")

    def do_POST(self):
        global history
        n = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(n) or b"{}")
        if self.path == "/api/chat":
            self._json({"reply": chat(body.get("message", "").strip())})
        elif self.path == "/api/schedule/add":
            try:
                hh, mm = int(body.get("hh")), int(body.get("mm"))
            except (TypeError, ValueError):
                hh = mm = -1
            task = str(body.get("task", "")).strip()
            if 0 <= hh < 24 and 0 <= mm < 60 and task:
                t = add_task(hh, mm, task)
                self._json({"ok": True, "task": t["id"],
                            "reply": random.choice(TSUNDERE_ACK).format(
                                time=t["time"], task=t["task"])})
            else:
                self._json({"ok": False, "reply": "时间或事项不对劲,再检查一下?哼。"})
        elif self.path == "/api/schedule/done":
            tid = int(body.get("id", 0))
            with lock:
                for t in sched["tasks"]:
                    if t["id"] == tid and not t["done"]:
                        t["done"] = True
                        add_event(f"✅ 完成了「{t['task']}」")
                        save_sched(sched)
            maybe_reward()
            self._json({"ok": True})
        elif self.path == "/api/reset":
            history = [{"role": "system", "content": SYSTEM_PROMPT}]
            self._json({"ok": True})
        else:
            self._send(404, "not found", "text/plain")

    def log_message(self, *a):
        pass

if __name__ == "__main__":
    print(f"listening on :{PORT}, model={MODEL}, key={'set' if API_KEY else 'MISSING'}")
    ThreadingHTTPServer(("0.0.0.0", PORT), H).serve_forever()
