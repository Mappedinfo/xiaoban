<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { addTask, markDone as storeMarkDone, store, todaysTasks } from '../lib/store'
import { notifState } from '../lib/guardian'
import ProgressRing from '../components/ProgressRing.vue'
import TaskItem from '../components/TaskItem.vue'

const { t, locale } = useI18n()
const tasks = ref([])
const permit = ref(notifState())
let timer = null

function refresh() {
  tasks.value = todaysTasks()
  permit.value = notifState()
}

const doneCount = computed(() => tasks.value.filter(x => x.done).length)
const weekDone = computed(() => {
  const now = new Date()
  const monday = new Date(now)
  monday.setDate(now.getDate() - ((now.getDay() + 6) % 7))
  const mondayStr = monday.toISOString().slice(0, 10) // 近似即可
  return store.tasks.filter(tk => tk.done && tk.date >= mondayStr).length
})

const time = ref('')
const taskText = ref()
;(function nextQuarter() {
  const d = new Date()
  d.setMinutes(Math.ceil((d.getMinutes() + 1) / 15) * 15, 0)
  time.value = `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`
})()

function add() {
  if (!time.value || !taskText.value.trim()) { toast(t('today.needBoth')); return }
  const [hh, mm] = time.value.split(':').map(Number)
  addTask(hh, mm, taskText.value.trim())
  taskText.value = ''
  refresh()
}
function done(id) {
  storeMarkDone(id)
  refresh()
}
function askNotif() {
  import('../lib/guardian').then(m => m.askNotifPermission()).then(refresh)
}
function toast(text) {
  const el = document.createElement('div')
  el.className = 'toast'
  el.textContent = text
  document.body.appendChild(el)
  setTimeout(() => el.remove(), 8000)
}
onMounted(() => { refresh(); timer = setInterval(refresh, 30000) })
onUnmounted(() => clearInterval(timer))
</script>

<template>
  <header><h1>{{ $t('today.title') }}</h1>
    <p>{{ new Date().toLocaleDateString(locale === 'zh' ? 'zh-CN' : 'en-US', { month: 'long', day: 'numeric', weekday: 'long' }) }}</p>
  </header>

  <div v-if="permit === 'default'" class="card notif-banner">
    <span>{{ $t('today.notifBanner') }}</span>
    <button class="primary" @click="askNotif">{{ $t('today.notifEnable') }}</button>
  </div>

  <section class="card" id="ring-card">
    <div id="ring-wrap">
      <ProgressRing :done="doneCount" :total="tasks.length"/>
      <div>
        <h2 style="margin:0">{{ $t('today.progress') }}</h2>
        <div class="stat-line">
          <template v-if="!tasks.length">{{ $t('today.progressEmpty') }}</template>
          <template v-else>{{ $t('today.progressLine', { done: doneCount, left: tasks.length - doneCount }) }}</template>
        </div>
        <div class="stat-line">{{ $t('today.weekDone', { n: weekDone }) }}</div>
      </div>
    </div>
  </section>

  <section class="card">
    <h2>{{ $t('today.listTitle') }} <span class="hint">{{ $t('today.listHint') }}</span></h2>
    <div v-if="!tasks.length" class="empty">
      {{ $t('today.emptyTasks') }}<br>{{ $t('today.emptyTasksAlt') }}
    </div>
    <TaskItem v-for="x in tasks" :key="x.id" :task="x" @done="done"/>

    <div class="add-row">
      <input type="time" v-model="time">
      <input type="text" v-model="taskText" :placeholder="$t('today.taskPh')" @keydown.enter="add">
      <button class="primary" @click="add">{{ $t('today.addBtn') }}</button>
    </div>
  </section>
</template>

<style scoped>
.notif-banner{display:flex;align-items:center;gap:12px;justify-content:space-between;
  font-size:13px;background:#fffbe8;border-color:#efe3ae}
</style>
