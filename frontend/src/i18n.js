import { createI18n } from 'vue-i18n'
import zhCN from './locales/zh-CN.json'
import enUS from './locales/en-US.json'
import { currentLang } from './api'

export default createI18n({
  legacy: false,
  locale: currentLang(),
  fallbackLocale: 'zh',
  messages: {
    zh: zhCN,
    en: enUS,
  },
})
