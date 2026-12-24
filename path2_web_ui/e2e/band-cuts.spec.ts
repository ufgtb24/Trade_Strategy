import { test, expect, type Page, type TestInfo } from '@playwright/test'
import { execFileSync } from 'node:child_process'
import { copyFileSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { HERE, REPO, annState, drag, klineY, routeTo, startBackend, stopBackend, xOf, type Backend } from './annotateHelpers'
import type { HitShape } from '../src/annotate/lineHeads'

/**
 * 副图 band 上的横杠,从 band 起切法记录(原子反馈 spec 第 2 节「图上」「拨」里在副图 band 上拖端头;第 3 节入口
 * 「副图 band 上选中一个 event 直接拨(从 band 上起的可以写一句)」与「存什么」;第 1 节「面板开着时不关面板」里
 * band 上拖当前行横杠的端头那一种;agent 默认 D3 抓端头的范围、D19 compare 里一直画)。
 *
 * new_step 对 pattern W底(基准 node step,股票 CRNC),手写 mapping;标注用 tests/path2_web/fixtures/annotation_grouping_v1
 * 的例子批次(指纹换成测试后端本机副本的)。写只写在临时标注目录里。日子不写死:开始前由后端那一头(e2e/headShapesOf.py)
 * 取出每个 hit 的四样现挑——一族至少 3 个 hit、阶跃相同、新平台终点各不相同(开口);另一族阶跃和它不相交。
 * 横杠的位置由页面的 e2e 钩子 cutBars 给(副图容器里的像素,同 render/cutBars.ts 的画法)。
 *
 * 覆盖(串行,后一条用前一条存下的切法记录):
 * 1. 作答面板挂 step、new_plat:两条黑色实线横杠在各自 band 上、能拖;拨 step 终点后那一头加粗;按住 step 起点的端头
 *    往左拖两根,块上起点跟着变、面板没关;在终点端头上按下不拖就松手,面板也没关;存下的切法记录两头都是拨过的。
 *    截图 band-cut-bars.png。
 * 2. 面板关着:存下的那一份在 step 的 band 上画成虚线(常显);重开那条反馈,它画成实线、不重复。
 * 3. 副图 band 上选中另一族的 step 事件,Enter 打开 cut 面板:块是它、没有 add(band 上不新补认);拖横杠终点的端头往右一根、写一句、Enter 存:
 *    多一份不挂反馈的切法记录(带 ref、带那句话),反馈条数不变;之后在那一族的买点日作答面板里挂 step,块上终点显示
 *    的就是这一份(拨过的那天),切法记录还是两份。截图 band-cut-panel.png。
 * 4. 开口端:副图上选中第一族里一个 new_plat 事件、拨它的终点存下;整族作答面板里挂 new_plat,块上终点显示的是
 *    band 上起的那一天、拨过,起点和 band 上起的一样。
 * 5. 已存着的补认(票 26:band 上不新补,只在正样本行首的 none 块上补;同一次形状上已存着的照样显示):这一条开头预置
 *    一份另一族 old_plat 上、ref 照那一族基准 event 起止的补认(经后端的批次接口写进临时标注目录)。收起左栏(它异步加载完会挤动
 *    主图),选中那一族的 old_plat 事件开 cut 面板:`add` 亮着、日期是存着的;点日期重新等,显示栏的 Esc 一格与
 *    feedback 按钮的悬停认这一层;按 Esc 只退出等待(补认留着、面板不关);再点日期、在主图上点一根 = 一天(面板不关、
 *    选中不变、不平移),再点日期拖一段(不平移、不关旧开新),横杠另画一条带 add;写一句、Enter 存:还是这一份,日期
 *    换了、带那句话,反馈条数不变。关掉重开,块上显示这份补认、那句话预填、没有没存的改动;在那一族买点日的作答面板里
 *    挂 old_plat(ref 相交),显示的也是这一份。最后在 cut 面板里点掉 `add`、Enter 存:那份记录没了。截图 band-cut-add.png。
 *
 * 环境变量 PATH2_E2E_SHOTS 给了目录时,截图另复制一份到那里(给人过目)。
 */

const SYMBOL = 'CRNC'
const PATTERN = 'W底'
const APP = 'new_step'
const ADDED = 'c-e2e-971'   // 预置:另一族 old_plat 上已存着的补认(第 5 条)
const GROUPING = join(REPO, 'tests/path2_web/fixtures/annotation_grouping_v1/batches')
const MAPPINGS = {
  [APP]: [
    `pattern: ${PATTERN}`, 'reference: step', 'features:', '  w-pc-3: plateau', 'notes:',
    '  old_plat: 旧平台', '  step: 阶跃', '  new_plat: 新平台', '  today: 当天(买点)', '',
  ].join('\n'),
}

let backend: Backend | null = null
/** 挑好的:第一族(新平台开口)与它的第 2 个买点日 A;另一族(阶跃和第一族不相交)与它的第一个买点日 C */
let plan: { dates: string[]; fam: HitShape[]; dayA: string; other: HitShape[]; dayC: string }

const view = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.view[key], k)
const annOf = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.ann()[key], k)
const fbOf = (page: Page, k: string) => page.evaluate(key => JSON.parse(JSON.stringify((window as any).__e2e.fb()[key] ?? null)), k)
const panel = (page: Page) => page.getByTestId('feedback-panel')
const cutPanel = (page: Page) => page.getByTestId('cut-panel')
const flushed = (page: Page) => page.evaluate(() => (window as any).__e2e.ann().flushed())
const chartOf = (st: any, sym: string) => st.charts.find((c: any) => c.symbol === sym)
const cutsOf = async (page: Page, node: string) =>
  ((chartOf(await annState(page), SYMBOL)?.annotated_cuts ?? []) as any[]).filter(c => c.node === node)
const feedbackCount = async (page: Page) => (chartOf(await annState(page), SYMBOL)?.feedback ?? []).length
/** 面板(tid 前缀 feedback / cut)里第一行 node 那一块的某一头的日期 */
const dateOf = (page: Page, tid: string, node: string, end: string) =>
  page.locator(`[data-testid="${tid}-head-date"][data-node="${node}"][data-end="${end}"]`).first()
const dayOf = (page: Page, tid: string, node: string, end: string) => dateOf(page, tid, node, end).getAttribute('data-day')
const stateOf = (page: Page, tid: string, node: string, end: string) => dateOf(page, tid, node, end).getAttribute('data-state')
/** 交易日往后挪 n 根 */
const shift = (dates: string[], d: string, n: number) => dates[dates.indexOf(d) + n]

interface ShownBar {
  node: string; start: string; end: string; startStated: boolean; endStated: boolean; mark: string | null; dashed: boolean
  drag: { line: number; block: number; point: boolean } | null; band: number; row: number
  x0: number; x1: number; y: number; bw: number
}
const barsOf = (page: Page): Promise<ShownBar[]> => page.evaluate(() => (window as any).__e2e.cutBars())
const barOf = async (page: Page, node: string, dashed = false) => (await barsOf(page)).find(b => b.node === node && b.dashed === dashed)

async function waitChart(page: Page, sym: string) {
  await expect(page.locator(`.symbol-title-bar [data-symbol="${sym}"]`)).toBeVisible()
  await expect.poll(() => page.evaluate(() =>
    ((window as any).__e2e.chartMain().getOption()?.xAxis?.[0]?.data ?? []).length)).toBeGreaterThan(100)
  await expect.poll(() => annOf(page, 'status')).toBe('ready')
}

/** 打开 CRNC 的 compare(当前 pattern 换成 W底),等 app 跑完、状态取到;返回图上的交易日。 */
async function openCompare(page: Page, day: string): Promise<string[]> {
  await routeTo(page, backend!)
  await page.goto(`/#symbol=${SYMBOL}&date=${day}`)
  await waitChart(page, SYMBOL)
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

/** 对一个买点日打开作答面板(选中那一天再按 Enter;那天已有同范围的反馈时打开的是那一条)。 */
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
const clickNode = (page: Page, node: string) => panel(page).locator(`[data-testid="feedback-node"][data-node="${node}"]`).click()

/** 选中 node 那条 band 上起止为 [s, e] 的那个事件(同点 band 上的它),返回它的编号。 */
async function selectEvent(page: Page, node: string, s: string, e: string): Promise<string> {
  const id = await page.evaluate(([n, a, b]) => {
    const e2e = (window as any).__e2e
    const dates = e2e.chartMain().getOption().xAxis[0].data as string[]
    const evs = e2e.view.effectiveAnalysis.events as any[]
    const hit = evs.find(x => x.node_id === n && dates[x.start_idx] === a && dates[x.end_idx] === b)
    if (hit) e2e.view.focusMark([hit.instance_id])
    return hit?.instance_id ?? null
  }, [node, s, e])
  expect(id, `${node} ${s}~${e} 的事件`).toBeTruthy()
  return id!
}

/** 在副图上按住一个横杠端头(相对副图容器的 x、y),往右拖 dx 像素再松手(dx 为 0 时按下就松手) */
async function dragOnSub(page: Page, x: number, y: number, dx: number) {
  // 那一行在副图的滚动容器外面时先滚进来
  await page.locator('.sub-outer').evaluate((el, yy) => {
    if (yy < el.scrollTop + 20 || yy > el.scrollTop + el.clientHeight - 20) el.scrollTop = Math.max(0, yy - el.clientHeight / 2)
  }, y)
  const box = (await page.locator('.sub-inner').boundingBox())!
  await page.mouse.move(box.x + x, box.y + y)
  await page.mouse.down()
  if (dx) {
    const n = 6
    for (let k = 1; k <= n; k++) await page.mouse.move(box.x + x + (dx * k) / n, box.y + y)
  }
  await page.mouse.up()
}

async function shot(page: Page, testInfo: TestInfo, name: string) {
  const path = testInfo.outputPath(name)
  await page.screenshot({ path, scale: 'device' })
  const dir = process.env.PATH2_E2E_SHOTS
  if (dir) {
    mkdirSync(dir, { recursive: true })
    copyFileSync(path, join(dir, name))
  }
}

/** 后端那一头:这只股票每个 hit 的四样(e2e/headShapesOf.py,训练段副本上真跑 app)。 */
function backendShapes(): HitShape[] {
  const py = process.env.PATH2_E2E_PYTHON ? [process.env.PATH2_E2E_PYTHON] : ['uv', 'run', 'python']
  const out = execFileSync(py[0], [...py.slice(1), join(HERE, 'headShapesOf.py'), APP, SYMBOL, 'step'], { cwd: REPO, encoding: 'utf8' })
  return JSON.parse(out.trim().split('\n').at(-1)!)
}

async function putFixture(b: Backend) {
  const local = (await (await fetch(`${b.base}/annotations`)).json()).fingerprint.local
  for (const f of readdirSync(GROUPING)) {
    const doc = JSON.parse(readFileSync(join(GROUPING, f), 'utf8'))
    writeFileSync(join(b.root, 'annotations', f), JSON.stringify({ ...doc, data_fingerprint: local }))
  }
}

const overlap = (a: [string, string], b: [string, string]) => a[0] <= b[1] && b[0] <= a[1]

/** 等主图停稳:主图在页面上的左边与宽度、图窗两次相隔 300 毫秒读到的一样(收起左栏之后主图会变宽,按像素点、拖 K 线之前
 *  先等它)。 */
async function chartSteady(page: Page) {
  const read = () => page.evaluate(() => {
    const r = document.querySelector('.main-chart')!.getBoundingClientRect()
    return JSON.stringify([r.left, r.width, (window as any).__e2e.chartMain().getOption().dataZoom[0]])
  })
  let last = await read()
  await expect.poll(async () => {
    await page.waitForTimeout(300)
    const now = await read()
    const same = now === last
    last = now
    return same
  }).toBe(true)
}

/** 主图视窗里、离 around 最近、横向不压在 cut 面板上的两根 K 线(隔一根):在等你拖一段时点它、拖它们。 */
async function freeBarsNear(page: Page, dates: string[], around: string): Promise<[number, number]> {
  const b = (await cutPanel(page).boundingBox())!
  const [lo, hi] = await page.evaluate(() => {
    const dz = (window as any).__e2e.chartMain().getOption().dataZoom[0]
    return [dz.startValue, dz.endValue] as [number, number]
  })
  const free = async (i: number) => { const x = await xOf(page, i); return x < b.x - 30 || x > b.x + b.width + 30 }
  const c = dates.indexOf(around)
  for (let d = 3; d < 80; d++) {
    for (const i of [c - d, c + d]) {
      if (i - 2 >= lo + 2 && i <= hi - 2 && await free(i) && await free(i - 2)) return [i - 2, i]
    }
  }
  throw new Error('视窗里要有不压在 cut 面板上的 K 线')
}

test.use({ viewport: { width: 2560, height: 1440 } })

test.describe('副图 band 上的横杠,从 band 起切法记录', () => {
  test.describe.configure({ mode: 'serial' })
  test.setTimeout(300_000)

  test.beforeAll(async () => {
    test.setTimeout(600_000)
    backend = await startBackend(undefined, MAPPINGS)
    await putFixture(backend)
    const shapes = backendShapes()
    const byStart = new Map<string, HitShape[]>()
    for (const h of shapes) byStart.set(h.start, [...(byStart.get(h.start) ?? []), h])
    const fams = [...byStart.values()]
    const fam = fams.find(f => f.length >= 3
      && new Set(f.map(h => JSON.stringify(h.nodes.step))).size === 1
      && new Set(f.map(h => h.nodes.new_plat?.[0]?.[1])).size > 1)
    expect(fam, `${SYMBOL} 上要有一族至少 3 个 hit、阶跃相同、新平台终点各不相同`).toBeTruthy()
    const step0 = fam![0].nodes.step[0]
    const other = fams.find(f => f !== fam && f.every(h => (h.nodes.step ?? []).length === 1)
      && new Set(f.map(h => JSON.stringify(h.nodes.step))).size === 1 && !overlap(f[0].nodes.step[0], step0))
    expect(other, `${SYMBOL} 上要有另一族阶跃和第一族不相交`).toBeTruthy()
    plan = { dates: [], fam: fam!, dayA: fam![1].buys[0], other: other!, dayC: other![0].buys[0] }
  })
  test.afterAll(() => stopBackend(backend))

  test('作答面板的行首画成横杠;拨过的端头加粗;拖起点端头改了块上的日期、面板没关;按下不拖也不关', async ({ page }, testInfo) => {
    plan.dates = await openCompare(page, plan.dayA)
    const [s0, e0] = plan.fam[0].nodes.step[0]
    await openOnDay(page, plan.dayA)
    await clickNode(page, 'step')
    await clickNode(page, 'new_plat')
    await page.keyboard.type('阶跃切短了')
    // 两条实线横杠在各自 node 的 band 上(上下两条 band),当前行的都能拖;两头都没动、端头不加粗
    await expect.poll(async () => (await barsOf(page)).filter(b => !b.dashed).map(b => b.node).sort()).toEqual(['new_plat', 'step'])
    const step = (await barOf(page, 'step'))!, plat = (await barOf(page, 'new_plat'))!
    expect([step.start, step.end, step.startStated, step.endStated, step.mark]).toEqual([s0, e0, false, false, null])
    expect(step.drag).not.toBeNull()
    expect(plat.drag).not.toBeNull()
    expect(step.band).not.toBe(plat.band)
    expect(step.y).not.toBe(plat.y)
    // 拨 step 的终点一根:横杠的终点跟着挪、那一头加粗
    await dateOf(page, 'feedback', 'step', 'end').click()
    await page.keyboard.press('ArrowUp')
    await expect.poll(async () => (await barOf(page, 'step'))?.end).toBe(shift(plan.dates, e0, 1))
    expect((await barOf(page, 'step'))!.endStated).toBe(true)
    // 按住起点的端头往左拖两根:块上的起点跟着变、加粗,面板开着、草稿还在
    const b1 = (await barOf(page, 'step'))!
    await dragOnSub(page, b1.x0, b1.y, -2 * b1.bw)
    await expect.poll(() => dayOf(page, 'feedback', 'step', 'start')).toBe(shift(plan.dates, s0, -2))
    expect(await stateOf(page, 'feedback', 'step', 'start')).toBe('moved')
    await expect(panel(page)).toBeVisible()
    await expect(panel(page).getByTestId('feedback-note')).toHaveValue('阶跃切短了')
    expect((await barOf(page, 'step'))!.startStated).toBe(true)
    // 在终点端头上按下不拖就松手:面板不关、日期不变、选中不变
    const sel = await view(page, 'selPath')
    const b2 = (await barOf(page, 'step'))!
    await dragOnSub(page, b2.x1, b2.y, 0)
    await expect(panel(page)).toBeVisible()
    expect(await dayOf(page, 'feedback', 'step', 'end')).toBe(shift(plan.dates, e0, 1))
    expect(await view(page, 'selPath')).toEqual(sel)
    await shot(page, testInfo, 'band-cut-bars.png')
    // 存:切法记录两头都是拨过的
    await page.keyboard.press('Enter')
    await expect(panel(page)).toHaveCount(0)
    await flushed(page)
    const cuts = await cutsOf(page, 'step')
    expect(cuts.map(c => [c.start, c.end])).toEqual([[shift(plan.dates, s0, -2), shift(plan.dates, e0, 1)]])
  })

  test('compare 里存下的切法记录画成虚线、一直画;重开那条反馈时画成实线、不重复', async ({ page }) => {
    plan.dates = await openCompare(page, plan.dayA)
    const [s0, e0] = plan.fam[0].nodes.step[0]
    await expect.poll(async () => (await barsOf(page)).map(b => [b.node, b.dashed, b.start, b.end, b.startStated, b.endStated, b.drag]))
      .toEqual([['step', true, shift(plan.dates, s0, -2), shift(plan.dates, e0, 1), true, true, null]])
    await openOnDay(page, plan.dayA)
    await expect.poll(async () => (await barsOf(page)).filter(b => b.node === 'step').map(b => [b.dashed, b.start, b.end]))
      .toEqual([[false, shift(plan.dates, s0, -2), shift(plan.dates, e0, 1)]])
    await page.keyboard.press('Escape')
    await expect(panel(page)).toHaveCount(0)
    await expect.poll(async () => (await barsOf(page)).filter(b => b.node === 'step').map(b => b.dashed)).toEqual([true])
  })

  test('副图 band 上选中一个事件拖一头、写一句,存出不挂反馈的切法记录;之后反馈里挂同一 node 显示的是这一份', async ({ page }, testInfo) => {
    plan.dates = await openCompare(page, plan.dayC)
    const [s, e] = plan.other[0].nodes.step[0]
    const fbBefore = await feedbackCount(page)
    await selectEvent(page, 'step', s, e)
    await page.keyboard.press('Enter')
    await expect(cutPanel(page)).toBeVisible()
    await expect(panel(page)).toHaveCount(0)
    expect([await dayOf(page, 'cut', 'step', 'start'), await dayOf(page, 'cut', 'step', 'end')]).toEqual([s, e])
    await expect(cutPanel(page).locator('[data-testid="cut-head-add"]')).toHaveCount(0)      // band 上不新补认
    // 这一块还什么都没说:save 灰、悬停写缺什么(拨过一头才能点)
    await expect(cutPanel(page).getByTestId('cut-save')).toBeDisabled()
    await expect(cutPanel(page).getByTestId('cut-save')).toHaveAttribute('title', /^cannot save yet: move or agree at least one end/)
    // 块画成能拖的实线横杠;按住终点的端头往右拖一根
    await expect.poll(async () => (await barsOf(page)).filter(b => !b.dashed && b.start === s).length).toBe(1)
    const b = (await barsOf(page)).find(x => !x.dashed && x.start === s)!
    expect(b.drag).not.toBeNull()
    await dragOnSub(page, b.x1, b.y, b.bw)
    await expect.poll(() => dayOf(page, 'cut', 'step', 'end')).toBe(shift(plan.dates, e, 1))
    expect(await stateOf(page, 'cut', 'step', 'end')).toBe('moved')
    await expect(cutPanel(page)).toBeVisible()
    await expect(cutPanel(page).getByTestId('cut-save')).toBeEnabled()
    // cancel:关掉、不存;重新打开还是 app 切的,再拨一次
    await cutPanel(page).getByTestId('cut-cancel').click()
    await expect(cutPanel(page)).toHaveCount(0)
    expect(await cutsOf(page, 'step')).toHaveLength(1)
    await selectEvent(page, 'step', s, e)
    await page.keyboard.press('Enter')
    await expect.poll(() => dayOf(page, 'cut', 'step', 'end')).toBe(e)
    await cutPanel(page).locator('[data-testid="cut-head-date"][data-end="end"]').click()
    await page.keyboard.press('ArrowUp')
    await expect.poll(() => dayOf(page, 'cut', 'step', 'end')).toBe(shift(plan.dates, e, 1))
    // 写一句,Enter 存
    await cutPanel(page).getByTestId('cut-note').click()
    await page.keyboard.type('阶跃其实多走了一天')
    await shot(page, testInfo, 'band-cut-panel.png')
    await page.keyboard.press('Enter')
    await expect(cutPanel(page)).toHaveCount(0)
    await flushed(page)
    const cuts = await cutsOf(page, 'step')
    expect(cuts).toHaveLength(2)
    const rec = cuts.find(c => c.seen[0][0] === s)!
    const { id: _id, ...rest } = rec
    expect(rest).toEqual({ pattern: PATTERN, app_id: APP, app_ver: rest.app_ver, node: 'step', seen: [[s, e]],
                           end: shift(plan.dates, e, 1), ref: [s, e], note: '阶跃其实多走了一天' })
    expect(await feedbackCount(page)).toBe(fbBefore)
    // 之后在那一族的买点日写反馈、挂 step:块上显示的就是这一份
    await openOnDay(page, plan.dayC)
    await clickNode(page, 'step')
    await expect.poll(() => dayOf(page, 'feedback', 'step', 'end')).toBe(shift(plan.dates, e, 1))
    expect(await stateOf(page, 'feedback', 'step', 'end')).toBe('moved')
    expect(await stateOf(page, 'feedback', 'step', 'start')).toBe('app')
    await page.keyboard.type('这一处买早了')
    await page.keyboard.press('Enter')
    await expect(panel(page)).toHaveCount(0)
    await flushed(page)
    expect(await cutsOf(page, 'step')).toHaveLength(2)
  })

  test('开口端:band 上对一个新平台事件拨的终点,整族作答面板的块上显示的是同一天、拨过', async ({ page }) => {
    plan.dates = await openCompare(page, plan.dayA)
    const [ps, pe] = plan.fam[0].nodes.new_plat[0]
    await selectEvent(page, 'new_plat', ps, pe)
    await page.keyboard.press('Enter')
    await expect(cutPanel(page)).toBeVisible()
    await dateOf(page, 'cut', 'new_plat', 'end').click()
    await page.keyboard.press('ArrowUp')
    await expect.poll(() => dayOf(page, 'cut', 'new_plat', 'end')).toBe(shift(plan.dates, pe, 1))
    await page.keyboard.press('Enter')
    await expect(cutPanel(page)).toHaveCount(0)
    await flushed(page)
    await page.evaluate(i => (window as any).__e2e.view.clickFamilyLine(`hits@${i}`), plan.dates.indexOf(plan.fam[0].start))
    await page.keyboard.press('Enter')
    await expect(panel(page)).toHaveAttribute('data-target', 'family')
    await clickNode(page, 'new_plat')
    await expect.poll(() => dayOf(page, 'feedback', 'new_plat', 'end')).toBe(shift(plan.dates, pe, 1))
    expect(await stateOf(page, 'feedback', 'new_plat', 'end')).toBe('moved')
    expect(await dayOf(page, 'feedback', 'new_plat', 'start')).toBe(ps)
    await page.keyboard.press('Escape')
    expect(await cutsOf(page, 'new_plat')).toHaveLength(1)
  })

  test('副图 band 上已存着的补认:add 亮着、日期在;点日期重新在主图上拖一段、写一句存回这一份;重开、反馈行首里显示的都是这一份;点掉存后没了', async ({ page }, testInfo) => {
    // 预置这份补认(到这一条才写,前几条画的虚线横杠里不该有它):另一族 old_plat 上,ref 照那一族的基准 event 起止,
    // 日期取它这一段的终点那一天
    const [os, oe] = plan.other[0].nodes.old_plat[0]
    const r = await fetch(`${backend!.base}/annotations/batch`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ ops: [{
        kind: 'annotated_cut', id: ADDED, base: null, value: { id: ADDED, symbol: SYMBOL, pattern: PATTERN, app_id: APP,
          app_ver: 'old-ver', node: 'old_plat', seen: [], start: oe, end: oe, add: true, ref: plan.other[0].refs[0] } }] }) })
    expect(r.status, await r.clone().text()).toBe(200)
    plan.dates = await openCompare(page, plan.dayC)
    const dates = plan.dates
    // 收起左栏:它的列表异步加载,到了会把主图挤动;下面要按像素点、拖 K 线
    await page.keyboard.press('Shift+L')
    await expect(page.getByTestId('left-clip')).toBeHidden()
    const fbBefore = await feedbackCount(page)
    await selectEvent(page, 'old_plat', os, oe)
    await page.keyboard.press('Enter')
    await expect(cutPanel(page)).toBeVisible()
    // 块的 ref 是这一族的基准 event 起止:按形状认出预置的那份补认
    const blockRef = await page.evaluate(() => (window as any).__e2e.bc().draft.lines[0].nodes[0].ref ?? null)
    expect(blockRef).toEqual(plan.other[0].refs[0])
    const add = cutPanel(page).locator('[data-testid="cut-head-add"][data-node="old_plat"]')
    const shown = cutPanel(page).locator('[data-testid="cut-head-add-dates"][data-node="old_plat"]')
    await expect(add).toHaveAttribute('data-on', 'true')
    await expect(shown).toHaveText(oe.slice(5))
    expect(await add.getAttribute('title')).toBe('add: one old_plat should be here. Click again to take it back')
    // 点日期重新等:显示栏认这一层;Esc 只退出等待,补认留着、日期不变,面板不关
    await shown.click()
    await expect(add).toHaveAttribute('data-waiting', 'true')
    await expect(page.getByTestId('sel-esc')).toHaveAttribute('title', 'Esc: stop waiting for a drag on the chart')
    await expect(page.getByTestId('sel-feedback'))
      .toHaveAttribute('title', 'close the cut panel (Esc twice: the first only stops waiting for a drag on the chart)')
    await page.keyboard.press('Escape')
    await expect(add).toHaveAttribute('data-waiting', 'false')
    await expect(add).toHaveAttribute('data-on', 'true')
    await expect(shown).toHaveText(oe.slice(5))
    await expect(cutPanel(page)).toBeVisible()
    await expect(page.getByTestId('sel-esc')).toHaveAttribute('title', 'Esc: close the cut panel')
    // 再点日期、在主图上点一根 = 一天:面板不关、选中不变、不关旧开新、不平移
    await shown.click()
    await expect(add).toHaveAttribute('data-waiting', 'true')
    const sel = await view(page, 'selPath')
    const opens = await page.evaluate(() => (window as any).__e2e.bc().opens)
    const zoomNow = () => page.evaluate(() => JSON.stringify((window as any).__e2e.chartMain().getOption().dataZoom[0]))
    await chartSteady(page)
    const zoom = await zoomNow()
    const [i0, i1] = await freeBarsNear(page, dates, plan.dayC)
    const y = await klineY(page)
    await page.mouse.click(await xOf(page, i1), y)
    await expect(shown).toHaveText(dates[i1].slice(5))
    await expect(add).toHaveAttribute('data-waiting', 'false')
    await expect(cutPanel(page)).toBeVisible()
    expect(await view(page, 'selPath')).toEqual(sel)
    expect(await zoomNow(), '点一根不平移').toBe(zoom)
    // 再点日期拖一段:日期换成这一段,不平移
    await shown.click()
    await expect(add).toHaveAttribute('data-waiting', 'true')
    expect(await zoomNow(), '点补认的日期不平移').toBe(zoom)
    await chartSteady(page)
    await drag(page, await xOf(page, i0), y, await xOf(page, i1), y)
    expect(await zoomNow(), '拖一段不平移').toBe(zoom)
    await expect(shown).toHaveText(`${dates[i0].slice(5)}→${dates[i1].slice(5)}`)
    await expect(cutPanel(page)).toBeVisible()
    expect(await page.evaluate(() => (window as any).__e2e.bc().opens)).toBe(opens)
    // 横杠另画一条带 add
    await expect.poll(async () => (await barsOf(page)).filter(b => b.mark === 'add' && !b.dashed).map(b => [b.node, b.start, b.end]))
      .toEqual([['old_plat', dates[i0], dates[i1]]])
    // 写一句,Enter 存:还是这一份,日期换了、带那句话
    await cutPanel(page).getByTestId('cut-note').click()
    await page.keyboard.type('旧平台前该有一段')
    await shot(page, testInfo, 'band-cut-add.png')
    await page.keyboard.press('Enter')
    await expect(cutPanel(page)).toHaveCount(0)
    await flushed(page)
    // 版本换成当前版(重拖日期时取的),ref 不变
    const ver = await page.evaluate(() => (window as any).__e2e.view.linkedRun.scan.app_ver)
    expect(await cutsOf(page, 'old_plat')).toEqual([{ id: ADDED, pattern: PATTERN, app_id: APP, app_ver: ver,
      node: 'old_plat', seen: [], start: dates[i0], end: dates[i1], add: true, ref: blockRef, note: '旧平台前该有一段' }])
    expect(await feedbackCount(page)).toBe(fbBefore)
    // 关掉重开同一次形状:块上显示这份补认,那句话预填,没有没存的改动
    await selectEvent(page, 'old_plat', os, oe)
    await page.keyboard.press('Enter')
    await expect(cutPanel(page)).toBeVisible()
    await expect(add).toHaveAttribute('data-on', 'true')
    await expect(shown).toHaveText(`${dates[i0].slice(5)}→${dates[i1].slice(5)}`)
    await expect(cutPanel(page).getByTestId('cut-note')).toHaveValue('旧平台前该有一段')
    await expect(cutPanel(page).getByTestId('cut-unsaved')).toHaveCount(0)
    await page.keyboard.press('Escape')
    await expect(cutPanel(page)).toHaveCount(0)
    // 那一族买点日的作答面板里挂 old_plat(ref 相交):显示的也是这一份
    await openOnDay(page, plan.dayC)
    await clickNode(page, 'old_plat')
    await expect(panel(page).locator('[data-testid="feedback-head-add"][data-node="old_plat"]')).toHaveAttribute('data-on', 'true')
    await expect(panel(page).locator('[data-testid="feedback-head-add-dates"][data-node="old_plat"]'))
      .toHaveText(`${dates[i0].slice(5)}→${dates[i1].slice(5)}`)
    for (let k = 0; k < 3 && await panel(page).count(); k++) await page.keyboard.press('Escape')
    await expect(panel(page)).toHaveCount(0)
    // 回到 cut 面板点掉 add、Enter 存:那份记录没了
    await selectEvent(page, 'old_plat', os, oe)
    await page.keyboard.press('Enter')
    await expect(cutPanel(page)).toBeVisible()
    await add.click()
    await expect(add).toHaveAttribute('data-on', 'false')
    await expect(shown).toHaveCount(0)
    await page.keyboard.press('Enter')
    await expect(cutPanel(page)).toHaveCount(0)
    await flushed(page)
    expect(await cutsOf(page, 'old_plat')).toEqual([])
  })
})
