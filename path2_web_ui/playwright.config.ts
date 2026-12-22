import { defineConfig } from '@playwright/test'
import { dirname } from 'node:path'
import { apiBase, baseURL, browserTmp, frontendPort, outputDir, reportDir } from './e2e/ports'
import { KEEP_DAYS, pruneOld, removeIfPassed } from './e2e/runOutputs'

/**
 * e2e(Playwright)配置。端口、地址、每次运行的目录从哪来见 e2e/ports.ts,临时后端见 e2e/annotateHelpers.ts。
 *
 * - 前端:每次运行在自选的空闲端口上起本 worktree 的开发服务,不复用已经开着的前端;VITE_API_BASE 指向没有服务的
 *   地址,页面请求只能经 routeTo 转到各 spec 自己起的临时后端,碰不到用户开着的后端。
 * - 浏览器:系统 Chrome(channel 'chrome')。本机没有 Playwright 自带的 chromium。它的临时目录(TMPDIR)放在本次运行
 *   的临时目录里:Chrome 在临时目录里建的下载用目录用完不删,放在那里随运行结束一起删掉。
 * - 输出:每次运行各用各的 outputDir(test-results/<运行编号>/)与 HTML 报告目录(--reporter=html 时,
 *   playwright-report/<运行编号>/);同时开着的几条运行互不清掉。临时目录由 e2e/globalTeardown.ts 在运行结束时删掉。
 *   全部通过就删本次的 outputDir,失败的留着排查,留着的过几天下次运行时删;PATH2_E2E_KEEP=1 时通过也留(见 e2e/runOutputs.ts)。
 * - 要扫描结果才开得了图的 spec 在自己的临时后端上现扫几只股票当种子(e2e/smallScan.ts),不在界面上发起整池扫描。
 */

process.env.PLAYWRIGHT_HTML_OUTPUT_DIR ??= reportDir
// 总闸:测试与截图工具起的后端、会话侧命令弹不出真的维修窗口、发不出真的桌面提醒(同 tests/conftest.py)
process.env.ANNOTATION_FIX_BIN ??= '/nonexistent/测试里没有真的'

// 只在主进程里收输出目录(配置文件也会在每个 worker 里求值)
if (process.env.TEST_WORKER_INDEX === undefined) {
  pruneOld(dirname(outputDir), KEEP_DAYS)
  pruneOld(dirname(reportDir), KEEP_DAYS)
  process.on('exit', () => removeIfPassed(outputDir))
}

export default defineConfig({
  testDir: './e2e',
  timeout: 600_000,
  outputDir,
  globalTeardown: './e2e/globalTeardown.ts',
  use: { baseURL, headless: true, channel: 'chrome', launchOptions: { env: { ...process.env, TMPDIR: browserTmp } } },
  webServer: {
    command: `npm run dev -- --port ${frontendPort} --strictPort`,
    url: baseURL,
    reuseExistingServer: false,
    timeout: 60_000,
    env: { VITE_API_BASE: apiBase },
  },
})
