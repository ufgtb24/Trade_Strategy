import { test, expect } from '@playwright/test'
import { useBackend } from './annotateHelpers'
import { BOTTOM_BURST_SEED, openSeedChart, pickSeedSymbol, runSeedScan, smallScanName } from './smallScan'

/**
 * 入口 D shift+click 沉默期反馈 e2e(spec 2026-07-10-shift-pair-feedback-design)。
 *
 * 5 场景:
 *   1. 第 1 击 → banner + marker 描边(shiftPairPending=true)
 *   2. Esc → 全清(shiftSelectedEvents=[])
 *   3. 空白 click → 全清
 *   4. 第 2 击 → banner 消失 + shift 累积器 length=2(pair query 触发)
 *   5. 第 3 击 → 重置回 1/2(banner 再次出现)
 *
 * 种子:在自己的临时后端上现扫 bottom_burst 的几只股票(./smallScan.ts 的 BOTTOM_BURST_SEED,为什么只扫几只、
 * 没命中为什么要报清楚见那里的说明),整个文件共用一次;挑一只至少 1 个 hit 的(副图上要有 event 记号可点)。
 * 点的是副图 intervals 系列的记号(burst、tb 等区间 event;bottom_burst 的 bo 画在主图价格区,副图没有点状记号,
 * 主图上的 Shift+按下另归 shiftCopy 管)。记号的屏幕坐标取 ECharts 画出来的那个元素的范围(同 feedback.spec.ts 的
 * itemBoxes):记号的 y 由副图的 band 几何派生,不是 y 轴数值映射,convertToPixel 对 y 不适用。
 * Shift+点用真实按住的 Shift(keyboard.down/up 包住 mouse.click),不合成事件。
 */

const SCAN_NAME = smallScanName('shift_pair_feedback')
let symbol = ''
useBackend(async (b) => {
  await runSeedScan(b, BOTTOM_BURST_SEED, SCAN_NAME)
  symbol = await pickSeedSymbol(b, BOTTOM_BURST_SEED, SCAN_NAME, 1)
})
const BANNER_TEXT = 'pair 1/2'

async function setupChart(page: import('@playwright/test').Page) {
  await openSeedChart(page, BOTTOM_BURST_SEED, SCAN_NAME, symbol)
}

async function zoomAroundBar(page: import('@playwright/test').Page, centerIdx: number, halfWindowPct = 8): Promise<void> {
  await page.evaluate(({ centerIdx, halfWindowPct }) => {
    const main = (window as any).__e2e.chartMain()
    const n = (main.getOption().xAxis?.[0]?.data || []).length
    const c = (centerIdx / n) * 100
    main.dispatchAction({ type: 'dataZoom', start: Math.max(0, c - halfWindowPct), end: Math.min(100, c + halfWindowPct) })
  }, { centerIdx, halfWindowPct })
  await page.waitForTimeout(300)
}

/** 副图 intervals 系列第 index 个记号的 instance_id 与起点下标(用于 zoom 定位)。 */
async function nthMarker(page: import('@playwright/test').Page, index: number) {
  return page.evaluate((i) => {
    const sub = (window as any).__e2e.chartSub()
    const s = sub.getOption().series.find((x: any) => x.name === 'intervals')
    const d = s?.data?.[i]
    if (!d) return null
    return { instance_id: d.instance_id as string, startIdx: d.value[0] as number }
  }, index)
}

/** 副图 intervals 系列里这个 event 的记号画在页面上的中心点(取 ECharts 画出来的元素的范围);不在可见窗里为 null。 */
async function locateMarkerPixel(page: import('@playwright/test').Page, instanceId: string) {
  return page.evaluate((iid) => {
    const sub = (window as any).__e2e.chartSub()
    const data = sub.getModel().getSeriesByName('intervals')[0]?.getData()
    if (!data) return null
    const base = document.querySelector('.sub-inner')!.getBoundingClientRect()
    for (let i = 0; i < data.count(); i++) {
      if (data.getRawDataItem(i)?.instance_id !== iid) continue
      const el = data.getItemGraphicEl(i)
      if (!el) return null
      const r = el.getBoundingRect().clone()
      const m = el.getComputedTransform ? el.getComputedTransform() : el.transform
      if (m) r.applyTransform(m)
      return { x: base.left + r.x + r.width / 2, y: base.top + r.y + r.height / 2 }
    }
    return null
  }, instanceId)
}

/** page.mouse.click(...,{modifiers:['Shift']}) 对 Mouse.click 无效(Playwright 只在
 * locator.click()/elementHandle.click() 支持 modifiers 选项;e2e 走 esbuild 免类型检查,
 * 无效字段被静默吞掉,实测 shiftKey 恒为 false)——改用 keyboard.down/up 包裹真实按住。 */
async function shiftClickMarker(page: import('@playwright/test').Page, instanceId: string): Promise<void> {
  const pos = await locateMarkerPixel(page, instanceId)
  if (!pos) throw new Error(`marker pixel not found for instance_id=${instanceId}`)
  await page.keyboard.down('Shift')
  await page.mouse.click(pos.x, pos.y)
  await page.keyboard.up('Shift')
}

test.describe('入口 D shift+click 沉默期反馈', () => {
  // 串行跑:多场景共用同一份扫描历史与前端的 __e2e 全局 store,
  // 并行时会互相污染扫描历史加载/图表实例(与 subchart-scroll-drag 等 e2e 同类)。
  test.describe.configure({ mode: 'serial' })

  test('场景 1: 第 1 击 → banner + marker 描边', async ({ page }) => {
    await setupChart(page)
    const m = await nthMarker(page, 0)
    expect(m).not.toBeNull()
    await zoomAroundBar(page, m!.startIdx)
    await shiftClickMarker(page, m!.instance_id)

    await expect(page.getByTestId('walk-pair')).toHaveText(BANNER_TEXT)
    // shift-veil 数据(spec 2026-07-11):副图 shift-veil / 主图 shift-veil-price series
    // 之一含此 event(instance_id);不再断言本体 marker itemStyle.borderColor(Task 4 mutate 路径已回滚)。
    const veilHit = await page.evaluate((eid) => {
      const readVeilData = (chart: any, name: string) => {
        const s = chart.getOption().series.find((x: any) => x.name === name)
        return s?.data ?? []
      }
      const sub = (window as any).__e2e.chartSub()
      const main = (window as any).__e2e.chartMain()
      const combined = [...readVeilData(sub, 'shift-veil'), ...readVeilData(main, 'shift-veil-price')]
      return combined.some((d: any) => (d.member_ids ?? [d.instance_id]).includes(eid))
    }, m!.instance_id)
    expect(veilHit).toBe(true)
  })

  test('场景 2: Esc 取消 → banner 消失 + shift 累积器空', async ({ page }) => {
    await setupChart(page)
    const m = await nthMarker(page, 0)
    expect(m).not.toBeNull()
    await zoomAroundBar(page, m!.startIdx)
    await shiftClickMarker(page, m!.instance_id)
    await expect(page.getByTestId('walk-pair')).toBeVisible()

    await page.keyboard.press('Escape')
    await expect(page.getByTestId('walk-pair')).not.toBeVisible()
    const len = await page.evaluate(() => (window as any).__e2e.view.shiftSelectedEvents.length)
    expect(len).toBe(0)
  })

  test('场景 3: 空白 click 取消 → banner 消失 + shift 累积器空', async ({ page }) => {
    await setupChart(page)
    const m = await nthMarker(page, 0)
    expect(m).not.toBeNull()
    await zoomAroundBar(page, m!.startIdx)
    await shiftClickMarker(page, m!.instance_id)
    await expect(page.getByTestId('walk-pair')).toBeVisible()

    // 空白 click:主图左上角(grid.left=56/grid.top=40 之外,保证脱靶任何 series)
    const mainBox = await page.locator('.main-chart canvas').first().boundingBox()
    if (!mainBox) throw new Error('main-chart canvas not found')
    await page.mouse.click(mainBox.x + 20, mainBox.y + 20)

    await expect(page.getByTestId('walk-pair')).not.toBeVisible()
    const len = await page.evaluate(() => (window as any).__e2e.view.shiftSelectedEvents.length)
    expect(len).toBe(0)
  })

  test('场景 4: 第 2 击 → banner 消失 + shift 累积器 length=2(pair query 触发)', async ({ page }) => {
    await setupChart(page)
    const m1 = await nthMarker(page, 0)
    expect(m1).not.toBeNull()
    const m2 = await nthMarker(page, 1)
    if (!m2) {
      test.skip(true, '种子股票副图 intervals 不足 2 个记号,场景 4 无法真实驱动第 2 击')
    }

    await zoomAroundBar(page, m1!.startIdx)
    await shiftClickMarker(page, m1!.instance_id)
    await expect(page.getByTestId('walk-pair')).toBeVisible()

    await zoomAroundBar(page, m2!.startIdx)
    await shiftClickMarker(page, m2!.instance_id)

    await expect(page.getByTestId('walk-pair')).not.toBeVisible()
    const len = await page.evaluate(() => (window as any).__e2e.view.shiftSelectedEvents.length)
    expect(len).toBe(2)
  })

  test('场景 5: 第 3 击重置 → banner 再次出现', async ({ page }) => {
    await setupChart(page)
    const m1 = await nthMarker(page, 0)
    expect(m1).not.toBeNull()
    await zoomAroundBar(page, m1!.startIdx)

    // 直接注入 shift 累积器 length=2 前置态,绕开场景 4 的 fixture 依赖(brief 约定手法)
    await page.evaluate(() => {
      const view = (window as any).__e2e.view
      view.setShiftSelectedEvents([
        { instance_id: 'fake1', node_id: 'bo', source: 'main' },
        { instance_id: 'fake2', node_id: 'bo', source: 'main' },
      ])
    })
    await expect(page.getByTestId('walk-pair')).not.toBeVisible()

    // 第 3 击:handleShiftClick 累积器 length===2 分支 → 重置为 [新点击 event]
    await shiftClickMarker(page, m1!.instance_id)
    await expect(page.getByTestId('walk-pair')).toBeVisible()
    const len = await page.evaluate(() => (window as any).__e2e.view.shiftSelectedEvents.length)
    expect(len).toBe(1)
  })
})
