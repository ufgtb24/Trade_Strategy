import { test, expect, type Page } from '@playwright/test'
import { readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { REPO, routeTo, startBackend, stopBackend, type Backend } from './annotateHelpers'
import { closeDisplay, openDisplay } from './displayPopover'

/**
 * 拓扑浮窗(src/components/TopologyWindow.vue):拓扑面板装在浮在图上的小窗里,开关在图头 display 弹层 panels · topology
 * 与窗上的 ×。
 * 1. 开不开它,K 线区(.kline-wrap-v2、主图)的上沿与高度都不变(app、compare 各量一遍);没记过位置时摆在主图左上角往里
 *    8px;窗开着、没有弹层时按 Esc 不关它;× 关窗后弹层里的勾选同步变关;
 * 2. 拖窗头挪开,关掉重开、刷新后重开,位置照旧(记在浏览器里);
 * 3. 浏览器存储读写抛错(窗的位置与面板开关这两个键):页面照常显示,窗照常开关、拖动,关掉重开位置照旧(只在本页记住);
 * 4. 开着作答面板(compare,写着半句草稿)时拖窗头、点节点切显隐、点 ×,面板都不关、草稿原样;双击节点照旧拉诊断、
 *    关掉面板(同点面板外,不存)。
 * 点边标签的行为照旧(点它算点面板外),由 tests/components/TopologyControl.spec.ts、TopologyWindow.spec.ts 与
 * e2e/miss-detection-walkthrough.spec.ts 管。
 *
 * 后端是 e2e/annotationBackend.py 起的测试后端(标注在临时目录,用 tests/path2_web/fixtures/annotation_grouping_v1
 * 的例子批次,mapping 手写:pattern W底 → bo_only,基准 node bo)。截图挂在测试结果里(topology-*.png)。
 */

const GROUPING = join(REPO, 'tests/path2_web/fixtures/annotation_grouping_v1/batches')
const MAPPING = 'pattern: W底\nreference: bo\nfeatures:\n  w-pc-3: bo\n  w-pc-1: pk\n'
const SYMBOL = 'AAPL'
const DRAFT = '写了半句'
const RECT_KEY = 'p2topo:rect'
const PANELS_KEY = 'path2_web_ui.panels.v1'

async function putFixture(b: Backend) {
  const local = (await (await fetch(`${b.base}/annotations`)).json()).fingerprint.local
  for (const f of readdirSync(GROUPING)) {
    const doc = JSON.parse(readFileSync(join(GROUPING, f), 'utf8'))
    writeFileSync(join(b.root, 'annotations', f), JSON.stringify({ ...doc, data_fingerprint: local }))
  }
}

const viewOf = (page: Page, k: string) => page.evaluate(key => JSON.parse(JSON.stringify((window as any).__e2e.view[key] ?? null)), k)
const fbNote = (page: Page) => page.evaluate(() => {
  const p = (window as any).__e2e.fb().panel
  return p ? (p.lines as any[]).map(l => l.text).join('\n') : null
})
const win = (page: Page) => page.getByTestId('topology-window')

/** 打开 AAPL(annotate),选 pattern W底 */
async function openAnnotate(page: Page, b: Backend) {
  await routeTo(page, b)
  await page.goto('/#sample=s-pc-11')
  await expect(page.locator(`.symbol-title-bar [data-symbol="${SYMBOL}"]`)).toBeVisible()
  await expect.poll(() => page.evaluate(() =>
    ((window as any).__e2e.chartMain().getOption()?.xAxis?.[0]?.data ?? []).length)).toBeGreaterThan(100)
  await page.getByTestId('top-pattern-button').click()
  await page.locator('[data-testid="top-pattern-option"][data-name="W底"]').click()
  await expect.poll(() => page.evaluate(() => (window as any).__e2e.ann().currentPattern)).toBe('W底')
}

/** 切到 compare 或 app(当前 pattern 的 app bo_only 现算完) */
async function enterLinked(page: Page, m: 'compare' | 'app') {
  await page.getByTestId(`mode-${m}`).click()
  await expect.poll(() => viewOf(page, 'mode')).toBe(m)
  await expect.poll(() => page.evaluate(() => (window as any).__e2e.view.linkedRun?.symbol ?? null),
                    { timeout: 60_000 }).toBe(SYMBOL)
  await page.waitForTimeout(300)
}

/** 弹层里把 topology 勾成 on(已是就不动),关上弹层 */
async function setTopology(page: Page, on: boolean) {
  await openDisplay(page)
  const t = page.getByTestId('panel-toggle-topology')
  if ((await t.isChecked()) !== on) await t.click()
  await expect(t).toBeChecked({ checked: on })
  await closeDisplay(page)
  await expect(win(page)).toHaveCount(on ? 1 : 0)
}

/** K 线区(整张图、主图)的上沿与高度 */
const klineBox = (page: Page) => page.evaluate(() => {
  const r = (s: string) => {
    const b = document.querySelector(s)!.getBoundingClientRect()
    return { top: Math.round(b.top * 10) / 10, height: Math.round(b.height * 10) / 10 }
  }
  return { wrap: r('.kline-wrap-v2'), main: r('.kline-wrap-v2 .main-chart') }
})

const winBox = async (page: Page) => {
  const b = (await win(page).boundingBox())!
  return { x: Math.round(b.x), y: Math.round(b.y), w: Math.round(b.width), h: Math.round(b.height) }
}

/** 按住窗头左边(× 在右边)拖 (dx, dy) */
async function dragHeader(page: Page, dx: number, dy: number) {
  const h = (await page.getByTestId('topology-drag').boundingBox())!
  const x = h.x + 20, y = h.y + h.height / 2
  await page.mouse.move(x, y)
  await page.mouse.down()
  await page.mouse.move(x + dx / 2, y + dy / 2, { steps: 4 })
  await page.mouse.move(x + dx, y + dy, { steps: 4 })
  await page.mouse.up()
}

test.use({ viewport: { width: 1640, height: 900 } })

test.describe('拓扑浮窗', () => {
  test.setTimeout(300_000)
  let backend: Backend | null = null
  test.beforeAll(async () => {
    test.setTimeout(300_000)
    backend = await startBackend(undefined, { bo_only: MAPPING })
    await putFixture(backend)
  })
  test.afterAll(() => stopBackend(backend))

  test('开不开它 K 线区上沿与高度都不变;默认摆在主图左上角;Esc 不关它;× 关窗后弹层勾选同步', async ({ page }, testInfo) => {
    await openAnnotate(page, backend!)
    for (const m of ['app', 'compare'] as const) {
      await enterLinked(page, m)
      await setTopology(page, false)
      const closed = await klineBox(page)
      await setTopology(page, true)
      await expect(win(page).locator('.topo [data-node-id]').first()).toBeVisible()
      expect(await klineBox(page)).toEqual(closed)
      if (m === 'app') {
        // 没记过位置:主图左上角往里 8px
        const main = (await page.locator('.kline-wrap-v2 .main-chart').boundingBox())!
        const w = await winBox(page)
        expect([w.x, w.y]).toEqual([Math.round(main.x + 8), Math.round(main.y + 8)])
        testInfo.annotations.push({ type: 'default-rect', description: JSON.stringify(w) })
        await page.screenshot({ path: testInfo.outputPath('topology-app-open.png'), scale: 'device' })
        // 没有弹层时按 Esc:窗不关
        await page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur())
        await page.keyboard.press('Escape')
        await page.waitForTimeout(200)
        await expect(win(page)).toBeVisible()
      }
      // × 关窗:弹层里的勾选同步变关
      await page.getByTestId('topology-close').click()
      await expect(win(page)).toHaveCount(0)
      expect(await klineBox(page)).toEqual(closed)
      await openDisplay(page)
      await expect(page.getByTestId('panel-toggle-topology')).not.toBeChecked()
      await closeDisplay(page)
    }
  })

  test('拖窗头挪开:关掉重开、刷新后重开,位置照旧', async ({ page }) => {
    await openAnnotate(page, backend!)
    await page.evaluate(k => localStorage.removeItem(k), RECT_KEY)
    await enterLinked(page, 'app')
    await setTopology(page, true)
    const before = await winBox(page)
    await dragHeader(page, 260, 140)
    const moved = await winBox(page)
    expect([moved.x, moved.y]).toEqual([before.x + 260, before.y + 140])
    await expect.poll(() => page.evaluate(k => {
      const r = JSON.parse(localStorage.getItem(k) ?? 'null')
      return r && { x: Math.round(r.x), y: Math.round(r.y) }
    }, RECT_KEY)).toEqual({ x: moved.x, y: moved.y })
    // 关掉重开
    await page.getByTestId('topology-close').click()
    await setTopology(page, true)
    expect(await winBox(page)).toMatchObject({ x: moved.x, y: moved.y })
    // 刷新:回来先是 annotate,进 app 后窗还开着(开关记在浏览器里),位置照旧
    await page.reload()
    await expect.poll(() => page.evaluate(() =>
      ((window as any).__e2e.chartMain().getOption()?.xAxis?.[0]?.data ?? []).length)).toBeGreaterThan(100)
    await page.getByTestId('top-pattern-button').click()
    await page.locator('[data-testid="top-pattern-option"][data-name="W底"]').click()
    await enterLinked(page, 'app')
    await expect(win(page)).toBeVisible()
    expect(await winBox(page)).toMatchObject({ x: moved.x, y: moved.y })
    await setTopology(page, false)
  })

  test('浏览器存储读写抛错:页面照常显示,窗照常开关、拖动,关掉重开位置照旧(只在本页记住)', async ({ page }) => {
    await page.addInitScript(([a, b]) => {
      const blocked = (k: string) => k === a || k === b
      const get = Storage.prototype.getItem
      const set = Storage.prototype.setItem
      Storage.prototype.getItem = function (k: string) { if (blocked(k)) throw new Error('denied'); return get.call(this, k) }
      Storage.prototype.setItem = function (k: string, v: string) { if (blocked(k)) throw new Error('quota'); return set.call(this, k, v) }
    }, [RECT_KEY, PANELS_KEY])
    const errors: string[] = []
    page.on('pageerror', e => errors.push(String(e)))
    await openAnnotate(page, backend!)
    await enterLinked(page, 'app')
    await setTopology(page, true)
    await expect(win(page).locator('.topo [data-node-id]').first()).toBeVisible()
    const before = await winBox(page)
    await dragHeader(page, 200, 120)
    const moved = await winBox(page)
    expect([moved.x, moved.y]).toEqual([before.x + 200, before.y + 120])
    await page.getByTestId('topology-close').click()
    await expect(win(page)).toHaveCount(0)
    await setTopology(page, true)
    expect(await winBox(page)).toMatchObject({ x: moved.x, y: moved.y })
    await expect(page.locator('.kline-wrap-v2 .main-chart')).toBeVisible()
    expect(errors).toEqual([])
  })

  test('开着作答面板时拖窗头、点节点切显隐、点 ×、双击节点拉诊断,面板都不关、草稿原样', async ({ page }, testInfo) => {
    await openAnnotate(page, backend!)
    await page.evaluate(k => localStorage.removeItem(k), RECT_KEY)
    await enterLinked(page, 'compare')
    await setTopology(page, true)
    const ds: string[] = await page.evaluate(() => (window as any).__e2e.chartMain().getOption().xAxis[0].data)
    const ok = await page.evaluate(([a, z]) => (window as any).__e2e.fb().open({ symbol: 'AAPL', start: a, end: z, target: 'range' }),
                                   [ds[ds.length - 30], ds[ds.length - 20]])
    expect(ok).toBe(true)
    const panel = page.getByTestId('feedback-panel')
    await expect(panel).toBeVisible()
    await page.waitForTimeout(100)                          // 「点面板外就关」的监听隔一轮才挂上
    await page.getByTestId('feedback-note').first().click()
    await page.keyboard.type(DRAFT)
    await expect.poll(() => fbNote(page)).toBe(DRAFT)

    // 拖窗头
    await dragHeader(page, 120, 60)
    await page.waitForTimeout(200)
    await expect(panel).toBeVisible()
    expect(await fbNote(page)).toBe(DRAFT)
    // 点节点切显隐(单击要等双击的判定过去才翻)
    const n0: string = await page.evaluate(() => (window as any).__e2e.view.effectivePattern.topology.nodes[0].node_id)
    const node = win(page).locator(`[data-node-id="${n0}"]`)
    await node.click()
    await expect(node).toHaveClass(/\boff\b/)
    await page.waitForTimeout(200)
    await expect(panel).toBeVisible()
    expect(await fbNote(page)).toBe(DRAFT)
    await node.click()
    await expect(node).not.toHaveClass(/\boff\b/)
    await page.screenshot({ path: testInfo.outputPath('topology-with-feedback-panel.png'), scale: 'device' })
    // 点 ×
    await page.getByTestId('topology-close').click()
    await expect(win(page)).toHaveCount(0)
    await page.waitForTimeout(200)
    await expect(panel).toBeVisible()
    expect(await fbNote(page)).toBe(DRAFT)
    // 双击节点:拉诊断(展开这个 node);同点面板外,有没存的字,面板留着
    await setTopology(page, true)
    await win(page).locator(`[data-node-id="${n0}"]`).dblclick()
    await expect.poll(() => page.evaluate(n => (window as any).__e2e.view.expandedNodeIds.has(n), n0)).toBe(true)
    await page.waitForTimeout(200)
    expect(await fbNote(page)).toBe(DRAFT)
    await expect(win(page).locator(`[data-node-id="${n0}"]`)).not.toHaveClass(/\boff\b/)
  })
})
