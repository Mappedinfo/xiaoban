<script setup>
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { store } from '../lib/store'
import { askNotifPermission, notifState } from '../lib/guardian'

const { t } = useI18n()

const draft = ref({ ...store.settings })
const savedFlash = ref(false)
const permit = ref(notifState())

const keyStatus = computed(() => (draft.value.key ? t('settings.statusOn') : t('settings.statusOff')))

function save() {
  store.settings = {
    key: draft.value.key.trim(),
    url: draft.value.url.trim().replace(/\/+$/, ''),
    model: draft.value.model.trim() || 'qwen-plus',
  }
  savedFlash.value = true
  setTimeout(() => (savedFlash.value = false), 2500)
}

function clearKey() {
  draft.value.key = ''
  save()
}

async function ask() {
  permit.value = await askNotifPermission()
}
</script>

<template>
  <header><h1>{{ $t('settings.title') }}</h1><p>{{ $t('settings.subtitle') }}</p></header>

  <section class="card">
    <h2>{{ $t('settings.keyTitle') }} <span class="hint">{{ keyStatus }}</span></h2>
    <p class="note">{{ $t('settings.keyHint') }}</p>
    <div class="form-row"><label>{{ $t('settings.keyTitle').replace('🔑 ', '') }}</label>
      <input v-model="draft.key" type="password" :placeholder="$t('settings.keyPh')" autocomplete="off"></div>
    <div class="form-row"><label>{{ $t('settings.urlTitle') }}</label>
      <input v-model="draft.url" type="text" spellcheck="false"></div>
    <div class="form-row"><label>{{ $t('settings.modelTitle') }}</label>
      <input v-model="draft.model" type="text" spellcheck="false"></div>
    <div class="btn-row">
      <button class="primary" @click="save">{{ $t('settings.saveBtn') }}</button>
      <button @click="clearKey">{{ $t('settings.clearBtn') }}</button>
      <Transition name="fade"><span v-if="savedFlash" class="ok-msg">{{ $t('settings.savedMsg') }}</span></Transition>
    </div>
  </section>

  <section class="card">
    <h2>{{ $t('settings.notifTitle') }}</h2>
    <p class="note">{{ $t('settings.notifHint') }}</p>
    <p class="status-line">
      <template v-if="permit === 'granted'">🟢 {{ $t('settings.notifOn') }}</template>
      <template v-else-if="permit === 'denied'">🔴 {{ $t('settings.notifDenied') }}</template>
      <button v-else-if="permit === 'default'" class="primary" @click="ask">{{ $t('settings.notifAsk') }}</button>
      <template v-else>⚠️ Notification API 不可用</template>
    </p>
  </section>

  <section class="card">
    <h2>{{ $t('settings.aboutTitle') }}</h2>
    <p class="note">{{ $t('settings.aboutText') }}</p>
  </section>
</template>

<style scoped>
.form-row{display:flex;align-items:center;gap:10px;margin:10px 0}
.form-row label{width:110px;flex:none;font-size:13px;color:var(--deep)}
.form-row input{flex:1;min-width:0}
.note{font-size:12.5px;color:var(--sub);margin:6px 0;line-height:1.6}
.btn-row{display:flex;gap:8px;align-items:center;margin-top:4px}
.ok-msg{font-size:13px;color:var(--green)}
.status-line{font-size:13.5px;margin:8px 0 0}
.fade-enter-active,.fade-leave-active{transition:opacity .4s}
.fade-enter-from,.fade-leave-to{opacity:0}
</style>
