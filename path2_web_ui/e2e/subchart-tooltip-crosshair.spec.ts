import { test, expect } from '@playwright/test'
import { BOTTOM_BURST_SEED, openSeedChart, smallScanName, useSeedScan } from './smallScan'

// 种子:在自己的临时后端上现扫 bottom_burst 的几只股票(./smallScan.ts 的 BOTTOM_BURST_SEED,为什么只扫几只、
// 没命中为什么要报清楚见那里的说明),整个文件共用一次;挑一只至少 1 个 hit 的(副图上要有 marker 才能悬停)。
//
// S1/S2/S3 反证 + 正证 e2e:
//
// S1 反证:hover 副图 marker → sub-outer 不再溢出、tooltip DOM 挂 document.body
// S2 反证:showTip on chartSub → 全屏只 1 个 tooltip DOM,不再跨图错位
// S3 正证:hover chartMain/chartSub → overlay dashed 竖线可见 + 高度贯穿 kline-wrap-v2
// 族底线摘要:图靠下时真实鼠标停在族底线上 → 族摘要框翻到上方、整个在屏幕里

const seed = useSeedScan(BOTTOM_BURST_SEED, smallScanName('subchart_tooltip_crosshair'), 1)

// 副图 marker 的系列:intervals(burst、tb 等区间 event 的记号,带 viewport 感知的 markerTooltip)。按名字找,
// 不用固定下标:副图第 0 个系列是族底线(family-lines,悬停给族摘要,同一套翻转定位,见「族底线摘要」那一例)。
const MARKER_SERIES = 'intervals'

/** dispatchAction showTip 到副图 marker 系列的第 0 个记号。 */
async function showFirstMarkerTip(page: import('@playwright/test').Page): Promise<void> {
  await page.evaluate((name) => {
    const sub = (window as any).__e2e.chartSub()
    const seriesIndex = sub.getOption().series.findIndex((x: any) => x.name === name)
    sub.dispatchAction({ type: 'showTip', seriesIndex, dataIndex: 0 })
  }, MARKER_SERIES)
}

test.describe('S1 sub-outer 不再溢出 + tooltip 挂 body', () => {
  test('hover 副图 marker → subOuter scrollHeight ≡ clientHeight + tooltip parent = body', async ({ page }) => {
    await openSeedChart(page, seed)

    // Trigger:dispatchAction showTip 到副图第 0 个 marker
    await showFirstMarkerTip(page)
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
    await openSeedChart(page, seed)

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

    await showFirstMarkerTip(page)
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

/** 族底线上悬停得到族摘要的候选点(页坐标),最靠下的排在前面。族底线的透明命中区占整行高,但格、条、点、▼ 这些记号
 *  压在它上面,点到记号弹的是记号的提示,所以去掉落在任何别的会响应鼠标的系列图形里的点;只留在副图可见范围
 *  (.sub-outer 的可见框)与屏幕里的点。 */
async function familyLineHoverPoints(page: import('@playwright/test').Page): Promise<Array<{ x: number; y: number }>> {
  return page.evaluate(() => {
    const sub = (window as any).__e2e.chartSub()
    const dom = sub.getDom().getBoundingClientRect()
    const outer = (document.querySelector('.sub-outer') as HTMLElement).getBoundingClientRect()
    const vis = { left: Math.max(outer.left, 0), right: Math.min(outer.right, window.innerWidth),
                  top: Math.max(outer.top, 0), bottom: Math.min(outer.bottom, window.innerHeight) }
    const toPage = (r: any) => ({ left: dom.left + r.x, top: dom.top + r.y, right: dom.left + r.x + r.width,
                                  bottom: dom.top + r.y + r.height })
    const rectsOf = (s: any): any[] => {
      const data = s.getData()
      const out: any[] = []
      for (let i = 0; i < data.count(); i++) {
        const el = data.getItemGraphicEl(i)
        if (el) out.push({ i, rect: toPage(el.getBoundingRect()) })
      }
      return out
    }
    const seriesModels: any[] = sub.getModel().getSeries()
    const family = seriesModels.find((s) => s.name === 'family-lines')
    const blockers = seriesModels.filter((s) => s !== family && !s.get('silent')).flatMap(rectsOf).map((b) => b.rect)
    const inside = (x: number, y: number, r: any) => x >= r.left - 1 && x <= r.right + 1 && y >= r.top - 1 && y <= r.bottom + 1
    const pts: Array<{ x: number; y: number }> = []
    for (const { rect } of rectsOf(family)) {
      const y = Math.round((rect.top + rect.bottom) / 2)
      if (y <= vis.top + 2 || y >= vis.bottom - 2) continue
      for (let x = Math.ceil(Math.max(rect.left, vis.left)) + 2; x < Math.min(rect.right, vis.right) - 2; x += 3) {
        if (!blockers.some((b) => inside(x, y, b))) pts.push({ x, y })
      }
    }
    return pts.sort((a, b) => b.y - a.y || a.x - b.x)
  })
}

/** 屏幕里那个看得见的提示框(ECharts 的提示框 z-index 很大):边框与文字;没有就是 null。 */
async function visibleTooltip(page: import('@playwright/test').Page) {
  return page.evaluate(() => {
    const tt = Array.from(document.querySelectorAll<HTMLElement>('div[style*="position: absolute"]')).find((el) => {
      const z = parseInt(el.style.zIndex || '0', 10)
      return z >= 999999 && el.style.display !== 'none' && el.offsetHeight > 0
    })
    if (!tt) return null
    const r = tt.getBoundingClientRect()
    return { top: r.top, bottom: r.bottom, height: r.height, text: tt.innerText, viewportH: window.innerHeight }
  })
}

test.describe('族底线摘要', () => {
  test('图靠近屏幕底边时用真实鼠标停在族底线上 → 摘要框整个在屏幕里', async ({ page }) => {
    // 族底线的摘要和记号的提示框用同一套按屏幕位置翻转的定位(makeViewportAwarePosition);没用的时候,副图靠下时
    // 摘要框照默认往下画,底边超出屏幕。停在族底线上(避开压在上面的记号)取最靠下、弹出族摘要的那一点。
    await openSeedChart(page, seed)

    const pts = await familyLineHoverPoints(page)
    expect(pts.length, '副图可见范围里找不到没被记号盖住的族底线点').toBeGreaterThan(0)
    let familyHover: { x: number; y: number; tip: NonNullable<Awaited<ReturnType<typeof visibleTooltip>>> } | null = null
    for (const p of pts.slice(0, 40)) {
      await page.mouse.move(p.x, p.y)
      await page.waitForTimeout(150)
      const tip = await visibleTooltip(page)
      // 族摘要的第一行是 `start: <日期>`(chart.ts 的 familySummary),记号的提示不是这样开头
      if (tip && tip.text.startsWith('start:') && tip.text.includes('members:')) { familyHover = { ...p, tip }; break }
    }
    expect(familyHover, '停在族底线上没弹出族摘要').not.toBeNull()
    const { y, tip } = familyHover!
    test.info().annotations.push({ type: 'family-tip',
      description: `hoverY=${y} top=${tip.top} bottom=${tip.bottom} height=${tip.height} viewportH=${tip.viewportH}` })
    // 前提:这一点靠下到摘要框照默认放在鼠标下方会超出屏幕,否则这一例测不到翻转
    expect(y + 8 + tip.height, `悬停点 y=${y} 不够靠下(摘要框高 ${tip.height},窗口高 ${tip.viewportH})`)
      .toBeGreaterThan(tip.viewportH - 8)
    expect(tip.top, `摘要框顶边 ${tip.top}`).toBeGreaterThanOrEqual(0)
    expect(tip.bottom, `摘要框底边 ${tip.bottom},窗口高 ${tip.viewportH}`).toBeLessThanOrEqual(tip.viewportH)
  })
})

test.describe('S2 单 tooltip(无跨图错位)', () => {
  test('dispatchAction showTip on chartSub → DOM 仅 1 个可见 tooltip', async ({ page }) => {
    await openSeedChart(page, seed)

    await showFirstMarkerTip(page)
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
    await openSeedChart(page, seed)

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
    await openSeedChart(page, seed)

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
    await openSeedChart(page, seed)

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
