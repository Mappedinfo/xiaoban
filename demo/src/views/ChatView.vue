<script setup>
// 浏览器直连百炼(兼容模式):Key 取自本机设置,CORS 由官方接口支持
import { nextTick, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { store, addTask, markDone, todaysTasks } from '../lib/store'
import { parseIntent } from '../lib/intent'
import { TEXTS } from '../lib/texts'
import { pushToast } from '../lib/guardian'

const { t, locale } = useI18n()
const log = ref(null)
const inp = ref('')
const typing = ref(false)
const msgs = ref([])

const MAX_TURNS = 20

function push(role, text) {
  msgs.value.push({ role, text })
  nextTick(() => {
    const el = log.value
    if (el) el.scrollTop = el.scrollHeight
  })
}

function lang() { return locale.value === 'en' ? 'en' : 'zh' }

// 命中本地意图则零成本处理;否则走 LLM
function localIntent(text) {
  const it = parseIntent(text)
  if (!it) return null
  const T = TEXTS[lang()]
  const rnd = arr => arr[Math.floor(Math.random() * arr.length)]
  if (it.type === 'add') {
    const tk = addTask(it.hh, it.mm, it.task)
    return rnd(T.ack).replace(/\{time\}/g, tk.time).replace(/\{task\}/g, tk.task)
  }
  if (it.type === 'done') {
    const name = markDone(it.id)
    if (name === null) return T.notask.replace('{tid}', String(it.id))
    checkReward()
    return rnd(T.done).replace(/\{task\}/g, name)
  }
  if (it.type === 'list') {
    const items = todaysTasks()
    if (!items.length) return T.list_empty || '(empty)'
    const header = locale.value === 'zh' ? '今天的日程，给我好好看着：\n' : "Today's schedule—keep your eyes on it:\n"
    return header + items.map(x =>
      `${x.done ? '✅' : '⏰'} #${x.id} ${x.time} ${x.task}`).join('\n')
  }
  return null
}

function checkReward() {
  // 与 guardian.tick 一致:全清发奖励
  import('../lib/store').then(({ maybeReward }) => {
    if (maybeReward()) {
      const T = TEXTS[lang()].reward
      pushToast(T[Math.floor(Math.random() * T.length)])
    }
  })
}

async function callLLM(text) {
  const s = store.settings
  if (!s.key) return TEXTS[lang()].nokey
  const sysLang = TEXTS[lang()].system
  const payload = {
    model: s.model,
    temperature: 0.8,
    messages: [{ role: 'system', content: sysLang }, ...store.history.slice(-MAX_TURNS * 2), ...[]],
  }
  payload.messages.push({ role: 'user', content: text })
  try {
    const r = await fetch(`${s.url}/chat/completions`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${s.key}`,
      },
      body: JSON.stringify(payload),
    })
    if (!r.ok) {
      const errText = await r.text()
      return TEXTS[lang()].apierr.replace('{code}', r.status).replace('{msg}', errText.slice(0, 160))
    }
    const d = await r.json()
    return d.choices?.[0]?.message?.content ?? '(empty)'
  } catch (e) {
    return TEXTS[lang()].callfail.replace('{err}', String(e))
  }
}

async function send() {
  const text = inp.value.trim()
  if (!text) return
  inp.value = ''
  push('user', text)

  const local = localIntent(text)
  if (local !== null) {
    store.history = [...store.history,
      { role: 'user', content: text },
      { role: 'assistant', content: local }]
    push('bot', local)
    return
  }

  typing.value = true
  const reply = await callLLM(text)
  typing.value = false
  const hist = store.history
  hist.push({ role: 'user', content: text })
  hist.push({ role: 'assistant', content: reply })
  store.history = hist.slice(-MAX_TURNS * 2)
  push('bot', reply)
}

function clearChat() {
  store.history = []
  msgs.value = []
  push('bot', t('chat.clearedMsg'))
}

onMounted(() => {
  push('bot', t('chat.greeting'))
})
</script>

<template>
  <div class="chat-shell">
    <header>
      <div class="left">
        <h1>{{ $t('chat.title') }}</h1>
        <p>{{ $t('chat.hint') }}</p>
      </div>
      <button @click="clearChat">{{ $t('chat.clearBtn') }}</button>
    </header>

    <div id="log" ref="log">
      <div v-for="(m, i) in msgs" :key="i" class="msg" :class="m.role">
        <div class="b">{{ m.text }}</div>
      </div>
    </div>
    <div class="typing" v-show="typing">{{ $t('chat.typing') }}</div>

    <div id="bar">
      <input v-model="inp" :placeholder="$t('chat.ph')" autofocus @keydown.enter="send">
      <button class="primary" @click="send">{{ $t('chat.sendBtn') }}</button>
    </div>
  </div>
</template>

<style scoped>
.chat-shell{flex:1;display:flex;flex-direction:column}
header{padding:14px 16px 8px;display:flex;justify-content:space-between;align-items:center;text-align:left}
header h1{margin:0;font-size:18px}
header p{margin:3px 0 0;font-size:12.5px;color:var(--sub)}
#log{flex:1;overflow-y:auto;padding:10px 14px 8px;min-height:0}
.msg{margin:10px 0;display:flex}
.msg .b{max-width:80%;padding:10px 14px;border-radius:14px;line-height:1.65;
  font-size:15px;white-space:pre-wrap;word-break:break-word;background:#fff;border:1px solid var(--line)}
.user{justify-content:flex-end}
.user .b{background:var(--green);color:#fff;border:none;border-bottom-right-radius:4px}
.bot .b{border-bottom-left-radius:4px}
.typing{color:var(--sub);font-size:13px;padding:0 16px 6px}
#bar{position:sticky;bottom:64px;display:flex;gap:8px;padding:10px 12px;
  background:#fff;border-top:1px solid var(--line)}
#bar input{flex:1;min-width:0}
</style>
