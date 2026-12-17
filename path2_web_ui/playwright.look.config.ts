import { defineConfig } from '@playwright/test'
import base from './playwright.config'

/**
 * 截图工具 e2e/look/look.sh 用的配置:前端、浏览器、临时目录与收尾全照页面测试的配置(playwright.config.ts),
 * 只把要跑的文件换成 e2e/look/look.ts。它不是测试:文件名不是 *.spec.ts,页面测试的配置与清单都收不到它。
 */
export default defineConfig({ ...base, testDir: './e2e/look', testMatch: 'look.ts', reporter: 'line' })
