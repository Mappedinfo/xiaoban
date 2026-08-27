<script setup>
import { RouterLink, useRoute } from 'vue-router'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { currentLang, setLang } from '../api'

const { t, locale } = useI18n()
const route = useRoute()

const tabs = [
  { to: '/', name: 'today', icon: '🌱', label: () => t('nav.today') },
  { to: '/chat', name: 'chat', icon: '💬', label: () => t('nav.chat') },
  { to: '/log', name: 'log', icon: '📖', label: () => t('nav.log') },
]

const activeName = computed(() =>
  tabs.find(x => x.to === route.path)?.name ?? 'today')

function toggleLang() {
  const next = locale.value === 'zh' ? 'en' : 'zh'
  locale.value = next
  setLang(next)
}

const showingZh = computed(() => locale.value === 'zh')
</script>

<template>
  <nav>
    <RouterLink v-for="x in tabs" :key="x.name" :to="x.to" :class="{ on: activeName === x.name }">
      <span class="ico">{{ x.icon }}</span>{{ x.label() }}
    </RouterLink>
    <button class="lang" @click="toggleLang">{{ showingZh ? 'EN' : '中文' }}</button>
  </nav>
</template>

<style scoped>
.lang {
  align-self: center;
  margin-right: 10px;
  border-radius: 999px;
  padding: 4px 12px;
}
</style>
