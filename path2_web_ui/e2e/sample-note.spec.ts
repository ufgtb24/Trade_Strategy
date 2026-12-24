import { test, expect, type Locator, type Page, type TestInfo } from '@playwright/test'
import { execFileSync } from 'node:child_process'
import { copyFileSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { HERE, REPO, annState, drag, klineY, routeTo, startBackend, stopBackend, xOf, type Backend } from './annotateHelpers'
import { candidateShapes, hitShapes, type HitShape } from '../src/annotate/lineHeads'

/**
 * 正样本的 note 接新编辑器(原子反馈 spec 第 8 节;第 1 节「一个组件三处用」;第 3 节「同一次形状同一 node 只存一份」;
 * D14、D15)。临时后端加临时标注目录,现成的 app new_step 加一份手写的 mapping(同 e2e/feedback-cuts.spec.ts),
 * 股票 CRNC;日子不写死:开始前由后端那一头(e2e/headShapesOf.py)取出每个 hit 的四样,挑一族阶跃相同的至少两个
 * hit,A、B 是它们的买点日(同一次形状)。写只写在临时标注目录里。
 *
 * 预置(经后端保存接口写,和页面同一个校验):CRNC 上另一族的两个买点日各一条反馈,共享 i-e2e-80 的一行
 * 「阶跃太短，【缩量横盘】」(整行挑来的源头)。
 *
 * 覆盖(串行,后一条用前一条存下的):
 * 1. 反馈里拨、正样本里接着拨,是同一份切法记录:A 的反馈里给 step 的终点拨两根存下;在 B 放正样本,样本页的 note
 *    没有现象时段按钮(挂 node 之前、拨过之后都没有)、node 按钮是拓扑里的全部 node;挂 step,块上显示的就是那一份(终点拨过);写字、标原子、起点
 *    拨一根,Enter 存。存下的样本 lines、派生的 note 对;切法记录仍只有一份、编号不变、两头都在;重开 A 的反馈,块上
 *    两头都是拨过的。焦点在样本行首的日期上时 Delete 不删样本、PageDown 不换股、Enter 不开反馈面板。截图
 *    sample-note-panel.png;
 * 2. 整行挑来是复制:在样本里打字,提示列表里挑那一行(悬停写 copied),再按 Enter 直接存、不问 all / only this;存下的
 *    那一行只记出处 from、不带共享标识,两条源头反馈不动;改了字照样直接存;
 * 3. Esc 逐层退:另起一行打字弹出提示,Esc 先收起提示(字还在),再按 Esc 丢掉没存的改动(新起的那一行也没了)、
 *    焦点离开这一块、样本还选着;
 *    有没存的字时:点图上空白、点亮工具再按 Esc 都不丢(样本还选着,Esc 先熄工具);random 换图、画新框、放新样本、删它、图上按 Esc 先问一声,不要就都不动;←/→ 走开它还选着。
 *    截图 sample-note-unsaved.png(整页);
 * 4. annotate 下:存下的行首照样显示、拨不动,node 按钮只有行首挂着的(没有可挂的 node);只改字照样能存,行首与切法
 *    记录不变;
 * 5. 行首的 add(票 26:补认只在正样本行首的 none 块上补):在没买到、也没有候选的那天放正样本,挂 new_plat(none
 *    块)和 today(买点 node):new_plat 有 add、today 没有;点 add,在主图上拖一段,日期给它、焦点还回原话,Enter 存成
 *    带起止的补认(和样本同一批写);再点 add 点掉、存:那份记录没了。截图 sample-note-add.png。
 * 6. 已存着的补认(预置一份以前补的、new_plat 上、ref 照 B 那一次的基准 event 起止、记下的样本日是 A——同一次形状
 *    上另一个样本说的):B 的正样本上存下的 step 块(有事件)没有 add;`+line` 另起一行挂 new_plat,块现在有事件,按同一次形状
 *    认,add 亮着、日期是存着的;点掉、存:那份记录没了。
 * 7. 补认各说各的(票 28:按形状或样本日认):另两个不买、也没有候选的日子各放一个正样本;第一个挂 step、补认、拖一段、
 *    存(记下样本日、不带 ref);第二个挂 step,块上 add 不亮、不带第一个的日期;第二个自己补一段不相交的日子,存得下;
 *    重新选中两个样本,各显示各的。
 * 8. 拿掉重挂(票 28):预置一个正样本(另一族的买点日),行首存的是当时的 none 块,补认不带 ref、记下这个样本日;
 *    打开时 add 亮着;把 step 从行首拿掉再挂上,块按当前版重取(这里认出了形状、带上基准 event 起止),add 照样亮着、
 *    日期在;点掉、存:那份记录没了。
 * 断言里的记录都在刷新后对后端重放出的标注做,并确认没有被拒的批次。
 *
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
const SRC_A = 'f-e2e-961', SRC_B = 'f-e2e-962'
const ADDED = 'c-e2e-963'   // 预置:B 那一次 new_plat 上、以前补的一份补认(第 6 条)
const SHARED = 'i-e2e-80'
const SRC_BODY = ['阶跃太短，', { atom: '缩量横盘' }]

let backend: Backend | null = null
/** 挑好的:A、B 两个买点日(同一族、阶跃相同),这一族的四样,源头反馈的两个日子 */
let plan: { dates: string[]; dayA: string; dayB: string; fam: HitShape[]; srcDays: [string, string] }
/** 第 1 条存下的样本编号、切法记录编号 */
let made: { sample: string; cut: string } = { sample: '', cut: '' }

const view = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.view[key], k)
const annOf = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.ann()[key], k)
const fbOf = (page: Page, k: string) => page.evaluate(key => JSON.parse(JSON.stringify((window as any).__e2e.fb()[key] ?? null)), k)
const snOf = (page: Page, k: string) => page.evaluate(key => JSON.parse(JSON.stringify((window as any).__e2e.sn()[key] ?? null)), k)
const fbPanel = (page: Page) => page.getByTestId('feedback-panel')
const smp = (page: Page) => page.getByTestId('sample-panel')
const flushed = (page: Page) => page.evaluate(() => (window as any).__e2e.ann().flushed())
const chartOf = (st: any) => st.charts.find((c: any) => c.symbol === SYMBOL)
const cutsOf = async (page: Page, node: string) => ((chartOf(await annState(page))?.annotated_cuts ?? []) as any[])
  .filter(c => c.node === node)
const sampleById = async (page: Page, id: string) => (chartOf(await annState(page))?.samples ?? []).find((s: any) => s.id === id)
const fbDate = (page: Page, node: string, end: string) => fbPanel(page)
  .locator(`[data-testid="feedback-head-date"][data-node="${node}"][data-end="${end}"]`).first()
const smpDate = (page: Page, node: string, end: string) => smp(page)
  .locator(`[data-testid="sample-head-date"][data-node="${node}"][data-end="${end}"]`).first()
const smpNote = (page: Page, k = 0) => smp(page).getByTestId('sample-note').nth(k)
const hints = (page: Page) => smp(page).getByTestId('sample-hint')
const dayOf = (l: Locator) => l.getAttribute('data-day')
const stateOf = (l: Locator) => l.getAttribute('data-state')
const shift = (dates: string[], d: string, n: number) => dates[dates.indexOf(d) + n]
const textOf = (body: any[]) => body.map(e => (typeof e === 'string' ? e : e.atom)).join('')

async function waitChart(page: Page) {
  await expect(page.locator(`.symbol-title-bar [data-symbol="${SYMBOL}"]`)).toBeVisible()
  await expect.poll(() => page.evaluate(() =>
    ((window as any).__e2e.chartMain().getOption()?.xAxis?.[0]?.data ?? []).length)).toBeGreaterThan(100)
  await expect.poll(() => annOf(page, 'status')).toBe('ready')
}

async function pickPattern(page: Page) {
  if ((await annOf(page, 'currentPattern')) === PATTERN) return
  await page.getByTestId('top-pattern-button').click()
  await page.locator(`[data-testid="top-pattern-option"][data-name="${PATTERN}"]`).click()
  await expect.poll(() => annOf(page, 'currentPattern')).toBe(PATTERN)
}

/** 打开 CRNC 的 compare(当前 pattern 换成 W底),等 app 跑完、状态取到;返回图上的交易日。 */
async function openCompare(page: Page, day: string): Promise<string[]> {
  await routeTo(page, backend!)
  await page.goto('about:blank')                     // 整页重新打开:同一页里只改 # 时直达链接会在之后把档位换回 annotate
  await page.goto(`/#symbol=${SYMBOL}&date=${day}`)
  await waitChart(page)
  await pickPattern(page)
  if ((await view(page, 'mode')) !== 'compare') {
    await page.getByTestId('mode-compare').click()
    await expect.poll(() => view(page, 'mode')).toBe('compare')
  }
  await expect.poll(() => page.evaluate(() => (window as any).__e2e.view.linkedRun?.symbol ?? null), { timeout: 120_000 })
    .toBe(SYMBOL)
  await expect.poll(() => fbOf(page, 'loading'), { timeout: 120_000 }).toBe(false)
  return page.evaluate(() => (window as any).__e2e.chartMain().getOption().xAxis[0].data as string[])
}

/** 对一个买点日打开反馈面板(选中那一天再按 Enter)。 */
async function openOnDay(page: Page, day: string) {
  // 图上的 hit 行画好了才点(刷新、换档后 app 重跑,副图要等一会儿)
  const famOf = (d: string) => page.evaluate((d) => {
    const e2e = (window as any).__e2e
    const i = (e2e.chartMain().getOption().xAxis[0].data as string[]).indexOf(d)
    const fam = e2e.chartSub().getOption()?.series?.find((s: any) => s.name === 'bracket-lines')
      ?.data.find((x: any) => (x.buy_days ?? []).includes(i))
    return fam ? { i, family: fam.family_start as number } : null
  }, d)
  await expect.poll(() => famOf(day), { timeout: 60_000 }).not.toBeNull()
  const at = (await famOf(day))!
  await page.evaluate(({ i, family }) => (window as any).__e2e.view.clickBuyDay(`hits@${family}`, i), at)
  await expect(fbPanel(page)).toHaveCount(0)
  await page.keyboard.press('Enter')
  await expect(fbPanel(page)).toBeVisible()
}

/** 选中一个样本(侧栏翻到 selection 页,样本页出来)。 */
async function selectSample(page: Page, id: string) {
  await page.evaluate(x => (window as any).__e2e.ann().selectSample(x), id)
  await page.getByTestId('annotation-tab-selection').click()
  await expect(smp(page)).toBeVisible()
}

/** 等都存完、没有被拒的批次。 */
async function saved(page: Page) {
  await flushed(page)
  expect(await annOf(page, 'saveError')).toBeNull()
}

/** 把光标(或选区)放到样本 note 第 k 行的 [s, e) */
const select = (page: Page, s: number, e = s, k = 0) => page.evaluate(([s, e, k]) => {
  const ta = document.querySelectorAll<HTMLTextAreaElement>('[data-testid="sample-note"]')[k]
  ta.focus()
  ta.setSelectionRange(s, e)
}, [s, e, k] as const)

async function shot(page: Page, testInfo: TestInfo, name: string) {
  const path = testInfo.outputPath(name)
  await smp(page).screenshot({ path, scale: 'device' })
  const dir = process.env.PATH2_E2E_SHOTS
  if (dir) {
    mkdirSync(dir, { recursive: true })
    copyFileSync(path, join(dir, name))
  }
}

/** 眼下这只股票当前版的现算结果:每个 hit 的四样、候选的四样、图上的交易日。 */
async function currentShapes(page: Page): Promise<{ hits: HitShape[]; cands: HitShape[]; dates: string[] }> {
  const got = await page.evaluate(() => {
    const v = (window as any).__e2e.view
    return JSON.parse(JSON.stringify({ a: v.effectiveAnalysis, endNode: v.endNode, barDates: v.barDates }))
  })
  const dates = got.barDates as string[]
  return { hits: hitShapes(got.a.hits, got.a.events, got.endNode, dates, 'step'),
           cands: candidateShapes(got.a.hits, got.a.events, got.endNode, dates, 'step'), dates }
}

/** 不买、也没有候选的日子(离图的首尾、离 B 那一次都远一点;第 5 条取第一个,第 7 条取后面的),按先后。 */
async function missDays(page: Page): Promise<string[]> {
  const { hits, cands, dates } = await currentShapes(page)
  const busy = new Set([...hits, ...cands].flatMap(h => h.buys))
  const near = dates.indexOf(plan.dayB)
  return dates.filter((d, i) => i > 40 && i < dates.length - 40 && !busy.has(d) && Math.abs(i - near) > 60)
}

/** 在 day 附近、视窗里拖一段(从 day 往前 back 根起,拖 2 根);返回拖出的起止。 */
async function dragNear(page: Page, dates: string[], day: string, back: number): Promise<[string, string]> {
  const [lo, hi] = await page.evaluate(() => {
    const dz = (window as any).__e2e.chartMain().getOption().dataZoom[0]
    return [dz.startValue, dz.endValue] as [number, number]
  })
  const from = Math.min(Math.max(dates.indexOf(day) - back, lo + 2), hi - 4)
  const y = await klineY(page)
  await drag(page, await xOf(page, from), y, await xOf(page, from + 2), y)
  return [dates[from], dates[from + 2]]
}

/** 后端那一头:这只股票每个 hit 的四样(e2e/headShapesOf.py,训练段副本上真跑 app)。 */
function backendShapes(): HitShape[] {
  const py = process.env.PATH2_E2E_PYTHON ? [process.env.PATH2_E2E_PYTHON] : ['uv', 'run', 'python']
  const out = execFileSync(py[0], [...py.slice(1), join(HERE, 'headShapesOf.py'), APP, SYMBOL, 'step'], { cwd: REPO, encoding: 'utf8' })
  return JSON.parse(out.trim().split('\n').at(-1)!)
}

async function postOps(b: Backend, ops: any[]) {
  const r = await fetch(`${b.base}/annotations/batch`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ ops }),
  })
  expect(r.status, await r.clone().text()).toBe(200)
}

/** 源头反馈:一行一行写、共享 SHARED 的那一行(note 由 lines 派生;新建必带的基准 event 起止只取个合规的形状)。 */
function seed(id: string, day: string) {
  const lines = [{ body: SRC_BODY, issue: SHARED }]
  return { kind: 'feedback', id, base: null, value: {
    id, symbol: SYMBOL, pattern: PATTERN, app_id: APP, app_ver: 'v0', source: 'picked', start: day, end: day, target: 'point',
    reference: { node: 'step', spans: [[day, day]] }, note: textOf(SRC_BODY), lines } }
}

async function putFixture(b: Backend) {
  const local = (await (await fetch(`${b.base}/annotations`)).json()).fingerprint.local
  for (const f of readdirSync(GROUPING)) {
    const doc = JSON.parse(readFileSync(join(GROUPING, f), 'utf8'))
    writeFileSync(join(b.root, 'annotations', f), JSON.stringify({ ...doc, data_fingerprint: local }))
  }
}

test.use({ viewport: { width: 2560, height: 1440 } })

test.describe('正样本的 note 接新编辑器(new_step + 手写 mapping,CRNC)', () => {
  test.describe.configure({ mode: 'serial' })
  test.setTimeout(300_000)

  test.beforeAll(async () => {
    test.setTimeout(600_000)
    backend = await startBackend(undefined, { [APP]: MAPPING })
    await putFixture(backend)
    const shapes = backendShapes()
    const byStart = new Map<string, HitShape[]>()
    for (const h of shapes) byStart.set(h.start, [...(byStart.get(h.start) ?? []), h])
    const fams = [...byStart.values()]
    const fam = fams.find(f => f.length >= 2 && new Set(f.map(h => JSON.stringify(h.nodes.step))).size === 1
      && f[0].buys[0] !== f[1].buys[0])
    expect(fam, `${SYMBOL} 上 ${APP} 要有一族至少 2 个 hit、阶跃相同`).toBeTruthy()
    // 源头反馈放在别的族的两个买点日上(和 A、B 的阶跃不相交,免得挂上的 step 认到别处)
    const other = shapes.filter(h => !fam!.includes(h)).flatMap(h => h.buys)
    expect(other.length, `${SYMBOL} 上除了这一族还要有两个买点日`).toBeGreaterThanOrEqual(2)
    plan = { dates: [], dayA: fam![0].buys[0], dayB: fam![1].buys[0], fam: fam!, srcDays: [other[0], other.at(-1)!] }
    const [ps, pe] = plan.fam[1].nodes.new_plat[0]
    const added = { kind: 'annotated_cut', id: ADDED, base: null, value: { id: ADDED, symbol: SYMBOL, pattern: PATTERN,
      app_id: APP, app_ver: 'v0', node: 'new_plat', seen: [], start: ps, end: pe, add: true, ref: plan.fam[1].refs[0],
      sample_date: plan.dayA } }
    await postOps(backend, [seed(SRC_A, plan.srcDays[0]), seed(SRC_B, plan.srcDays[1]), added])
  })
  test.afterAll(() => { stopBackend(backend); backend = null })

  test('反馈里拨、正样本里接着拨是同一份切法记录;没有现象时段按钮;焦点在行首日期上时全局快捷键不生效', async ({ page }, testInfo) => {
    plan.dates = await openCompare(page, plan.dayA)
    const [s0, e0] = plan.fam[0].nodes.step[0]
    // A 的反馈:step 终点拨两根
    await openOnDay(page, plan.dayA)
    await fbPanel(page).locator('[data-testid="feedback-node"][data-node="step"]').click()
    await page.keyboard.type('阶跃终点晚两天')
    await fbDate(page, 'step', 'end').click()
    await page.keyboard.press('ArrowUp')
    await page.keyboard.press('ArrowUp')
    await expect.poll(() => dayOf(fbDate(page, 'step', 'end'))).toBe(shift(plan.dates, e0, 2))
    await page.keyboard.press('Enter')
    await expect(fbPanel(page)).toHaveCount(0)
    await saved(page)
    const [cut] = await cutsOf(page, 'step')
    expect([cut.start, cut.end]).toEqual([undefined, shift(plan.dates, e0, 2)])

    // B 放正样本:样本页的 note 是新编辑器
    const sid = await page.evaluate(([s, d]) => (window as any).__e2e.ann().placeSample(s, d), [SYMBOL, plan.dayB])
    await selectSample(page, sid)
    await expect(smp(page).locator('[data-testid*="stretch"]')).toHaveCount(0)              // 没有现象时段按钮
    const topo = await page.evaluate(() => (window as any).__e2e.view.effectivePattern.topology.nodes.map((n: any) => n.node_id))
    expect(await smp(page).getByTestId('sample-node').evaluateAll(els => els.map(e => e.getAttribute('data-node'))))
      .toEqual(topo)
    // 挂 step:块显示的就是 A 上拨的那一份(终点拨过)
    await smp(page).locator('[data-testid="sample-node"][data-node="step"]').click()
    const start = smpDate(page, 'step', 'start'), end = smpDate(page, 'step', 'end')
    expect([await dayOf(start), await stateOf(start), await dayOf(end), await stateOf(end)])
      .toEqual([s0, 'app', shift(plan.dates, e0, 2), 'moved'])
    // 挂了行首、一个字都没写:save 灰、悬停写缺什么;写了字就能点
    await expect(smp(page).getByTestId('sample-note-save')).toBeDisabled()
    await expect(smp(page).getByTestId('sample-note-save')).toHaveAttribute('title', /^cannot save yet: a line has a 行首/)
    // 写字、标原子、起点拨一根
    expect(await page.evaluate(() => document.activeElement?.getAttribute('data-testid'))).toBe('sample-note')
    await page.keyboard.type('放量阶跃，起点早一天')
    await expect(smp(page).getByTestId('sample-note-save')).toBeEnabled()
    await select(page, 0, 4)
    await smp(page).getByTestId('sample-mark').click()
    await expect(smp(page).getByTestId('sample-atom')).toHaveAttribute('data-atom', '放量阶跃')
    await start.click()
    await page.keyboard.press('ArrowDown')
    await expect.poll(() => dayOf(start)).toBe(shift(plan.dates, s0, -1))
    await expect(smp(page).getByTestId('sample-note-unsaved')).toBeVisible()
    await expect(smp(page).locator('[data-testid*="stretch"]')).toHaveCount(0)              // 拨过的块上也没有
    // 焦点在行首日期上:Delete 不删样本、PageDown 不换股、Enter 是存(不开反馈面板)
    await page.keyboard.press('Delete')
    await page.keyboard.press('PageDown')
    expect([await view(page, 'symbol'), await annOf(page, 'selectedSampleId')]).toEqual([SYMBOL, sid])
    await shot(page, testInfo, 'sample-note-panel.png')
    await page.keyboard.press('Enter')
    await expect(fbPanel(page)).toHaveCount(0)
    await saved(page)
    await expect(smp(page).getByTestId('sample-note-foot')).toHaveCount(0)
    made = { sample: sid, cut: cut.id }

    // 刷新后对后端重放出的标注核对
    await page.reload()
    await waitChart(page)
    const rec = await sampleById(page, sid)
    expect(rec.lines).toHaveLength(1)
    expect(rec.lines[0].body).toEqual([{ atom: '放量阶跃' }, '，起点早一天'])
    expect(rec.lines[0].nodes.map((b: any) => b.node)).toEqual(['step'])
    expect(rec.lines[0].nodes[0].seen).toEqual(plan.fam[1].nodes.step)
    expect(['issue' in rec.lines[0], 'stretch' in rec.lines[0]]).toEqual([false, false])
    expect(rec.note).toBe('放量阶跃，起点早一天')
    const cuts = await cutsOf(page, 'step')
    expect(cuts.map(c => [c.id, c.start, c.end])).toEqual([[cut.id, shift(plan.dates, s0, -1), shift(plan.dates, e0, 2)]])
    // 重开 A 的反馈:两头都是拨过的(样本上拨的起点也在)
    await openCompare(page, plan.dayA)
    await openOnDay(page, plan.dayA)
    expect([await dayOf(fbDate(page, 'step', 'start')), await stateOf(fbDate(page, 'step', 'start')),
            await dayOf(fbDate(page, 'step', 'end')), await stateOf(fbDate(page, 'step', 'end'))])
      .toEqual([shift(plan.dates, s0, -1), 'moved', shift(plan.dates, e0, 2), 'moved'])
  })

  test('整行挑来是复制:只记出处、不带共享标识,存的时候不问 all / only this,源头反馈不动', async ({ page }) => {
    plan.dates = await openCompare(page, plan.dayB)
    await selectSample(page, made.sample)
    const ta = smpNote(page)
    await ta.click()
    await page.keyboard.press('End')
    await page.keyboard.press('Shift+Enter')
    await page.keyboard.type('阶跃太')
    const line = smp(page).locator('[data-testid="sample-hint"][data-kind="line"]')
    await expect(line.first()).toBeVisible()
    await expect(line.first()).toHaveAttribute('title', /^line: the whole line, copied here/)
    await line.first().click()
    await expect(smpNote(page, 1)).toHaveValue(textOf(SRC_BODY))
    await page.keyboard.press('Enter')
    await saved(page)
    await expect(page.getByTestId('feedback-share')).toHaveCount(0)
    await expect(smp(page).getByTestId('sample-note-foot')).toHaveCount(0)
    // 改字:照样直接存
    await smpNote(page, 1).click()
    await page.keyboard.press('End')
    await page.keyboard.type('了')
    await expect(hints(page)).toHaveCount(0)
    await page.keyboard.press('Enter')
    await saved(page)
    await page.reload()
    await waitChart(page)
    const rec = await sampleById(page, made.sample)
    expect(rec.lines).toHaveLength(2)
    expect(rec.lines[1]).toEqual({ body: [...SRC_BODY, '了'], from: expect.stringMatching(/^f-e2e-96[12]$/) })
    expect(rec.note).toBe(`放量阶跃，起点早一天\n${textOf(SRC_BODY)}了`)
    const fbs = (chartOf(await annState(page)).feedback as any[]).filter(f => [SRC_A, SRC_B].includes(f.id))
    expect(fbs.map(f => f.lines)).toEqual([[{ body: SRC_BODY, issue: SHARED }], [{ body: SRC_BODY, issue: SHARED }]])
  })

  test('Esc 逐层退:先收起提示,再丢掉没存的改动、焦点离开', async ({ page }) => {
    await openCompare(page, plan.dayB)
    await selectSample(page, made.sample)
    await smpNote(page, 1).click()
    await page.keyboard.press('End')
    await page.keyboard.press('Shift+Enter')
    await page.keyboard.type('阶跃太')
    await expect(hints(page).first()).toBeVisible()
    await page.keyboard.press('Escape')
    await expect(hints(page)).toHaveCount(0)
    await expect(smpNote(page, 2)).toHaveValue('阶跃太')
    await expect(smp(page).getByTestId('sample-note-unsaved')).toBeVisible()
    await page.keyboard.press('Escape')
    await expect(smpNote(page, 0)).toHaveValue('放量阶跃，起点早一天')
    await expect(smp(page).getByTestId('sample-note')).toHaveCount(2)
    await expect(smp(page).getByTestId('sample-note-foot')).toHaveCount(0)
    expect(await page.evaluate(() => document.activeElement?.tagName)).toBe('BODY')
    expect(await annOf(page, 'selectedSampleId')).toBe(made.sample)                         // 样本还选着
  })

  test('note 里有没存的字:点空白、工具亮着按 Esc 都不丢;random、画新框先问一声,不要就都不动', async ({ page }, testInfo) => {
    await openCompare(page, plan.dayB)
    await selectSample(page, made.sample)
    await smpNote(page, 1).click()
    await page.keyboard.press('End')
    await page.keyboard.press('Shift+Enter')
    await page.keyboard.type('还没存的一句')
    if (await hints(page).first().isVisible()) await page.keyboard.press('Escape')          // 提示开着就先收起
    const kept = async () => {
      await page.waitForTimeout(200)
      expect(await annOf(page, 'selectedSampleId')).toBe(made.sample)
      await expect(smpNote(page, 2)).toHaveValue('还没存的一句')
      await expect(smp(page).getByTestId('sample-note-unsaved')).toBeVisible()
    }
    const asked: string[] = []
    page.on('dialog', (d) => { asked.push(d.message()); void d.dismiss() })
    // 点图上空白
    const lo = await page.evaluate(() => (window as any).__e2e.chartMain().getOption().dataZoom[0].startValue as number)
    const y = await klineY(page)
    await page.mouse.click(await xOf(page, lo + 3), y)
    await kept()
    expect(asked).toEqual([])
    if (process.env.PATH2_E2E_SHOTS) {
      mkdirSync(process.env.PATH2_E2E_SHOTS, { recursive: true })
      await page.screenshot({ path: join(process.env.PATH2_E2E_SHOTS, 'sample-note-unsaved.png'), scale: 'device' })
    }
    await shot(page, testInfo, 'sample-note-unsaved-panel.png')
    // random 换图:问一声,不要就图不动
    await page.getByTestId('random-button').click()
    await expect.poll(() => asked.length).toBe(1)
    expect(asked[0]).toBe('the note of the selected sample: something is not saved, going on drops it. Go on?')
    expect(await view(page, 'symbol')).toBe(SYMBOL)
    await kept()
    // 画新框:松手时问,不要就不画
    const boxes = async () => (chartOf(await annState(page))?.boxes ?? []).length
    const n = await boxes()
    await page.getByTestId('tool-box').click()
    await drag(page, await xOf(page, lo + 3), y, await xOf(page, lo + 6), y)
    await expect.poll(() => asked.length).toBe(2)
    await kept()
    expect(await boxes()).toBe(n)
    expect(await annOf(page, 'tool')).toBe('box')                                            // 没画成:工具还亮着
    // 点工具放新样本、点 delete、在图上按 Esc:都先问,不要就都不动
    await page.getByTestId('tool-point').click()
    await page.mouse.click(await xOf(page, lo + 3), y)
    await expect.poll(() => asked.length).toBe(3)
    await kept()
    await page.getByTestId('tool-point').click()                                             // 熄掉
    expect(await annOf(page, 'tool')).toBeNull()
    await smp(page).getByTestId('sample-delete').click()
    const only = smp(page).getByTestId('sample-delete-no')
    if (await only.count()) await only.click()
    await expect.poll(() => asked.length).toBe(4)
    await kept()
    await page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur())
    await page.keyboard.press('Escape')
    await expect.poll(() => asked.length).toBe(5)
    await kept()
    // 按键走到别的样本、别的买点:它还选着,不问
    await page.keyboard.press('ArrowRight')
    await page.keyboard.press('ArrowLeft')
    await kept()
    // 工具亮着、焦点在 note 里:Esc 先熄工具,再按一下才丢掉
    await page.getByTestId('tool-box').click()
    await smpNote(page, 2).click()
    await page.keyboard.press('Escape')
    expect(await annOf(page, 'tool')).toBeNull()
    await kept()
    await page.keyboard.press('Escape')
    await expect(smp(page).getByTestId('sample-note')).toHaveCount(2)
    expect(asked).toHaveLength(5)
  })

  test('annotate 下:行首照样显示、拨不动,只有挂着的 node;只改字照样能存,行首与切法记录不变', async ({ page }) => {
    await openCompare(page, plan.dayB)
    const before = await sampleById(page, made.sample)
    const cutsBefore = await cutsOf(page, 'step')
    await page.getByTestId('mode-annotate').click()
    await expect.poll(() => view(page, 'mode')).toBe('annotate')
    await selectSample(page, made.sample)
    expect(await smp(page).getByTestId('sample-node').evaluateAll(els => els.map(e => e.getAttribute('data-node'))))
      .toEqual(['step'])
    const start = smpDate(page, 'step', 'start')
    expect([await dayOf(start), await stateOf(start)]).toEqual([cutsBefore[0].start, 'moved'])
    expect(await start.getAttribute('tabindex')).toBe('-1')                              // 拨不动
    await smpNote(page).click()
    await page.keyboard.press('End')
    await page.keyboard.type('！')
    await page.keyboard.press('Enter')
    await saved(page)
    await page.reload()
    await waitChart(page)
    const rec = await sampleById(page, made.sample)
    expect(rec.lines[0]).toEqual({ ...before.lines[0], body: [{ atom: '放量阶跃' }, '，起点早一天！'] })
    expect(rec.lines[1]).toEqual(before.lines[1])
    expect(await cutsOf(page, 'step')).toEqual(cutsBefore)
  })

  test('行首的 add:没买到那天的 none 块有 add、买点 node 没有;拖一段给日期、焦点还回原话,Enter 存成补认;点掉存后没了', async ({ page }, testInfo) => {
    // 没买到、也没有候选的那一天:离 B 那一次远一点(免得块的 ref 认到预置的那份补认)
    await openCompare(page, plan.dayB)
    const misses = await missDays(page)
    expect(misses.length, `${SYMBOL} 上要有一天不买、也没有候选`).toBeGreaterThan(0)
    const miss = misses[0]
    const dates = await openCompare(page, miss)
    const sid = await page.evaluate(([s, d]) => (window as any).__e2e.ann().placeSample(s, d), [SYMBOL, miss])
    await selectSample(page, sid)
    await smp(page).locator('[data-testid="sample-node"][data-node="new_plat"]').click()
    await smp(page).locator('[data-testid="sample-node"][data-node="today"]').click()
    const block = (n: string) => smp(page).locator(`[data-testid="sample-head-block"][data-node="${n}"]`)
    await expect(block('new_plat').locator('.ann-nil')).toHaveText('none')
    const add = smp(page).locator('[data-testid="sample-head-add"][data-node="new_plat"]')
    await expect(add).toHaveAttribute('data-on', 'false')
    await expect(smp(page).locator('[data-testid="sample-head-add"][data-node="today"]')).toHaveCount(0)   // 买点 node 没有
    expect(await block('new_plat').getAttribute('title')).toBe('new_plat: no 事件 of it here in the current app; '
      + 'to say one should be here, click add, then drag a span on the 主图')
    expect(await page.evaluate(() => document.activeElement?.getAttribute('data-testid'))).toBe('sample-note')
    await page.keyboard.type('这里该有新平台')
    await add.click()
    await expect(add).toHaveAttribute('data-waiting', 'true')
    // 在 miss 附近、视窗里拖两根 K 线(隔一根)
    const [lo, hi] = await page.evaluate(() => {
      const dz = (window as any).__e2e.chartMain().getOption().dataZoom[0]
      return [dz.startValue, dz.endValue] as [number, number]
    })
    const from = Math.min(Math.max(dates.indexOf(miss) - 1, lo + 2), hi - 4)
    const y = await klineY(page)
    await drag(page, await xOf(page, from), y, await xOf(page, from + 2), y)
    const [a, b] = [dates[from], dates[from + 2]]
    const shown = smp(page).locator('[data-testid="sample-head-add-dates"][data-node="new_plat"]')
    await expect(shown).toHaveText(`${a.slice(5)}→${b.slice(5)}`)
    await expect(add).toHaveAttribute('data-waiting', 'false')
    expect(await page.evaluate(() => document.activeElement?.getAttribute('data-testid'))).toBe('sample-note')  // 焦点还回原话
    expect(await annOf(page, 'selectedSampleId')).toBe(sid)
    await expect(hints(page)).toHaveCount(0)
    await shot(page, testInfo, 'sample-note-add.png')
    await page.keyboard.press('Enter')
    await saved(page)
    await expect(smp(page).getByTestId('sample-note-foot')).toHaveCount(0)
    const rec = await sampleById(page, sid)
    const nb = rec.lines[0].nodes[0]
    expect([nb.node, nb.seen]).toEqual(['new_plat', []])
    const mine = (await cutsOf(page, 'new_plat')).filter(c => c.id !== ADDED)
    expect(mine.map(({ id, ...rest }) => rest)).toEqual([{ pattern: PATTERN, app_id: APP, app_ver: nb.ver, node: 'new_plat',
      seen: [], start: a, end: b, add: true, ...(nb.ref ? { ref: nb.ref } : {}), sample_date: miss }])
    // 再点 add 点掉、存:那份记录没了
    await expect(add).toHaveAttribute('data-on', 'true')
    await add.click()
    await expect(add).toHaveAttribute('data-on', 'false')
    await expect(shown).toHaveCount(0)
    await smpNote(page).click()
    await page.keyboard.press('End')
    await page.keyboard.press('Enter')
    await saved(page)
    expect((await cutsOf(page, 'new_plat')).map(c => c.id)).toEqual([ADDED])
  })

  test('已存着的补认:有事件的块本来没有 add;块现在有事件也照样亮着、日期在;点掉存后那份没了', async ({ page }) => {
    await openCompare(page, plan.dayB)
    await selectSample(page, made.sample)
    await expect(smp(page).locator('[data-testid="sample-head-block"][data-node="step"]').first()).toBeVisible()
    await expect(smp(page).locator('[data-testid="sample-head-add"][data-node="step"]')).toHaveCount(0)
    await smpNote(page).click()
    await page.keyboard.press('End')
    await smp(page).getByTestId('sample-add-line').click()                                    // 第一行写了字:+line 另起一行再挂
    await smp(page).locator('[data-testid="sample-node"][data-node="new_plat"]').click()
    const block = smp(page).locator('[data-testid="sample-head-block"][data-node="new_plat"]')
    await expect(block.locator('.ln-dates')).toHaveCount(1)                                   // 块上有事件
    const [ps, pe] = plan.fam[1].nodes.new_plat[0]
    const add = smp(page).locator('[data-testid="sample-head-add"][data-node="new_plat"]')
    await expect(add).toHaveAttribute('data-on', 'true')
    await expect(smp(page).locator('[data-testid="sample-head-add-dates"][data-node="new_plat"]'))
      .toHaveText(ps === pe ? ps.slice(5) : `${ps.slice(5)}→${pe.slice(5)}`)
    await add.click()
    await expect(add).toHaveAttribute('data-on', 'false')
    await page.keyboard.type('新平台这次认出来了')
    await expect(hints(page)).toHaveCount(0)
    await page.keyboard.press('Enter')
    await saved(page)
    expect((await cutsOf(page, 'new_plat')).filter(c => c.id === ADDED)).toEqual([])
  })

  test('补认各说各的:两个 app 什么都没认出的正样本,第二个上 add 不亮、不带第一个的日期;各补各的、存得下,各显示在自己的样本上', async ({ page }) => {
    await openCompare(page, plan.dayB)
    const misses = await missDays(page)
    // 第 5 条用了第一个;另取两个,相隔远一点(两段补认的日子不相交)
    expect(misses.length, `${SYMBOL} 上要有十几个不买、也没有候选的日子`).toBeGreaterThan(12)
    const m1 = misses[1], m2 = misses[12]
    const addOf = () => smp(page).locator('[data-testid="sample-head-add"][data-node="step"]')
    const datesOf = () => smp(page).locator('[data-testid="sample-head-add-dates"][data-node="step"]')
    const addCuts = async () => (await cutsOf(page, 'step')).filter(c => c.add)

    const said: Record<string, { sid: string; span: [string, string] }> = {}
    for (const day of [m1, m2]) {
      const dates = await openCompare(page, day)
      const sid = await page.evaluate(([s, d]) => (window as any).__e2e.ann().placeSample(s, d), [SYMBOL, day])
      await selectSample(page, sid)
      await smp(page).locator('[data-testid="sample-node"][data-node="step"]').click()
      await expect(smp(page).locator('[data-testid="sample-head-block"][data-node="step"]').locator('.ann-nil')).toHaveText('none')
      await expect(addOf()).toHaveAttribute('data-on', 'false')            // 第二个:不认第一个那份
      await expect(datesOf()).toHaveCount(0)
      await page.keyboard.type(`这里该有阶跃 ${day}`)
      await addOf().click()
      await expect(addOf()).toHaveAttribute('data-waiting', 'true')
      const span = await dragNear(page, dates, day, 3)
      await expect(datesOf()).toHaveText(`${span[0].slice(5)}→${span[1].slice(5)}`)
      await expect(smp(page).locator('[data-problem]')).toHaveCount(0)                       // 不和第一份相交
      await page.keyboard.press('Enter')
      await saved(page)
      said[day] = { sid, span }
    }
    const rec = (await addCuts()).map(c => [c.sample_date, c.start, c.end, 'ref' in c])
    expect(rec).toEqual([m1, m2].map(d => [d, ...said[d].span, false]))
    // 重新选中两个样本:各显示各的
    for (const day of [m1, m2]) {
      await openCompare(page, day)
      await selectSample(page, said[day].sid)
      await expect(addOf()).toHaveAttribute('data-on', 'true')
      await expect(datesOf()).toHaveText(`${said[day].span[0].slice(5)}→${said[day].span[1].slice(5)}`)
    }
  })

  test('拿掉重挂:块按当前版重取、带上基准 event 起止,说它的那个样本上补认照样亮着、点得掉', async ({ page }) => {
    await openCompare(page, plan.dayB)
    // 另一族的一个买点日:当前版在这里认得出形状;它的 step 不碰已有的 step 切法记录
    const { hits } = await currentShapes(page)
    const taken = (await cutsOf(page, 'step')).flatMap((c: any) =>
      [...c.seen, ...(c.start || c.end ? [[c.start ?? c.seen[0][0], c.end ?? c.seen.at(-1)[1]]] : [])]) as [string, string][]
    const meets = (a: readonly string[], b: readonly string[]) => a[0] <= b[1] && b[0] <= a[1]
    const h = hits.find(x => x.refs.length && (x.nodes.step ?? []).length && x.buys[0] !== plan.dayA && x.buys[0] !== plan.dayB
      && ![[x.buys[0], x.buys[0]], ...x.nodes.step].some(sp => taken.some(t => meets(sp, t))))
    expect(h, `${SYMBOL} 上要有别的一族认得出 step`).toBeTruthy()
    const day = h!.buys[0]
    // 预置:当时 app 在这里什么都没认出——行首存的是 none 块,补认不带 ref、记下样本日(编号按后端的 next_seq 取)
    const seq = (await (await fetch(`${backend!.base}/annotations`)).json()).next_seq as number
    const REHUNG = { sample: `s-e2e-${seq}`, cut: `c-e2e-${seq + 1}` }
    await postOps(backend!, [
      { kind: 'sample', id: REHUNG.sample, base: null, value: { id: REHUNG.sample, symbol: SYMBOL, date: day, pattern: PATTERN,
        judgment: 'pos', members: [], note: '没买到', lines: [{ body: ['没买到'], nodes: [{ node: 'step', seen: [], ver: 'v0' }] }] } },
      { kind: 'annotated_cut', id: REHUNG.cut, base: null, value: { id: REHUNG.cut, symbol: SYMBOL, pattern: PATTERN, app_id: APP,
        app_ver: 'v0', node: 'step', seen: [], start: day, end: day, add: true, sample_date: day } }])
    await openCompare(page, day)
    await selectSample(page, REHUNG.sample)
    const addOf = () => smp(page).locator('[data-testid="sample-head-add"][data-node="step"]')
    const datesOf = () => smp(page).locator('[data-testid="sample-head-add-dates"][data-node="step"]')
    await expect(addOf()).toHaveAttribute('data-on', 'true')
    await expect(datesOf()).toHaveText(day.slice(5))
    await smpNote(page).click()
    await page.keyboard.press('End')
    await smp(page).locator('[data-testid="sample-node"][data-node="step"]').click()          // 拿掉
    await expect(smp(page).locator('[data-testid="sample-head-block"][data-node="step"]')).toHaveCount(0)
    await smp(page).locator('[data-testid="sample-node"][data-node="step"]').click()          // 重挂:按当前版重取
    const block = smp(page).locator('[data-testid="sample-head-block"][data-node="step"]')
    await expect(block.locator('.ln-dates')).toHaveCount(1)                                   // 块上有事件
    const draft = await snOf(page, 'draft')
    const nb = draft.lines.flatMap((l: any) => l.nodes).find((b: any) => b.node === 'step')
    expect(nb.ref, '重取的块带上基准 event 起止').toBeTruthy()
    await expect(addOf()).toHaveAttribute('data-on', 'true')
    await expect(datesOf()).toHaveText(day.slice(5))
    await addOf().click()
    await expect(addOf()).toHaveAttribute('data-on', 'false')
    await smpNote(page).click()
    await page.keyboard.press('End')
    await page.keyboard.press('Enter')
    await saved(page)
    expect((await cutsOf(page, 'step')).filter(c => c.id === REHUNG.cut)).toEqual([])
  })
})
