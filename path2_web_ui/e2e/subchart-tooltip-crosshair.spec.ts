import { test, expect } from '@playwright/test'
import { useBackend } from './annotateHelpers'
import { BOTTOM_BURST_SEED, openSeedChart, pickSeedSymbol, runSeedScan, smallScanName } from './smallScan'

// 种子:在自己的临时后端上现扫 bottom_burst 的几只股票(./smallScan.ts 的 BOTTOM_BURST_SEED,为什么只扫几只、
// 没命中为什么要报清楚见那里的说明),整个文件共用一次;挑一只至少 1 个 hit 的(副图上要有 marker 才能悬停)。
//
// S1/S2/S3 反证 + 正证 e2e:
//
// S1 反证:hover 副图 marker → sub-outer 不再溢出、tooltip DOM 挂 document.body
// S2 反证:showTip on chartSub → 全屏只 1 个 tooltip DOM,不再跨图错位
// S3 正证:hover chartMain/chartSub → overlay dashed 竖线可见 + 高度贯穿 kline-wrap-v2

const SCAN_NAME = smallScanName('subchart_tooltip_crosshair')
let symbol = ''
useBackend(async (b) => {
  await runSeedScan(b, BOTTOM_BURST_SEED, SCAN_NAME)
  symbol = await pickSeedSymbol(b, BOTTOM_BURST_SEED, SCAN_NAME, 1)
})

// 副图 marker 的系列:intervals(burst、tb 等区间 event 的记号,带 viewport 感知的 markerTooltip)。按名字找,
// 不用固定下标:副图第 0 个系列现在是族底线(family-lines,悬停给族摘要,用 ECharts 默认的提示定位)。
const MARKER_SERIES = 'intervals'

test.describe('S1 sub-outer 不再溢出 + tooltip 挂 body', () => {
  test('hover 副图 marker → subOuter scrollHeight ≡ clientHeight + tooltip parent = body', async ({ page }) => {
    await openSeedChart(page, BOTTOM_BURST_SEED, SCAN_NAME, symbol)

    // Trigger:dispatchAction showTip 到 chartSub 第 0 系列第 0 项
    await page.evaluate((name) => {
      const sub = (window as any).__e2e.chartSub()
      const seriesIndex = sub.getOption().series.findIndex((x: any) => x.name === name)
      sub.dispatchAction({ type: 'showTip', seriesIndex, dataIndex: 0 })
    }, MARKER_SERIES)
    await page.waitForTimeout(200)

    const metrics = await page.evaluate(() => {
      const outer = document.querySelector('.sub-outer') as HTMLElement
      // Tooltip DOM:ECharts 高 z-index 判定(9999999 by default)
      const candidates = Array.from(document.querySelectorAll<HTMLElement>('div[style*="position: absolute"]'))
      const tt = candidates.find((el) => {
        const z = parseInt(el.style.zIndex || '0', 10)
        return z >= 999999 && el.style.display !== 'none' && el.offsetHeight > 0
      })
      return {
        outerScroll: outer.scrollHeight,
        outerClient: outer.clientHeight,
        tooltipParentIsBody: tt?.parentElement === document.body,
        tooltipParentClass: tt?.parentElement?.className || '(no tooltip found)',
      }
    })

    expect(metrics.outerScroll).toBe(metrics.outerClient)
    expect(metrics.tooltipParentIsBody).toBe(true)
  })

  test('zoom in 后 hover 副图 marker → tooltip flip 到 marker 上方,完全在 viewport 内', async ({ page }) => {
    // 双实例架构下,viewportAwareTooltipPosition 若用 querySelector('[_echarts_instance_]')
    // 会返回主图 rect(第一个匹配),导致副图 markerTooltip 的 flip 判定基于错的 cursorPageY
    // (少了副图 top offset),不翻转,tooltip 一路向下超出 viewport 底。
    // Factory pattern(makeViewportAwarePosition + opts.getChartEl)确保源 chart rect 正确,
    // flip 判定 (cursorPageY + tooltipH > viewport-margin) 正确触发,tooltip 翻到 marker 上方。
    await openSeedChart(page, BOTTOM_BURST_SEED, SCAN_NAME, symbol)

    // Zoom in 到第 0 个 marker 附近(可见窗宽 20%,以它的起点为中心),
    // marker 保持在 sub-inner 底半区靠近 viewport 底,是原 bug 触发条件
    await page.evaluate((name) => {
      const e = (window as any).__e2e
      const n = e.chartMain().getOption().xAxis[0].data.length
      const first = e.chartSub().getOption().series.find((x: any) => x.name === name).data[0]
      const c = (first.value[0] / n) * 100
      e.chartMain().dispatchAction({ type: 'dataZoom', start: Math.max(0, c - 10), end: Math.min(100, c + 10) })
    }, MARKER_SERIES)
    await page.waitForTimeout(200)

    await page.evaluate((name) => {
      const sub = (window as any).__e2e.chartSub()
      const seriesIndex = sub.getOption().series.findIndex((x: any) => x.name === name)
      sub.dispatchAction({ type: 'showTip', seriesIndex, dataIndex: 0 })
    }, MARKER_SERIES)
    await page.waitForTimeout(200)

    const metrics = await page.evaluate(() => {
      const candidates = Array.from(document.querySelectorAll<HTMLElement>('div[style*="position: absolute"]'))
      const tt = candidates.find((el) => {
        const z = parseInt(el.style.zIndex || '0', 10)
        return z >= 999999 && el.style.display !== 'none' && el.offsetHeight > 0
      })
      if (!tt) return null
      const rect = tt.getBoundingClientRect()
      const subEl = document.querySelector('.sub-inner') as HTMLElement
      const subRect = subEl.getBoundingClientRect()
      return {
        tooltipTop: rect.top,
        tooltipBottom: rect.bottom,
        tooltipHeight: rect.height,
        viewportH: window.innerHeight,
        subTop: subRect.top,
      }
    })

    expect(metrics).not.toBeNull()
    // tooltip 完全在 viewport 内(修 flip bug 的核心断言)
    expect(metrics!.tooltipBottom).toBeLessThanOrEqual(metrics!.viewportH)
    // tooltip flip 到 marker 上方:tooltip 顶 < sub-inner 顶 = marker 上方
    expect(metrics!.tooltipTop).toBeLessThan(metrics!.subTop)
  })
})

test.describe('S2 单 tooltip(无跨图错位)', () => {
  test('dispatchAction showTip on chartSub → DOM 仅 1 个可见 tooltip', async ({ page }) => {
    await openSeedChart(page, BOTTOM_BURST_SEED, SCAN_NAME, symbol)

    await page.evaluate((name) => {
      const sub = (window as any).__e2e.chartSub()
      const seriesIndex = sub.getOption().series.findIndex((x: any) => x.name === name)
      sub.dispatchAction({ type: 'showTip', seriesIndex, dataIndex: 0 })
    }, MARKER_SERIES)
    await page.waitForTimeout(200)

    const tooltipCount = await page.evaluate(() => {
      const candidates = Array.from(document.querySelectorAll<HTMLElement>('div[style*="position: absolute"]'))
      return candidates.filter((el) => {
        const z = parseInt(el.style.zIndex || '0', 10)
        return z >= 999999 && el.style.display !== 'none' && el.offsetHeight > 0
      }).length
    })

    expect(tooltipCount).toBe(1)
  })
})

test.describe('S3 overlay 贯穿', () => {
  test('hover chartMain 中部 → overlay 可见 + 高度覆盖 kline-wrap-v2', async ({ page }) => {
    await openSeedChart(page, BOTTOM_BURST_SEED, SCAN_NAME, symbol)

    const mainBox = await page.locator('.main-chart canvas').first().boundingBox()
    if (!mainBox) throw new Error('main-chart canvas 未渲染')
    await page.mouse.move(
      mainBox.x + mainBox.width / 2,
      mainBox.y + mainBox.height / 2,
    )
    await page.waitForTimeout(200)

    const overlay = await page.evaluate(() => {
      const el = document.querySelector('.crosshair-overlay') as HTMLElement | null
      if (!el) return null
      const rect = el.getBoundingClientRect()
      return { left: rect.left, top: rect.top, height: rect.height }
    })

    expect(overlay).not.toBeNull()
    const wrapBox = await page.locator('.kline-wrap-v2').boundingBox()
    if (!wrapBox) throw new Error('.kline-wrap-v2 not found')
    // overlay 高度 ≥ wrap 90%(允许 <=10% padding 差)
    expect(overlay!.height).toBeGreaterThan(wrapBox.height * 0.9)
  })

  test('hover chartSub 中部 → overlay 对称可见', async ({ page }) => {
    await openSeedChart(page, BOTTOM_BURST_SEED, SCAN_NAME, symbol)

    const subBox = await page.locator('.sub-inner').boundingBox()
    if (!subBox) throw new Error('.sub-inner 未渲染')
    await page.mouse.move(
      subBox.x + subBox.width / 2,
      subBox.y + subBox.height / 2,
    )
    await page.waitForTimeout(200)

    const overlayVisible = await page.evaluate(() => {
      return document.querySelector('.crosshair-overlay') != null
    })
    expect(overlayVisible).toBe(true)
  })

  test('鼠标移出图 → overlay 消失', async ({ page }) => {
    await openSeedChart(page, BOTTOM_BURST_SEED, SCAN_NAME, symbol)

    const mainBox = await page.locator('.main-chart canvas').first().boundingBox()
    if (!mainBox) throw new Error('main-chart canvas 未渲染')
    await page.mouse.move(mainBox.x + mainBox.width / 2, mainBox.y + mainBox.height / 2)
    await page.waitForTimeout(200)
    // 移到 viewport 角落触发 chart 的 mouseout
    await page.mouse.move(1, 1)
    await page.waitForTimeout(200)

    const overlayExists = await page.evaluate(() => {
      return document.querySelector('.crosshair-overlay') != null
    })
    expect(overlayExists).toBe(false)
  })
})
