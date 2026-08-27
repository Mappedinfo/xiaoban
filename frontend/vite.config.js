import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// 构建产物输出到 dist/,由 Python 端(app.py)直接托管;
// 开发时 `npm run dev` 走本地代理到 8081 的后端接口。
export default defineConfig({
  plugins: [vue()],
  server: {
    proxy: {
      '/api': 'http://127.0.0.1:8081',
    },
  },
})
