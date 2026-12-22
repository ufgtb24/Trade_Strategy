import { test, expect, type Page, type TestInfo } from '@playwright/test'
import { copyFileSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { REPO, routeTo, startBackend, stopBackend, type Backend } from './annotateHelpers'
import { openDisplay } from './displayPopover'
import { openNotice } from './noticeArea'
import { apiBase } from './ports'
import { PAGE_ONE_ROW_MIN } from '../src/components/headerFit'

/**
 * 页头的通知区:
 * 1. 来了 same_name、conflict、save rejected、撤销那一行,K 线区上沿与高度、页头高度都不变(量 DOM;1920、用户的 1640、
 *    页头还排得成一行的最窄宽度(headerFit.ts 的 PAGE_ONE_ROW_MIN)三种宽度下各比一次);页头够宽(1920)时各自一块,
 *    撤销那一行在通知区最右、tip 左边;页头窄了(一行的最窄宽度):小块合成 notices N,撤销那一行截短,undo、ok 还在,
 *    页头高度仍不随通知变;
 * 2. save rejected 自己展开、不抢焦点:作答面板的 note 里打字不断;点外面收回成小块,这一下照常落到下面(点到 tip zh);
 *    用户自己点开的,点外面那一下照别的下拉吞掉;点 ok 小块就没了,作答面板一直开着;合并着时来了被拒,合成的那块自己展开;
 * 3. 开着作答面板时点通知小块、开下拉、点下拉里的 ok,面板不关;下拉开着时一下 Esc 只关下拉;开下拉会关掉开着的显示设置;
 * 4. 鼠标键按着(平移图窗、用 box 拖框)时来了被拒不弹,松手才展开;拖框松手存下了新框,被拒照样留着,点 ok 才没;
 * 5. app 下也看得到标注的通知;扫描块只显示扫描的通知,切回标注块没点掉的还在。
 * 通知用 __e2e.ann() 直接放进标注 store(被拒、冲突、同名、最近一次删除),量的是排版与开关,不是各自的产生条件。
 * 截图挂在测试结果里(notices-*.png);PATH2_E2E_SHOTS 给了目录时另复制一份。
 *
 * 后端是 e2e/annotationBackend.py 起的测试后端(标注在临时目录,用 tests/path2_web/fixtures/annotation_grouping_v1
 * 的例子批次,mapping 手写:pattern W底 → bo_only,基准 node bo)。
 */

const GROUPING = join(REPO, 'tests/path2_web/fixtures/annotation_grouping_v1/batches')
const MAPPING = 'pattern: W底\nreference: bo\nfeatures:\n  w-pc-3: bo\n  w-pc-1: pk\n'
const SYMBOL = 'AAPL'

async function putFixture(b: Backend) {
  const local = (await (await fetch(`${b.base}/annotations`)).json()).fingerprint.local
  for (const f of readdirSync(GROUPING)) {
    const doc = JSON.parse(readFileSync(join(GROUPING, f), 'utf8'))
    writeFileSync(join(b.root, 'annotations', f), JSON.stringify({ ...doc, data_fingerprint: local }))
  }
}

async function shot(page: Page, testInfo: TestInfo, name: string, testid: string | null = null) {
  const path = testInfo.outputPath(name)
  if (testid) await page.getByTestId(testid).screenshot({ path, scale: 'device' })
  else await page.screenshot({ path, scale: 'device' })
  await testInfo.attach(name, { path, contentType: 'image/png' })
  const dir = process.env.PATH2_E2E_SHOTS
  if (dir) { mkdirSync(dir, { recursive: true }); copyFileSync(path, join(dir, name)) }
}

const viewOf = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.view[key], k)
const fbNote = (page: Page) => page.evaluate(() => {
  const p = (window as any).__e2e.fb().panel
  return p ? (p.lines as any[]).map(l => l.text).join('\n') : null
})
const noteFocused = (page: Page) => page.evaluate(() =>
  document.activeElement === document.querySelector('[data-testid="feedback-note"]'))

/** 页头高度、K 线区上沿(页面坐标)与高度 */
const layout = (page: Page) => page.evaluate(() => {
  const g = (window as any).__e2e.chartMain().getOption().grid[0]
  const r = document.querySelector('.main-chart')!.getBoundingClientRect()
  const top = document.querySelector('[data-testid="top-bar"]')!.getBoundingClientRect()
  return { header: top.height, klineTop: r.top + g.top, klineHeight: g.height as number }
})
/** 主图 K 线区里某个高度(0 = 顶,1 = 底)的页面坐标 y,与横向正中的 x */
const klinePoint = (page: Page, frac: number) => page.evaluate(f => {
  const g = (window as any).__e2e.chartMain().getOption().grid[0]
  const r = document.querySelector('.main-chart')!.getBoundingClientRect()
  return { x: r.left + r.width / 2, y: r.top + g.top + g.height * f }
}, frac)

/** 放进几种通知(直接写标注 store) */
const putSameName = (page: Page) => page.evaluate(() => {
  ;(window as any).__e2e.ann().sameName = [{ fid: 'w-pc-1', name: '放量', places: 2 }]
})
const putConflict = (page: Page) => page.evaluate(() => {
  const ann = (window as any).__e2e.ann()
  ann.server = { ...ann.server, conflicts: [{ kind: 'pattern', id: 'W底', base: null,
    later: { ref: 'e2e-later', machine: 'upc', ts: '20261216T010203.000Z' },
    earlier: { ref: 'e2e-earlier', machine: 'pc', ts: '20261215T010203.000Z' } }] }
})
const putDeletion = (page: Page) => page.evaluate(() => {
  ;(window as any).__e2e.ann().lastDeletion = { intent: () => [], removed: [{ kind: 'box', id: 'b-e2e-1',
    value: { id: 'b-e2e-1', symbol: 'AAPL', start: '2024-03-01', end: '2024-03-15', feature: null } }] }
})
const putRejected = (page: Page) => page.evaluate(() => {
  ;(window as any).__e2e.ann().saveError = [{ code: 'box_crosses_sample_date', message: 'e2e: the box crosses a sample date' }]
})

async function waitChart(page: Page) {
  await expect(page.locator(`.symbol-title-bar [data-symbol="${SYMBOL}"]`)).toBeVisible()
  await expect.poll(() => page.evaluate(() =>
    ((window as any).__e2e.chartMain().getOption()?.xAxis?.[0]?.data ?? []).length)).toBeGreaterThan(100)
}

/** 打开 AAPL(annotate),选 pattern W底 */
async function openAnnotate(page: Page, b: Backend) {
  await routeTo(page, b)
  await page.goto('/#sample=s-pc-11')
  await waitChart(page)
  await page.getByTestId('top-pattern-button').click()
  await page.locator('[data-testid="top-pattern-option"][data-name="W底"]').click()
  await expect.poll(() => page.evaluate(() => (window as any).__e2e.ann().currentPattern)).toBe('W底')
  await page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur())
}

/** 切到 compare 或 app(当前 pattern 的 app bo_only 现算完),图窗缩到最后 200 根 */
async function enterLinked(page: Page, m: 'compare' | 'app') {
  await page.getByTestId(`mode-${m}`).click()
  await expect.poll(() => viewOf(page, 'mode')).toBe(m)
  await expect.poll(() => page.evaluate(() => (window as any).__e2e.view.linkedRun?.symbol ?? null),
                    { timeout: 60_000 }).toBe(SYMBOL)
  await page.evaluate(() => {
    const main = (window as any).__e2e.chartMain()
    const n = main.getOption().xAxis[0].data.length
    main.dispatchAction({ type: 'dataZoom', start: ((n - 200) / n) * 100, end: 100 })
  })
  await page.waitForTimeout(300)
}

/** compare 下对图窗里最晚的一个 app 买点日前后几根打开新反馈的作答面板,在 note 里写下 text(光标在末尾) */
async function openPanelWithDraft(page: Page, text: string) {
  const ds: string[] = await page.evaluate(() => (window as any).__e2e.chartMain().getOption().xAxis[0].data)
  const buy = await page.evaluate(() => {
    const e2e = (window as any).__e2e
    const a = e2e.view.effectiveAnalysis, endNode: string = e2e.view.endNode
    const byId = new Map<string, any>(a.events.map((e: any) => [e.instance_id, e]))
    const [nid] = endNode.split('.')
    let last = -1
    for (const h of a.hits) { const p = byId.get(h.node_index?.[nid]); if (p) last = Math.max(last, p.end_idx) }
    return last
  })
  expect(buy, '要有 app 的买点').toBeGreaterThan(0)
  const ok = await page.evaluate(([a, z]) => (window as any).__e2e.fb().open({ symbol: 'AAPL', start: a, end: z, target: 'range' }),
                                 [ds[Math.max(0, buy - 3)], ds[Math.min(ds.length - 1, buy + 3)]])
  expect(ok).toBe(true)
  await expect(page.getByTestId('feedback-panel')).toBeVisible()
  await page.waitForTimeout(100)            // 「点面板外就关」的监听隔一轮才挂上
  await page.getByTestId('feedback-note').click()
  await page.keyboard.type(text)
  await expect.poll(() => fbNote(page)).toBe(text)
}

test.use({ viewport: { width: 1640, height: 850 } })

test.describe('页头的通知区', () => {
  test.setTimeout(300_000)
  let backend: Backend | null = null
  test.beforeAll(async () => {
    test.setTimeout(300_000)
    backend = await startBackend(undefined, { bo_only: MAPPING })
    await putFixture(backend)
  })
  test.afterAll(() => stopBackend(backend))

  test('来了 same_name、conflict、save rejected、撤销那一行:K 线区上沿与高度、页头高度不变;窄了先合小块、再截撤销那一行', async ({ page }, testInfo) => {
    await openAnnotate(page, backend!)
    // 导航带上 tool_needs_you:一行的最窄宽度是按导航最长时定的,导航短了通知区放得下、不截
    await page.route(u => u.href === `${apiBase}/progress`, r => r.fulfill({ json: { patterns: {}, fixes: { fixing: 0, waiting: 12 } } }))
    await page.evaluate(() => window.dispatchEvent(new Event('focus')))
    await expect(page.getByTestId('flow-waiting')).toBeVisible()
    const before = await layout(page)
    await page.setViewportSize({ width: PAGE_ONE_ROW_MIN, height: 850 })
    await page.waitForTimeout(300)
    const narrowBefore = await layout(page)
    await page.setViewportSize({ width: 1640, height: 850 })
    await page.waitForTimeout(300)
    expect(await layout(page)).toEqual(before)
    // 页头够宽时四种通知各自一块(1640 下页头左边有流程导航,四种一起来时已先合小块)
    await page.setViewportSize({ width: 1920, height: 850 })
    await page.waitForTimeout(300)
    const wideBefore = await layout(page)

    await putSameName(page)
    await putConflict(page)
    await putDeletion(page)
    await putRejected(page)
    for (const id of ['notice-save-chip', 'notice-conflict-chip', 'notice-same-name-chip', 'notice-undo']) {
      await expect(page.getByTestId(id)).toBeVisible()
    }
    await expect(page.getByTestId('notice-save-chip')).toHaveText('save rejected 1 ▾')
    await expect(page.getByTestId('notice-save-list')).toBeVisible()          // 被拒自己展开
    await page.waitForTimeout(300)
    expect(await layout(page)).toEqual(wideBefore)
    // 撤销那一行在通知区最右、tip 左边
    const undo = (await page.getByTestId('notice-undo').boundingBox())!
    const tip = (await page.getByTestId('tip-group').boundingBox())!
    expect(undo.x + undo.width).toBeLessThanOrEqual(tip.x)
    for (const id of ['notice-save-chip', 'notice-conflict-chip', 'notice-same-name-chip']) {
      expect((await page.getByTestId(id).boundingBox())!.x).toBeLessThan(undo.x)
    }
    await shot(page, testInfo, 'notices-header-1920.png')

    // 用户的宽度:页头高度、K 线区上沿与高度和没有通知时一样
    await page.keyboard.press('Escape')                                       // 收起被拒的下拉
    await expect(page.getByTestId('notice-save-list')).toHaveCount(0)
    await page.setViewportSize({ width: 1640, height: 850 })
    await page.waitForTimeout(300)
    expect(await layout(page)).toEqual(before)
    await shot(page, testInfo, 'notices-header-1640.png')

    // 窄了:小块合成 notices 3,撤销那一行截短,undo、ok 还在;页头高度与没有通知时一样
    await page.setViewportSize({ width: PAGE_ONE_ROW_MIN, height: 850 })
    await expect(page.getByTestId('notice-merged-chip')).toBeVisible()
    await expect(page.getByTestId('notice-merged-chip')).toHaveText('notices 3 ▾')
    await expect(page.getByTestId('notice-conflict-chip')).toBeHidden()
    await expect(page.getByTestId('notice-undo-btn')).toBeVisible()
    await expect(page.getByTestId('notice-undo-ok')).toBeVisible()
    await page.waitForTimeout(300)
    expect(await layout(page)).toEqual(narrowBefore)
    const zone = (await page.getByTestId('notice-area').boundingBox())!
    const undoNarrow = (await page.getByTestId('notice-undo').boundingBox())!
    expect(undoNarrow.x).toBeGreaterThanOrEqual(zone.x - 1)                  // 放得下,没溢出到中段上
    expect(await page.getByTestId('notice-undo').getAttribute('title')).toContain('deleted box AAPL 2024-03-01 – 2024-03-15')
    // 合成的那块:下拉里全列,被拒在里面
    await page.getByTestId('notice-merged-chip').click()
    const merged = page.getByTestId('notice-merged-list')
    await expect(merged.getByTestId('notice-save-list')).toBeVisible()
    await expect(merged.getByTestId('notice-conflict-list')).toContainText('W底')
    await expect(merged.getByTestId('notice-same-name-list')).toContainText('放量')
    await shot(page, testInfo, 'notices-header-narrow.png')
    // 合并着时又来了一份被拒:合成的那块自己展开
    await page.keyboard.press('Escape')
    await expect(merged).toHaveCount(0)
    await putRejected(page)
    await expect(page.getByTestId('notice-merged-list')).toBeVisible()
  })

  test('save rejected 自己展开不抢焦点(note 里打字不断);点外面收回,这一下落到下面;点 ok 小块没了;作答面板一直开着', async ({ page }, testInfo) => {
    await openAnnotate(page, backend!)
    await enterLinked(page, 'compare')
    await openPanelWithDraft(page, 'ab')
    await putRejected(page)
    await expect(page.getByTestId('notice-save-list')).toBeVisible()
    await expect(page.getByTestId('notice-save-reason')).toContainText('box_crosses_sample_date')
    expect(await noteFocused(page)).toBe(true)
    await page.keyboard.type('cd')
    await expect.poll(() => fbNote(page)).toBe('abcd')
    await shot(page, testInfo, 'notices-save-rejected.png')

    // 点外面:下拉收回成小块,这一下落到 tip zh 上
    await page.getByTestId('tip-zh').click()
    await expect(page.getByTestId('notice-save-list')).toHaveCount(0)
    await expect(page.getByTestId('notice-save-chip')).toBeVisible()
    await expect(page.getByTestId('tip-zh')).toHaveAttribute('aria-pressed', 'true')
    await expect(page.getByTestId('feedback-panel')).toBeVisible()
    await page.getByTestId('tip-en').click()

    // 用户自己点开的:点外面照别的下拉,这一下被吞掉(tip 不变)
    await page.getByTestId('notice-save-chip').click()
    await expect(page.getByTestId('notice-save-list')).toBeVisible()
    await page.getByTestId('tip-zh').click()
    await expect(page.getByTestId('notice-save-list')).toHaveCount(0)
    await expect(page.getByTestId('tip-en')).toHaveAttribute('aria-pressed', 'true')

    // 再开,点 ok:小块没了,面板还开着、草稿原样
    await page.getByTestId('notice-save-chip').click()
    await expect(page.getByTestId('notice-save-list')).toBeVisible()
    await page.getByTestId('notice-save-ok').click()
    await expect(page.getByTestId('notice-save')).toHaveCount(0)
    await expect(page.getByTestId('feedback-panel')).toBeVisible()
    expect(await fbNote(page)).toBe('abcd')
  })

  test('开着作答面板时点小块、开下拉、点下拉里的 ok,面板不关;Esc 只关下拉;开下拉关掉显示设置', async ({ page }) => {
    await openAnnotate(page, backend!)
    await enterLinked(page, 'compare')
    await openPanelWithDraft(page, '半句')
    await putSameName(page)
    await putConflict(page)

    const list = await openNotice(page, 'notice-same-name')
    await expect(list).toContainText('放量')
    await expect(page.getByTestId('feedback-panel')).toBeVisible()
    await page.keyboard.press('Escape')                                       // 只关下拉
    await expect(list).toHaveCount(0)
    await expect(page.getByTestId('feedback-panel')).toBeVisible()
    expect(await fbNote(page)).toBe('半句')
    await openNotice(page, 'notice-same-name')
    await page.getByTestId('notice-same-name-ok').click()
    await expect(page.getByTestId('notice-same-name')).toHaveCount(0)
    await expect(page.getByTestId('feedback-panel')).toBeVisible()

    // 显示设置开着时点通知小块:显示设置关上,下拉打开,面板还开着
    await openDisplay(page)
    await page.getByTestId('notice-conflict-chip').click()
    await expect(page.getByTestId('display-popover')).toHaveCount(0)
    await expect(page.getByTestId('notice-conflict-list')).toBeVisible()
    await expect(page.getByTestId('feedback-panel')).toBeVisible()
    await page.keyboard.press('Escape')
    await expect(page.getByTestId('notice-conflict-list')).toHaveCount(0)
    await expect(page.getByTestId('feedback-panel')).toBeVisible()
    expect(await fbNote(page)).toBe('半句')
  })

  test('鼠标键按着时来了被拒不弹,松手才展开', async ({ page }) => {
    await openAnnotate(page, backend!)
    // 平移图窗中来了被拒:按着时只有小块,松手才展开
    const p = await klinePoint(page, 0.5)
    await page.mouse.move(p.x, p.y)
    await page.mouse.down()
    await page.mouse.move(p.x - 150, p.y, { steps: 6 })
    await putRejected(page)
    await expect(page.getByTestId('notice-save-chip')).toBeVisible()
    await page.waitForTimeout(300)
    await expect(page.getByTestId('notice-save-list')).toHaveCount(0)
    await page.mouse.up()
    await expect(page.getByTestId('notice-save-list')).toBeVisible()
    await page.getByTestId('notice-save-ok').click()
    await expect(page.getByTestId('notice-save')).toHaveCount(0)

    // 用 box 拖框中来了被拒:按着时同样不弹;松手存下新框(这次保存不清掉被拒),下拉展开,点 ok 才没
    await page.getByTestId('tool-box').click()
    const q = await klinePoint(page, 0.3)
    await page.mouse.move(q.x, q.y)
    await page.mouse.down()
    await page.mouse.move(q.x + 80, q.y, { steps: 6 })
    await putRejected(page)
    await expect(page.getByTestId('notice-save-chip')).toBeVisible()
    await page.waitForTimeout(300)
    await expect(page.getByTestId('notice-save-list')).toHaveCount(0)
    const boxesBefore = await page.evaluate(() => (window as any).__e2e.ann().state.charts
      .find((c: any) => c.symbol === 'AAPL').boxes.length)
    await page.mouse.up()
    await expect(page.getByTestId('notice-save-list')).toBeVisible()
    await expect.poll(() => page.evaluate(() => (window as any).__e2e.ann().state.charts
      .find((c: any) => c.symbol === 'AAPL').boxes.length)).toBe(boxesBefore + 1)
    await expect.poll(() => page.evaluate(() => (window as any).__e2e.ann().saving)).toBe(false)
    await expect(page.getByTestId('notice-save-list')).toBeVisible()
    await page.getByTestId('notice-save-ok').click()
    await expect(page.getByTestId('notice-save')).toHaveCount(0)
  })

  test('app 下也看得到标注的通知;扫描块只显示扫描的通知,切回标注块没点掉的还在', async ({ page }, testInfo) => {
    await openAnnotate(page, backend!)
    await putSameName(page)
    await putDeletion(page)
    await enterLinked(page, 'app')
    await expect(page.getByTestId('notice-same-name-chip')).toBeVisible()
    await expect(page.getByTestId('notice-undo')).toBeVisible()
    await shot(page, testInfo, 'notices-app.png', 'top-bar')

    await page.getByTestId('mode-scan').click()
    await expect(page.getByTestId('mode-scan')).toHaveClass(/\bon\b/)
    await expect(page.getByTestId('notice-same-name')).toHaveCount(0)
    await expect(page.getByTestId('notice-undo')).toHaveCount(0)

    await page.getByTestId('block-annotation').click()
    await expect.poll(() => viewOf(page, 'mode')).toBe('app')
    await expect(page.getByTestId('notice-same-name-chip')).toBeVisible()
    await expect(page.getByTestId('notice-undo')).toBeVisible()
  })
})
