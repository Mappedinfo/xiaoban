<script setup>
import { onMounted, ref } from 'vue'
import NavBar from './components/NavBar.vue'
import NagToast from './components/NagToast.vue'
import FxLayer from './components/FxLayer.vue'
import TodayView from './views/TodayView.vue'
import ChatView from './views/ChatView.vue'
import LogView from './views/LogView.vue'
import SettingsPanel from './components/SettingsPanel.vue'
import { startGuardian } from './lib/guardian'

const active = ref('today')
const VIEWS = { today: TodayView, chat: ChatView, log: LogView, settings: SettingsPanel }

onMounted(() => {
  // 页面加载即开始看护:到期任务会弹通知(需授权)+ 页内弹条
  startGuardian()
})
</script>

<template>
  <FxLayer />
  <div id="app" :class="'tab-' + active">
    <component :is="VIEWS[active]" />
    <NagToast />
    <NavBar :active="active" @switch="active = $event" />
  </div>
</template>
