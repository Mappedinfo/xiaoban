// 本地数据引擎:所有状态存 localStorage,浏览器即后端
const P = 'kompa.demo.'

export function load(key, fallback) {
  try {
    const v = JSON.parse(localStorage.getItem(P + key))
    return v === null || v === undefined ? fallback : v
  } catch {
    return fallback
  }
}

export function save(key, val) {
  localStorage.setItem(P + key, JSON.stringify(val))
}

export const store = {
  get tasks() { return load('tasks', []) },
  set tasks(v) { save('tasks', v) },

  get meta() { return load('meta', { nextId: 1, rewardedDate: null, lastSleepNag: 0 }) },
  set meta(v) { save('meta', v) },

  get events() { return load('events', []) },
  set events(v) { save('events', v.slice(-300)) },

  get history() { return load('history', []) },
  set history(v) { save('history', v) },

  get settings() {
    return load('settings', {
      key: '',
      url: 'https://dashscope.aliyuncs.com/compatible-mode/v1',
      model: 'qwen-plus',
    })
  },
  set settings(v) { save('settings', v) },
}

export function today() {
  return new Date().toLocaleDateString('sv') // YYYY-MM-DD(本地时区)
}

function addEvent(kind, args = {}) {
  const tstamp = new Date().toISOString()
  const keep = store.events.filter(e =>
    typeof e === 'object' && (e.ts || '').slice(0, 10) === today())
  keep.push({ ts: tstamp, kind, args })
  store.events = keep
}

// ---------- 任务操作(全部本地) ----------
export function addTask(hh, mm, task) {
  const meta = store.meta
  const tasks = store.tasks
  const t = {
    id: meta.nextId++,
    date: today(),
    time: `${String(hh).padStart(2, '0')}:${String(mm).padStart(2, '0')}`,
    task: task.trim(),
    done: false,
    lastNag: 0,
  }
  tasks.push(t)
  store.tasks = tasks
  store.meta = meta
  meta.rewardedDate = null // 有新任务后当天可再触发奖励
  store.meta = meta
  addEvent('task_added', { time: t.time, task: t.task })
  return t
}

export function markDone(id) {
  const tasks = store.tasks
  for (const t of tasks) {
    if (t.id === id && !t.done) {
      t.done = true
      store.tasks = tasks
      addEvent('task_done', { task: t.task })
      return t.task
    }
  }
  return null
}

export function todaysTasks() {
  const d = today()
  return store.tasks.filter(t => t.date === d)
}

export function maybeReward() {
  const meta = store.meta
  const todays = todaysTasks()
  if (!todays.length || meta.rewardedDate === today()) return false
  if (todays.every(t => t.done)) {
    meta.rewardedDate = today()
    store.meta = meta
    addEvent('reward')
    return true
  }
  return false
}

// ---------- 导出 / 导入(不含 API Key) ----------
const DATA_KEYS = ['tasks', 'meta', 'events']
const OPTIONAL_KEYS = ['history']

export function exportData() {
  const data = { _app: 'kompa-demo', _version: 1, exportedAt: new Date().toISOString() }
  for (const k of [...DATA_KEYS, ...OPTIONAL_KEYS]) {
    const v = load(k, null)
    if (v !== null) data[k] = v
  }
  return JSON.stringify(data, null, 1)
}

export function importData(jsonText) {
  const data = JSON.parse(jsonText)
  if (data._app !== 'kompa-demo') throw new Error('not a kompa export file')
  for (const k of DATA_KEYS) {
    if (k in data) save(k, data[k])
  }
}
