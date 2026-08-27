import { createRouter, createWebHistory } from 'vue-router'
import TodayView from './views/TodayView.vue'
import ChatView from './views/ChatView.vue'
import LogView from './views/LogView.vue'

// Python 端对非 /api、非静态资源路径一律回退 index.html(SPA history 模式)
export default createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'today', component: TodayView },
    { path: '/chat', name: 'chat', component: ChatView },
    { path: '/log', name: 'log', component: LogView },
    { path: '/:pathMatch(.*)*', redirect: '/' },
  ],
})
