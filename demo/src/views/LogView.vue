<script setup>
// 记录页:本地事件流 + 数据导出/导入(localStorage → JSON 文件)
import { onMounted, onUnmounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { exportData, importData, store } from '../lib/store'

const { t, te } = useI18n()
const events = ref([])
const flash = ref('')
let timer = null
const fileInput = ref(null)

function refresh() {
  events.value = store.events.filter(e => typeof e === 'object')
  const todayStr = new Date().toISOString().slice(0, 10)
  // 只显示今天的(与后端语义一致)
  events.value = events.value.filter(e => (e.ts || '').slice(0, 10) === todayStr).reverse()
}

function evText(e) {
  const key = `log.ev.${e.kind}`
  return te(key) ? t(key, e.args || {}) : e.text ?? ''
}

function download() {
  const blob = new Blob([exportData()], { type: 'application/json' })
  const a = document.createElement('a')
  a.href = URL.createObjectURL(blob)
  a.download = `kompa-backup-${new Date().toISOString().slice(0, 10)}.json`
  a.click()
  URL.revokeObjectURL(a.href)
}

function pickFile() { fileInput.value.click() }

async function onFile(ev) {
  const f = ev.target.files?.[0]
  if (!f) return
  try {
    importData(await f.text())
    flashMsg(t('log.importedOk'))
    refresh()
  } catch (e) {
    flashMsg(t('log.importFail', { msg: String(e) }))
  }
  ev.target.value = ''
}

function flashMsg(text) {
  flash.value = text
  setTimeout(() => (flash.value = ''), 3500)
}

onMounted(() => { refresh(); timer = setInterval(refresh, 20000) })
onUnmounted(() => clearInterval(timer))
</script>

<template>
  <header><h1>{{ $t('log.title') }}</h1><p>{{ $t('log.subtitle') }}</p></header>

  <section class="card">
    <h2>{{ $t('log.cardTitle') }}</h2>
    <div v-if="!events.length" class="empty">{{ $t('log.empty') }}</div>
    <div v-for="(e, i) in events" :key="i" class="ev">
      <time>{{ e.ts.slice(11, 16) }}</time><span>{{ evText(e) }}</span>
    </div>
  </section>

  <section class="card">
    <h2>💾 Backup</h2>
    <div class="backup-row">
      <button @click="download">{{ $t('log.exportBtn') }}</button>
      <button @click="pickFile">{{ $t('log.importBtn') }}</button>
      <input ref="fileInput" type="file" accept=".json,application/json"
        style="display:none" @change="onFile">
    </div>
    <Transition name="fade"><p v-if="flash" class="flash">{{ flash }}</p></Transition>
  </section>
</template>

<style scoped>
.ev{display:flex;gap:10px;padding:8px 0;border-bottom:1px dashed var(--line);font-size:13.5px}
.ev:last-child{border-bottom:none}
.ev time{flex:none;color:var(--sub);font-variant-numeric:tabular-nums}
.backup-row{display:flex;gap:8px;flex-wrap:wrap}
.flash{font-size:13px;color:var(--green);margin:8px 0 0}
.fade-enter-active,.fade-leave-active{transition:opacity .4s}
.fade-enter-from,.fade-leave-to{opacity:0}
</style>
