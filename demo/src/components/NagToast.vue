<script setup>
import { onMounted, onUnmounted, ref } from 'vue'
import { toastQueue } from '../lib/guardian'

const current = ref(null)
let busy = false
let timer = null

function showNext() {
  if (busy || !toastQueue.value.length) return
  busy = true
  current.value = toastQueue.value.shift()
  setTimeout(() => {
    current.value = null
    busy = false
    showNext()
  }, 8000)
}

timer = setInterval(showNext, 1500)
onUnmounted(() => clearInterval(timer))
</script>

<template>
  <Transition name="drop">
    <div v-if="current" class="toast">{{ current }}</div>
  </Transition>
</template>

<style scoped>
.toast{position:fixed;top:12px;left:50%;transform:translateX(-50%);
  background:var(--pink-bg);border:1px solid var(--pink-line);color:var(--ink);
  padding:10px 16px;border-radius:14px;font-size:14px;max-width:88%;
  box-shadow:0 4px 14px rgba(150,80,100,.15);z-index:99;
  white-space:pre-wrap;word-break:break-word}
.drop-enter-active,.drop-leave-active{transition:all .3s ease}
.drop-enter-from,.drop-leave-to{opacity:0;transform:translateX(-50%) translateY(-14px)}
</style>
