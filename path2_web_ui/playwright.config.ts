import { defineConfig } from '@playwright/test'
import { join } from 'node:path'
import { apiBase, baseURL, browserTmp, frontendPort, outputDir } from './e2e/ports'

/**
 * e2e(Playwright)配置。端口、地址、每次运行的目录从哪来见 e2e/ports.ts,临时后端见 e2e/annotateHelpers.ts。
 *
 * - 前端:每次运行在自选的空闲端口上起本 worktree 的开发服务,不复用已经开着的前端;VITE_API_BASE 指向没有服务的
 *   地址,页面请求只能经 routeTo 转到各 spec 自己起的临时后端,碰不到用户开着的后端。
 * - 浏览器:系统 Chrome(channel 'chrome')。本机没有 Playwright 自带的 chromium。它的临时目录(TMPDIR)放在本次运行
 *   的临时目录里:Chrome 在临时目录里建的下载用目录用完不删,放在那里随运行结束一起删掉。
 * - 输出:每次运行各用各的 outputDir(test-results/<运行编号>/),HTML 报告(--reporter=html 时)也放在里面;
 *   同时开着的几条运行互不清掉。临时目录由 e2e/globalTeardown.ts 在运行结束时删掉。
 * - 默认不跑的两类(打了标签,默认的 `playwright test` 与 `--list` 都不含):
 *   - @history-scan:写死了一份历史扫描文件(时间戳 + BTMWW + bottom_burst),那些文件在本机已不存在,
 *     在哪里都跑不过;
 *   - @full-scan:种子是整池扫描(训练段副本全部股票、全部 pattern),每次在自己的临时后端上现扫,很重。
 *   显式打开:环境变量 PATH2_E2E_ALL=1 时不排除它们,再用 --grep 挑,例如
 *   `PATH2_E2E_ALL=1 npx playwright test --grep @full-scan`。命令行的 --grep / --grep-invert 只能在
 *   这里的排除之上再收窄,打不开它们。
 */

process.env.PLAYWRIGHT_HTML_OUTPUT_DIR ??= join(outputDir, 'report')

export default defineConfig({
  testDir: './e2e',
  timeout: 600_000,
  outputDir,
  globalTeardown: './e2e/globalTeardown.ts',
  grepInvert: process.env.PATH2_E2E_ALL ? undefined : /@history-scan|@full-scan/,
  use: { baseURL, headless: true, channel: 'chrome', launchOptions: { env: { ...process.env, TMPDIR: browserTmp } } },
  webServer: {
    command: `npm run dev -- --port ${frontendPort} --strictPort`,
    url: baseURL,
    reuseExistingServer: false,
    timeout: 60_000,
    env: { VITE_API_BASE: apiBase },
  },
})
