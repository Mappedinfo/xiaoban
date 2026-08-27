<script setup>
defineProps({ task: { type: Object, required: true } })
defineEmits(['done'])
</script>

<template>
  <div class="task" :class="{ done: task.done }">
    <span>{{ task.done ? '✅' : '⏳' }}</span>
    <div class="info">
      <span class="t-time">#{{ task.id }} {{ task.time }}</span>
      <span class="t-text">{{ task.task }}</span>
    </div>
    <button v-if="!task.done" @click="$emit('done', task.id)">{{ $t('today.doneBtn') }}</button>
  </div>
</template>

<style scoped>
.task{display:flex;align-items:center;gap:10px;padding:9px 2px;border-bottom:1px dashed var(--line)}
.task:last-child{border-bottom:none}
.info{flex:1;min-width:0}
.t-time{font-size:12.5px;color:var(--green);font-weight:600;margin-right:8px}
.done .t-text{color:var(--sub);text-decoration:line-through}
.t-text{font-size:14.5px;word-break:break-word}
</style>
