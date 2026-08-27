# 小伴 / Kompa 🧚

傲娇陪伴型 AI 朋友 + 日程监督员。**双版本并行开发**:

| | 展示版(纯前端) | 完整版(前后端) |
|---|---|---|
| 位置 | `demo/` → 构建到 `docs/` | `frontend/` + `app.py` |
| 运行环境 | 任意静态托管(GitHub Pages)| 树莓派等常驻主机 |
| API Key | 访客自带,存浏览器 localStorage,可清除 | 服务端 `.env` 保管 |
| 数据存储 | 全部本机 localStorage,支持导出/导入 JSON | 服务端 schedule.json 共享看板 |
| 多用户 | 不需要登录 | 匿名会话隔离(账号体系待建) |
| 到点催促/深夜催睡/全清奖励 | 浏览器通知(标签页需打开)| 服务端线程 7×24 看护 ✓ |

## 展示版(Pages)

https://mappedinfo.github.io/xiaoban/ ← 构建产物提交在 `docs/`,Pages 以
「main 分支 + /docs 目录」托管(vite base 已设为 `/xiaoban/`)。

```bash
cd demo && npm install && npm run build   # 输出到 ../docs/
```

功能:聊天直连百炼兼容接口(CORS 官方支持)、日程本地增删 + 自然语言
「提醒我18点写报告 / done 3」、到期浏览器通知催促、15 分钟再催、23 点后催睡、
全清奖励、互动记录、一键导出备份。

## 完整版(自托管)

```bash
cp .env.example .env          # 填 DASHSCOPE_API_KEY
cd frontend && npm install && npm run build
cd .. && python3 app.py       # http://localhost:8081
# 前端热更开发:cd frontend && npm run dev(代理 /api → 8081)
```

树莓派部署:`systemd` 单元运行 `python3 app.py`(Restart=always),
更新 = 拉代码 + 重启。多语言扩展、会话模型详见下方说明。

## 双语文案在哪改

- 界面文案:`demo/src/locales/*.json` 与 `frontend/src/locales/*.json`
- 傲娇话术/人设:完整版在 `texts.py`;演示版在 `demo/src/lib/texts.js`
- 新增语言 = 两处各加一个键

## 推送流程(在 Mac 上)

```bash
# 0. 保底:把当前 Pages 上的旧版存到 legacy 分支(旧仓库本地副本里执行)
git push origin main:legacy-site

# 1. 从树莓派拉取本仓库(Mac 需能 SSH 到 Pi)
git clone sys001@<PI_IP>:/home/sys001/workspace/companion-bot xiaoban
cd xiaoban

# 2. 覆盖远端 main(docs/ 已含构建产物,Pages 无需重新构建)
git push -f origin main

# 3. GitHub 仓库 Settings → Pages:Source 改为 main + /docs 目录
```

## 目录速览

```
app.py texts.py      完整版后端(stdlib HTTP + 会话 + 双语话术)
frontend/            完整版 Vue3 SPA(src→dist)
demo/                展示版纯前端应用(src→../docs/)
docs/                展示版构建产物(Pages 托管入口,已入库)
.env.example         机密模板;schedule.json 为运行数据不入库
```

## 会话与多用户(完整版)

匿名 `sid` cookie 区分访客:对话上下文、语言、催促信箱互相独立;
只有显式携带 `X-Lang` 头才切换会话语言。接正式账号体系是后续独立工作。
