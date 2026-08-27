<script setup>
import { onMounted, onUnmounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { api } from '../api'

const { t, te } = useI18n()
const events = ref([])
const failMsg = ref('')
let timer = null

async function load() {
  try {
    events.value = await api('/api/log')
    failMsg.value = ''
  } catch (e) {
    failMsg.value = String(e)
  }
}

// 结构化事件在客户端本地化渲染;未知类型退回原文
function evText(e) {
  const key = `log.ev.${e.kind}`
  return te(key) ? t(key, e.args || {}) : e.text ?? ''
}

onMounted(() => {
  load()
  timer = setInterval(load, 20000)
})
onUnmounted(() => clearInterval(timer))
</script>

<template>
  <header>
    <h1>{{ $t('log.title') }}</h1>
    <p>{{ $t('log.subtitle') }}</p>
  </header>

  <section class="card">
    <h2>{{ $t('log.cardTitle') }}</h2>
    <div v-if="failMsg" class="empty">{{ $t('log.loadFail', { msg: failMsg }) }}</div>
    <div v-else-if="!events.length" class="empty">{{ $t('log.empty') }}</div>
    <div v-for="(e, i) in events" :key="i" class="ev">
      <time>{{ e.ts.slice(11, 16) }}</time><span>{{ evText(e) }}</span>
    </div>
  </section>
</template>
