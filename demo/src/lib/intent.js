// 本地意图解析:与 app.py 的正则同源。纯模块,可在 Node 中单测。
const ZH_ADD = /提醒我.{0,6}?(\d{1,2})\s*[点时:：]\s*(\d{1,2})?\s*分?\s*(.+)/
const EN_ADD = /(?:remind me|add)(?:\s+(?:a\s+)?(?:task|reminder))?(?:\s+(?:for|on|at))?\s+(\d{1,2})(?::(\d{2}))?\s*([ap])\.?m\.?(?:\s+to\s+)?(.+)/i
const ZH_DONE = /^(?:完成|做完|搞定|做好了?)\s*[了啦]?\s*#?(\d+)$/
const EN_DONE = /^(?:i\s+)?(?:done|finished|completed)\s+(?:with\s+|#?)(\d+)\s*[.!]?$/i
const EN_LIST = /^\s*(my |the )?(schedule|agenda|todos?|todo list|plans?)\s*(for today)?\??$/i

export function parseTimeHint(hh, mm, ampm) {
  let h = parseInt(hh, 10)
  const m = parseInt(mm || '0', 10)
  const ap = (ampm || '').replace(/\./g, '').toLowerCase()
  if (ap.startsWith('p') && h < 12) h += 12
  else if (ap.startsWith('a') && h === 12) h = 0
  return [h, m]
}

// 返回 {type:'add', hh, mm, task} | {type:'done', id} | {type:'list'} | null
export function parseIntent(msg) {
  const m = msg.match(ZH_ADD) || msg.match(EN_ADD)
  if (m) {
    // ZH_ADD 3 组:[hh, mm?, task];EN_ADD 4 组:[hh, mm?, am/pm, task]
    const ampm = m.length === 5 ? m[3] : ''
    const [hh, mm] = parseTimeHint(m[1], m[2], ampm)
    const task = m[m.length - 1].replace(/[，。,. !]+$/g, '').trim()
    if (hh >= 0 && hh < 24 && mm >= 0 && mm < 60 && task)
      return { type: 'add', hh, mm, task }
  }
  const d = msg.trim().match(ZH_DONE) || msg.trim().match(EN_DONE)
  if (d) return { type: 'done', id: parseInt(d[1], 10) }
  if ((/日程|安排|todo|任务列表/i.test(msg) && msg.length <= 12) ||
      EN_LIST.test(msg.trim())) {
    return { type: 'list' }
  }
  return null
}
