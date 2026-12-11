// 票 02 的临时诊断 spec（存档，不在 e2e/ 里，默认不会被跑）：查 annotate-rally-random 两例失败的原因。
// 复跑：复制到 path2_web_ui/e2e/zz-pt02-debug.spec.ts，在 path2_web_ui/ 下
//   npx playwright test e2e/zz-pt02-debug.spec.ts -g <scroll|random$|random-first> --workers=1 --reporter=line
// 跑完删掉那份副本。输出里以 PT02 开头的行存在 raw/diag/：scroll.log、random-in-annotate.log、random-first-from-scan.log。
// - scroll：照第 5 例（:265）的做法把扫描列表滚到底、切到 annotate 再回 scan，记下滚动容器的几何（行高、表头高、
//   scrollHeight、clientHeight、scrollTop）。
// - random：在 annotate 下连点 25 次 random，每次等 300 ms 后读主图可见范围（不超过 250 根？）。
// - random-first：照第 2 例（:163）的做法从 scan 档的扫描视图点 random，不等就读可见范围，再隔 50～800 ms 读几次，
//   看换图那一刻图上还是不是上一只的数据。
import { test, expect, type APIRequestContext, type Page } from '@playwright/test'
import { useBackend } from './annotateHelpers'
import { gotoScanTier } from './scanTier'

const TRAIN_END = '2025-12-31'
const backend = useBackend()
test.describe.configure({ mode: 'serial' })

async function ensureScan(request: APIRequestContext) {
  const api = backend().base
  const list = async () => (await (await request.get(`${api}/scans/`)).json()) as any[]
  if ((await list()).length > 0) return
  const r = await request.post(`${api}/scan`, { data: {
    pattern_ids: ['bo_only'], start_date: '2025-01-01', end_date: TRAIN_END,
    workers: 2, ticker_regex: '^AA', label_horizon: 20,
  } })
  expect(r.ok()).toBe(true)
  await expect.poll(async () => (await list()).length, { timeout: 240_000 }).toBeGreaterThan(0)
}
async function enterScanView(page: Page) {
  await gotoScanTier(page)
  await page.getByRole('button', { name: /打开历史/ }).click()
  await expect(page.locator('.file-list tbody tr').first()).toBeVisible({ timeout: 15_000 })
  await page.locator('.file-list tbody tr').first().click()
  await page.getByRole('button', { name: /^Open$/ }).click()
  await expect(page.locator('td.sym[data-symbol]').first()).toBeVisible({ timeout: 30_000 })
}
async function visibleRange(page: Page) {
  return page.evaluate(() => {
    const opt = (window as any).__e2e.chartMain().getOption()
    const dates: string[] = opt?.xAxis?.[0]?.data ?? []
    const dz = opt?.dataZoom?.[0]
    if (!dates.length || !dz) return { first: '', last: '', n: 0, lastBar: '', N: 0, dz: null }
    const N = dates.length
    const i0 = Math.round((dz.start / 100) * N)
    const i1 = Math.round((dz.end / 100) * N) - 1
    return { first: dates[i0], last: dates[i1], n: i1 - i0 + 1, lastBar: dates[N - 1], N, dz: { start: dz.start, end: dz.end, sv: dz.startValue, ev: dz.endValue } }
  })
}
const opened = (page: Page) => page.evaluate(() => {
  const v = (window as any).__e2e.view
  return { symbol: v.symbol, win: v.viewWindow ? { start: v.viewWindow.start, end: v.viewWindow.end } : null }
})

test.beforeAll(async ({ request }) => { await request.get(`${backend().base}/rally`, { timeout: 300_000 }); await ensureScan(request) })

test('scroll', async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 340 })
  await enterScanView(page)
  const wrap = page.getByTestId('scan-side').locator('.table-wrap')
  const geo = () => wrap.evaluate(el => ({ sh: el.scrollHeight, ch: el.clientHeight, st: el.scrollTop,
    rows: el.querySelectorAll('tbody tr').length, rowH: Array.from(el.querySelectorAll('tbody tr')).map(r => (r as HTMLElement).getBoundingClientRect().height).join(','), theadH: el.querySelector('thead')?.getBoundingClientRect().height, tableH: (el.querySelector('table') as HTMLElement | null)?.offsetHeight,
    kids: Array.from(el.children).map(c => `${c.tagName}.${(c as HTMLElement).className}:${(c as HTMLElement).offsetHeight}`) }))
  await expect.poll(() => wrap.evaluate(el => el.scrollHeight - el.clientHeight)).toBeGreaterThan(0)
  console.log('PT02 before', JSON.stringify(await geo()))
  await wrap.evaluate(el => { el.scrollTop = el.scrollHeight })
  console.log('PT02 scrolled', JSON.stringify(await geo()))
  await page.getByTestId('mode-annotate').click()
  await expect(page.getByTestId('finder-list')).toBeVisible()
  await page.getByTestId('mode-scan').click()
  await expect(wrap).toBeVisible()
  console.log('PT02 back', JSON.stringify(await geo()))
  await page.waitForTimeout(1500)
  console.log('PT02 back+1.5s', JSON.stringify(await geo()))
})

test('random', async ({ page }) => {
  await enterScanView(page)
  let prev: any = null
  for (let k = 0; k < 25; k++) {
    await page.getByTestId('random-button').click()
    await expect(page.getByTestId('random-button')).toBeEnabled({ timeout: 90_000 })
    await expect.poll(() => opened(page), { timeout: 30_000 }).not.toEqual(prev)
    prev = await opened(page)
    await expect.poll(async () => (await visibleRange(page)).n, { timeout: 30_000 }).toBeGreaterThan(0)
    await page.waitForTimeout(300)
    const v = await visibleRange(page)
    console.log('PT02 random', JSON.stringify({ k, ...prev, v }))
  }
})

test('random-first', async ({ page }) => {
  for (let k = 0; k < 12; k++) {
    await enterScanView(page)
    await page.getByTestId('random-button').click()
    await expect(page.getByTestId('annotation-sidebar')).toBeVisible()
    const first = await opened(page)
    await expect(page.locator(`.symbol-title-bar [data-symbol="${first.symbol}"]`)).toBeVisible()
    await expect.poll(async () => (await visibleRange(page)).n, { timeout: 30_000 }).toBeGreaterThan(0)
    const seq = []
    for (const ms of [0, 50, 100, 200, 400, 800]) {
      const v = await visibleRange(page)
      seq.push({ ms, n: v.n, N: v.N, first: v.first, last: v.last })
      await page.waitForTimeout(ms === 0 ? 50 : ms)
    }
    console.log('PT02 first', JSON.stringify({ k, ...first, seq }))
  }
})
