import { test, expect, type Page, type TestInfo } from '@playwright/test'
import { execFileSync } from 'node:child_process'
import { copyFileSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { HERE, REPO, annState, routeTo, startBackend, stopBackend, type Backend } from './annotateHelpers'
import { headBlock, type HitShape } from '../src/annotate/lineHeads'

/**
 * 反馈一行一行写、行首挂 node(原子反馈 spec 第 1 节「面板的一行」、第 2 节「起一行」、第 5 节反馈 lines、D11)。
 *
 * 用现成的 app new_step 加一份手写的 mapping(pattern W底 → new_step,基准 node step;e2e 后端从临时目录读它),
 * 标注用 tests/path2_web/fixtures/annotation_grouping_v1 的例子批次(指纹换成测试后端本机副本的);写只写在临时
 * 标注目录里。股票 CRNC,日子不写死:开始前在 compare 里读一遍图上的族与买点日现挑。
 *
 * 覆盖:
 * 1. 起一行:对一个买点日打开面板,点 step、再点 new_plat(这一行还空着:都挂在这一行的行首,块写这一处 app 切的
 *    起止),写字;Shift+Enter 另起一行,点 old_plat 挂到新的一行,写字;Enter 存。存下的 lines、派生的 note、nodes
 *    照写的;每一块的块字段与后端从同一批 hit 取出的四样(e2e/headShapesOf.py,走 app_buys(nodes=True))经同一个
 *    取法函数算出的逐键相同。刷新后重开那一条:两行、行首、字原样。截图 feedback-lines-panel.png。
 * 2. 只写一句、不挂 node:按键和以前一样(写一句、Enter),存成一段 note(没有 nodes、lines)。
 * 3. 旧反馈(一段 note + 点出的 node)在新面板里改(D11),各一例:
 *    - 只改字:存回仍是旧形状(note 改了、点出的 node 照旧、没有 lines);
 *    - 挂了行首:note 按换行拆成行;原来点出的单独摆在 old nodes,界面不替你挂,点哪个就挂到光标所在的那一行;
 *      没挂上的列在 dropped;存下的 lines 往回连出的 note 与原来一字不差、nodes 只剩挂上的;
 *    - 原来和别处共享一个旧 issue 的:挂了行首就离开那个 issue(面板提示 issue leaving),别处原样。
 *
 * 环境变量 PATH2_E2E_SHOTS 给了目录时,截图另复制一份到那里(给人过目)。
 */

const SYMBOL = 'CRNC'
const PATTERN = 'W底'
const APP = 'new_step'
const GROUPING = join(REPO, 'tests/path2_web/fixtures/annotation_grouping_v1/batches')
const MAPPING = [
  `pattern: ${PATTERN}`,
  'reference: step',
  'features:',
  '  w-pc-3: plateau',
  'notes:',
  '  plateau: 站上新平台(旧平台 → 阶跃 → 新平台)',
  '  old_plat: 旧平台',
  '  step: 阶跃',
  '  new_plat: 新平台',
  '  today: 当天(买点)',
  '',
].join('\n')
const KEEP_TEXT = 'f-e2e-901'      // 旧形状,只改字
const TO_LINES = 'f-e2e-902'       // 旧形状,挂上行首
const SHARED_A = 'f-e2e-903'       // 旧形状,和 SHARED_B 共享 i-e2e-1;挂上行首后离开
const SHARED_B = 'f-e2e-904'

interface Plan { dates: string[]; appVer: string; days: number[] }
let backend: Backend | null = null
let plan: Plan

const view = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.view[key], k)
const annOf = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.ann()[key], k)
const fbOf = (page: Page, k: string) => page.evaluate(key => JSON.parse(JSON.stringify((window as any).__e2e.fb()[key] ?? null)), k)
const panel = (page: Page) => page.getByTestId('feedback-panel')
const feedbackOf = (st: any): any[] => st.charts.find((c: any) => c.symbol === SYMBOL)?.feedback ?? []
const recordOf = async (page: Page, id: string) => feedbackOf(await annState(page)).find((f: any) => f.id === id)

async function waitChart(page: Page) {
  await expect(page.locator(`.symbol-title-bar [data-symbol="${SYMBOL}"]`)).toBeVisible()
  await expect.poll(() => page.evaluate(() =>
    ((window as any).__e2e.chartMain().getOption()?.xAxis?.[0]?.data ?? []).length)).toBeGreaterThan(100)
  await expect.poll(() => annOf(page, 'status')).toBe('ready')
}

/** 当前 pattern 是 W底、在 compare 里、这只股票的 app 跑完了。 */
async function readyCompare(page: Page) {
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
  await expect.poll(() => page.evaluate(() => (window as any).__e2e.view.linkedRun?.symbol ?? null), { timeout: 60_000 })
    .toBe(SYMBOL)
  await expect.poll(() => fbOf(page, 'loading'), { timeout: 120_000 }).toBe(false)
}

async function openCompare(page: Page, day: string) {
  await routeTo(page, backend!)
  await page.goto(`/#symbol=${SYMBOL}&date=${day}`)
  await readyCompare(page)
}

/** 对一个买点日打开作答面板(选中那一天再按 Enter;那天已有同范围的反馈时打开的是那一条)。 */
async function openOnDay(page: Page, day: number) {
  await page.evaluate(d => {
    const v = (window as any).__e2e.view
    const fam = (window as any).__e2e.chartSub().getOption().series.find((s: any) => s.name === 'bracket-lines')
      ?.data.find((x: any) => (x.buy_days ?? []).includes(d))
    v.clickBuyDay(`hits@${fam.family_start}`, d)
  }, day)
  await expect(panel(page)).toHaveCount(0)
  await page.keyboard.press('Enter')
  await expect(panel(page)).toBeVisible()
}

/** 面板里点一个 node 按钮 / 原来点出的那个 node(old nodes 一行)。 */
const clickNode = (page: Page, node: string) => panel(page).locator(`[data-testid="feedback-node"][data-node="${node}"]`).click()
const clickLegacy = (page: Page, node: string) =>
  panel(page).locator(`[data-testid="feedback-legacy-node"][data-node="${node}"]`).click()
/** 面板里各行:行首挂的 node 与块上写的字(node 名与起止;块上的按钮 ×n / deny / add 与 app、old 记号不算)、原话 */
async function panelLines(page: Page): Promise<{ heads: [string, string][]; text: string }[]> {
  return panel(page).locator('[data-testid="feedback-line"]').evaluateAll(els => els.map(el => ({
    heads: [...el.querySelectorAll('[data-testid="feedback-head-block"]')].map(b => {
      const c = b.cloneNode(true) as Element
      c.querySelectorAll('.ln-ctl, .ln-src, .ln-old').forEach(x => x.remove())
      return [b.getAttribute('data-node')!, (c.textContent ?? '').replace(/\s+/g, ' ').trim()] as [string, string]
    }),
    text: (el.querySelector('[data-testid="feedback-note"]') as HTMLTextAreaElement).value,
  })))
}

async function shot(page: Page, testInfo: TestInfo, name: string) {
  const path = testInfo.outputPath(name)
  const box = (await panel(page).boundingBox())!
  const vp = page.viewportSize()!
  const x = Math.max(0, box.x - 40), y = Math.max(0, box.y - 40)
  await page.screenshot({ path, scale: 'device', clip: {
    x, y, width: Math.min(vp.width, box.x + box.width + 40) - x, height: Math.min(vp.height, box.y + box.height + 40) - y } })
  const dir = process.env.PATH2_E2E_SHOTS
  if (dir) {
    mkdirSync(dir, { recursive: true })
    copyFileSync(path, join(dir, name))
  }
}

/** 后端那一头:这只股票每个 hit 的四样(e2e/headShapesOf.py,训练段副本上真跑 app)。 */
function backendShapes(): HitShape[] {
  const py = process.env.PATH2_E2E_PYTHON ? [process.env.PATH2_E2E_PYTHON] : ['uv', 'run', 'python']
  const out = execFileSync(py[0], [...py.slice(1), join(HERE, 'headShapesOf.py'), APP, SYMBOL, 'step'],
                           { cwd: REPO, encoding: 'utf8' })
  return JSON.parse(out.trim().split('\n').at(-1)!)
}

async function putFixture(b: Backend) {
  const local = (await (await fetch(`${b.base}/annotations`)).json()).fingerprint.local
  for (const f of readdirSync(GROUPING)) {
    const doc = JSON.parse(readFileSync(join(GROUPING, f), 'utf8'))
    writeFileSync(join(b.root, 'annotations', f), JSON.stringify({ ...doc, data_fingerprint: local }))
  }
}

/** 预置的旧形状反馈(一段 note + 点出的 node,不带 answer)经后端的批次接口写进临时标注目录(同界面的保存,过同一套校验)。 */
async function seed(b: Backend, pl: Plan, shapes: HitShape[]) {
  const day = (k: number) => pl.dates[pl.days[k]]
  /** 这一天在买的 hit 的基准 event 起止(新建的反馈必带) */
  const ref = (d: string) => ({ node: 'step', spans: [...new Map(shapes.filter(h => h.buys.includes(d))
    .flatMap(h => h.refs).map(s => [s.join('|'), s] as const)).values()].sort() })
  const fb = (id: string, k: number, v: Record<string, unknown>) => ({ kind: 'feedback', id, base: null, value: {
    id, symbol: SYMBOL, pattern: PATTERN, app_id: APP, app_ver: pl.appVer, start: day(k), end: day(k), target: 'point',
    source: 'picked', reference: ref(day(k)), ...v } })
  const ops = [
    fb(KEEP_TEXT, 2, { note: '阶跃太短\n当天追高', nodes: ['step', 'today'] }),
    fb(TO_LINES, 3, { note: '阶跃太短\n\n新平台太长', nodes: ['step', 'new_plat'] }),
    fb(SHARED_A, 4, { note: '追得太高', nodes: ['today'], issue: 'i-e2e-1' }),
    fb(SHARED_B, 5, { note: '追得太高', nodes: ['today'], issue: 'i-e2e-1' }),
  ]
  const r = await fetch(`${b.base}/annotations/batch`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ ops }) })
  expect(r.status, await r.clone().text()).toBe(200)
}

test.use({ viewport: { width: 2560, height: 1440 } })

test.describe('反馈一行一行写、行首挂 node(new_step + 手写 mapping,CRNC)', () => {
  test.setTimeout(300_000)
  let shapes: HitShape[] = []
  test.beforeAll(async ({ browser }) => {
    test.setTimeout(300_000)
    backend = await startBackend(undefined, { [APP]: MAPPING })
    await putFixture(backend)
    const page = await browser.newPage({ viewport: { width: 2560, height: 1440 } })
    await openCompare(page, '2025-01-02')
    const got = await page.evaluate(() => {
      const e2e = (window as any).__e2e
      const days = (e2e.chartSub().getOption().series.find((s: any) => s.name === 'bracket-lines')?.data ?? [])
        .flatMap((d: any) => d.buy_days ?? []) as number[]
      return { days: [...new Set(days)].sort((a, b) => a - b), dates: e2e.chartMain().getOption().xAxis[0].data as string[],
               appVer: e2e.view.linkedRun?.scan?.app_ver ?? null }
    })
    await page.close()
    expect(got.appVer, '单股预览要带回 app_ver').toBeTruthy()
    expect(got.days.length, `${SYMBOL} 上 ${APP} 至少要有 6 个买点日`).toBeGreaterThanOrEqual(6)
    // 隔开挑 6 天,互不在同一天:0 起一行、1 只写一句、2~5 是预置的旧反馈
    const step = Math.max(1, Math.floor(got.days.length / 6))
    plan = { dates: got.dates, appVer: got.appVer, days: [0, 1, 2, 3, 4, 5].map(k => got.days[k * step]) }
    shapes = backendShapes()
    await seed(backend, plan, shapes)
  })
  test.afterAll(() => stopBackend(backend))

  test('起一行:挂一个 node、再挂第二个,Shift+Enter 另起一行再挂别的,写字,Enter 存;块字段与后端同一批 hit 取出的逐键相同;刷新后原样', async ({ page }, testInfo) => {
    const d = plan.dates[plan.days[0]]
    await openCompare(page, d)
    await openOnDay(page, plan.days[0])
    await expect(panel(page).getByTestId('feedback-note')).toHaveCount(1)
    await clickNode(page, 'step')
    await clickNode(page, 'new_plat')                              // 这一行还空着:挂在同一行
    await expect.poll(() => page.evaluate(() => document.activeElement?.getAttribute('data-testid'))).toBe('feedback-note')
    await page.keyboard.type('阶跃和新平台交界放量')
    await page.keyboard.press('Shift+Enter')
    await expect(panel(page).getByTestId('feedback-note')).toHaveCount(2)
    await clickNode(page, 'old_plat')                              // 新的一行还空着:挂在第二行
    await page.keyboard.type('旧平台太短')
    const lines = await panelLines(page)
    expect(lines.map(l => [l.heads.map(h => h[0]), l.text])).toEqual([[['step', 'new_plat'], '阶跃和新平台交界放量'],
                                                                         [['old_plat'], '旧平台太短']])
    // 块上写 node 名和这一处 app 切的起止(MM-DD,开口的一头写 …;这一处没有事件写 none)
    for (const l of lines) for (const [node, txt] of l.heads) {
      expect(txt.startsWith(node)).toBe(true)
      expect(txt.slice(node.length)).toMatch(/^(\d\d-\d\d|…)(→(\d\d-\d\d|…))?$|^none$/)
    }
    await shot(page, testInfo, 'feedback-lines-panel.png')
    await page.keyboard.press('Enter')
    await expect(panel(page)).toHaveCount(0)
    await expect.poll(() => page.evaluate(() => (window as any).__e2e.ann().flushed().then(() => true))).toBe(true)
    const st = await annState(page)
    const rec = feedbackOf(st).find((f: any) => f.start === d && f.end === d && f.lines)
    expect(rec, '存下了一条一行一行写的反馈').toBeTruthy()
    expect(rec.note).toBe('阶跃和新平台交界放量\n旧平台太短')
    expect(rec.nodes).toEqual(['step', 'new_plat', 'old_plat'])
    expect('issue' in rec).toBe(false)
    expect(rec.lines.map((l: any) => [l.body, l.nodes.map((b: any) => b.node)]))
      .toEqual([[['阶跃和新平台交界放量'], ['step', 'new_plat']], [['旧平台太短'], ['old_plat']]])
    // 块字段:后端从同一批 hit 取出的四样,经同一个取法函数算,逐键相同(连键的先后)
    const place = { target: rec.target, start: rec.start, end: rec.end }
    for (const l of rec.lines) for (const b of l.nodes) {
      const want = headBlock(shapes, place, b.node, rec.reference.spans, plan.appVer)
      expect(JSON.stringify(b), `${b.node} 的块`).toBe(JSON.stringify(want))
      expect(b.seen.length, `${b.node} 在这一天的 hit 里有事件`).toBeGreaterThan(0)
    }
    // 刷新后重开那一条:两行、行首、字原样
    await page.reload()
    await readyCompare(page)
    await openOnDay(page, plan.days[0])
    expect(await page.evaluate(() => (window as any).__e2e.fb().panel?.editingId)).toBe(rec.id)
    expect(await panelLines(page)).toEqual(lines)
    expect((await recordOf(page, rec.id)).lines).toEqual(rec.lines)
  })

  test('只写一句、不挂 node:按键和以前一样,存成一段 note(没有 nodes、lines)', async ({ page }) => {
    const d = plan.dates[plan.days[1]]
    await openCompare(page, d)
    await openOnDay(page, plan.days[1])
    await panel(page).getByTestId('feedback-note').click()
    await page.keyboard.type('整体不像')
    await page.keyboard.press('Enter')
    await expect(panel(page)).toHaveCount(0)
    await expect.poll(async () => feedbackOf(await annState(page)).find((f: any) => f.start === d)?.note ?? null).toBe('整体不像')
    const rec = feedbackOf(await annState(page)).find((f: any) => f.start === d)
    for (const k of ['nodes', 'lines', 'answer', 'issue']) expect(k in rec, k).toBe(false)
  })

  test('旧反馈在新面板里改(D11):只改字仍是旧形状;挂了行首拆成行、原来点出的单独摆着自己挂、没挂上的提示;共享的旧 issue 那一处离开、别处不动', async ({ page }) => {
    await openCompare(page, plan.dates[plan.days[2]])
    // 只改字:存回仍是旧形状
    await openOnDay(page, plan.days[2])
    expect(await page.evaluate(() => (window as any).__e2e.fb().panel?.editingId)).toBe(KEEP_TEXT)
    expect((await panelLines(page)).map(l => [l.heads, l.text])).toEqual([[[], '阶跃太短'], [[], '当天追高']])
    await expect(panel(page).locator('[data-testid="feedback-legacy-node"]')).toHaveText(['step', 'today'])
    const second = panel(page).getByTestId('feedback-note').nth(1)
    await second.click()
    await page.keyboard.press('End')
    await page.keyboard.type('了')
    await page.keyboard.press('Enter')
    await expect(panel(page)).toHaveCount(0)
    await expect.poll(async () => (await recordOf(page, KEEP_TEXT)).note).toBe('阶跃太短\n当天追高了')
    const kept = await recordOf(page, KEEP_TEXT)
    expect([kept.nodes, 'lines' in kept]).toEqual([['step', 'today'], false])

    // 挂了行首:拆成行;原来点出的单独摆着,挂到光标所在的那一行;没挂上的提示;note 一字不差
    await openOnDay(page, plan.days[3])
    expect(await page.evaluate(() => (window as any).__e2e.fb().panel?.editingId)).toBe(TO_LINES)
    expect((await panelLines(page)).map(l => l.text)).toEqual(['阶跃太短', '', '新平台太长'])
    await expect(panel(page).getByTestId('feedback-unplaced')).toHaveCount(0)
    await panel(page).getByTestId('feedback-note').first().click()
    await clickLegacy(page, 'step')                                // 第一行写着字:照样挂在这一行
    expect((await panelLines(page)).map(l => [l.heads.map(h => h[0]), l.text]))
      .toEqual([[['step'], '阶跃太短'], [[], ''], [[], '新平台太长']])
    await expect(panel(page).getByTestId('feedback-unplaced')).toContainText('new_plat')
    await expect(panel(page).getByTestId('feedback-unplaced')).toHaveAttribute('title',
      'these old nodes are on no line; saving with 行首 or 主动引用 drops them. Put them on a line to keep them')
    await page.keyboard.press('Enter')
    await expect(panel(page)).toHaveCount(0)
    await expect.poll(async () => !!(await recordOf(page, TO_LINES)).lines).toBe(true)
    const conv = await recordOf(page, TO_LINES)
    expect(conv.note).toBe('阶跃太短\n\n新平台太长')
    expect(conv.nodes).toEqual(['step'])
    expect(conv.lines.map((l: any) => [l.body, (l.nodes ?? []).map((b: any) => b.node)]))
      .toEqual([[['阶跃太短'], ['step']], [[], []], [['新平台太长'], []]])

    // 共享一个旧 issue 的那一处:挂了行首就离开它,别处原样
    const otherBefore = await recordOf(page, SHARED_B)
    await openOnDay(page, plan.days[4])
    expect(await page.evaluate(() => (window as any).__e2e.fb().panel?.editingId)).toBe(SHARED_A)
    await expect(panel(page).getByTestId('feedback-leaves')).toHaveCount(0)
    await panel(page).getByTestId('feedback-note').first().click()
    await panel(page).locator('[data-testid="feedback-legacy-node"][data-node="today"]').click()   // 原来点出的 today 挂到这一行
    await expect(panel(page).getByTestId('feedback-leaves')).toContainText('others 1')
    await expect(panel(page).getByTestId('feedback-share')).toHaveCount(0)
    await page.keyboard.press('Enter')
    await expect(panel(page)).toHaveCount(0)
    await expect.poll(async () => !!(await recordOf(page, SHARED_A)).lines).toBe(true)
    const left = await recordOf(page, SHARED_A)
    expect(['issue' in left, left.note, left.nodes]).toEqual([false, '追得太高', ['today']])   // note 一字不差
    expect(await recordOf(page, SHARED_B)).toEqual(otherBefore)
    expect(otherBefore.issue).toBe('i-e2e-1')
  })
})
