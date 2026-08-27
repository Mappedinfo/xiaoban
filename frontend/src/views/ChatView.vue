<script setup>
import { onMounted, nextTick, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { api } from '../api'

const { t } = useI18n()
const log = ref(null)
const inp = ref('')
const typing = ref(false)
const msgs = ref([])

function push(role, text, cls = '') {
  msgs.value.push({ role, text, cls })
  nextTick(() => {
    const el = log.value
    if (el) el.scrollTop = el.scrollHeight
  })
}

async function send() {
  const text = inp.value.trim()
  if (!text) return
  inp.value = ''
  push('user', text)
  typing.value = true
  try {
    const d = await api('/api/chat', { method: 'POST', body: { message: text } })
    push('bot', d.reply)
  } catch (e) {
    push('bot', t('chat.netError', { msg: String(e) }))
  }
  typing.value = false
}

async function clearChat() {
  await api('/api/reset', { method: 'POST' })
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
      <div v-for="(m, i) in msgs" :key="i" class="msg" :class="[m.role, m.cls]">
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
.chat-shell {
  flex: 1;
  display: flex;
  flex-direction: column;
}
header{padding:14px 16px 8px;display:flex;justify-content:space-between;align-items:center;text-align:left}
header h1{margin:0;font-size:18px}
header p{margin:3px 0 0;font-size:12.5px;color:var(--sub)}
#log{flex:1;overflow-y:auto;padding:10px 14px 8px;min-height:0}
.msg{margin:10px 0;display:flex}
.msg .b{max-width:80%;padding:10px 14px;border-radius:14px;line-height:1.65;
  font-size:15px;white-space:pre-wrap;word-break:break-word}
.user{justify-content:flex-end}
.user .b{background:var(--green);color:#fff;border-bottom-right-radius:4px}
.bot .b{background:#fff;border:1px solid var(--line);border-bottom-left-radius:4px}
.typing{color:var(--sub);font-size:13px;padding:0 16px 6px}
#bar{position:fixed;left:0;right:0;bottom:56px;max-width:560px;margin:0 auto;
  display:flex;gap:8px;padding:10px 12px;background:#fff;border-top:1px solid var(--line);
  z-index:8}
#bar input{flex:1;min-width:0}
</style>
