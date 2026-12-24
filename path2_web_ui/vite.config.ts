/// <reference types="vitest/config" />
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  // 平时开着的那份(scripts/path2/run_path2_web.py)关热更新:代码合进来时页面不动,用户没存的标注不会被冲掉,他自己刷新
  // 才换成新的。页面测试与截图工具不设这个变量,照旧
  server: { hmr: process.env.PATH2_WEB_NO_HMR ? false : undefined },
  // 两页:标注与扫描(index.html),维修看板(board.html)
  build: { rollupOptions: { input: ['index.html', 'board.html'] } },
  test: {
    environment: 'jsdom',
    globals: true,
    include: ['tests/**/*.spec.ts'],
    exclude: ['e2e/**'],
  },
})
