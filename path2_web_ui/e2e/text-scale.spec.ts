import { test, expect, type Page } from '@playwright/test'
import { execFileSync } from 'node:child_process'
import { readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { REPO, openSymbol, routeTo, startBackend, stopBackend, type Backend } from './annotateHelpers'
import { gotoScanTier } from './scanTier'
import { openSmallScan, runSmallScan, smallScanName } from './smallScan'

/**
 * 左右栏里的字单独放大(src/components/textScale.ts;真浏览器里的几何,算法的细项在 tests/textScale.spec.ts):
 * 鼠标停在栏里按着 Ctrl 滚滚轮,栏里的字变大,栏宽、K 线图的宽高、页头和图头的高都不变。
 * 1. 左栏:没拖过、拖窄过都不改栏宽;换页后栏宽和没放大时一样;random 按钮、四个页签、答题的题面与选项折行、不被遮;
 *    被遮的列拖栏边能露出来;PageDown 翻到的行整行可见;滚回 1 和原来一模一样;刷新后比例还在。
 * 2. 右栏:标注侧栏、诊断侧栏共用一份比例;最窄时放大,四个页签折行、都看得见,feedback 页停住的那一行在页签下面;特征组旁的
 *    定义面板贴着侧栏、整块在窗口里。图上的 Ctrl+滚轮照旧只缩放 K 线,不改两栏的字。
 * 3. 扫描列表:两行表头不错开;往下翻到的行整行可见;扫描的弹窗不跟着放大,整块在窗口里。
 * 用自己起的后端(标注在临时目录,夹具 annotation_grouping_v1,另放 60 只股票各一个框让 charts 页能滚动)。
 */

const GROUPING = join(REPO, 'tests/path2_web/fixtures/annotation_grouping_v1/batches')
const MAPPING = 'pattern: W底\nreference: bo\nfeatures:\n  w-pc-3: bo\n  w-pc-1: pk\n'
const STORE_KEY = 'path2_web_ui.panels.v1'

async function putFixture(b: Backend) {
  const local = (await (await fetch(`${b.base}/annotations`)).json()).fingerprint.local
  for (const f of readdirSync(GROUPING)) {
    const doc = JSON.parse(readFileSync(join(GROUPING, f), 'utf8'))
    writeFileSync(join(b.root, 'annotations', f), JSON.stringify({ ...doc, data_fingerprint: local }))
  }
  const symbols = readdirSync(join(REPO, 'datasets/pkls_until_20251231')).filter(f => f.endsWith('.pkl'))
    .map(f => f.slice(0, -4)).filter(s => /^[A-Z]{2,5}$/.test(s) && !['AAPL', 'MSFT', 'NVDA'].includes(s)).slice(0, 60)
  const ts = '20261104T120000.000Z'
  const ops: unknown[] = symbols.map((symbol, i) => ({
    ts, machine: 'pc', kind: 'box', id: `b-pc-${100 + i}`, base: null,
    value: { id: `b-pc-${100 + i}`, symbol, feature: null, start: '2024-02-01', end: '2024-03-01' },
  }))
  writeFileSync(join(b.root, 'annotations', `pc-${ts}-1.json`),
                JSON.stringify({ schema: 'path2_web.annotation/1', data_fingerprint: local, ops }))
  // 四条反馈(feedback 页要有东西、能往下滚;「放量」「派发」是例子标注里的特征),一道长选项的选择题
  const fb = ['平台上放量', '又是放量之后派发', '派发', '阶跃太短，前面没有缩量'].map((note, i) => {
    const id = `f-e2e-9${i}`, day = `2024-03-${11 + i}`
    return { kind: 'feedback', id, base: null, value: {
      id, symbol: 'AAPL', pattern: 'W底', app_id: 'bo_only', app_ver: 'v0', source: 'picked', start: day, end: day, target: 'point',
      reference: { node: 'bo', spans: [[day, day]] }, note, lines: [{ body: [note] }] } }
  })
  const r = await fetch(`${b.base}/annotations/batch`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ ops: fb }) })
  expect(r.status, await r.clone().text()).toBe(200)
  execFileSync('uv', ['run', 'python', join(REPO, 'path2_web_ui/e2e/factchecked.py'), 'questions.py', 'place', 'W底', '--type', 'chat',
    '--topic', '你说的「上方有前高」', '--text', '前高按哪一段看，下跌途中的横盘里留下的那个高点离现在的价格很近，还算不算上方有前高？',
    '--option', '按阶跃冲高时看：这几天不再买，等它回到新平台的下沿再说', '--option', '按之前的下跌横盘里看：照旧买',
    '--recommendation', 'a', '--rank', '1', '--rounds-dir', join(b.root, 'rounds')], { cwd: REPO, encoding: 'utf8' })
}

const view = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.view[key], k)
const stored = (page: Page) => page.evaluate(k => JSON.parse(localStorage.getItem(k) ?? '{}'), STORE_KEY)

/** 用户说的「布局」:两栏、页头、图头、主图的大小(取整到像素)。 */
const layout = (page: Page) => page.evaluate(() => {
  const size = (sel: string) => {
    const r = document.querySelector(sel)?.getBoundingClientRect()
    return r ? `${Math.round(r.width)}x${Math.round(r.height)}` : null
  }
  return { left: size('[data-testid="left-clip"]'), right: size('.chart-area > .sidebar'), top: size('.top-bar'),
           header: size('.chart-col > :first-child'), chart: size('.main-chart') }
})
/** 等左栏的清单取完(机器忙时要几秒,栏宽跟着清单变)、隔半秒量两次一样再量。 */
async function settledLayout(page: Page) {
  await page.waitForLoadState('networkidle')
  let was = await layout(page)
  await expect.poll(async () => {
    await page.waitForTimeout(500)
    const now = await layout(page)
    const same = JSON.stringify(now) === JSON.stringify(was)
    was = now
    return same
  }).toBe(true)
  return was
}
/** 鼠标停在元素的上部正中,按着 Ctrl 滚 |n| 格(正数放大);返回滚轮事件有没有被页面拦下(没拦下的归浏览器整页缩放)。 */
async function ctrlWheel(page: Page, sel: string, n: number) {
  const b = (await page.locator(sel).first().boundingBox())!
  await page.mouse.move(b.x + b.width / 2, b.y + Math.min(60, b.height / 2))
  await page.evaluate(() => {
    (window as any).__prevented = []
    window.addEventListener('wheel', e => (window as any).__prevented.push(e.defaultPrevented), { once: false })
  })
  await page.keyboard.down('Control')
  for (let i = 0; i < Math.abs(n); i++) await page.mouse.wheel(0, n > 0 ? -100 : 100)
  await page.waitForTimeout(200)
  await page.keyboard.up('Control')
  return page.evaluate(() => (window as any).__prevented as boolean[])
}
async function dragEdge(page: Page, tid: string, dx: number) {
  const b = (await page.getByTestId(tid).boundingBox())!
  const x = b.x + b.width / 2, y = b.y + b.height / 2
  await page.mouse.move(x, y)
  await page.mouse.down()
  await page.mouse.move(x + dx / 2, y, { steps: 5 })
  await page.mouse.move(x + dx, y, { steps: 5 })
  await page.mouse.up()
}
const width = async (page: Page, sel: string) => (await page.locator(sel).first().boundingBox())!.width
const LEFT = '[data-testid="left-clip"]', SIDE = '[data-testid="annotation-sidebar"]'

test.use({ viewport: { width: 1920, height: 1080 } })

test.describe('左右栏里的字单独放大', () => {
  test.setTimeout(600_000)
  let backend: Backend | null = null
  test.beforeAll(async () => {
    backend = await startBackend(undefined, { bo_only: MAPPING })
    await putFixture(backend)
  })
  test.afterAll(() => stopBackend(backend))

  test('左栏:放大后布局不变,拖栏边露出被遮的列,滚回 1 和原来一样', async ({ page }, info) => {
    await routeTo(page, backend!)
    await page.goto('/')
    await openSymbol(page, 'AAPL')
    await page.getByTestId('finder-tab-charts').click()
    const symH = () => page.getByTestId('finder-page-charts').locator('.chip').first().evaluate(e => e.getBoundingClientRect().height)
    const before = await settledLayout(page), h0 = await symH()

    // 一格一格放大,每一格布局都不动
    for (let i = 0; i < 4; i++) {
      await ctrlWheel(page, LEFT, 1)
      expect(await layout(page)).toEqual(before)
    }
    expect((await stored(page)).leftScale).toBe(1.4)
    expect(await symH()).toBeGreaterThan(h0 * 1.3)
    expect((await stored(page)).rightScale).toBe(1)
    await page.screenshot({ path: info.outputPath('left-140.png') })

    // 不是表格的几行折行、都露在栏里:random 按钮、四个页签
    const shown = async (sel: string) => {
      const clip = (await page.locator(LEFT).boundingBox())!
      for (const el of await page.locator(sel).all()) {
        const b = (await el.boundingBox())!
        expect(b.x + b.width, await el.innerText()).toBeLessThanOrEqual(clip.x + clip.width + 0.5)
      }
    }
    await shown('[data-testid="random-button"]')
    await shown('[data-testid="finder-list"] [role="tab"]')

    // PageDown 翻到的行整行看得见(不被表头盖住、不掉到下面去)
    const rowVisible = () => page.getByTestId('finder-page-charts').evaluate(p => {
      const r = p.querySelector('tr.current')!.getBoundingClientRect(), b = p.getBoundingClientRect()
      const head = p.querySelector('thead')!.getBoundingClientRect().height
      return [r.top >= b.top + head - 1, r.bottom <= b.bottom + 1]
    })
    for (let i = 0; i < 45; i++) await page.keyboard.press('PageDown')
    await expect.poll(rowVisible).toEqual([true, true])
    for (let i = 0; i < 30; i++) await page.keyboard.press('PageUp')
    await expect.poll(rowVisible).toEqual([true, true])

    // 刷新:比例和布局都在
    await page.reload()
    await page.getByTestId('finder-tab-charts').click()
    await expect(page.getByTestId('finder-page-charts').locator('.chip').first()).toBeVisible({ timeout: 60_000 })
    expect(await symH()).toBeGreaterThan(h0 * 1.3)
    expect(Math.abs(await width(page, LEFT) - parseInt(before.left!))).toBeLessThan(8)   // 字宽不严格按比例,差几像素

    // 拖栏边往外:露出放大后的全部内容,到头就停;再往里拖回原宽以内照旧
    const content = await width(page, '[data-testid="left-content"]')
    await dragEdge(page, 'left-edge', 600)
    expect(await width(page, LEFT)).toBeCloseTo(content, 0)
    await ctrlWheel(page, LEFT, 2)
    expect(await width(page, LEFT)).toBeCloseTo(content, 0)                              // 再放大也不再变宽

    // 滚回 1:多滚几格停在 1,布局和最开始一样
    await ctrlWheel(page, LEFT, -15)
    expect((await stored(page))).toMatchObject({ leftScale: 1, leftWide: null, leftWidth: null })
    expect((await layout(page)).left).toBe(before.left)

    // 拖窄过的栏:放大也不改宽
    await dragEdge(page, 'left-edge', -60)
    const narrow = await layout(page)
    await ctrlWheel(page, LEFT, 5)
    expect(await layout(page)).toEqual(narrow)
    // 换到内容窄的页:栏宽和没放大时同一页一样
    await page.getByTestId('finder-tab-random').click()
    const randomAt15 = await width(page, LEFT)
    await ctrlWheel(page, LEFT, -5)
    expect(Math.abs(await width(page, LEFT) - randomAt15)).toBeLessThan(8)

    // 答题页:放大后题面、选项照栏宽折行,看得全、点得到
    await dragEdge(page, 'left-edge', 900)                                              // 全开
    await page.getByTestId('finder-tab-questions').click()
    await page.getByTestId('question-row').first().locator('.head').click()
    await expect(page.getByTestId('question-card')).toBeVisible()
    const q0 = await layout(page)
    await page.screenshot({ path: info.outputPath('questions-100.png') })
    await ctrlWheel(page, LEFT, 5)
    expect(await layout(page)).toEqual(q0)
    await page.screenshot({ path: info.outputPath('questions-150.png') })
    await shown('[data-testid="question-card"] button, [data-testid="question-card"] .say')
    await page.unrouteAll({ behavior: 'ignoreErrors' })
  })

  test('右栏:标注侧栏、诊断侧栏放大后布局不变,页签看得全,定义面板贴着侧栏;图上的 Ctrl+滚轮不改字', async ({ page }, info) => {
    await routeTo(page, backend!)
    await page.goto('/')
    await openSymbol(page, 'AAPL')
    await page.getByTestId('annotation-tab-features').click()
    const before = await settledLayout(page)
    const prevented = await ctrlWheel(page, SIDE, 5)
    expect(prevented.length).toBeGreaterThan(0)
    expect(prevented.every(Boolean)).toBe(true)
    expect(await stored(page)).toMatchObject({ leftScale: 1, rightScale: 1.5 })
    expect(await layout(page)).toEqual(before)
    await page.screenshot({ path: info.outputPath('ann-150.png') })
    // 拖到最窄仍是 300,四个页签都在栏里
    await dragEdge(page, 'ann-edge', 2000)
    expect(await width(page, SIDE)).toBeCloseTo(300, 0)
    await page.screenshot({ path: info.outputPath('ann-150-min.png') })
    const side = (await page.locator(SIDE).boundingBox())!
    for (const t of ['selection', 'features', 'pattern', 'feedback']) {
      const b = (await page.getByTestId(`annotation-tab-${t}`).boundingBox())!
      expect(b.x + b.width, t).toBeLessThanOrEqual(side.x + side.width + 0.5)
    }

    // feedback 页:停在顶上的那一行在(折成两行的)页签下面;组头的 def 打开的定义面板贴着侧栏、整块在窗口里,
    // 开着时再放大、缩小也一样
    await page.getByTestId('top-pattern-button').click()
    await page.locator('[data-testid="top-pattern-option"][data-name="W底"]').click()
    await page.getByTestId('annotation-tab-feedback').click()
    await expect(page.getByTestId('feedback-group').first()).toBeVisible()
    await page.setViewportSize({ width: 1920, height: 620 })                             // 矮窗口:这一页才滚得动
    await page.locator(SIDE).evaluate(el => { el.scrollTop = 150 })
    await page.waitForTimeout(100)
    await page.screenshot({ path: info.outputPath('feedback-150-min.png') })
    const stuck = await page.locator(SIDE).evaluate(el =>
      el.querySelector('.fb-bar')!.getBoundingClientRect().top - el.querySelector('.tabs')!.getBoundingClientRect().bottom)
    expect(Math.abs(stuck)).toBeLessThan(1.5)
    expect(await page.locator(SIDE).evaluate(el => el.scrollTop)).toBeGreaterThan(100)
    expect(await page.locator(SIDE).evaluate(el => el.scrollWidth - el.clientWidth)).toBeLessThanOrEqual(1)   // 没有横向溢出
    await page.setViewportSize({ width: 1920, height: 1080 })
    await page.locator(SIDE).evaluate(el => { el.scrollTop = 0 })
    await page.getByTestId('feedback-group-def').first().click()
    const def = page.locator('[data-def-panel]')
    const defPlaced = async () => {
      const d = (await def.boundingBox())!, s = (await page.locator(SIDE).boundingBox())!
      expect(d.x).toBeGreaterThanOrEqual(0)
      expect(d.y + d.height).toBeLessThanOrEqual(1080)
      expect(Math.abs(d.x + d.width - s.x)).toBeLessThan(20)                            // 右边就是侧栏(隔着栏边、侧栏的边距)
    }
    await defPlaced()
    await page.screenshot({ path: info.outputPath('def-150.png') })
    await ctrlWheel(page, '[data-def-panel]', -3)
    expect((await stored(page)).rightScale).toBe(1.2)
    await defPlaced()
    await ctrlWheel(page, '[data-def-panel]', 3)
    await defPlaced()
    await page.getByTestId('feedback-group-def').first().click()

    // 图上的 Ctrl+滚轮:只缩放 K 线,不改字
    const zoomStart = () => page.evaluate(() => (window as any).__e2e.chartMain().getOption().dataZoom[0].start)
    const s0 = await zoomStart()
    await ctrlWheel(page, '.main-chart', 2)
    expect(await zoomStart()).not.toBe(s0)
    expect(await stored(page)).toMatchObject({ leftScale: 1, rightScale: 1.5 })

    // 诊断侧栏(app 看法):比例共用,打开就是放大的;放大缩小不改布局
    await page.getByTestId('mode-app').click()
    await expect.poll(() => view(page, 'mode')).toBe('app')
    await page.getByTestId('detail-edge-toggle').click()
    await expect(page.locator('.chart-area > .sidebar .node-label').first()).toBeVisible({ timeout: 60_000 })
    expect(await width(page, '.chart-area > .sidebar')).toBeCloseTo(280, 0)
    const d0 = await layout(page)
    await page.screenshot({ path: info.outputPath('detail-150.png') })
    await ctrlWheel(page, '.chart-area > .sidebar', -20)
    expect((await stored(page)).rightScale).toBe(1)
    expect(await layout(page)).toEqual(d0)
    await page.unrouteAll({ behavior: 'ignoreErrors' })
  })

  test('扫描列表:两行表头不错开,翻到的行整行可见;弹窗不跟着放大', async ({ page }, info) => {
    const name = smallScanName('text_scale')
    await runSmallScan(backend!, name)
    await routeTo(page, backend!)
    await gotoScanTier(page)
    await openSmallScan(page, name)
    const rows = page.getByTestId('scan-side').locator('td.sym[data-symbol]')
    await expect(rows.first()).toBeVisible({ timeout: 30_000 })
    await rows.first().click()
    const before = await settledLayout(page)
    await ctrlWheel(page, LEFT, 5)
    expect(await layout(page)).toEqual(before)
    const gap = await page.getByTestId('scan-side').evaluate(el =>
      el.querySelector('.hdr-field th')!.getBoundingClientRect().top - el.querySelector('.hdr-pattern th.col-pattern')!.getBoundingClientRect().bottom)
    expect(Math.abs(gap)).toBeLessThan(2.5)
    await page.screenshot({ path: info.outputPath('scan-150.png') })
    // 列表比一屏长时翻到中间:当前行整行可见
    for (let i = 0; i < 40; i++) await page.keyboard.press('PageDown')
    const seen = await page.getByTestId('scan-side').evaluate(el => {
      const w = el.querySelector('.table-wrap')!.getBoundingClientRect(), r = el.querySelector('tr.active')!.getBoundingClientRect()
      const head = el.querySelector('thead')!.getBoundingClientRect().height
      return [r.top >= w.top + head - 2, r.bottom <= w.bottom + 2]
    })
    expect(seen).toEqual([true, true])
    await page.screenshot({ path: info.outputPath('scan-150-down.png') })
    // 弹窗:字号照旧,整块在窗口里
    await page.getByRole('button', { name: /扫描 ⚙/ }).click()
    await page.waitForTimeout(500)
    await page.screenshot({ path: info.outputPath('scan-dialog.png') })
    const dlg = await page.locator('.dialogs').evaluate(el => {
      const box = [...el.querySelectorAll('*')].map(x => x.getBoundingClientRect()).filter(r => r.width > 0)
      return { zoom: (el as any).currentCSSZoom, count: box.length }
    })
    expect(dlg.zoom).toBeCloseTo(1, 5)
    expect(dlg.count).toBeGreaterThan(0)
    await page.unrouteAll({ behavior: 'ignoreErrors' })
  })
})
