<script setup>
// 小伴的催促弹条:全局轮询 /api/nag,任何页面都能收到“唠叨”
import { onMounted, onUnmounted, ref } from 'vue'
import { api } from '../api'

const current = ref(null)
const queue = ref([])
let timer = null
let busy = false

async function poll() {
  try {
    const d = await api('/api/nag')
    if (d.nags?.length) queue.value.push(...d.nags)
  } catch { /* 离线时静默 */ }
  showNext()
  timer = setTimeout(poll, 20000)
}

function showNext() {
  if (busy || !queue.value.length) return
  busy = true
  current.value = queue.value.shift()
  setTimeout(() => {
    current.value = null
    busy = false
    showNext()
  }, 8000)
}

onMounted(poll)
onUnmounted(() => clearTimeout(timer))
</script>

<template>
  <Transition name="drop">
    <div v-if="current" class="toast">{{ current }}</div>
  </Transition>
</template>

<style scoped>
.toast {
  position: fixed;
  top: 12px;
  left: 50%;
  transform: translateX(-50%);
  background: var(--pink-bg);
  border: 1px solid var(--pink-line);
  color: var(--ink);
  padding: 10px 16px;
  border-radius: 14px;
  font-size: 14px;
  max-width: 88%;
  box-shadow: 0 4px 14px rgba(150, 80, 100, .15);
  z-index: 99;
  white-space: pre-wrap;
  word-break: break-word;
}
.drop-enter-active,.drop-leave-active{transition:all .3s ease}
.drop-enter-from,.drop-leave-to{opacity:0;transform:translateX(-50%) translateY(-14px)}
</style>
