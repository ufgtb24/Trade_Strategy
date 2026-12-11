import { test, expect } from '@playwright/test'
import { useBackend } from './annotateHelpers'
import { BOTTOM_BURST_SEED, openSeedChart, pickSeedSymbol, runSeedScan, smallScanName } from './smallScan'

// Ctrl+wheel 右锚定 x 缩放 e2e:
// 种子:在自己的临时后端上现扫 bottom_burst 的几只股票(./smallScan.ts 的 BOTTOM_BURST_SEED,为什么只扫几只、
// 没命中为什么要报清楚见那里的说明),整个文件共用一次;挑一只至少 1 个 hit 的(要 bottom_burst 的主副两张图)。
// 合成 WheelEvent 技巧承 subchart-band-zoom.spec.ts 的 C3 注释(真实 wheel 会被 ECharts inside dataZoom 内部消费,合成 dispatchEvent
// 直达 capture 监听;E4 用真实事件验证 capture 先于 ECharts 可达)。
// 断言核心:Ctrl 缩放 end 恒不变(右锚定)、start 按 0.85 公式变化、主副图同步。

const SCAN_NAME = smallScanName('kline_ctrl_wheel')
let symbol = ''
useBackend(async (b) => {
  await runSeedScan(b, BOTTOM_BURST_SEED, SCAN_NAME)
  symbol = await pickSeedSymbol(b, BOTTOM_BURST_SEED, SCAN_NAME, 1)
})

/** 读主/副图 dataZoom[0] 的 {start, end} */
function readZoom(page: import('@playwright/test').Page) {
  return page.evaluate(() => {
    const e = (window as any).__e2e
    const dzOf = (c: any) => {
      const dz = c.getOption()?.dataZoom?.[0]
      return { start: dz?.start as number, end: dz?.end as number }
    }
    return { main: dzOf(e.chartMain()), sub: dzOf(e.chartSub()) }
  })
}

/** 对 selector 元素派发合成 Ctrl+wheel */
async function dispatchCtrlWheel(page: import('@playwright/test').Page, selector: string, deltaY: number) {
  await page.locator(selector).evaluate((el, dy) => {
    el.dispatchEvent(new WheelEvent('wheel', { deltaY: dy, ctrlKey: true, bubbles: true, cancelable: true }))
  }, deltaY)
  await page.waitForTimeout(200)
}

test.beforeEach(async ({ page }) => {
  await openSeedChart(page, BOTTOM_BURST_SEED, SCAN_NAME, symbol)
})

test('E1: 主图 Ctrl+wheel 放大 → end 不变、start 按 0.85 公式增大、主副同步', async ({ page }) => {
  const before = await readZoom(page)
  await dispatchCtrlWheel(page, '.main-chart', -100)
  const after = await readZoom(page)

  expect(after.main.end).toBeCloseTo(before.main.end, 6)
  const expectedStart = before.main.end - (before.main.end - before.main.start) * 0.85
  expect(after.main.start).toBeCloseTo(expectedStart, 6)
  expect(after.main.start).toBeGreaterThan(before.main.start)
  // 主副同步(relayZoom 链)
  expect(after.sub.start).toBeCloseTo(after.main.start, 6)
  expect(after.sub.end).toBeCloseTo(after.main.end, 6)
})

test('E2: 副图容器 Ctrl+wheel → 同 E1(副图 → chartMain 单入口链路)', async ({ page }) => {
  const before = await readZoom(page)
  await dispatchCtrlWheel(page, '.sub-outer', -100)
  const after = await readZoom(page)

  expect(after.main.end).toBeCloseTo(before.main.end, 6)
  const expectedStart = before.main.end - (before.main.end - before.main.start) * 0.85
  expect(after.main.start).toBeCloseTo(expectedStart, 6)
  expect(after.sub.start).toBeCloseTo(after.main.start, 6)
  expect(after.sub.end).toBeCloseTo(after.main.end, 6)
})

test('E3: 放大后缩小 → start 精确还原(0.85 与 1/0.85 互逆)', async ({ page }) => {
  const before = await readZoom(page)
  await dispatchCtrlWheel(page, '.main-chart', -100)
  await dispatchCtrlWheel(page, '.main-chart', +100)
  const after = await readZoom(page)

  expect(after.main.start).toBeCloseTo(before.main.start, 4)
  expect(after.main.end).toBeCloseTo(before.main.end, 6)
})

test('E4: 真实 Ctrl+wheel → 缩放生效、页面未被浏览器缩放、band zoom 未误触', async ({ page }) => {
  const dprBefore = await page.evaluate(() => window.devicePixelRatio)
  const before = await readZoom(page)

  const box = (await page.locator('.main-chart').boundingBox())!
  await page.keyboard.down('Control')
  await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2)
  await page.mouse.wheel(0, -100)
  await page.keyboard.up('Control')
  await page.waitForTimeout(200)

  const after = await readZoom(page)
  expect(after.main.start).toBeGreaterThan(before.main.start) // 真实事件到达 capture 监听
  expect(after.main.end).toBeCloseTo(before.main.end, 6) // 右锚定:end 不变
  const dprAfter = await page.evaluate(() => window.devicePixelRatio)
  expect(dprAfter).toBe(dprBefore) // preventDefault 挡住浏览器页面缩放
  await expect(page.locator('.band-zoom-readout')).toContainText('1.0×') // 未误入 Shift 分支
})
