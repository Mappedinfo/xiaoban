<script setup>
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

const props = defineProps({ active: { type: String, required: true } })
const emit = defineEmits(['switch'])
const { t, locale } = useI18n()

const tabs = [
  ['today', '🌱', () => t('nav.today')],
  ['chat', '💬', () => t('nav.chat')],
  ['log', '📖', () => t('nav.log')],
  ['settings', '⚙️', () => t('nav.settings')],
]
const label = name => tabs.find(x => x[0] === name)[2]()
const showingZh = computed(() => locale.value === 'zh')
function toggleLang() {
  locale.value = showingZh.value ? 'en' : 'zh'
  document.documentElement.lang = locale.value === 'zh' ? 'zh-CN' : 'en'
  localStorage.setItem('kompa.lang', locale.value)
}
</script>

<template>
  <nav>
    <a v-for="[id, icon] in tabs" :key="id" href="#"
       :class="{ on: active === id }" @click.prevent="emit('switch', id)">
      <span class="ico">{{ icon }}</span>{{ label(id) }}
    </a>
    <button class="lang" @click="toggleLang">{{ showingZh ? 'EN' : '中文' }}</button>
  </nav>
</template>

<style scoped>
.lang{align-self:center;margin-right:10px;border-radius:999px;padding:4px 12px}
</style>
