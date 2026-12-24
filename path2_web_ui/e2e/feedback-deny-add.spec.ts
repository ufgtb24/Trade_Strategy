import { test, expect, type Locator, type Page, type TestInfo } from '@playwright/test'
import { copyFileSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { REPO, annState, drag, klineY, routeTo, startBackend, stopBackend, xOf, type Backend } from './annotateHelpers'
import { candidateShapes, hitShapes, overlaps, type HitShape } from '../src/annotate/lineHeads'

/**
 * 行首的否认、补认、买点 node 只挂不拨、见到的段的退路(原子反馈 spec 第 2 节「认可、否认、补认」「几种 node」
 * 「买点 node 只能挂、不能拨」「这一处当前版已不买时」;第 3 节「存什么」里否认标记与补认)。补认在反馈上不新补,
 * 只看已存着的那份照样显示、能重拖、能点掉。
 *
 * new_step 对 pattern W底(基准 node step,股票 CRNC),配一份手写的 mapping(e2e 后端从临时目录读);标注用
 * tests/path2_web/fixtures/annotation_grouping_v1 的例子批次(指纹换成测试后端本机副本的),另预置两条「当前版这一处
 * 已不买」的旧形状反馈;写只写在临时标注目录里。日子不写死:开始前从页面这只股票的现算结果里现挑(hit 的四样、没成
 * 买点的候选都用前端的取法 annotate/lineHeads.ts 换出)。
 *
 * 覆盖(串行,后一条不依赖前一条存下的东西,只是共用一个后端):
 * 1. deny:存成带否认标记、不带起止的切法记录(见到的段、版本、ref 照块);否认时日期划掉、拨不动;悬停写明「不该单独
 *    算一次」怎么说;重开显示否认。截图 feedback-deny-add-panel.png。
 * 2. 反馈上不新补认(票 26:补认只在正样本行首的 none 块上补):有事件的块上没有 add。
 * 3. 已存着的补认(预置一份以前补的、old_plat 上、ref 照那一天的基准 event 起止):反馈行首挂 old_plat,add 亮着、日期是
 *    存着的;点日期重新等你拖一段,Esc 只退出等待、面板还开着;再点日期在主图上拖一段,日期换了(不平移、不弹新面板);
 *    再点 add 点掉、存:那份记录没了。截图 feedback-stored-add-panel.png。
 * 4. 买点 node(today):挂得上;点了日期再按 ↑、滚轮都拨不动;悬停指向正样本;没有 deny / add;存下来没有它的切法记录。
 * 5. 退路 ①:当前版这一处不买、有候选:挂上的块来自候选(data-from candidate),存下的 seen_from 与重开显示一致。
 * 6. 退路 ② 与 ③:没有候选:基准 node 退到存下的基准 event 起止(块上写 old);新平台空白(none),没有 deny、也没有
 *    add,悬停不提补认;存下的来源与显示一致,没存出补认。
 *
 * 截图 feedback-fallback-panel.png(第 6 条存之前)。环境变量 PATH2_E2E_SHOTS 给了目录时,截图另复制一份到那里(给人过目)。
 */

const SYMBOL = 'CRNC'
const PATTERN = 'W底'
const APP = 'new_step'
const GROUPING = join(REPO, 'tests/path2_web/fixtures/annotation_grouping_v1/batches')
const MAPPING = [
  `pattern: ${PATTERN}`, 'reference: step', 'features:', '  w-pc-3: plateau', 'notes:',
  '  old_plat: 旧平台', '  step: 阶跃', '  new_plat: 新平台', '  today: 当天(买点)', '',
].join('\n')
const CAND = 'f-e2e-951'   // 预置:有候选的那一天(当前版不买)
const FREE = 'f-e2e-952'   // 预置:没有候选、也不买的那一天
const ADDED = 'c-e2e-953'  // 预置:famB 第二个买点日 old_plat 上、以前补的一份补认

let backend: Backend | null = null
/** 挑好的日子:两族里各两个买点日、有候选的一天与它的候选、什么都没有的一天与给它编的旧阶跃 */
let plan: { dates: string[]; famA: string[]; famB: string[]; candDay: string; cand: HitShape; freeDay: string;
            oldStep: [string, string]; addRef: [string, string]; addDay: string }

const view = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.view[key], k)
const annOf = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.ann()[key], k)
const fbOf = (page: Page, k: string) => page.evaluate(key => JSON.parse(JSON.stringify((window as any).__e2e.fb()[key] ?? null)), k)
const panel = (page: Page) => page.getByTestId('feedback-panel')
const flushed = (page: Page) => page.evaluate(() => (window as any).__e2e.ann().flushed())
const chartOf = (st: any, sym: string) => st.charts.find((c: any) => c.symbol === sym)
const cutsOf = async (page: Page, node: string) =>
  ((chartOf(await annState(page), SYMBOL)?.annotated_cuts ?? []) as any[]).filter(c => c.node === node)
/** 面板里最后一行(或第 line 行)node 那一块里的某样东西 */
const inBlock = (page: Page, node: string, tid: string, line = -1) => {
  const lines = panel(page).locator('[data-testid="feedback-line"]')
  return (line < 0 ? lines.last() : lines.nth(line)).locator(`[data-testid="feedback-${tid}"][data-node="${node}"]`)
}
const blockOf = (page: Page, node: string, line = -1) => inBlock(page, node, 'head-block', line)
const dayOf = (l: Locator) => l.getAttribute('data-day')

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

/** 打开一条已有的反馈(预置的两条在当前版不买的日子上,图上没有可选的买点)。 */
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

async function shot(page: Page, testInfo: TestInfo, name: string) {
  const path = testInfo.outputPath(name)
  await panel(page).screenshot({ path, scale: 'device' })
  const dir = process.env.PATH2_E2E_SHOTS
  if (dir) {
    mkdirSync(dir, { recursive: true })
    copyFileSync(path, join(dir, name))
  }
}

/** 主图视窗里、离 around 最近、横向不压在面板上的两根 K 线(隔一根):在等你拖一段时拖它们。 */
async function dragSpanNear(page: Page, dates: string[], around: string): Promise<[string, string]> {
  const b = (await panel(page).boundingBox())!
  const [lo, hi] = await page.evaluate(() => {
    const dz = (window as any).__e2e.chartMain().getOption().dataZoom[0]
    return [dz.startValue, dz.endValue] as [number, number]
  })
  const free = async (i: number) => { const x = await xOf(page, i); return x < b.x - 30 || x > b.x + b.width + 30 }
  const c = dates.indexOf(around)
  let pick: number | null = null
  for (let d = 3; d < 80 && pick === null; d++) {
    for (const i of [c - d, c + d]) {
      if (pick === null && i - 2 >= lo + 2 && i <= hi - 2 && await free(i) && await free(i - 2)) pick = i
    }
  }
  expect(pick, '视窗里要有不压在面板上的 K 线').not.toBeNull()
  const y = await klineY(page)
  await drag(page, await xOf(page, pick! - 2), y, await xOf(page, pick!), y)
  return [dates[pick! - 2], dates[pick!]]
}

async function putFixture(b: Backend) {
  const local = (await (await fetch(`${b.base}/annotations`)).json()).fingerprint.local
  for (const f of readdirSync(GROUPING)) {
    const doc = JSON.parse(readFileSync(join(GROUPING, f), 'utf8'))
    writeFileSync(join(b.root, 'annotations', f), JSON.stringify({ ...doc, data_fingerprint: local }))
  }
}

/** 预置两条旧形状的反馈(当前版在那一天已不买;写它们那一版叫 old-ver),经后端的批次接口写进临时标注目录。 */
async function seed(b: Backend) {
  const fb = (id: string, day: string, spans: [string, string][]) => ({ kind: 'feedback', id, base: null, value: {
    id, symbol: SYMBOL, pattern: PATTERN, app_id: APP, app_ver: 'old-ver', start: day, end: day, target: 'point',
    source: 'picked', note: '以前写的', reference: { node: 'step', spans } } })
  const added = { kind: 'annotated_cut', id: ADDED, base: null, value: { id: ADDED, symbol: SYMBOL, pattern: PATTERN,
    app_id: APP, app_ver: 'old-ver', node: 'old_plat', seen: [], start: plan.addDay, end: plan.addDay, add: true,
    ref: plan.addRef } }
  const ops = [fb(CAND, plan.candDay, [plan.cand.nodes.step[0]]), fb(FREE, plan.freeDay, [plan.oldStep]), added]
  const r = await fetch(`${b.base}/annotations/batch`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ ops }) })
  expect(r.status, await r.clone().text()).toBe(200)
}

test.use({ viewport: { width: 2560, height: 1440 } })

test.describe('行首的否认、补认、买点 node、见到的段的退路', () => {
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
    const cands = candidateShapes(got.a.hits, got.a.events, got.endNode, got.barDates, 'step')
    // 两族,各取前两个买点日
    const byStart = new Map<string, string[]>()
    for (const h of hits) byStart.set(h.start, [...(byStart.get(h.start) ?? []), ...h.buys])
    const fams = [...byStart.values()].map(ds => [...new Set(ds)].sort()).filter(ds => ds.length >= 2)
    expect(fams.length, `${SYMBOL} 上 ${APP} 要有两族、各至少两个买点日`).toBeGreaterThanOrEqual(2)
    const buys = new Set(hits.flatMap(h => h.buys))
    const hitSteps = hits.flatMap(h => h.nodes.step ?? [])
    // 有候选的一天:当前版不买,候选的阶跃和 hit 的都不相交(免得碰上前几条拨的切法)
    const cand = cands.find(c => c.buys.length && !c.buys.some(d => buys.has(d)) && c.nodes.step?.length
      && !hitSteps.some(s => overlaps(s, c.nodes.step[0])) && dates.indexOf(c.buys[0]) > 30)
    expect(cand, `${SYMBOL} 上要有一个当前版不买的候选`).toBeTruthy()
    // 什么都没有的一天:不买、没有候选,离候选那天远一点;给它编一段两根的旧阶跃(写反馈那一版存下的)
    const candDays = new Set(cands.flatMap(c => c.buys))
    const i = dates.findIndex((d, k) => k > 40 && !buys.has(d) && !candDays.has(d)
      && Math.abs(k - dates.indexOf(cand!.buys[0])) > 60)
    expect(i, `${SYMBOL} 上要有一天不买、也没有候选`).toBeGreaterThan(0)
    // 预置的补认:famB 第二个买点日买的那个 hit 的基准 event 起止当 ref(按形状认),日期取它旧平台的终点那一天
    const addHit = hits.find(h => h.buys.includes(fams[1][1]) && h.refs.length && h.nodes.old_plat?.length)
    expect(addHit, `${SYMBOL} 上 famB 第二个买点日要有带旧平台的 hit`).toBeTruthy()
    plan = { dates, famA: fams[0], famB: fams[1], candDay: cand!.buys[0], cand: cand!, freeDay: dates[i],
             oldStep: [dates[i - 8], dates[i - 7]], addRef: addHit!.refs[0], addDay: addHit!.nodes.old_plat[0][1] }
    await seed(backend)
  })
  test.afterAll(() => stopBackend(backend))

  test('deny:存成带否认标记、不带起止的切法记录;日期划掉、拨不动;重开显示否认', async ({ page }, testInfo) => {
    const day = plan.famA[0]
    await openCompare(page, day)
    await openOnDay(page, day)
    await clickNode(page, 'step')
    await page.keyboard.type('这里根本不该有阶跃')
    const deny = inBlock(page, 'step', 'head-deny')
    await expect(deny).toHaveText('deny')
    expect(await deny.getAttribute('title')).toContain('move the end of the block before it over this one instead')
    await deny.click()
    await expect(deny).toHaveAttribute('data-on', 'true')
    await expect(blockOf(page, 'step').locator('.ln-dates')).toHaveClass(/is-denied/)
    const end = inBlock(page, 'step', 'head-date').last()
    const was = await dayOf(end)
    await end.click()
    await page.keyboard.press('ArrowUp')                               // 否认着:拨不动
    expect(await dayOf(end)).toBe(was)
    await shot(page, testInfo, 'feedback-deny-add-panel.png')
    await panel(page).locator('[data-testid="feedback-note"]').last().click()
    await save(page)
    const st = await annState(page)
    const rec = (chartOf(st, SYMBOL).feedback as any[]).find(f => f.start === day && f.lines)
    const block = rec.lines[0].nodes[0]
    const cuts = await cutsOf(page, 'step')
    expect(cuts).toHaveLength(1)
    const { id, ...rest } = cuts[0]
    expect(id).toMatch(/^c-e2e-\d+$/)
    expect(rest).toEqual({ pattern: PATTERN, app_id: APP, app_ver: block.ver, node: 'step', seen: block.seen, deny: true,
                           ref: block.ref })
    await openOnDay(page, day)
    await expect(inBlock(page, 'step', 'head-deny')).toHaveAttribute('data-on', 'true')
  })

  test('反馈上不新补认:有事件的块上没有 add', async ({ page }) => {
    const day = plan.famB[0]
    await openCompare(page, day)
    await openOnDay(page, day)
    await clickNode(page, 'step')
    await clickNode(page, 'new_plat')
    for (const n of ['step', 'new_plat']) {
      await expect(blockOf(page, n).locator('.ln-dates')).toHaveCount(1)          // 有事件的块
      await expect(inBlock(page, n, 'head-deny')).toHaveCount(1)
      await expect(inBlock(page, n, 'head-add')).toHaveCount(0)
    }
    for (let k = 0; k < 3 && await panel(page).count(); k++) await page.keyboard.press('Escape')   // 先收起提示,再关
    await expect(panel(page)).toHaveCount(0)
    expect(await cutsOf(page, 'new_plat')).toEqual([])
  })

  test('已存着的补认:add 亮着、日期在;点日期重新拖一段,Esc 只退出等待;点掉存后那份记录没了', async ({ page }, testInfo) => {
    const day = plan.famB[1]
    const dates = await openCompare(page, day)
    await openOnDay(page, day)
    await clickNode(page, 'old_plat')
    await page.keyboard.type('旧平台这次认出来了')
    const add = inBlock(page, 'old_plat', 'head-add')
    const shown = inBlock(page, 'old_plat', 'head-add-dates')
    await expect(add).toHaveAttribute('data-on', 'true')
    await expect(shown).toHaveText(plan.addDay.slice(5))
    expect(await add.getAttribute('title')).toBe('add: one old_plat should be here. Click again to take it back')
    // 点日期重新等;Esc 只退出等待,日期不变、面板还开着
    await shown.click()
    await expect(add).toHaveAttribute('data-waiting', 'true')
    expect(await fbOf(page, 'escTop')).toBe('await_drag')
    await page.keyboard.press('Escape')
    await expect(panel(page)).toBeVisible()
    await expect(add).toHaveAttribute('data-waiting', 'false')
    await expect(add).toHaveAttribute('data-on', 'true')
    await expect(shown).toHaveText(plan.addDay.slice(5))
    // 再点日期,在主图上拖一段:日期给它,不平移、不弹新面板
    await shown.click()
    const opens = await fbOf(page, 'opens')
    const zoom = await page.evaluate(() => JSON.stringify((window as any).__e2e.chartMain().getOption().dataZoom[0]))
    const [a, b] = await dragSpanNear(page, dates, day)
    await expect(shown).toHaveText(`${a.slice(5)}→${b.slice(5)}`)
    await expect(add).toHaveAttribute('data-waiting', 'false')
    expect(await fbOf(page, 'opens')).toBe(opens)                     // 没有关旧开新
    expect(await page.evaluate(() => JSON.stringify((window as any).__e2e.chartMain().getOption().dataZoom[0]))).toBe(zoom)
    await shot(page, testInfo, 'feedback-stored-add-panel.png')
    // 点掉 add、存:那份记录没了
    await add.click()
    await expect(add).toHaveAttribute('data-on', 'false')
    await expect(shown).toHaveCount(0)
    await panel(page).locator('[data-testid="feedback-note"]').last().click()
    await save(page)
    expect(await cutsOf(page, 'old_plat')).toEqual([])
  })

  test('买点 node(today)只能挂:拨不动,悬停指向正样本,没有 deny / add;存下来没有它的切法记录', async ({ page }) => {
    const day = plan.famA[1]
    await openCompare(page, day)
    await openOnDay(page, day)
    await clickNode(page, 'today')
    await page.keyboard.type('这天不该买')
    const date = inBlock(page, 'today', 'head-date')
    const was = await dayOf(date)
    expect(was).toBe(day)
    expect(await date.getAttribute('tabindex')).toBe('-1')
    expect(await date.getAttribute('title')).toContain('put a positive sample on them')
    expect(await blockOf(page, 'today').getAttribute('title')).toContain('put a positive sample on them')
    await date.click()
    await page.keyboard.press('ArrowUp')
    await date.hover()
    await page.mouse.wheel(0, -100)
    expect(await dayOf(date)).toBe(was)
    await expect(inBlock(page, 'today', 'head-deny')).toHaveCount(0)
    await expect(inBlock(page, 'today', 'head-add')).toHaveCount(0)
    await panel(page).locator('[data-testid="feedback-note"]').last().click()
    await save(page)
    expect(await cutsOf(page, 'today')).toEqual([])
  })

  test('退路 ①:当前版这一处不买、有候选:块来自候选,存下的来源与重开显示一致', async ({ page }) => {
    await openCompare(page, plan.candDay)
    await openRecord(page, CAND)
    await panel(page).getByTestId('feedback-add-line').click()         // 旧反馈那一行写了字:+line 另起一行再挂
    await clickNode(page, 'step')
    await clickNode(page, 'today')
    for (const n of ['step', 'today']) await expect(blockOf(page, n)).toHaveAttribute('data-from', 'candidate')
    const [s0, e0] = plan.cand.nodes.step[0]
    expect(await dayOf(inBlock(page, 'step', 'head-date').first())).toBe(s0)
    expect(await dayOf(inBlock(page, 'step', 'head-date').last())).toBe(e0)
    expect(await blockOf(page, 'step').getAttribute('title')).toContain('did not become a buy')
    await page.keyboard.type('当时这一次的阶跃')
    await save(page)
    const rec = (chartOf(await annState(page), SYMBOL).feedback as any[]).find(f => f.id === CAND)
    expect(rec.lines.at(-1).nodes.map((b: any) => [b.node, b.seen_from, b.seen])).toEqual([
      ['step', 'candidate', [plan.cand.nodes.step[0]]], ['today', 'candidate', [[plan.candDay, plan.candDay]]]])
    await openRecord(page, CAND)
    for (const n of ['step', 'today']) await expect(blockOf(page, n)).toHaveAttribute('data-from', 'candidate')
  })

  test('退路 ②③:没有候选:基准 node 退到存下的段(old);新平台空白(none),没有 deny、也没有 add;存下的来源与显示一致', async ({ page }, testInfo) => {
    await openCompare(page, plan.freeDay)
    await openRecord(page, FREE)
    await clickNode(page, 'step')
    await clickNode(page, 'new_plat')
    await expect(blockOf(page, 'step')).toHaveAttribute('data-from', 'old')
    await expect(inBlock(page, 'step', 'head-old')).toHaveText('old')
    expect(await dayOf(inBlock(page, 'step', 'head-date').first())).toBe(plan.oldStep[0])
    await expect(blockOf(page, 'new_plat')).toHaveAttribute('data-from', '')
    await expect(blockOf(page, 'new_plat').locator('.ann-nil')).toHaveText('none')
    await expect(inBlock(page, 'new_plat', 'head-deny')).toHaveCount(0)
    await expect(inBlock(page, 'new_plat', 'head-add')).toHaveCount(0)              // 反馈上不新补认,none 块也没有
    expect(await blockOf(page, 'new_plat').getAttribute('title')).toBe('new_plat: no 事件 of it here in the current app')
    await panel(page).locator('[data-testid="feedback-note"]').last().click()
    await page.keyboard.type('这里该有新平台')
    await shot(page, testInfo, 'feedback-fallback-panel.png')
    await save(page)
    const rec = (chartOf(await annState(page), SYMBOL).feedback as any[]).find(f => f.id === FREE)
    const blocks = rec.lines.at(-1).nodes
    expect(blocks.map((x: any) => [x.node, x.seen_from ?? null, x.ver])).toEqual([['step', 'old', 'old-ver'],
                                                                                 ['new_plat', null, blocks[1].ver]])
    expect(blocks[0].seen).toEqual([plan.oldStep])
    expect(await cutsOf(page, 'new_plat')).toEqual([])
    await openRecord(page, FREE)
    await expect(blockOf(page, 'step')).toHaveAttribute('data-from', 'old')
    await expect(blockOf(page, 'new_plat')).toHaveAttribute('data-from', '')
    await expect(inBlock(page, 'new_plat', 'head-add')).toHaveCount(0)
  })
})
