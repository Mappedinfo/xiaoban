// 看护引擎:浏览器版的 nag_watcher(app.py 同源逻辑移植)
// 每 30s 检查到期任务 → 系统通知 + 页内弹条;标签页保持打开即生效
import { ref } from 'vue'
import i18n from '../i18n'
import { store, todaysTasks, maybeReward } from './store'
import { TEXTS } from './texts'

const RENAG_MS = 15 * 60 * 1000
const SLEEP_EVERY_MS = 45 * 60 * 1000

// 页内弹条队列(NagToast 组件消费)
export const toastQueue = ref([])

export function pushToast(text) {
  toastQueue.value.push(text)
}

function notify(text) {
  pushToast(text)
  try {
    if ('Notification' in window && Notification.permission === 'granted') {
      new Notification('🧚 小伴 · Kompa', { body: text })
    }
  } catch { /* 部分环境限制,忽略 */ }
}

function tsun(key, kw) {
  const lang = i18n.global.locale.value === 'en' ? 'en' : 'zh'
  const tpl = TEXTS[lang][key]
  return tpl[Math.floor(Math.random() * tpl.length)].replace(
    /\{(\w+)\}/g, (_, k) => (kw && k in kw ? kw[k] : `{${k}}`))
}

export function notifState() {
  if (!('Notification' in window)) return 'unavailable'
  return Notification.permission // 'default' | 'granted' | 'denied'
}

export function askNotifPermission() {
  if (!('Notification' in window)) return Promise.resolve('unavailable')
  return Notification.requestPermission()
}

const pad2 = n => String(n).padStart(2, '0')

export function tick() {
  const now = new Date()
  const hm = `${pad2(now.getHours())}:${pad2(now.getMinutes())}`
  const tasks = store.tasks
  let dirty = false

  for (const t of tasks) {
    if (t.done || t.time > hm || t.date !== todayStr(now)) continue
    if (!t.lastNag) {
      t.lastNag = Date.now()
      dirty = true
      notify(tsun('nag', { time: t.time, task: t.task }))
      logEvent('nag', { time: t.time, task: t.task })
    } else if (Date.now() - t.lastNag >= RENAG_MS) {
      t.lastNag = Date.now()
      dirty = true
      notify(tsun('renag', { task: t.task }))
      logEvent('renag', { task: t.task })
    }
  }
  if (dirty) store.tasks = tasks

  const meta = store.meta
  const hour = now.getHours()
  if ((hour >= 23 || hour < 6) &&
      Date.now() - (meta.lastSleepNag || 0) >= SLEEP_EVERY_MS) {
    meta.lastSleepNag = Date.now()
    store.meta = meta
    notify(tsun('sleep', { hour: pad2(hour) }))
    logEvent('sleep', { hm })
  }

  if (maybeReward()) {
    notify(tsun('reward'))
  }
}

function todayStr(d = new Date()) {
  return `${d.getFullYear()}-${pad2(d.getMonth() + 1)}-${pad2(d.getDate())}`
}

function logEvent(kind, args) {
  const keep = store.events.filter(e =>
    typeof e === 'object' && (e.ts || '').slice(0, 10) === todayStr())
  keep.push({ ts: new Date().toISOString(), kind, args })
  store.events = keep
}

let started = false
export function startGuardian() {
  if (started) return
  started = true
  tick()
  setInterval(tick, 30 * 1000)
}
