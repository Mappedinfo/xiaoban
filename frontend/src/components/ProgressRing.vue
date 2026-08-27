<script setup>
// 完成进度环(对应设计稿的圆环统计)
const props = defineProps({
  done: { type: Number, default: 0 },
  total: { type: Number, default: 0 },
})
const CIRC = 2 * Math.PI * 34
</script>

<template>
  <svg width="86" height="86" viewBox="0 0 86 86">
    <circle cx="43" cy="43" r="34" fill="none" stroke="#e4ecd8" stroke-width="9"/>
    <circle cx="43" cy="43" r="34" fill="none" stroke="var(--green)" stroke-width="9"
      stroke-linecap="round" transform="rotate(-90 43 43)"
      :stroke-dasharray="CIRC.toFixed(1)"
      :stroke-dashoffset="(CIRC * (1 - (total ? done / total : 0))).toFixed(1)"
      style="transition: stroke-dashoffset .5s ease"/>
    <text x="43" y="49" text-anchor="middle" font-size="17"
      fill="var(--deep)" font-weight="600">{{ done }}/{{ total }}</text>
  </svg>
</template>
