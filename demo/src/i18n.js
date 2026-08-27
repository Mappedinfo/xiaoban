import { createI18n } from 'vue-i18n'
import zhCN from './locales/zh-CN.json'
import enUS from './locales/en-US.json'

const LANG_KEY = 'kompa.lang'
function currentLang() {
  const saved = localStorage.getItem(LANG_KEY)
  if (saved === 'zh' || saved === 'en') return saved
  return (navigator.language || '').toLowerCase().startsWith('zh') ? 'zh' : 'en'
}
export function setLang(lang) {
  localStorage.setItem(LANG_KEY, lang)
  document.documentElement.lang = lang === 'zh' ? 'zh-CN' : 'en'
}

export default createI18n({
  legacy: false,
  locale: currentLang(),
  fallbackLocale: 'zh',
  messages: { zh: zhCN, en: enUS },
})
