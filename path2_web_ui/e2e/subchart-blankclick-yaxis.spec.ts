import { test, expect } from '@playwright/test'
import { useBackend } from './annotateHelpers'
import { BOTTOM_BURST_SEED, openSeedChart, pickSeedSymbol, runSeedScan, smallScanName } from './smallScan'

// 回归 e2e:水平 zoom-in 后触发全量 render(false)(点副图空白 / Esc 清选中)不得让主图
// y 轴范围回跳到「全窗价格」——那会把可见段 K 线压到底部、上方留大片留白。
//
// 根因:buildMainOption 曾用固定 strictWindow/全窗算 yAxis min/max,忽略当前 zoom;
// 修复后 y 轴计算窗口跟随 zoomOverride,与 datazoom handler 口径一致。
//
// 种子:在自己的临时后端上现扫 bottom_burst 的几只股票(./smallScan.ts 的 BOTTOM_BURST_SEED,为什么只扫几只、
// 没命中为什么要报清楚见那里的说明),整个文件共用一次;挑一只至少 1 个 hit 的(要选中一个 hit)。种子股票都是
// 前低后高(第一例要可见窗上界远低于全窗上界才有鉴别力)。

const SCAN_NAME = smallScanName('subchart_blankclick_yaxis')
let symbol = ''
useBackend(async (b) => {
  await runSeedScan(b, BOTTOM_BURST_SEED, SCAN_NAME)
  symbol = await pickSeedSymbol(b, BOTTOM_BURST_SEED, SCAN_NAME, 1)
})

const LS_KEY_BAND_ZOOM = 'kline-band-zoom-v1'

async function setupChart(page: import('@playwright/test').Page) {
  await page.goto('/')
  await page.evaluate((key) => {
    try { localStorage.removeItem(key) } catch { /* noop */ }
  }, LS_KEY_BAND_ZOOM)
  await openSeedChart(page, BOTTOM_BURST_SEED, SCAN_NAME, symbol)
}

test.beforeEach(async ({ page }) => {
  await setupChart(page)
})

// 水平 zoom-in 到低价前段,读回 datazoom handler 贴合可见窗后的 y 轴上界。
async function zoomInAndReadMax(page: import('@playwright/test').Page): Promise<number> {
  await page.evaluate(() => {
    ;(window as any).__e2e.chartMain().dispatchAction({ type: 'dataZoom', start: 0, end: 25 })
  })
  await page.waitForTimeout(300) // 等 datazoom handler 重算 y 轴
  return await page.evaluate(() => {
    return (window as any).__e2e.chartMain().getOption().yAxis[0].max as number
  })
}

test('zoom-in 后点副图空白触发全量 render → 主图 y 轴不回跳全窗(无留白)', async ({ page }) => {
  const visMax = await zoomInAndReadMax(page)

  // 全窗上界:临时 zoom 回全集读一次,确认"可见窗上界 ≪ 全窗上界"(否则本 case 无鉴别力)。
  await page.evaluate(() => {
    ;(window as any).__e2e.chartMain().dispatchAction({ type: 'dataZoom', start: 0, end: 100 })
  })
  await page.waitForTimeout(200)
  const fullMax = await page.evaluate(() => (window as any).__e2e.chartMain().getOption().yAxis[0].max as number)
  expect(fullMax, `种子股票 ${symbol} 不是前低后高,本例没有鉴别力`).toBeGreaterThan(visMax * 2) // 前低后高,全窗 max 远大于前段

  // 回到 zoom-in 状态
  const visMax2 = await zoomInAndReadMax(page)
  expect(visMax2).toBeCloseTo(visMax, 6)

  // 铺垫非空态(选一个 hit),再点副图空白清空 —— 两步各触发一次 render(false)。
  await page.evaluate(() => {
    const view = (window as any).__e2e.view
    const m = view.effectiveAnalysis?.hits?.[0]
    if (m) view.focusHit(m.event_id)
  })
  await page.waitForTimeout(200)

  // 点副图空白(.sub-inner 顶部边缘,band lane 之外) → ZRender blank click → 清 store。
  const subInner = page.locator('.sub-inner')
  const box = (await subInner.boundingBox())!
  await page.mouse.click(box.x + box.width - 6, box.y + 4)
  await page.waitForTimeout(300)

  // render(false) 后 y 轴上界仍贴合可见窗,未回跳到全窗(修复前会等于 fullMax)。
  const afterMax = await page.evaluate(() => (window as any).__e2e.chartMain().getOption().yAxis[0].max as number)
  expect(afterMax).toBeCloseTo(visMax, 6)
  expect(afterMax).toBeLessThan(fullMax) // 冗余护栏:绝不回跳全窗
})

test('zoom-in 后 Esc 清选中触发全量 render → 主图 y 轴不回跳全窗(波及面同因)', async ({ page }) => {
  const visMax = await zoomInAndReadMax(page)

  await page.evaluate(() => {
    const view = (window as any).__e2e.view
    const m = view.effectiveAnalysis?.hits?.[0]
    if (m) view.focusHit(m.event_id)
  })
  await page.waitForTimeout(200)

  await page.keyboard.press('Escape')
  await page.waitForTimeout(300)

  const afterMax = await page.evaluate(() => (window as any).__e2e.chartMain().getOption().yAxis[0].max as number)
  expect(afterMax).toBeCloseTo(visMax, 6)
})
