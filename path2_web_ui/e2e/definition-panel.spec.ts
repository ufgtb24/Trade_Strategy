import { test, expect, type Locator, type Page, type TestInfo } from '@playwright/test'
import { copyFileSync, mkdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { annState, routeTo, startBackend, stopBackend, type Backend } from './annotateHelpers'

/**
 * 定义面板与「[」特征列表每条一行(规格 `.scratch/def-nearby-gray-disabled/spec.md` 第一、二节,D1～D8)。临时后端加
 * 临时标注目录,用现成的 app new_step 加一份手写的 mapping(同 e2e/feedback-hints.spec.ts),股票 CRNC,在 compare 里
 * 对一个买点日打开作答面板,写的都是不存的草稿;样本那一条在 annotate 下给一个预置的样本写原话(同样不存)。
 *
 * 预置(经后端保存接口写,和页面同一个校验):三个特征——「派发」(定义多行、长过面板,里面写到另两个特征的名字)、
 * 「缩量企稳」(定义只有一句)、「缩量横盘」(没定义);AAPL 上 W底 的三条反馈,行首挂 step,亲手标了「缩量横盘」两处、
 * 「缩量企稳」一处(「派发」谁都没用);CRNC 上 W底 的一条正样本,原话「看图」。
 *
 * 覆盖:
 * 1. 次序与外观的对照记录:打 `[` 列出的次序、接着打「缩量」筛出的次序写进 order-trigger.json;边打字边出的提示
 *    (敲「缩量」)截图 typed-hints.png;挂上 node、话还空着时的提示截图 node-hints.png。只读列表原有的属性(data-text、
 *    data-mode),不碰定义面板,所以哪一版代码上都能跑,拿两版跑出的产物逐字节比;
 * 2. 列表每条一行(名字下有定义的实线、没定义的不画线);↑↓ 移到哪条,右侧的定义面板就显示哪条(没定义写 no def;
 *    长的在面板里滚到最后一行,拖滚动条也能滚,焦点不离开原话);鼠标移到另一条换成那一条、从那一行移进面板不关;按住页头拖开,留在放下的地方、整块
 *    在窗口里,再 ↑↓ 只换内容;接着打字照名字筛、焦点一直在原话里,筛到零条面板不留;Enter 挑的和之前一样,面板随列表
 *    关;原话里没定义的特征照旧画虚线。截图 panel-no-def.png、panel-def.png、panel-long-scrolled.png、panel-dragged.png;
 * 3. 把作答面板拖到窗口右边缘再打 `[`:定义面板出现在列表左侧、整块在窗口里,压在图上面。截图 panel-left.png;
 *    鼠标移到不是 ↑↓ 移到的那一行:面板换成它、那一行描虚线;点它,挑的就是它,面板随列表关;
 * 4. 右栏样本原话里打 `[`:定义面板翻到列表左侧盖在图上,压得过图。
 *
 * 环境变量 PATH2_E2E_SHOTS 给了目录时,截图与 order-trigger.json 另复制一份到那里(给人过目、做证据)。
 */

const SYMBOL = 'CRNC'
const OTHER = 'AAPL'
const PATTERN = 'W底'
const APP = 'new_step'
const LONG = 'w-e2e-81', SHORT = 'w-e2e-82', NODEF = 'w-e2e-83'
const SAMPLE = 's-e2e-85'
/** 「派发」的定义:头一句释义,下面一长串条目(长过面板),写到「缩量企稳」「缩量横盘」(自动匹配,一个有定义一个没有) */
const LONG_DEF = ['机构在高位卖出离场', '都要有：', ...Array.from({ length: 24 }, (_, k) => `${k + 1}. 第 ${k + 1} 条：高位放量滞涨，之后没有缩量企稳`),
                  '反证：', '25. 回落后缩量横盘、再放量突破的不算', '最后一行'].join('\n')
const SHORT_DEF = '跌势停下来、量缩着横走几天'
const MAPPING = [
  `pattern: ${PATTERN}`,
  'reference: step',
  'features:',
  `  ${NODEF}: step`,
  'notes:',
  '  step: 阶跃',
  '',
].join('\n')

interface Plan { dates: string[]; days: number[] }
let backend: Backend | null = null
let plan: Plan

const textOf = (body: any[]) => body.map(e => (typeof e === 'string' ? e : e.atom)).join('')
const view = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.view[key], k)
const annOf = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.ann()[key], k)
const fbOf = (page: Page, k: string) => page.evaluate(key => JSON.parse(JSON.stringify((window as any).__e2e.fb()[key] ?? null)), k)
const panel = (page: Page) => page.getByTestId('feedback-panel')
const note = (page: Page, k = 0) => panel(page).getByTestId('feedback-note').nth(k)
const hints = (page: Page) => panel(page).getByTestId('feedback-hint')
const list = (page: Page) => panel(page).getByTestId('feedback-hints')
const defPanel = (page: Page) => page.getByTestId('feedback-def')
const texts = (loc: Locator) => loc.evaluateAll(els => els.map(e => e.getAttribute('data-text')))
/** 焦点在不在作答面板第 0 行原话的文本区里 */
const focusInNote = (page: Page) => page.evaluate(() =>
  document.activeElement === document.querySelectorAll('[data-testid="feedback-note"]')[0])
/** 一个元素的视口矩形(四边) */
const rectOf = (loc: Locator) => loc.evaluate(e => {
  const r = e.getBoundingClientRect()
  return { left: r.left, right: r.right, top: r.top, bottom: r.bottom }
})
const viewportOf = (page: Page) => page.evaluate(() => ({ w: window.innerWidth, h: window.innerHeight }))
/** 一个矩形整块在窗口里 */
async function inWindow(page: Page, loc: Locator) {
  const r = await rectOf(loc), v = await viewportOf(page)
  expect(r.left).toBeGreaterThanOrEqual(0)
  expect(r.top).toBeGreaterThanOrEqual(0)
  expect(r.right).toBeLessThanOrEqual(v.w + 0.5)
  expect(r.bottom).toBeLessThanOrEqual(v.h + 0.5)
}
/** 面板正中那一点上最上面的元素在不在面板里(压没压住别的) */
const onTop = (loc: Locator) => loc.evaluate(e => {
  const r = e.getBoundingClientRect()
  const hit = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2)
  return !!hit && e.contains(hit)
})

async function waitChart(page: Page) {
  await expect(page.locator(`.symbol-title-bar [data-symbol="${SYMBOL}"]`)).toBeVisible()
  await expect.poll(() => page.evaluate(() =>
    ((window as any).__e2e.chartMain().getOption()?.xAxis?.[0]?.data ?? []).length), { timeout: 120_000 }).toBeGreaterThan(100)
  await expect.poll(() => annOf(page, 'status')).toBe('ready')
}

/** 当前 pattern 是 W底、在 compare 里、这只股票的 app 跑完了。 */
async function readyCompare(page: Page) {
  await waitChart(page)
  if ((await annOf(page, 'currentPattern')) !== PATTERN) {
    await page.evaluate(p => (window as any).__e2e.ann().setCurrentPattern(p), PATTERN)
    await expect.poll(() => annOf(page, 'currentPattern')).toBe(PATTERN)
  }
  if ((await view(page, 'mode')) !== 'compare') {
    await page.getByTestId('mode-compare').click()
    await expect.poll(() => view(page, 'mode')).toBe('compare')
  }
  await expect.poll(() => page.evaluate(() => (window as any).__e2e.view.linkedRun?.symbol ?? null), { timeout: 60_000 })
    .toBe(SYMBOL)
  await expect.poll(() => fbOf(page, 'loading'), { timeout: 120_000 }).toBe(false)
}

/** 打开 CRNC 的 compare,对第一个买点日打开作答面板,光标放进第 0 行原话。 */
async function openPanel(page: Page) {
  await routeTo(page, backend!)
  await page.goto('about:blank')
  await page.goto(`/#symbol=${SYMBOL}&date=${plan.dates[plan.days[0]]}`)
  await readyCompare(page)
  await page.evaluate(d => {
    const v = (window as any).__e2e.view
    const fam = (window as any).__e2e.chartSub().getOption().series.find((s: any) => s.name === 'bracket-lines')
      ?.data.find((x: any) => (x.buy_days ?? []).includes(d))
    v.clickBuyDay(`hits@${fam.family_start}`, d)
  }, plan.days[0])
  await page.keyboard.press('Enter')
  await expect(panel(page)).toBeVisible()
  await note(page).click()
}

/** 截图:element 给了截它;否则截 union 里各块(不给为作答面板)连同弹着的提示列表、定义面板合起来的那一片(它们浮在面板外)。 */
async function shot(page: Page, testInfo: TestInfo, name: string, element?: Locator,
                    union: Locator[] = [panel(page), list(page), defPanel(page)]) {
  const path = testInfo.outputPath(name)
  if (element) await element.screenshot({ path, scale: 'device' })
  else {
    const boxes = []
    for (const extra of union) if (await extra.count()) boxes.push((await extra.boundingBox())!)
    const x = Math.min(...boxes.map(b => b.x)), y = Math.min(...boxes.map(b => b.y))
    const r = Math.max(...boxes.map(b => b.x + b.width)), b = Math.max(...boxes.map(b => b.y + b.height))
    await page.screenshot({ path, scale: 'device', clip: { x, y, width: r - x, height: b - y } })
  }
  keep(path, name)
}
/** 产物另复制一份到 PATH2_E2E_SHOTS */
function keep(path: string, name: string) {
  const dir = process.env.PATH2_E2E_SHOTS
  if (dir) {
    mkdirSync(dir, { recursive: true })
    copyFileSync(path, join(dir, name))
  }
}

async function postOps(b: Backend, ops: any[]) {
  const r = await fetch(`${b.base}/annotations/batch`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ ops }),
  })
  expect(r.status, await r.clone().text()).toBe(200)
}

/** AAPL 上一条反馈,行首挂 step(新建必带的基准 event 起止只取个合规的形状)。 */
function seed(id: string, day: string, body: any[]) {
  const line = { body, nodes: [{ node: 'step', seen: [['2024-03-01', '2024-03-05']], ver: 'v0' }] }
  return { kind: 'feedback', id, base: null, value: {
    id, symbol: OTHER, pattern: PATTERN, app_id: APP, app_ver: 'v0', source: 'picked', start: day, end: day, target: 'point',
    reference: { node: 'step', spans: [[day, day]] }, note: textOf(body), nodes: ['step'], lines: [line] } }
}

// 显示滚动条(无头浏览器默认藏起来):定义面板里拖滚动条那一步要用到,截图也和用户看到的一样
test.use({ viewport: { width: 2560, height: 1440 }, launchOptions: { ignoreDefaultArgs: ['--hide-scrollbars'] } })

test.describe('定义面板;「[」特征列表每条一行(new_step + 手写 mapping,CRNC)', () => {
  test.describe.configure({ mode: 'serial' })
  test.setTimeout(300_000)
  test.beforeAll(async ({ browser }) => {
    test.setTimeout(300_000)
    backend = await startBackend(undefined, { [APP]: MAPPING })
    const feature = (id: string, name: string, definition?: string) =>
      ({ kind: 'feature', id, base: null, value: { id, name, ...(definition ? { definition } : {}) } })
    await postOps(backend, [
      { kind: 'pattern', id: PATTERN, base: null, value: { name: PATTERN } },
      feature(LONG, '派发', LONG_DEF), feature(SHORT, '缩量企稳', SHORT_DEF), feature(NODEF, '缩量横盘'),
    ])
    const page = await browser.newPage({ viewport: { width: 2560, height: 1440 } })
    await routeTo(page, backend)
    await page.goto(`/#symbol=${SYMBOL}&date=2025-01-02`)
    await readyCompare(page)
    const got = await page.evaluate(() => {
      const e2e = (window as any).__e2e
      const days = (e2e.chartSub().getOption().series.find((s: any) => s.name === 'bracket-lines')?.data ?? [])
        .flatMap((d: any) => d.buy_days ?? []) as number[]
      return { days: [...new Set(days)].sort((a, b) => a - b), dates: e2e.chartMain().getOption().xAxis[0].data as string[] }
    })
    await page.close()
    expect(got.days.length, `${SYMBOL} 上 ${APP} 至少要有 1 个买点日`).toBeGreaterThanOrEqual(1)
    plan = got
    await postOps(backend, [
      seed('f-e2e-86', '2024-03-11', [{ atom: '缩量横盘' }, '后回落']),
      seed('f-e2e-87', '2024-03-12', [{ atom: '缩量横盘' }]),
      seed('f-e2e-88', '2024-03-13', ['又是', { atom: '缩量企稳' }]),
      { kind: 'sample', id: SAMPLE, base: null, value: {
        id: SAMPLE, symbol: SYMBOL, date: got.dates[got.dates.length - 20], pattern: PATTERN, judgment: 'pos', members: [],
        note: '看图', lines: [{ body: ['看图'] }] } },
    ])
  })
  test.afterAll(() => stopBackend(backend))

  test('对照记录:打 [ 列出的次序、筛出的次序;边打字与挂着 node 时的提示外观', async ({ page }, testInfo) => {
    await openPanel(page)
    await page.keyboard.type('[')
    await expect(list(page)).toHaveAttribute('data-mode', 'trigger')
    const all = await texts(hints(page))
    await page.keyboard.type('缩量')
    await expect(hints(page)).toHaveCount(2)
    const filtered = await texts(hints(page))
    expect(all).toEqual(['缩量横盘', '缩量企稳', '派发'])
    expect(filtered).toEqual(['缩量横盘', '缩量企稳'])
    const path = testInfo.outputPath('order-trigger.json')
    writeFileSync(path, `${JSON.stringify({ trigger: all, trigger_filtered_by_缩量: filtered }, null, 2)}\n`)
    keep(path, 'order-trigger.json')
    // 边打字边出的提示:清掉再敲「，缩量」
    await page.keyboard.press('Escape')
    await page.keyboard.press('Control+A')
    await page.keyboard.press('Backspace')
    await page.keyboard.type('看图，缩量')
    await expect(list(page)).toHaveAttribute('data-mode', 'typed')
    expect(await texts(hints(page))).toEqual(['缩量横盘', '缩量企稳'])
    await shot(page, testInfo, 'typed-hints.png', list(page))
    // 挂上 node、话还空着时的提示
    await page.keyboard.press('Escape')
    await page.keyboard.press('Control+A')
    await page.keyboard.press('Backspace')
    await panel(page).locator('[data-testid="feedback-node"][data-node="step"]').click()
    await note(page).click()
    await expect(list(page)).toHaveAttribute('data-mode', 'node')
    expect(await texts(hints(page))).toEqual(['缩量横盘', '缩量企稳'])
    await shot(page, testInfo, 'node-hints.png', list(page))
  })

  test('每条一行;定义面板跟着选中的那一条,长了能滚;鼠标移过去换、移进面板不关;拖开后留着只换内容;接着打字照筛;挑了随列表关', async ({ page }, testInfo) => {
    await openPanel(page)
    await page.keyboard.type('[')
    await expect(list(page)).toHaveAttribute('data-mode', 'trigger')
    expect(await texts(hints(page))).toEqual(['缩量横盘', '缩量企稳', '派发'])
    // 每条一行:各行一样高、没有第二行;名字下有定义的实线,没定义的不画线
    const heights = await hints(page).evaluateAll(els => els.map(e => e.getBoundingClientRect().height))
    expect(Math.max(...heights) - Math.min(...heights)).toBeLessThan(1)
    const lineH = await hints(page).first().locator('.ln-hint-text').evaluate(e => parseFloat(getComputedStyle(e).lineHeight) || 18)
    expect(Math.max(...heights)).toBeLessThan(lineH * 1.8)
    const lines = await hints(page).evaluateAll(els => els.map(e => {
      const cs = getComputedStyle(e.querySelector('.ln-hint-text')!)
      return [e.getAttribute('data-text'), cs.textDecorationLine, cs.textDecorationStyle]
    }))
    expect(lines).toEqual([['缩量横盘', 'none', 'solid'], ['缩量企稳', 'underline', 'solid'], ['派发', 'underline', 'solid']])
    // 第一条(移到的)没定义:面板里是 no def,在列表右侧
    await expect(defPanel(page)).toHaveAttribute('data-feature', '缩量横盘')
    await expect(defPanel(page).getByTestId('feedback-def-none')).toHaveText('no def')
    expect((await rectOf(defPanel(page))).left).toBeGreaterThanOrEqual((await rectOf(list(page))).right)
    await inWindow(page, defPanel(page))
    expect(await onTop(defPanel(page))).toBe(true)
    await shot(page, testInfo, 'panel-no-def.png')
    // ↓ 到只有一句定义的
    await page.keyboard.press('ArrowDown')
    await expect(defPanel(page)).toHaveAttribute('data-feature', '缩量企稳')
    await expect(defPanel(page).getByTestId('feedback-def-text')).toHaveText(SHORT_DEF)
    await shot(page, testInfo, 'panel-def.png')
    // ↓ 到长的:面板里滚得到最后一行;焦点一直在原话里
    await page.keyboard.press('ArrowDown')
    await expect(defPanel(page)).toHaveAttribute('data-feature', '派发')
    expect(await defPanel(page).getByTestId('feedback-def-text').evaluate(e => e.textContent)).toBe(LONG_DEF)
    const body = defPanel(page).getByTestId('feedback-def-body')
    expect(await body.evaluate(e => e.scrollHeight > e.clientHeight + 20)).toBe(true)
    const bb = (await body.boundingBox())!
    await page.mouse.move(bb.x + bb.width / 2, bb.y + bb.height / 2)
    await page.mouse.wheel(0, 4000)
    await expect.poll(() => body.evaluate(e => Math.ceil(e.scrollTop + e.clientHeight) >= e.scrollHeight)).toBe(true)
    // 最后一行在面板里看得见
    const lastVisible = await body.evaluate((e) => {
      const t = e.querySelector('[data-testid="feedback-def-text"]')!
      const range = document.createRange()
      const node = [...t.childNodes].reverse().find(n => n.nodeType === Node.TEXT_NODE && n.textContent!.includes('最后一行'))!
      range.setStart(node, node.textContent!.lastIndexOf('最后一行'))
      range.setEnd(node, node.textContent!.length)
      const r = range.getBoundingClientRect(), b = e.getBoundingClientRect()
      return r.top >= b.top - 0.5 && r.bottom <= b.bottom + 0.5
    })
    expect(lastVisible).toBe(true)
    await expect(defPanel(page).getByTestId('feedback-def-feature')).toHaveCount(25)
    expect(await focusInNote(page)).toBe(true)
    await shot(page, testInfo, 'panel-long-scrolled.png')
    // 拖滚动条也能滚,拖完焦点照旧在原话里、列表与面板都还开着
    await page.mouse.wheel(0, -4000)
    await expect.poll(() => body.evaluate(e => e.scrollTop)).toBe(0)
    const sb = await body.evaluate(e => ({ x: e.getBoundingClientRect().right - (e.offsetWidth - e.clientWidth) / 2,
                                           y: e.getBoundingClientRect().top, bar: e.offsetWidth - e.clientWidth }))
    expect(sb.bar).toBeGreaterThan(0)
    await page.mouse.move(sb.x, sb.y + 30)          // 滚动条的滑块(最上面是一个箭头按钮)
    await page.mouse.down()
    await page.mouse.move(sb.x, sb.y + 200, { steps: 8 })
    await page.mouse.up()
    expect(await body.evaluate(e => e.scrollTop)).toBeGreaterThan(0)
    expect(await focusInNote(page)).toBe(true)
    await expect(defPanel(page)).toHaveAttribute('data-feature', '派发')
    // 鼠标移到另一条:面板换成那一条;从那一行移进面板不关、不换
    const r0 = (await hints(page).nth(0).boundingBox())!
    await page.mouse.move(r0.x + 40, r0.y + r0.height / 2, { steps: 4 })
    await expect(defPanel(page)).toHaveAttribute('data-feature', '缩量横盘')
    const r1 = (await hints(page).nth(1).boundingBox())!
    await page.mouse.move(r1.x + 40, r1.y + r1.height / 2, { steps: 4 })
    await expect(defPanel(page)).toHaveAttribute('data-feature', '缩量企稳')
    const d1 = await rectOf(defPanel(page))
    await page.mouse.move(d1.left + 60, r1.y + r1.height / 2, { steps: 12 })
    await expect(defPanel(page)).toHaveAttribute('data-feature', '缩量企稳')
    await page.mouse.move(d1.left + 60, d1.bottom - 8, { steps: 6 })
    await page.mouse.wheel(0, 200)
    await expect(defPanel(page)).toHaveAttribute('data-feature', '缩量企稳')
    await expect(list(page)).toBeVisible()
    // ↑↓ 之后又跟着移到的那条(Enter 挑的那条始终是 ↑↓ 移到的)
    await page.keyboard.press('ArrowDown')
    await expect(hints(page).nth(0)).toHaveAttribute('data-on', 'true')
    await expect(defPanel(page)).toHaveAttribute('data-feature', '缩量横盘')
    // 按住页头拖开:留在放下的地方、整块在窗口里;再 ↓ 只换内容
    const before = await rectOf(defPanel(page))
    const hdr = (await defPanel(page).getByTestId('feedback-def-drag').boundingBox())!
    await page.mouse.move(hdr.x + hdr.width - 20, hdr.y + hdr.height / 2)
    await page.mouse.down()
    await page.mouse.move(hdr.x + hdr.width - 20 + 260, hdr.y + hdr.height / 2 - 180, { steps: 6 })
    await page.mouse.up()
    await expect(defPanel(page)).toHaveAttribute('data-dragged', 'true')
    const moved = await rectOf(defPanel(page))
    expect(Math.abs(moved.left - (before.left + 260))).toBeLessThan(2)
    expect(Math.abs(moved.top - (before.top - 180))).toBeLessThan(2)
    await inWindow(page, defPanel(page))
    expect(await focusInNote(page)).toBe(true)
    await page.keyboard.press('ArrowDown')
    await expect(defPanel(page)).toHaveAttribute('data-feature', '缩量企稳')
    const still = await rectOf(defPanel(page))
    expect([still.left, still.top]).toEqual([moved.left, moved.top])
    await shot(page, testInfo, 'panel-dragged.png')
    // 拖出窗口:整块留在窗口里
    const hdr2 = (await defPanel(page).getByTestId('feedback-def-drag').boundingBox())!
    const v = await viewportOf(page)
    await page.mouse.move(hdr2.x + 20, hdr2.y + hdr2.height / 2)
    await page.mouse.down()
    await page.mouse.move(v.w + 400, v.h + 400, { steps: 6 })
    await page.mouse.up()
    await inWindow(page, defPanel(page))
    // 开着时接着打字:照名字筛,焦点一直在原话里;筛到零条面板不留
    await page.keyboard.type('派')
    expect(await texts(hints(page))).toEqual(['派发'])
    await expect(defPanel(page)).toHaveAttribute('data-feature', '派发')
    expect(await focusInNote(page)).toBe(true)
    await page.keyboard.type('x')
    await expect(list(page)).toHaveCount(0)
    await expect(defPanel(page)).toHaveCount(0)
    // 删回去:列表、面板又出来(回到默认位置);Enter 挑的和之前一样:连触发字一起换成主动引用,面板随列表关
    await page.keyboard.press('Backspace')
    await page.keyboard.press('Backspace')
    await expect(hints(page)).toHaveCount(3)
    await expect(defPanel(page)).toHaveAttribute('data-dragged', 'false')
    expect((await rectOf(defPanel(page))).left).toBeGreaterThanOrEqual((await rectOf(list(page))).right)
    for (let k = 0; k < 3 && (await hints(page).nth(0).getAttribute('data-on')) !== 'true'; k++) await page.keyboard.press('ArrowDown')
    await expect(defPanel(page)).toHaveAttribute('data-feature', '缩量横盘')
    await page.keyboard.press('Enter')
    await expect(list(page)).toHaveCount(0)
    await expect(defPanel(page)).toHaveCount(0)
    await expect(panel(page)).toBeVisible()
    const atoms = await page.evaluate(() => [...document.querySelectorAll('[data-testid="feedback-atom"]')].map(a => a.getAttribute('data-atom')))
    expect(atoms).toEqual(['缩量横盘'])
    expect(await note(page).inputValue()).toBe('缩量横盘')
    // 原话里没定义的特征照旧画虚线
    const mark = panel(page).locator('[data-testid="feedback-feature"][data-feature="缩量横盘"]')
    await expect(mark).toHaveAttribute('data-defined', 'false')
    expect(await mark.evaluate(e => getComputedStyle(e).textDecorationStyle)).toBe('dashed')
  })

  test('作答面板拖到窗口右边缘再打 [:定义面板出现在列表左侧,整块在窗口里,压在图上面', async ({ page }, testInfo) => {
    await openPanel(page)
    const v = await viewportOf(page)
    const hdr = (await page.getByTestId('feedback-drag').boundingBox())!
    await page.mouse.move(hdr.x + 20, hdr.y + hdr.height / 2)
    await page.mouse.down()
    await page.mouse.move(v.w + 200, hdr.y + hdr.height / 2, { steps: 8 })
    await page.mouse.up()
    expect((await rectOf(panel(page))).right).toBeGreaterThan(v.w - 2)
    await note(page).click()
    await page.keyboard.type('[')
    await expect(defPanel(page)).toHaveAttribute('data-feature', '缩量横盘')
    const d = await rectOf(defPanel(page)), l = await rectOf(list(page))
    expect(d.right).toBeLessThanOrEqual(l.left)
    await inWindow(page, defPanel(page))
    expect(await onTop(defPanel(page))).toBe(true)
    await page.keyboard.press('ArrowDown')
    await page.keyboard.press('ArrowDown')
    await expect(defPanel(page)).toHaveAttribute('data-feature', '派发')
    expect((await rectOf(defPanel(page))).right).toBeLessThanOrEqual(l.left)
    await shot(page, testInfo, 'panel-left.png')
    // 鼠标移到另一行(不是 ↑↓ 移到的):面板换成它、那一行描虚线;点它挑的就是它,面板随列表关
    const r1 = (await hints(page).nth(1).boundingBox())!
    await page.mouse.move(r1.x + 40, r1.y + r1.height / 2, { steps: 4 })
    await expect(defPanel(page)).toHaveAttribute('data-feature', '缩量企稳')
    await expect(hints(page).nth(1)).toHaveClass(/\bshown\b/)
    await expect(hints(page).nth(2)).toHaveAttribute('data-on', 'true')
    await page.mouse.click(r1.x + 40, r1.y + r1.height / 2)
    await expect(list(page)).toHaveCount(0)
    await expect(defPanel(page)).toHaveCount(0)
    expect(await note(page).inputValue()).toBe('缩量企稳')
    expect(await page.evaluate(() => [...document.querySelectorAll('[data-testid="feedback-atom"]')].map(a => a.getAttribute('data-atom'))))
      .toEqual(['缩量企稳'])
  })

  test('右栏样本原话里打 [:定义面板翻到列表左侧盖在图上,压得过图', async ({ page }, testInfo) => {
    await routeTo(page, backend!)
    await page.goto('about:blank')
    await page.goto(`/#symbol=${SYMBOL}&date=${plan.dates[plan.dates.length - 10]}`)
    await waitChart(page)
    await page.evaluate(x => (window as any).__e2e.ann().selectSample(x), SAMPLE)
    await page.getByTestId('annotation-tab-selection').click()
    const smp = page.getByTestId('sample-panel')
    await expect(smp).toBeVisible()
    const ta = smp.getByTestId('sample-note').first()
    await ta.click()
    await page.keyboard.press('End')
    await page.keyboard.type('，[')
    const def = page.getByTestId('sample-def')
    const first = (await texts(smp.getByTestId('sample-hint')))[0]
    await expect(def).toHaveAttribute('data-feature', first!)
    const d = await rectOf(def), l = await rectOf(smp.getByTestId('sample-hints'))
    expect(d.right).toBeLessThanOrEqual(l.left)
    await inWindow(page, def)
    expect(await onTop(def)).toBe(true)
    await page.keyboard.press('ArrowDown')
    expect(await onTop(def)).toBe(true)
    await shot(page, testInfo, 'panel-sample-left.png', undefined, [smp, smp.getByTestId('sample-hints'), def])
    await page.keyboard.press('Escape')
    await expect(def).toHaveCount(0)
  })
})
