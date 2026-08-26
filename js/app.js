/* 小伴 · 傲娇陪伴机器人（纯前端版）
 * 对话走用户自配置的阿里云百炼 OpenAI 兼容接口；
 * 日程、记忆、奖励、深夜提醒全部保存在浏览器 localStorage。 */
(function () {
  const { createApp } = Vue;

  const LS = {
    settings: "xb_settings",
    history: "xb_history",
    tasks: "xb_tasks",
    meta: "xb_meta",
  };

  const SYSTEM_PROMPT =
    "你叫小伴，是一个有点小傲娇的陪伴型AI朋友兼日程监督员，住在暮光森林里。" +
    "你嘴上不饶人但其实非常关心对方：表达关心时常用「才、才不是担心你呢」这类别扭的说法。" +
    "监督日程时：对方拖延就假装生气地催促，比如「哼，都几点了还不做，我可是在替你着急，笨蛋」；" +
    "对方完成了任务就嘴硬地表扬，比如「做得还行吧……好吧，其实挺棒的，哼」。" +
    "回复口语化、简短自然，像朋友聊天，不要用列表和标题，偶尔用一两个emoji。" +
    "日程的添加、查看、完成由系统自动处理，你只需用傲娇的语气回应即可。";

  const MAX_TURNS = 20;
  const RENAG_INTERVAL = 15 * 60 * 1000;
  const SLEEP_INTERVAL = 45 * 60 * 1000;

  const pick = (arr) => arr[Math.floor(Math.random() * arr.length)];

  const TSUNDERE_ACK = [
    "记下了记下了，{time} {task}。哼，才不是特意帮你记的，只是顺手而已。",
    "好啦，{time} {task}，我帮你盯着。到时候可别想偷懒哦。",
    "{time} {task}，已记录。你最好乖乖去做，不然……哼，你自己知道的。",
  ];
  const TSUNDERE_NAG = [
    "喂！{time} 的「{task}」时间到了！还不快去做？才、才不是担心你完不成呢……哼！",
    "都到点了！「{task}」！你是打算让我一直等下去吗？笨蛋！",
    "咳咳……「{task}」的时间到了哦。我提醒你可不是因为关心你，只是职责所在！",
    "{time} 到了，「{task}」做了没有？没做的话……我、我可要生气了！",
  ];
  const TSUNDERE_RENAG = [
    "还没做？！「{task}」都拖了多久了！你你你……快去啦！",
    "哼，我就知道你还没做「{task}」。再不去做，我可不理你了……骗你的，快去做！",
    "「{task}」！！这是我第好几次提醒了！真是的，拿你没办法……",
  ];
  const TSUNDERE_DONE = [
    "「{task}」做完了？哼，做得还行吧……好吧，其实挺棒的。",
    "哦？「{task}」完成了？不、不错嘛。才没有要夸你的意思！",
    "完成了「{task}」啊……嗯，乖。今天表现可以，继续保持哦。",
  ];
  const TSUNDERE_REWARD = [
    "等等……今天的日程全、全部完成了？！哼……今天就勉强承认你超厉害吧。这是特别奖励：本小伴的盖章认证一次！🎉 先别得意，回头检查一下有没有落下什么事没记，明天的安排也可以先丢给我哦。",
    "全部做完了？不可能吧……让我看看……居然是真的！好吧好吧，奖励你一朵小红花 🌸 才不是特意准备的！对了，再想想有没有漏掉的事，别到时候想起来了赖我。",
    "今日日程全清！厉害厉害，拍拍手 👏 奖励就是……今晚可以理直气壮地休息！睡前再检查一下有没有落下的，有遗漏随时告诉我，哼。",
  ];
  const TSUNDERE_SLEEP = [
    "都 {hour} 点了！还不睡觉？熬夜会变笨的……才、才不是担心你，是你明天起不来又要怪我！快去睡！",
    "{hour} 点了还在浪？手机放下，关灯，睡觉！明天精神不好可别找我哭诉……哼。",
    "喂，{hour} 点了诶。再不睡的话……我、我就要开启无限唠叨模式了！晚安啦，笨蛋。",
  ];

  const fmt = (tpl, obj) => tpl.replace(/\{(\w+)\}/g, (_, k) => obj[k]);
  const todayStr = () => {
    const d = new Date();
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
  };
  const nowHM = () => {
    const d = new Date();
    return `${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`;
  };

  function load(key, fallback) {
    try {
      const v = JSON.parse(localStorage.getItem(key));
      return v === null || v === undefined ? fallback : v;
    } catch (e) { return fallback; }
  }
  function save(key, val) { localStorage.setItem(key, JSON.stringify(val)); }

  createApp({
    data() {
      return {
        messages: [],
        input: "",
        typing: false,
        showSettings: false,
        settings: load(LS.settings, { key: "", url: "https://dashscope.aliyuncs.com/compatible-mode/v1", model: "qwen-plus" }),
        draft: { key: "", url: "", model: "" },
        history: load(LS.history, [{ role: "system", content: SYSTEM_PROMPT }]),
        tasks: load(LS.tasks, []),
        meta: load(LS.meta, { nextId: 1, rewardedDate: null, lastSleepNag: 0 }),
        msgId: 1,
      };
    },
    computed: {
      todayTasks() {
        return this.tasks.filter((t) => t.date === todayStr());
      },
    },
    mounted() {
      if (!this.settings.key) this.showSettings = true;
      this.addMsg("bot", "你好呀，我是小伴 🧚 欢迎来到暮光森林～有日程要交给我盯着吗？才、才不是想管你，就是怕你忘了而已！");
      setInterval(this.tick, 15000);
      setTimeout(this.tick, 3000);
    },
    methods: {
      addMsg(role, text, nag = false) {
        this.messages.push({ id: this.msgId++, role, text, nag });
        this.$nextTick(() => {
          const log = this.$refs.log;
          if (log) log.scrollTop = log.scrollHeight;
        });
      },

      /* ---------- 日程意图（本地解析，不烧 token） ---------- */
      handleIntent(msg) {
        let m = msg.match(/提醒我.{0,6}?(\d{1,2})\s*[点时:：]\s*(\d{1,2})?\s*分?\s*(.+)/);
        if (m) {
          const hh = parseInt(m[1], 10);
          const mm = parseInt(m[2] || "0", 10);
          const task = m[3].replace(/[，。,. ]+$/, "").trim();
          if (hh >= 0 && hh < 24 && mm >= 0 && mm < 60 && task) {
            const t = {
              id: this.meta.nextId++, date: todayStr(),
              time: `${String(hh).padStart(2, "0")}:${String(mm).padStart(2, "0")}`,
              task, done: false, lastNag: 0,
            };
            this.tasks.push(t);
            this.meta.rewardedDate = null;
            this.persist();
            return fmt(pick(TSUNDERE_ACK), { time: t.time, task: t.task });
          }
        }
        m = msg.trim().match(/^(?:完成|做完|搞定|做好了?)\s*[了啦]?\s*#?(\d+)$/);
        if (m) {
          const tid = parseInt(m[1], 10);
          const t = this.tasks.find((x) => x.id === tid && !x.done);
          if (!t) return `嗯？没有找到 #${tid} 这个日程，或者它早就完成了。你是不是记错了，笨蛋？`;
          t.done = true;
          this.persist();
          const reply = fmt(pick(TSUNDERE_DONE), { task: t.task });
          this.maybeReward();
          return reply;
        }
        if (/日程|安排|任务列表|todo/i.test(msg) && msg.length <= 12) {
          const items = this.todayTasks;
          if (!items.length) return "今天还没有日程哦。哼，要不要我帮你安排一下？才不是想管你，就是怕你虚度光阴。";
          const lines = items.map((t) => `${t.done ? "✅" : "⏰"} #${t.id} ${t.time} ${t.task}`);
          return "今天的日程，给我好好看着：\n" + lines.join("\n") + "\n做完要说一声哦，比如「完成了1」。";
        }
        return null;
      },

      doneTask(id) {
        const t = this.tasks.find((x) => x.id === id && !x.done);
        if (!t) return;
        t.done = true;
        this.persist();
        this.addMsg("bot", fmt(pick(TSUNDERE_DONE), { task: t.task }));
        this.maybeReward();
      },

      maybeReward() {
        const today = todayStr();
        if (this.meta.rewardedDate === today) return;
        const items = this.tasks.filter((t) => t.date === today);
        if (items.length && items.every((t) => t.done)) {
          this.meta.rewardedDate = today;
          this.persist();
          this.addMsg("bot", pick(TSUNDERE_REWARD), true);
        }
      },

      /* ---------- 定时巡检：催促 + 深夜提醒 ---------- */
      tick() {
        const now = Date.now();
        const hm = nowHM();
        const today = todayStr();
        for (const t of this.tasks) {
          if (t.done || t.date !== today || t.time > hm) continue;
          if (!t.lastNag) {
            this.addMsg("bot", fmt(pick(TSUNDERE_NAG), t), true);
            t.lastNag = now;
          } else if (now - t.lastNag >= RENAG_INTERVAL) {
            this.addMsg("bot", fmt(pick(TSUNDERE_RENAG), t), true);
            t.lastNag = now;
          }
        }
        const hour = new Date().getHours();
        if ((hour >= 23 || hour < 6) && now - (this.meta.lastSleepNag || 0) >= SLEEP_INTERVAL) {
          this.addMsg("bot", fmt(pick(TSUNDERE_SLEEP), { hour: String(hour).padStart(2, "0") }), true);
          this.meta.lastSleepNag = now;
        }
        this.persist();
      },

      /* ---------- 大模型调用 ---------- */
      async callLLM(msg) {
        if (!this.settings.key) {
          this.showSettings = true;
          return "（还没配置 API Key 哦，先在右上角 ⚙ 里填好百炼的 Key 吧，填完我才能动脑……哼。）";
        }
        this.history.push({ role: "user", content: msg });
        if (this.history.length > 1 + MAX_TURNS * 2) {
          this.history = this.history.slice(0, 1).concat(this.history.slice(-MAX_TURNS * 2));
        }
        const base = (this.settings.url || "").replace(/\/+$/, "");
        try {
          const r = await fetch(`${base}/chat/completions`, {
            method: "POST",
            headers: {
              "Content-Type": "application/json",
              Authorization: `Bearer ${this.settings.key}`,
            },
            body: JSON.stringify({
              model: this.settings.model || "qwen-plus",
              messages: this.history,
              temperature: 0.8,
            }),
          });
          const data = await r.json();
          if (!r.ok) {
            this.history.pop();
            return `（API 错误 ${r.status}：${(data.error && data.error.message) || "未知错误"}，检查一下 ⚙ 里的配置吧）`;
          }
          const reply = data.choices[0].message.content;
          this.history.push({ role: "assistant", content: reply });
          save(LS.history, this.history);
          return reply;
        } catch (e) {
          this.history.pop();
          return `（网络出错了：${e.message}）`;
        }
      },

      async send() {
        const text = this.input.trim();
        if (!text) return;
        this.input = "";
        this.addMsg("user", text);
        this.typing = true;
        let reply = this.handleIntent(text);
        if (reply !== null) {
          this.history.push({ role: "user", content: text });
          this.history.push({ role: "assistant", content: reply });
          save(LS.history, this.history);
          await new Promise((r) => setTimeout(r, 350)); // 一点点拟人停顿
        } else {
          reply = await this.callLLM(text);
        }
        this.typing = false;
        this.addMsg("bot", reply);
      },

      resetChat() {
        this.messages = [];
        this.history = [{ role: "system", content: SYSTEM_PROMPT }];
        save(LS.history, this.history);
        this.addMsg("bot", "对话清空了。哼，反正我们还会再聊的，对吧？");
      },

      saveSettings() {
        this.settings = {
          key: this.draft.key.trim() || this.settings.key,
          url: this.draft.url.trim() || this.settings.url,
          model: this.draft.model.trim() || this.settings.model,
        };
        save(LS.settings, this.settings);
        this.showSettings = false;
        this.addMsg("bot", "配置保存好啦。哼，从现在起我就是有大脑的精灵了～");
      },

      persist() {
        save(LS.tasks, this.tasks);
        save(LS.meta, this.meta);
      },
    },
  }).mount("#app");
})();
