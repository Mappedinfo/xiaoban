# 小伴 / Kompa 🌱

傲娇陪伴型 AI 朋友 + 日程监督员。可多人访问的 Web 应用:每个浏览器会话拥有独立的
对话上下文与催促收件箱,界面支持中 / 英双语,后端话术同步双语。

## 架构

```
浏览器 (Vue 3 SPA, 静态产物 ~63KB gzip)
   │  fetch /api/*  (cookie 会话 + X-Lang 语言头)
   ▼
app.py —— Python 标准库 ThreadingHTTPServer(无框架、无第三方依赖)
   ├── 静态托管 frontend/dist(SPA history 回退 + gzip)
   ├── 会话管理:sid cookie → 对话历史/语言/催促信箱(LRU ≤64)
   ├── 日程存储 schedule.json(结构化事件流,锁保护)
   ├── 后台线程:到期催促 / 15 分钟再催 / 深夜催睡 / 全清奖励
   └── texts.py:zh/en 傲娇话术模板 + 人设提示词
        ▼
阿里云百炼 DashScope(OpenAI 兼容接口,qwen-plus)
```

## 目录

```
app.py            后端服务(Python 标准库)
texts.py          双语文案(人设、傲娇模板、本地意图回复)
frontend/         Vue 3 + Vite + vue-router + vue-i18n 源码
  src/views/      三个页面:今日 / 聊天 / 记录
  src/components/ NavBar、NagToast、ProgressRing、TaskItem
  src/locales/    zh-CN.json、en-US.json(界面文案)
  dist/           构建产物(由 app.py 托管,已 gitignore)
schedule.json     运行数据(已 gitignore)
.env              机密(已 gitignore,.env.example 为模板)
```

## 开发

```bash
# 后端(先构建一次前端)
cd frontend && npm install && npm run build
cd .. && python3 app.py            # http://localhost:8081

# 前端热更开发(代理 /api → 8081,需后端在跑)
cd frontend && npm run dev
```

## 多语言

- **界面**:编辑 `frontend/src/locales/*.json`,右下角按钮切换,
  持久化在 localStorage,初始跟随浏览器语言。
- **后端话术**:编辑 `texts.py` 的 `TEXTS`;前端每个请求带 `X-Lang`,
  傲娇回复、催促、奖励按会话语言渲染。新增语言 = 新增一个键 + 前端一个 json。
- 记录页事件按 `kind` 结构化存储,客户端本地化渲染。

## 会话模型

匿名 `sid` cookie 区分访客:对话上下文、语言、催促信箱互相独立;
日程为共享看板(家庭/团队共用)。催促会按各会话语言广播给所有在线会话。
接正式账号体系(注册/登录/OAuth)是下一步的独立工作。

## 部署(树莓派)

`/etc/systemd/system/companion-bot.service` 以 `sys001` 运行
`python3 /home/sys001/workspace/companion-bot/app.py`,`Restart=always`。
更新流程:`git pull && cd frontend && npm run build && sudo systemctl restart companion-bot`。
