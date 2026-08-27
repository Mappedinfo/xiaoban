import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// 纯前端演示版:构建产物输出到仓库根的 docs/,GitHub Pages 以
// 「main 分支 + /docs 目录」托管在 https://mappedinfo.github.io/xiaoban/
export default defineConfig({
  base: '/xiaoban/',
  plugins: [vue()],
  build: {
    outDir: '../docs',
    emptyOutDir: true,
  },
})
