<script setup>
import { RouterView } from 'vue-router'
import NavBar from './components/NavBar.vue'
import NagToast from './components/NagToast.vue'
</script>

<template>
  <RouterView />
  <NagToast />
  <NavBar />
</template>
