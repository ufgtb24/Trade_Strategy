// 票 05 临时诊断：真实浏览器里 500 行扫描列表，滚到中间 / 底部，切到 annotate 再切回 scan，滚动位置是否不变。
// 跑法：复制到 path2_web_ui/e2e/ 下，PATH2_E2E_PYTHON=<worktree>/.venv/bin/python npx --no-install playwright test e2e/diag-long-list.spec.ts --workers=1；跑完删掉（留在 e2e/ 下会被页面测试清单当成新单元）。输出见 ../raw/diag-long-list.log
import { test, expect, type Page } from '@playwright/test'
import { useBackend } from './annotateHelpers'
import { gotoScanTier } from './scanTier'
useBackend()
const N = 500
function file() {
  const ea = { events: [], hits: [] }
  return {
    pattern_ids: ['bo_only'],
    per_pattern: { bo_only: { pattern_spec: { pattern_id: 'bo_only', topology: { nodes: [], edges: [] }, event_styles: {} }, end_node: 'bo' } },
    scan: { scan_ts: '20261211T120000', start_date: '2025-01-01', end_date: '2025-12-31', workers: 1, scanned: N, hit_stocks: N,
            errors: 0, dataset_dir: '/d', params: 'd', win_start: '2025-01-01', win_end: '2025-12-31', label_horizon: 20 },
    results: Array.from({ length: N }, (_, i) => ({ symbol: `S${String(i).padStart(4, '0')}`,
      per_pattern: { bo_only: { summary: { hits: 1 }, analysis: ea, max_forward_return: 0.1, min_forward_drawdown: -0.05 } } })),
  }
}
async function run(page: Page, label: string) {
  await page.setViewportSize({ width: 1280, height: 340 })
  await gotoScanTier(page)
  await expect.poll(() => page.evaluate(() => !!(window as any).__e2e)).toBe(true)
  await page.evaluate((f) => (window as any).__e2e.view.loadScanFile(f), file())
  const wrap = page.getByTestId('scan-side').locator('.table-wrap')
  await expect(wrap.locator('td.sym[data-symbol]').first()).toBeVisible()
  for (const where of ['mid', 'bottom']) {
    await wrap.evaluate((el, w) => { el.scrollTop = w === 'mid' ? 6000 : el.scrollHeight }, where)
    await page.waitForTimeout(300)
    const dump = await wrap.evaluate(el => {
      const kids = [...el.querySelectorAll('tbody > tr')] as HTMLElement[]
      const d = kids.map(k => `${k.className || 'row'}:${k.style.height || '-'}:${k.getBoundingClientRect().height}`)
      const th = (el.querySelector('thead') as HTMLElement).getBoundingClientRect().height
      return { n: kids.length, thead: th, head: d.slice(0, 4), tail: d.slice(-3) }
    })
    console.log(`DIAG05 dump ${where} ${JSON.stringify(dump)}`)
    const before = await wrap.evaluate(el => ({ st: el.scrollTop, sh: el.scrollHeight, ch: el.clientHeight,
      rowH: (el.querySelector('tbody tr:not(.vpad)') as HTMLElement).getBoundingClientRect().height }))
    await page.getByTestId('mode-annotate').click()
    await expect(page.getByTestId('finder-list')).toBeVisible()
    await expect(wrap).toBeHidden()
    await page.waitForTimeout(300)
    await page.getByTestId('mode-scan').click()
    await expect(wrap).toBeVisible()
    await page.waitForTimeout(300)
    const after = await wrap.evaluate(el => ({ st: el.scrollTop, sh: el.scrollHeight }))
    console.log(`DIAG05 ${label} ${where} before=${JSON.stringify(before)} after=${JSON.stringify(after)}`)
    expect(after.st).toBe(before.st)
  }
}
test.describe('dpr1', () => { test('500 行 dpr 1', async ({ page }) => { await run(page, 'dpr1') }) })
test.describe('dpr125', () => { test.use({ deviceScaleFactor: 1.25 }); test('500 行 dpr 1.25', async ({ page }) => { await run(page, 'dpr1.25') }) })
