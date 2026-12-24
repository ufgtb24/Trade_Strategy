import { test, expect, type Locator, type Page, type TestInfo } from '@playwright/test'
import { copyFileSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { REPO, annState, drag, klineY, routeTo, startBackend, stopBackend, xOf, type Backend } from './annotateHelpers'
import { hitShapes } from '../src/annotate/lineHeads'

/**
 * 现象时段与 `dates`(原子反馈 spec 第 2 节「两种槽」「起一行」「显示时段」「图上」;第 1 节「按键」
 * Esc 第二档;第 5 节现象时段的存法)。
 *
 * new_step 对 pattern W底(基准 node step,股票 CRNC),配一份手写的 mapping(e2e 后端从临时目录读);标注用
 * tests/path2_web/fixtures/annotation_grouping_v1 的例子批次(指纹换成测试后端本机副本的);写只写在临时标注目录里。
 * 日子不写死:开始前从页面这只股票的现算结果里现挑两族的买点日(hit 的四样用前端的取法 annotate/lineHeads.ts 换出)。
 *
 * 覆盖(串行,后一条不依赖前一条存下的东西,只是共用一个后端):
 * 1. `+stretch` 后在主图上拖一段 → 存;点一根 = 一天;「到当天」(`to_day`)存成起点加 to_day;刷新后原样(面板里三段,
 *    主图顶上那一层画着三段:面板开着时画草稿的,面板关着、选中这条反馈时画存下的)。截图 feedback-stretch-panel.png、
 *    feedback-stretch-main.png(面板开着时主图上面三分之一)。
 * 2. 等你拖一段时按 Esc 只退出等待、面板还开着、什么都没挂上;再按 Esc 才关面板。
 * 3. 拨出的段不搬成现象时段:拨过 step 终点(存前、存下重开)块上都没有 `to stretch`;要改说位置,Backspace 撤回那一头、
 *    `+line` 另起一行再 `+stretch` 拖一段(点 `+stretch` 只挂当前行),在那一行写完话再补挂 step(一行既挂 node 又挂现象时段,行首悬停写原子按哪段
 *    读,D7)→ 存后那份切法记录删掉了,现象时段在第二行。
 * 4. `dates`:收起 step 的日期存一次,记录除块上的 show 外逐键不变、切法记录逐键不变;再展开存一次,与最初逐键相同。
 *
 * 另截 feedback-stretch-head.png(第 3 条存下重开、撤回之前:`nodes` 与 `stretch` 两行,拨过一头的块上没有 `to stretch`)、
 * feedback-dates-hidden.png(第 4 条收起日期之后)。
 * 环境变量 PATH2_E2E_SHOTS 给了目录时,截图另复制一份到那里(给人过目)。
 */

const SYMBOL = 'CRNC'
const PATTERN = 'W底'
const APP = 'new_step'
const GROUPING = join(REPO, 'tests/path2_web/fixtures/annotation_grouping_v1/batches')
const MAPPING = [
  `pattern: ${PATTERN}`, 'reference: step', 'features:', '  w-pc-3: plateau', 'notes:',
  '  old_plat: 旧平台', '  step: 阶跃', '  new_plat: 新平台', '  today: 当天(买点)', '',
].join('\n')

let backend: Backend | null = null
/** 挑好的日子:图上的交易日、两族里各两个买点日 */
let plan: { dates: string[]; famA: string[]; famB: string[] }

const view = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.view[key], k)
const annOf = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.ann()[key], k)
const fbOf = (page: Page, k: string) => page.evaluate(key => JSON.parse(JSON.stringify((window as any).__e2e.fb()[key] ?? null)), k)
const panel = (page: Page) => page.getByTestId('feedback-panel')
const flushed = (page: Page) => page.evaluate(() => (window as any).__e2e.ann().flushed())
const chartOf = (st: any, sym: string) => st.charts.find((c: any) => c.symbol === sym)
const cutsOf = async (page: Page, node: string) =>
  ((chartOf(await annState(page), SYMBOL)?.annotated_cuts ?? []) as any[]).filter(c => c.node === node)
const feedbackOn = async (page: Page, day: string) =>
  (chartOf(await annState(page), SYMBOL).feedback as any[]).find(f => f.start === day && f.end === day)
const lines = (page: Page) => panel(page).locator('[data-testid="feedback-line"]')
/** 面板里第 line 行(默认最后一行)的某样东西 */
const inLine = (page: Page, tid: string, line = -1) =>
  (line < 0 ? lines(page).last() : lines(page).nth(line)).locator(`[data-testid="feedback-${tid}"]`)
const inBlock = (page: Page, node: string, tid: string, line = -1) =>
  (line < 0 ? lines(page).last() : lines(page).nth(line)).locator(`[data-testid="feedback-${tid}"][data-node="${node}"]`)
const plus = (page: Page) => panel(page).getByTestId('feedback-stretch')
const dayOf = (l: Locator) => l.getAttribute('data-day')
/** 主图顶上那一层画着的现象时段:[起点日期, 终点日期, 到当天] */
const shownStretches = (page: Page) => page.evaluate(() => {
  const opt = (window as any).__e2e.chartMain().getOption()
  const dates = opt.xAxis[0].data as string[]
  const data = opt.series.find((s: any) => s.name === 'feedback-stretch')?.data ?? []
  return data.map((d: number[]) => [dates[d[0]], dates[d[1]], d[3] === 1])
})

async function waitChart(page: Page) {
  await expect(page.locator(`.symbol-title-bar [data-symbol="${SYMBOL}"]`)).toBeVisible()
  await expect.poll(() => page.evaluate(() =>
    ((window as any).__e2e.chartMain().getOption()?.xAxis?.[0]?.data ?? []).length)).toBeGreaterThan(100)
  await expect.poll(() => annOf(page, 'status')).toBe('ready')
}

/** 打开 CRNC 的 compare(当前 pattern 换成 W底),视窗落在 day,等 app 跑完、状态取到;返回图上的交易日。 */
async function openCompare(page: Page, day: string): Promise<string[]> {
  await routeTo(page, backend!)
  await page.goto(`/#symbol=${SYMBOL}&date=${day}`)
  return readyCompare(page)
}
/** 页面已打开(或刚刷新):切到 compare 与当前 pattern,等 app 跑完、状态取到;返回图上的交易日。 */
async function readyCompare(page: Page): Promise<string[]> {
  await waitChart(page)
  if ((await annOf(page, 'currentPattern')) !== PATTERN) {
    await page.getByTestId('top-pattern-button').click()
    await page.locator(`[data-testid="top-pattern-option"][data-name="${PATTERN}"]`).click()
    await expect.poll(() => annOf(page, 'currentPattern')).toBe(PATTERN)
  }
  if ((await view(page, 'mode')) !== 'compare') {
    await page.getByTestId('mode-compare').click()
    await expect.poll(() => view(page, 'mode')).toBe('compare')
  }
  await expect.poll(() => page.evaluate(() => (window as any).__e2e.view.linkedRun?.symbol ?? null), { timeout: 120_000 })
    .toBe(SYMBOL)
  await expect.poll(() => fbOf(page, 'loading'), { timeout: 120_000 }).toBe(false)
  return page.evaluate(() => (window as any).__e2e.chartMain().getOption().xAxis[0].data as string[])
}

/** 对一个买点日打开作答面板(选中那一天再按 Enter)。 */
async function openOnDay(page: Page, day: string) {
  await page.evaluate(d => {
    const e2e = (window as any).__e2e
    const i = (e2e.chartMain().getOption().xAxis[0].data as string[]).indexOf(d)
    const fam = e2e.chartSub().getOption().series.find((s: any) => s.name === 'bracket-lines')
      ?.data.find((x: any) => (x.buy_days ?? []).includes(i))
    e2e.view.clickBuyDay(`hits@${fam.family_start}`, i)
  }, day)
  await expect(panel(page)).toHaveCount(0)
  await page.keyboard.press('Enter')
  await expect(panel(page)).toBeVisible()
}

async function openRecord(page: Page, id: string) {
  expect(await page.evaluate(x => (window as any).__e2e.fb().open({ id: x }), id)).toBe(true)
  await expect(panel(page)).toBeVisible()
}

const clickNode = (page: Page, node: string) => panel(page).locator(`[data-testid="feedback-node"][data-node="${node}"]`).click()

async function save(page: Page) {
  await page.keyboard.press('Enter')
  await expect(panel(page)).toHaveCount(0)
  await flushed(page)
}

/** 面板的截图(另复制一份到 PATH2_E2E_SHOTS) */
async function panelShot(page: Page, testInfo: TestInfo, name: string) {
  const path = testInfo.outputPath(name)
  await panel(page).screenshot({ path, scale: 'device' })
  await keep(path, name)
}

async function keep(path: string, name: string) {
  const dir = process.env.PATH2_E2E_SHOTS
  if (dir) {
    mkdirSync(dir, { recursive: true })
    copyFileSync(path, join(dir, name))
  }
}

/** 主图视窗里离 around 最近、横向不压在面板上的一根 K 线(左右两根也不压):在等你拖一段时拖或点它。 */
async function freeBarNear(page: Page, dates: string[], around: string, span: number, avoid: number[] = []): Promise<number> {
  const b = (await panel(page).boundingBox())!
  const [lo, hi] = await page.evaluate(() => {
    const dz = (window as any).__e2e.chartMain().getOption().dataZoom[0]
    return [dz.startValue, dz.endValue] as [number, number]
  })
  const free = async (i: number) => { const x = await xOf(page, i); return x < b.x - 30 || x > b.x + b.width + 30 }
  const c = dates.indexOf(around)
  for (let d = 3; d < 120; d++) {
    for (const i of [c - d, c + d]) {
      if (i - span < lo + 2 || i > hi - 2 || avoid.some(a => Math.abs(a - i) <= span + 1)) continue
      if (await free(i) && await free(i - span)) return i
    }
  }
  throw new Error('视窗里要有不压在面板上的 K 线')
}
/** 等你拖一段时在主图上拖 [i - span, i] 这一段(span 为 0 时点一根);返回起止日期。 */
async function dragBars(page: Page, dates: string[], i: number, span: number): Promise<[string, string]> {
  const y = await klineY(page)
  if (span === 0) await page.mouse.click(await xOf(page, i), y)
  else await drag(page, await xOf(page, i - span), y, await xOf(page, i), y)
  return [dates[i - span], dates[i]]
}

async function putFixture(b: Backend) {
  const local = (await (await fetch(`${b.base}/annotations`)).json()).fingerprint.local
  for (const f of readdirSync(GROUPING)) {
    const doc = JSON.parse(readFileSync(join(GROUPING, f), 'utf8'))
    writeFileSync(join(b.root, 'annotations', f), JSON.stringify({ ...doc, data_fingerprint: local }))
  }
}

test.use({ viewport: { width: 2560, height: 1440 } })

test.describe('现象时段与 dates', () => {
  test.describe.configure({ mode: 'serial' })
  test.setTimeout(300_000)

  test.beforeAll(async ({ browser }) => {
    test.setTimeout(600_000)
    backend = await startBackend(undefined, { [APP]: MAPPING })
    await putFixture(backend)
    const page = await browser.newPage({ viewport: { width: 2560, height: 1440 } })
    const dates = await openCompare(page, '2025-01-02')
    const got = await page.evaluate(() => {
      const v = (window as any).__e2e.view
      return JSON.parse(JSON.stringify({ a: v.effectiveAnalysis, endNode: v.endNode, barDates: v.barDates }))
    })
    await page.close()
    const hits = hitShapes(got.a.hits, got.a.events, got.endNode, got.barDates, 'step')
    const byStart = new Map<string, string[]>()
    for (const h of hits) if (h.nodes.step?.length) byStart.set(h.start, [...(byStart.get(h.start) ?? []), ...h.buys])
    const fams = [...byStart.values()].map(ds => [...new Set(ds)].sort()).filter(ds => ds.length >= 2)
    expect(fams.length, `${SYMBOL} 上 ${APP} 要有两族带阶跃、各至少两个买点日`).toBeGreaterThanOrEqual(2)
    plan = { dates, famA: fams[0], famB: fams[1] }
  })
  test.afterAll(() => stopBackend(backend))

  test('+stretch 拖一段存下;点一根 = 一天;到当天存成起点加 to_day;刷新后原样,主图顶上画着', async ({ page }, testInfo) => {
    const day = plan.famA[0]
    const dates = await openCompare(page, day)
    await openOnDay(page, day)
    const note = (k: number) => lines(page).nth(k).locator('[data-testid="feedback-note"]')
    // 第 1 行:拖一段(这一行还空着,挂在这一行)
    expect(await plus(page).getAttribute('title')).toContain('without saying how any node is cut')
    await plus(page).click()
    await expect(plus(page)).toHaveAttribute('data-waiting', 'true')
    expect(await fbOf(page, 'escTop')).toBe('await_drag')
    const opens = await fbOf(page, 'opens')
    const zoom = await page.evaluate(() => JSON.stringify((window as any).__e2e.chartMain().getOption().dataZoom[0]))
    const i1 = await freeBarNear(page, dates, day, 2)
    const [a1, b1] = await dragBars(page, dates, i1, 2)
    await expect(plus(page)).toHaveAttribute('data-waiting', 'false')
    expect(await fbOf(page, 'opens')).toBe(opens)                     // 没有关旧开新、没弹新面板
    expect(await page.evaluate(() => JSON.stringify((window as any).__e2e.chartMain().getOption().dataZoom[0]))).toBe(zoom)
    await expect(lines(page)).toHaveCount(1)
    await expect(inLine(page, 'head-stretch', 0)).toHaveAttribute('data-start', a1)
    await expect(inLine(page, 'head-stretch', 0)).toHaveAttribute('data-end', b1)
    await expect(inLine(page, 'stretch-dates', 0)).toHaveText(`${a1.slice(5)}→${b1.slice(5)}`)
    await expect(plus(page)).toHaveAttribute('data-on', 'true')        // 当前行挂着:再点是拿掉
    await expect(note(0)).toBeFocused()                                // 光标落到挂上的那一行
    await page.keyboard.type('这几天在派发')
    // 第 2 行:点一根 = 一天
    await page.keyboard.press('Shift+Enter')
    await plus(page).click()
    const i2 = await freeBarNear(page, dates, day, 0, [i1, i1 - 1, i1 - 2])
    const [d2] = await dragBars(page, dates, i2, 0)
    await expect(inLine(page, 'head-stretch', 1)).toHaveAttribute('data-start', d2)
    await expect(inLine(page, 'head-stretch', 1)).toHaveAttribute('data-end', d2)
    await expect(inLine(page, 'stretch-dates', 1)).toHaveText(d2.slice(5))
    await note(1).click()
    await page.keyboard.type('这天大阴线')
    // 第 3 行:拖一段再设到当天
    await page.keyboard.press('Shift+Enter')
    await plus(page).click()
    const i3 = await freeBarNear(page, dates, day, 1, [i1, i1 - 1, i1 - 2, i2])
    const [a3] = await dragBars(page, dates, i3, 1)
    await inLine(page, 'stretch-to-day', 2).click()
    await expect(inLine(page, 'stretch-to-day', 2)).toHaveAttribute('data-on', 'true')
    await expect(inLine(page, 'head-stretch', 2)).toHaveAttribute('data-to-day', 'true')
    await expect(inLine(page, 'stretch-dates', 2)).toHaveText(`${a3.slice(5)}→`)
    await note(2).click()
    await page.keyboard.type('之后持续阴跌')
    // 面板开着时主图顶上画的是草稿的三段
    await expect.poll(() => shownStretches(page)).toEqual(expect.arrayContaining([[a1, b1, false], [d2, d2, false]]))
    expect(await shownStretches(page)).toHaveLength(3)
    const shot = testInfo.outputPath('feedback-stretch-panel.png')
    await panel(page).screenshot({ path: shot, scale: 'device' })
    await keep(shot, 'feedback-stretch-panel.png')
    const main = testInfo.outputPath('feedback-stretch-main.png')
    const box = (await page.locator('.main-chart').boundingBox())!
    await page.screenshot({ path: main, scale: 'device', clip: { x: box.x, y: box.y, width: box.width, height: box.height / 3 } })
    await keep(main, 'feedback-stretch-main.png')
    await save(page)
    const rec = await feedbackOn(page, day)
    expect(rec.lines).toEqual([
      { body: ['这几天在派发'], stretch: { start: a1, end: b1 } },
      { body: ['这天大阴线'], stretch: { start: d2, end: d2 } },
      { body: ['之后持续阴跌'], stretch: { start: a3, to_day: true } },
    ])
    expect(rec.note).toBe('这几天在派发\n这天大阴线\n之后持续阴跌')

    // 刷新后原样:面板里三段;面板关着、选中这条反馈时主图顶上画着存下的三段(到当天的画到这一处范围的末日)
    await page.reload()
    await readyCompare(page)
    await openRecord(page, rec.id)
    await expect(lines(page)).toHaveCount(3)
    await expect(inLine(page, 'stretch-dates', 0)).toHaveText(`${a1.slice(5)}→${b1.slice(5)}`)
    await expect(inLine(page, 'stretch-dates', 1)).toHaveText(d2.slice(5))
    await expect(inLine(page, 'head-stretch', 2)).toHaveAttribute('data-to-day', 'true')
    await page.keyboard.press('Escape')
    await expect(panel(page)).toHaveCount(0)
    await page.evaluate(x => (window as any).__e2e.fb().select(x), rec.id)
    // 到当天的画到这一处范围的末日(这一天);起点在它之后时画到起点
    await expect.poll(() => shownStretches(page)).toEqual([[a1, b1, false], [d2, d2, false], [a3, a3 > day ? a3 : day, true]])
  })

  test('等你拖一段时按 Esc 只退出等待、面板还开着、什么都没挂上;再按 Esc 才关面板', async ({ page }) => {
    const day = plan.famA[1]
    await openCompare(page, day)
    await openOnDay(page, day)
    await plus(page).click()
    await expect(plus(page)).toHaveAttribute('data-waiting', 'true')
    await page.keyboard.press('Escape')
    await expect(panel(page)).toBeVisible()
    await expect(plus(page)).toHaveAttribute('data-waiting', 'false')
    await expect(panel(page).locator('[data-testid="feedback-head-stretch"]')).toHaveCount(0)
    expect(await fbOf(page, 'escTop')).toBeNull()
    await page.keyboard.press('Escape')
    await expect(panel(page)).toHaveCount(0)
  })

  test('拨过一头的块上没有 to stretch;要改说位置:Backspace 撤回那一头,再 +stretch 拖一段', async ({ page }, testInfo) => {
    const day = plan.famB[0]
    const dates = await openCompare(page, day)
    await openOnDay(page, day)
    await clickNode(page, 'step')
    const end = inBlock(page, 'step', 'head-date').last()
    const toStretch = panel(page).locator('[data-testid="feedback-head-to-stretch"]')
    await expect(toStretch).toHaveCount(0)                                    // 没拨过:没有
    await end.click()
    await page.keyboard.press('ArrowUp')
    const e1 = (await dayOf(end))!
    await expect(end).toHaveAttribute('data-state', 'moved')
    await expect(toStretch).toHaveCount(0)                                    // 拨过也没有
    await panel(page).locator('[data-testid="feedback-note"]').last().click()
    await page.keyboard.type('阶跃拉得久')
    await save(page)
    const [cut] = await cutsOf(page, 'step')
    expect([cut.start, cut.end]).toEqual([undefined, e1])
    const rec = await feedbackOn(page, day)
    await openRecord(page, rec.id)
    await expect(inBlock(page, 'step', 'head-date').last()).toHaveAttribute('data-state', 'moved')
    await expect(toStretch).toHaveCount(0)                                    // 存下重开也没有
    await expect(panel(page).getByRole('button', { name: 'to stretch' })).toHaveCount(0)
    await panelShot(page, testInfo, 'feedback-stretch-head.png')
    // 要改说位置:Backspace 撤回那一头,+line 另起一行,再 +stretch 拖一段(点 +stretch 只挂当前行,不另起)
    await inBlock(page, 'step', 'head-date').last().click()
    await page.keyboard.press('Backspace')
    await expect(inBlock(page, 'step', 'head-date').last()).toHaveAttribute('data-state', 'app')
    await panel(page).getByTestId('feedback-add-line').click()
    await expect(lines(page)).toHaveCount(2)
    await plus(page).click()
    const i = await freeBarNear(page, dates, day, 1)
    const [a, b] = await dragBars(page, dates, i, 1)
    await expect(lines(page)).toHaveCount(2)
    await expect(inLine(page, 'head-stretch', 1)).toHaveAttribute('data-start', a)
    await expect(inLine(page, 'head-stretch', 1)).toHaveAttribute('data-end', b)
    await page.keyboard.type('这几天放量滞涨')                                // 不和写过的整行同字:提示列表不弹出来接 Enter
    // 写完话再补挂 step:挂在这一行,不另起一行;一行既挂 node 又挂现象时段,行首悬停写引用按哪段读(D7)
    await clickNode(page, 'step')
    await expect(lines(page)).toHaveCount(2)
    await expect(inBlock(page, 'step', 'head-block', 1)).toHaveCount(1)
    expect(await inLine(page, 'head', 1).getAttribute('title')).toContain('引用 are read against the 现象时段; whole-span 引用 against the node')
    await save(page)
    expect(await cutsOf(page, 'step')).toEqual([])
    const after = await feedbackOn(page, day)
    expect(after.lines.map((l: any) => l.stretch ?? null)).toEqual([null, { start: a, end: b }])
  })

  test('dates:收起日期前后存下的记录除显示开关外逐键不变;切法记录逐键不变;再展开与最初相同', async ({ page }, testInfo) => {
    const day = plan.famA[1]
    await openCompare(page, day)
    await openOnDay(page, day)
    await clickNode(page, 'step')
    await inBlock(page, 'step', 'head-date').last().click()
    await page.keyboard.press('ArrowUp')
    await panel(page).locator('[data-testid="feedback-note"]').last().click()
    await page.keyboard.type('阶跃终点晚一天')
    await save(page)
    const first = await feedbackOn(page, day)
    const cuts0 = await cutsOf(page, 'step')
    expect(cuts0).toHaveLength(1)
    await openRecord(page, first.id)
    const show = inBlock(page, 'step', 'head-show')
    await expect(show).toHaveText('dates')
    await expect(show).toHaveAttribute('data-on', 'true')
    await show.click()
    await expect(show).toHaveAttribute('data-on', 'false')
    await expect(inBlock(page, 'step', 'head-block')).toHaveAttribute('data-show', 'false')
    await expect(inBlock(page, 'step', 'head-date')).toHaveCount(0)            // 日期不画了
    expect(await inBlock(page, 'step', 'head-block').getAttribute('title')).toContain('a 切法 on it is kept')
    await panelShot(page, testInfo, 'feedback-dates-hidden.png')
    await panel(page).locator('[data-testid="feedback-note"]').last().click()
    await save(page)
    const hidden = await feedbackOn(page, day)
    const strip = (r: any) => JSON.parse(JSON.stringify(r, (k, v) => (k === 'show' ? undefined : v)))
    expect(hidden.lines[0].nodes[0].show).toBe(false)
    expect(strip(hidden)).toEqual(strip(first))
    expect(await cutsOf(page, 'step')).toEqual(cuts0)
    await openRecord(page, first.id)
    await inBlock(page, 'step', 'head-show').click()
    await expect(inBlock(page, 'step', 'head-date')).toHaveCount(2)
    await panel(page).locator('[data-testid="feedback-note"]').last().click()
    await save(page)
    expect(await feedbackOn(page, day)).toEqual(first)
    expect(await cutsOf(page, 'step')).toEqual(cuts0)
  })
})
