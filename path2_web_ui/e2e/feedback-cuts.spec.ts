import { test, expect, type Locator, type Page, type TestInfo } from '@playwright/test'
import { execFileSync } from 'node:child_process'
import { copyFileSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { HERE, REPO, annState, routeTo, startBackend, stopBackend, type Backend } from './annotateHelpers'
import { eventGroups, type HitShape } from '../src/annotate/lineHeads'
import { tagTitle } from '../src/annotate/headCuts'

/**
 * 行首拨两头,写出切法记录(原子反馈 spec 第 2 节「拨」「任何 node 的两头都能拨，不联动」「几种 node」「认可」
 * 「`≠app` 小标签」;第 3 节「同一次形状同一 node 只存一份」「删反馈不删切法记录」)。
 *
 * 两个现成的 app,各配一份手写的 mapping(e2e 后端从临时目录读):new_step 对 pattern W底(基准 node step,股票 CRNC),
 * bb_v1 对 pattern bb测(基准 node burst,股票 AMTX:一个 hit 里有几个 bo,bo 是点事件 node、又不是买点 node)。
 * 标注用 tests/path2_web/fixtures/annotation_grouping_v1 的例子批次(指纹换成测试后端本机副本的),另建 pattern bb测;
 * 写只写在临时标注目录里。日子不写死:开始前由后端那一头(e2e/headShapesOf.py)取出每个 hit 的四样现挑。
 *
 * 覆盖(串行,后一条用前一条存下的切法记录):
 * 1. 先点再滚:没点日期就滚,日期不动;点了再滚、↑↓ 一格一根,Shift 一格 5 根(D3);←/→ 不动、竖线不走;空格出
 *    agree;Backspace 回到没动;另一头拨了又拨回 app 那天。存下的切法记录只带拨过的那一头,块字段照块;`≠app` 的悬停
 *    写前写后一样(写后来自状态接口的 cuts)。截图 feedback-cuts-panel.png。
 * 2. 两条反馈里拨同一只股票、同一 node、相交的两段:存储里只有一份,两处块显示一致。
 * 3. 删反馈:切法记录还在,撤销那一行写 annotated cut kept。
 * 4. 开口端:整族的 new_plat 终点各不相同,块上写 …;第一次拨从第一个买点日那段的终点起(D4);一根一根拨过去,每天都停得住,
 *    空格不起作用;拨到第一个买点日那段的终点也存得下,重新打开还是那天、没有没存的改动(save 灰、不写 unsaved)。
 * 5. 点事件 node(bb_v1 的 bo):一个日子,起止一起挪;`×n` 换到第二组后拨的是第二组(拨了第一组又换走的那份不存)。
 *
 * 环境变量 PATH2_E2E_SHOTS 给了目录时,截图另复制一份到那里(给人过目)。
 */

const SYMBOL = 'CRNC'
const PATTERN = 'W底'
const APP = 'new_step'
const BB_SYMBOL = 'AMTX'
const BB_PATTERN = 'bb测'
const BB_APP = 'bb_v1'
const GROUPING = join(REPO, 'tests/path2_web/fixtures/annotation_grouping_v1/batches')
const MAPPINGS = {
  [APP]: [
    `pattern: ${PATTERN}`, 'reference: step', 'features:', '  w-pc-3: plateau', 'notes:',
    '  old_plat: 旧平台', '  step: 阶跃', '  new_plat: 新平台', '  today: 当天(买点)', '',
  ].join('\n'),
  [BB_APP]: [`pattern: ${BB_PATTERN}`, 'reference: burst', 'features: {}', 'notes:', '  bo: 突破', '  burst: 一串突破',
             '  tb: 回踩', ''].join('\n'),
}

let backend: Backend | null = null
/** new_step 上挑好的:族起点(下标)、族里两个买点日 A、B,与这一族各 hit 的四样 */
let plan: { dates: string[]; fam: HitShape[]; dayA: string; dayB: string; shapes: HitShape[] }
/** bb_v1 上挑好的:买点日,与这一天的 bo 事件组 */
let bb: { dates: string[]; day: string; groups: [string, string][][]; shapes: HitShape[] }

const view = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.view[key], k)
const annOf = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.ann()[key], k)
const fbOf = (page: Page, k: string) => page.evaluate(key => JSON.parse(JSON.stringify((window as any).__e2e.fb()[key] ?? null)), k)
const panel = (page: Page) => page.getByTestId('feedback-panel')
const flushed = (page: Page) => page.evaluate(() => (window as any).__e2e.ann().flushed())
const chartOf = (st: any, sym: string) => st.charts.find((c: any) => c.symbol === sym)
const cutsOf = async (page: Page, sym: string, node: string) =>
  ((chartOf(await annState(page), sym)?.annotated_cuts ?? []) as any[]).filter(c => c.node === node)
/** 面板里第 line 行、node 那一块的某一头的日期(data-end:start / end,点事件为 day) */
const dateOf = (page: Page, node: string, end: string, line = 0) => panel(page).locator('[data-testid="feedback-line"]').nth(line)
  .locator(`[data-testid="feedback-head-date"][data-node="${node}"][data-end="${end}"]`)
const dayOf = (l: Locator) => l.getAttribute('data-day')
const stateOf = (l: Locator) => l.getAttribute('data-state')
/** 交易日往后挪 n 根 */
const shift = (dates: string[], d: string, n: number) => dates[dates.indexOf(d) + n]

async function waitChart(page: Page, sym: string) {
  await expect(page.locator(`.symbol-title-bar [data-symbol="${sym}"]`)).toBeVisible()
  await expect.poll(() => page.evaluate(() =>
    ((window as any).__e2e.chartMain().getOption()?.xAxis?.[0]?.data ?? []).length)).toBeGreaterThan(100)
  await expect.poll(() => annOf(page, 'status')).toBe('ready')
}

/** 打开 sym 的 compare(当前 pattern 换成 pattern),等这只股票的 app 跑完、状态取到;返回图上的交易日。 */
async function openCompare(page: Page, sym: string, pattern: string, day: string): Promise<string[]> {
  await routeTo(page, backend!)
  await page.goto(`/#symbol=${sym}&date=${day}`)
  await waitChart(page, sym)
  if ((await annOf(page, 'currentPattern')) !== pattern) {
    await page.getByTestId('top-pattern-button').click()
    await page.locator(`[data-testid="top-pattern-option"][data-name="${pattern}"]`).click()
    await expect.poll(() => annOf(page, 'currentPattern')).toBe(pattern)
  }
  if ((await view(page, 'mode')) !== 'compare') {
    await page.getByTestId('mode-compare').click()
    await expect.poll(() => view(page, 'mode')).toBe('compare')
  }
  await expect.poll(() => page.evaluate(() => (window as any).__e2e.view.linkedRun?.symbol ?? null), { timeout: 120_000 })
    .toBe(sym)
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

/** 存:按 Enter,面板关,等都存完。 */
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

/** 后端那一头:这只股票每个 hit 的四样(e2e/headShapesOf.py,训练段副本上真跑 app)。 */
function backendShapes(app: string, sym: string, ref: string): HitShape[] {
  const py = process.env.PATH2_E2E_PYTHON ? [process.env.PATH2_E2E_PYTHON] : ['uv', 'run', 'python']
  const out = execFileSync(py[0], [...py.slice(1), join(HERE, 'headShapesOf.py'), app, sym, ref], { cwd: REPO, encoding: 'utf8' })
  return JSON.parse(out.trim().split('\n').at(-1)!)
}

async function putFixture(b: Backend) {
  const local = (await (await fetch(`${b.base}/annotations`)).json()).fingerprint.local
  for (const f of readdirSync(GROUPING)) {
    const doc = JSON.parse(readFileSync(join(GROUPING, f), 'utf8'))
    writeFileSync(join(b.root, 'annotations', f), JSON.stringify({ ...doc, data_fingerprint: local }))
  }
  const ops = [{ kind: 'pattern', id: BB_PATTERN, base: null, value: { name: BB_PATTERN } }]
  const r = await fetch(`${b.base}/annotations/batch`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ ops }) })
  expect(r.status, await r.clone().text()).toBe(200)
}

test.use({ viewport: { width: 2560, height: 1440 } })

test.describe('行首拨两头,写出切法记录', () => {
  test.describe.configure({ mode: 'serial' })
  test.setTimeout(300_000)

  test.beforeAll(async () => {
    test.setTimeout(600_000)
    backend = await startBackend(undefined, MAPPINGS)
    await putFixture(backend)
    // new_step:挑一族至少 3 个 hit、阶跃相同、新平台终点各不相同(开口);A、B 是这一族第 2、3 个买点日
    const shapes = backendShapes(APP, SYMBOL, 'step')
    const byStart = new Map<string, HitShape[]>()
    for (const h of shapes) byStart.set(h.start, [...(byStart.get(h.start) ?? []), h])
    const fam = [...byStart.values()].find(f => f.length >= 3
      && new Set(f.map(h => JSON.stringify(h.nodes.step))).size === 1
      && new Set(f.map(h => h.nodes.new_plat?.[0]?.[1])).size > 1)
    expect(fam, `${SYMBOL} 上 ${APP} 要有一族至少 3 个 hit、阶跃相同、新平台终点各不相同`).toBeTruthy()
    // bb_v1:挑一个 hit 里至少两个 bo 的买点日
    const bbShapes = backendShapes(BB_APP, BB_SYMBOL, 'burst')
    const h = bbShapes.find(x => (x.nodes.bo ?? []).length >= 2)
    expect(h, `${BB_SYMBOL} 上 ${BB_APP} 要有一个 hit 里至少两个 bo`).toBeTruthy()
    const day = h!.buys[0]
    const groups = eventGroups(bbShapes, { target: 'point', start: day, end: day }, 'bo', null).map(g => g.seen)
    expect(groups.length, `${BB_SYMBOL} ${day} 的 bo 要有两组以上`).toBeGreaterThanOrEqual(2)
    plan = { dates: [], fam: fam!, dayA: fam![1].buys[0], dayB: fam![2].buys[0], shapes }
    bb = { dates: [], day, groups, shapes: bbShapes }
  })
  test.afterAll(() => stopBackend(backend))

  test('先点再滚、↑↓ 一格一根、Shift 加速、←/→ 不动、空格认可、Backspace 回到没动、拨回 app 那天不存;≠app 写前写后一样', async ({ page }, testInfo) => {
    plan.dates = await openCompare(page, SYMBOL, PATTERN, plan.dayA)
    const [s0, e0] = plan.fam[0].nodes.step[0]
    await openOnDay(page, plan.dayA)
    await clickNode(page, 'step')
    await page.keyboard.type('阶跃该多两天')
    const end = dateOf(page, 'step', 'end'), start = dateOf(page, 'step', 'start')
    expect([await dayOf(start), await dayOf(end), await stateOf(end)]).toEqual([s0, e0, 'app'])
    // 没点日期就滚:不动(焦点还在原话里)
    await end.hover()
    await page.mouse.wheel(0, -100)
    await page.mouse.wheel(0, -100)
    expect(await dayOf(end)).toBe(e0)
    // 点了再滚 / ↑↓:一格一根交易日(往上是往后)
    await end.click()
    expect(await page.evaluate(() => document.activeElement?.getAttribute('data-end'))).toBe('end')
    await page.mouse.wheel(0, -100)
    await expect.poll(() => dayOf(end)).toBe(shift(plan.dates, e0, 1))
    await page.keyboard.press('ArrowUp')
    await expect.poll(() => dayOf(end)).toBe(shift(plan.dates, e0, 2))
    expect(await stateOf(end)).toBe('moved')
    await page.keyboard.press('ArrowDown')
    await page.keyboard.press('ArrowDown')
    await expect.poll(() => stateOf(end)).toBe('app')                      // 拨回 app 那天 = 没动
    // Shift:一格 5 根(方向键、滚轮都是)
    await page.keyboard.press('Shift+ArrowUp')
    await expect.poll(() => dayOf(end)).toBe(shift(plan.dates, e0, 5))
    await end.hover()                                                    // 拨过的加粗,块变宽:鼠标挪回日期上
    await page.keyboard.down('Shift')
    await page.mouse.wheel(0, 100)
    await page.keyboard.up('Shift')
    await expect.poll(() => dayOf(end)).toBe(e0)
    expect(await stateOf(end)).toBe('app')
    // ←/→:日期不动,竖线也不走
    const cur = await view(page, 'currentDay')
    await page.keyboard.press('ArrowRight')
    await page.keyboard.press('ArrowLeft')
    expect([await dayOf(end), await stateOf(end), await view(page, 'currentDay')]).toEqual([e0, 'app', cur])
    // 空格认可、Backspace 回到没动
    await page.keyboard.press(' ')
    await expect.poll(() => stateOf(end)).toBe('agree')
    await expect(end).toHaveText(`${e0.slice(5)}agree`)
    expect(await dayOf(end)).toBe(e0)
    await page.keyboard.press('Backspace')
    await expect.poll(() => stateOf(end)).toBe('app')
    await expect(panel(page)).toBeVisible()
    // 终点拨两根;起点拨了又拨回 app 那天
    await page.keyboard.press('ArrowUp')
    await page.keyboard.press('ArrowUp')
    await start.click()
    await page.keyboard.press('ArrowDown')
    await expect.poll(() => stateOf(start)).toBe('moved')
    await page.keyboard.press('ArrowUp')
    await expect.poll(() => stateOf(start)).toBe('app')
    // ≠app:写的当下按眼前这一版比
    const tag = panel(page).locator('[data-testid="feedback-head-tag"][data-node="step"]')
    await expect(tag).toHaveText('≠app')
    const before = await tag.getAttribute('title')
    expect(before).toContain(`end: yours ${shift(plan.dates, e0, 2)}; app ${e0} (2 bars earlier)`)
    await shot(page, testInfo, 'feedback-cuts-panel.png')
    await save(page)
    // 存下的:一份切法记录,只带拨过的终点;见到的段、版本、ref 照块
    const st = await annState(page)
    const rec = (chartOf(st, SYMBOL).feedback as any[]).find(f => f.start === plan.dayA && f.lines)
    const block = rec.lines[0].nodes[0]
    const cuts = await cutsOf(page, SYMBOL, 'step')
    expect(cuts).toHaveLength(1)
    const { id, ...rest } = cuts[0]
    expect(id).toMatch(/^c-e2e-\d+$/)
    expect(rest).toEqual({ pattern: PATTERN, app_id: APP, app_ver: block.ver, node: 'step', seen: block.seen,
                           end: shift(plan.dates, e0, 2), ref: block.ref })
    // 存后:状态接口给了这一份的核对事实,重开后 ≠app 的悬停照它写,和写前一样
    await expect.poll(async () => !!(await fbOf(page, 'cutChecks'))?.[id]).toBe(true)
    const checks = await fbOf(page, 'cutChecks')
    expect(tagTitle(checks[id].ends)?.en).toBe(before)   // 页面默认 en
    await openOnDay(page, plan.dayA)
    await expect(tag).toHaveAttribute('title', before!)
    expect([await dayOf(end), await stateOf(end), await stateOf(start)]).toEqual([shift(plan.dates, e0, 2), 'moved', 'app'])
  })

  test('两条反馈里拨同一只股票、同一 node、相交的两段:存储里只有一份,两处块显示一致', async ({ page }) => {
    plan.dates = await openCompare(page, SYMBOL, PATTERN, plan.dayB)
    const [s0, e0] = plan.fam[0].nodes.step[0]
    await openOnDay(page, plan.dayB)
    await clickNode(page, 'step')
    const end = dateOf(page, 'step', 'end'), start = dateOf(page, 'step', 'start')
    expect([await dayOf(end), await stateOf(end)]).toEqual([shift(plan.dates, e0, 2), 'moved'])     // 显示的就是那一份
    await start.click()
    await page.keyboard.press('ArrowDown')
    await expect.poll(() => dayOf(start)).toBe(shift(plan.dates, s0, -1))
    await panel(page).getByTestId('feedback-note').click()
    await page.keyboard.type('阶跃起点早一天')
    await save(page)
    const cuts = await cutsOf(page, SYMBOL, 'step')
    expect(cuts.map(c => [c.start, c.end])).toEqual([[shift(plan.dates, s0, -1), shift(plan.dates, e0, 2)]])
    const shown = async (day: string) => {
      await openOnDay(page, day)
      const v = [await dayOf(start), await stateOf(start), await dayOf(end), await stateOf(end)]
      await page.keyboard.press('Escape')
      await expect(panel(page)).toHaveCount(0)
      return v
    }
    const a = await shown(plan.dayA)
    expect(a).toEqual([shift(plan.dates, s0, -1), 'moved', shift(plan.dates, e0, 2), 'moved'])
    expect(await shown(plan.dayB)).toEqual(a)
  })

  test('删反馈:切法记录还在,撤销那一行写 annotated cut kept', async ({ page }) => {
    await openCompare(page, SYMBOL, PATTERN, plan.dayB)
    await openOnDay(page, plan.dayB)
    const id = await page.evaluate(() => (window as any).__e2e.fb().panel?.editingId)
    expect(id).toBeTruthy()
    await page.getByTestId('feedback-delete').click()
    await expect(panel(page)).toHaveCount(0)
    await flushed(page)
    const st = await annState(page)
    expect((chartOf(st, SYMBOL).feedback as any[]).map(f => f.id)).not.toContain(id)
    expect(await cutsOf(page, SYMBOL, 'step')).toHaveLength(1)
    await expect(page.getByTestId('notice-undo')).toHaveAttribute('data-kind', 'feedback')
    await expect(page.getByTestId('notice-cuts-kept')).toHaveText('annotated cut kept')
    await expect(page.getByTestId('notice-cuts-kept')).toHaveAttribute('title', /kept \(1\)/)
  })

  test('开口端:整族的新平台终点各不相同,块上写 …;第一次拨从第一个买点日那段的终点起,拨到那天也停得住、存得下', async ({ page }, testInfo) => {
    plan.dates = await openCompare(page, SYMBOL, PATTERN, plan.dayA)
    await page.evaluate(i => (window as any).__e2e.view.clickFamilyLine(`hits@${i}`), plan.dates.indexOf(plan.fam[0].start))
    await page.keyboard.press('Enter')
    await expect(panel(page)).toHaveAttribute('data-target', 'family')
    await clickNode(page, 'new_plat')
    const end = dateOf(page, 'new_plat', 'end')
    expect([await dayOf(end), await stateOf(end)]).toEqual(['', 'app'])
    await expect(end).toHaveText('…')
    const first = [...plan.fam].sort((a, b) => (a.buys[0] < b.buys[0] ? -1 : 1))[0].nodes.new_plat[0][1]
    await end.click()
    await page.keyboard.press('Space')                                     // 几个 hit 不同天,没有哪一天可认
    expect([await dayOf(end), await stateOf(end)]).toEqual(['', 'app'])
    await page.keyboard.press('ArrowUp')
    await expect.poll(() => dayOf(end)).toBe(shift(plan.dates, first, 1))
    await page.keyboard.press('ArrowDown')
    await expect.poll(() => dayOf(end)).toBe(first)
    await expect(end).toHaveText(first.slice(5))                           // 写日子,不变回 …、不写 agree
    expect(await stateOf(end)).toBe('moved')
    await shot(page, testInfo, 'open-end-first-day.png')
    await panel(page).getByTestId('feedback-note').click()
    await page.keyboard.type('新平台到这天就结束了')
    await expect(panel(page).getByTestId('feedback-unsaved')).toHaveText('unsaved')
    await expect(panel(page).getByTestId('feedback-save')).toBeEnabled()
    await shot(page, testInfo, 'open-end-unsaved.png')
    await save(page)
    const st = await annState(page)
    const rec = (chartOf(st, SYMBOL).feedback as any[]).find(f => f.target === 'family' && f.lines)
    const block = rec.lines[0].nodes[0]
    expect(block.seen.length, '块的见到的段是这一族各段').toBeGreaterThan(1)
    const cuts = await cutsOf(page, SYMBOL, 'new_plat')
    expect(cuts.map(c => [c.end, c.seen, 'start' in c])).toEqual([[first, block.seen, false]])
    // 重新打开:还是拨到的那天;没改动时 save 灰、不写 unsaved
    await page.evaluate(i => (window as any).__e2e.view.clickFamilyLine(`hits@${i}`), plan.dates.indexOf(plan.fam[0].start))
    await page.keyboard.press('Enter')
    await expect(panel(page)).toBeVisible()
    expect([await dayOf(end), await stateOf(end)]).toEqual([first, 'moved'])
    await expect(panel(page).getByTestId('feedback-save')).toBeDisabled()
    await expect(panel(page).getByTestId('feedback-save')).toHaveAttribute('title', /^no changes to save/)
    await expect(panel(page).getByTestId('feedback-unsaved')).toHaveCount(0)
    await shot(page, testInfo, 'reopened-nothing-to-save.png')
  })

  test('点事件 node 起止一起挪;×n 换到第二组后拨的是第二组', async ({ page }) => {
    bb.dates = await openCompare(page, BB_SYMBOL, BB_PATTERN, bb.day)
    await openOnDay(page, bb.day)
    await clickNode(page, 'bo')
    const day = dateOf(page, 'bo', 'day')
    await expect(panel(page).locator('[data-testid="feedback-head-date"][data-node="bo"]')).toHaveCount(1)   // 只有一个日子
    const [g1, g2] = [bb.groups[0][0][0], bb.groups[1][0][0]]
    expect(await dayOf(day)).toBe(g1)
    const groups = panel(page).locator('[data-testid="feedback-head-groups"][data-node="bo"]')
    await expect(groups).toHaveText(`×${bb.groups.length}`)
    await expect(groups).toHaveAttribute('data-group', '0')
    await day.click()
    await page.keyboard.press('ArrowUp')
    await expect.poll(() => dayOf(day)).toBe(shift(bb.dates, g1, 1))
    // 换到第二组:块的见到的段换成第二组,日期回到 app 那天(第一组那份草稿不再挂在行首上,不存)
    await groups.click()
    await expect(groups).toHaveAttribute('data-group', '1')
    expect([await dayOf(day), await stateOf(day)]).toEqual([g2, 'app'])
    await day.click()
    await page.keyboard.press('ArrowUp')
    await expect.poll(() => dayOf(day)).toBe(shift(bb.dates, g2, 1))
    await panel(page).getByTestId('feedback-note').click()
    await page.keyboard.type('这一次突破该晚一天')
    await save(page)
    const st = await annState(page)
    const rec = (chartOf(st, BB_SYMBOL).feedback as any[]).find(f => f.start === bb.day && f.lines)
    expect(rec.lines[0].nodes[0].seen).toEqual(bb.groups[1])
    const cuts = await cutsOf(page, BB_SYMBOL, 'bo')
    expect(cuts.map(c => [c.seen, c.start, c.end, c.app_id])).toEqual([[bb.groups[1], shift(bb.dates, g2, 1), shift(bb.dates, g2, 1), BB_APP]])
  })
})
