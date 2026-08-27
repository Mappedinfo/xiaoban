<script setup>
import { onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { api } from '../api'
import ProgressRing from '../components/ProgressRing.vue'
import TaskItem from '../components/TaskItem.vue'

const { t, te, locale } = useI18n()
const tasks = ref([])
const weekDone = ref(0)
const loading = ref(true)
const failMsg = ref('')

const time = ref('')
const taskText = ref('')

// 默认时间:下一个整刻钟
function nextQuarter() {
  const d = new Date()
  d.setMinutes(Math.ceil((d.getMinutes() + 1) / 15) * 15, 0)
  return `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`
}
time.value = nextQuarter()

const doneCount = () => tasks.value.filter(x => x.done).length

async function load() {
  try {
    const [t2, s] = await Promise.all([api('/api/schedule'), api('/api/stats')])
    tasks.value = t2
    weekDone.value = s.week_done
    failMsg.value = ''
  } catch (e) {
    failMsg.value = String(e)
  }
  loading.value = false
}

async function markDone(id) {
  await api('/api/schedule/done', { method: 'POST', body: { id } })
  load()
}

// 表单快捷添加:展示后端返回的傲娇确认语
async function addTask() {
  if (!time.value || !taskText.value.trim()) { toast(t('today.needBoth')); return }
  const [hh, mm] = time.value.split(':').map(Number)
  try {
    const d = await api('/api/schedule/add', { method: 'POST', body: { hh, mm, task: taskText.value.trim() } })
    if (d.reply) toast(d.reply)
    taskText.value = ''
  } catch { /* 静默 */ }
  load()
}

function toast(text) {
  const el = document.createElement('div')
  el.className = 'toast'
  el.textContent = text
  document.body.appendChild(el)
  setTimeout(() => el.remove(), 8000)
}

onMounted(load)
</script>

<template>
  <header>
    <h1>{{ $t('today.title') }}</h1>
    <p>{{ new Date().toLocaleDateString(locale === 'zh' ? 'zh-CN' : 'en-US', { month: 'long', day: 'numeric', weekday: 'long' }) }}</p>
  </header>

  <section class="card" id="ring-card">
    <div id="ring-wrap">
      <ProgressRing :done="doneCount()" :total="tasks.length"/>
      <div>
        <h2 style="margin:0">{{ $t('today.progress') }}</h2>
        <div class="stat-line">
          <template v-if="!tasks.length">{{ $t('today.progressEmpty') }}</template>
          <template v-else>{{ $t('today.progressLine', { done: doneCount(), left: tasks.length - doneCount() }) }}</template>
        </div>
        <div class="stat-line">{{ $t('today.weekDone', { n: weekDone }) }}</div>
      </div>
    </div>
  </section>

  <section class="card">
    <h2>{{ $t('today.listTitle') }} <span class="hint">{{ $t('today.listHint') }}</span></h2>
    <div v-if="failMsg" class="empty">{{ $t('today.loadFail', { msg: failMsg }) }}</div>
    <div v-else-if="loading" class="empty">…</div>
    <div v-else-if="!tasks.length" class="empty">
      {{ $t('today.emptyTasks') }}<br>{{ $t('today.emptyTasksAlt', { chat: $t('nav.chat') }) }}
    </div>
    <TaskItem v-for="x in tasks" :key="x.id" :task="x" @done="markDone"/>

    <div class="add-row">
      <input type="time" v-model="time">
      <input type="text" v-model="taskText" :placeholder="$t('today.taskPh')" @keydown.enter="addTask">
      <button class="primary" @click="addTask">{{ $t('today.addBtn') }}</button>
    </div>
  </section>
</template>
