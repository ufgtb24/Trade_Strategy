import { test, expect, type Page, type TestInfo } from '@playwright/test'
import { copyFileSync, mkdirSync, readFileSync, readdirSync, statSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { REPO, routeTo, startBackend, stopBackend, type Backend } from './annotateHelpers'

/**
 * 逐处退出(`.scratch/feature-unification/spec.md` 第 4 节「`to text` 管这一处」、第 3 节新存的退出、`FU-V6` 页面那一项)。
 * 临时后端加临时标注目录,现成的 app new_step 加一份手写的 mapping(同 e2e/feedback-atom-to-text.spec.ts),股票 CRNC,
 * 开跑前在 compare 里读一遍图上的买点日现挑。写只写在临时标注目录里。
 *
 * 预置(经后端保存接口写,和页面同一个校验;fixture 里已有特征「放量」),都在 CRNC 上、一行一行写的:
 * - 特征「持续阴跌」(和原子同名);
 * - E:「持续放量后又放量，【大阴线】」,两处「放量」是自动匹配,大阴线是原子(三种状态的截图用它);
 * - G:「前期【持续阴跌】」,原子和特征同名;
 * - H1、H2 共享 i-e2e-93 的一行「放量不够」;
 * - 正样本 P「放量了」;盲看标记 BL「像【持续阴跌】又放量」(来源 random)。
 *
 * 覆盖(串行,后一条用前一条存下的):
 * 1. 没点过 to text:正样本 P 只改字、存,写出的批次里没有退出、note_exits;
 * 2. 盲看标记(对照窗是页面上唯一看得到它原话的地方):从 G 的面板 `places` 打开「持续阴跌」的对照窗,翻到 BL,点
 *    自动匹配上的「放量」退出:后端不拒收,写出的那一条除 note_exits 外逐键和原来一样;重读后这一处是退出;点它恢复;
 * 3. 反馈面板里对自动匹配上的「放量」点 to text:换成退出的样子、不再画线,别处的「放量」照画;改它旁边的字、存、重读,
 *    这一处仍然退着;点它(按钮按下的样子)恢复、存、重读后又照认。三种状态截图 exit-three-states-*.png;
 * 4. 对主动引用点 to text(有同名特征):字留着、不是主动引用了、也没有被自动匹配认回去;Ctrl+Z 恢复成主动引用;
 *    再点、存:存下 {exit, prior: atom},重读后照样;
 * 5. 共享的一行上退出后保存:问 all / only this,选 all 两处一批改齐、共享标识不变;
 * 6. 正样本 note 里退出、存、重读:这一处是退出。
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
const FEAT = 'w-e2e-80'
const E = 'f-e2e-981', G = 'f-e2e-982', H1 = 'f-e2e-983', H2 = 'f-e2e-984', BL = 'f-e2e-985'
const P = 's-e2e-986'
const SHARED = 'i-e2e-93'
const PICKED_HERE = [E, G, H1, H2]

interface Plan { dates: string[]; days: number[]; quiet: number[] }
let backend: Backend | null = null
let plan: Plan

const textOf = (body: any[]) => body.map(e => (typeof e === 'string' ? e : e.atom ?? e.exit)).join('')
const view = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.view[key], k)
const annOf = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.ann()[key], k)
const fbOf = (page: Page, k: string) => page.evaluate(key => JSON.parse(JSON.stringify((window as any).__e2e.fb()[key] ?? null)), k)
const panel = (page: Page) => page.getByTestId('feedback-panel')
const smp = (page: Page) => page.getByTestId('sample-panel')
const group = (page: Page, key: string) => page.locator(`[data-testid="feedback-group"][data-key="${key}"]`)
const rowIn = (page: Page, key: string, id: string) => group(page, key).locator(`[data-testid="feedback-row"][data-id="${id}"]`)
/** 面板(prefix 为 feedback 或 sample)里第 k 行原话现在的样子:字、原子、退出、画线的特征名(连同状态) */
const lineState = (page: Page, prefix: string, k = 0) => page.evaluate(([p, k]) => {
  const ta = document.querySelectorAll<HTMLTextAreaElement>(`[data-testid="${p}-note"]`)[k as number]
  const hl = document.querySelectorAll(`[data-testid="${p}-atoms"]`)[k as number]
  const all = (id: string, attr: string) => [...hl.querySelectorAll(`[data-testid="${p}-${id}"]`)].map(a => a.getAttribute(attr))
  return { text: ta.value, atoms: all('atom', 'data-atom'), exits: all('exit', 'data-exit'),
           feats: [...hl.querySelectorAll(`[data-testid="${p}-feature"]`)].map(a => `${a.textContent}:${a.getAttribute('data-state')}`) }
}, [prefix, k] as const)
/** 把光标放到面板第 k 行的 at 处 */
const caret = (page: Page, prefix: string, at: number, k = 0) => page.evaluate(([p, at, k]) => {
  const ta = document.querySelectorAll<HTMLTextAreaElement>(`[data-testid="${p}-note"]`)[k as number]
  ta.focus()
  ta.setSelectionRange(at as number, at as number)
  document.dispatchEvent(new Event('selectionchange'))
}, [prefix, at, k] as const)

/** 直接从临时后端重读标注(后端重放出的状态),不经页面。 */
async function stored(): Promise<any> {
  return (await (await fetch(`${backend!.base}/annotations`)).json())
}
const recOf = (st: any, id: string) => st.charts.flatMap((c: any) => [...(c.feedback ?? []), ...c.samples]).find((x: any) => x.id === id)
/** 临时标注目录里最新写出的那个批次文件的内容 */
function newestBatch(): any {
  const dir = join(backend!.root, 'annotations')
  const f = readdirSync(dir).filter(x => x.endsWith('.json')).sort((a, b) => statSync(join(dir, a)).mtimeMs - statSync(join(dir, b)).mtimeMs).pop()!
  return JSON.parse(readFileSync(join(dir, f), 'utf8'))
}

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

/** 当前 pattern 是 W底、在 compare 里、CRNC 的 app 跑完了。 */
async function openCompare(page: Page, day: string) {
  await routeTo(page, backend!)
  await page.goto('about:blank')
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
}

/** 侧栏翻到 feedback 页,等各处的状态都取到。 */
async function feedbackTab(page: Page) {
  await page.getByTestId('annotation-tab-feedback').click()
  await expect.poll(async () => {
    const st = await fbOf(page, 'statusById')
    return PICKED_HERE.every(id => st?.[id]?.status)
  }, { timeout: 120_000 }).toBe(true)
}

/** 从侧栏打开一条反馈的面板(它在组 key 里) */
async function openRow(page: Page, key: string, id: string) {
  await rowIn(page, key, id).getByTestId('feedback-row-edit').click()
  await expect(panel(page)).toHaveAttribute('data-editing', id)
}

/** 选中一个样本(侧栏翻到 selection 页,样本页出来)。 */
async function selectSample(page: Page, id: string) {
  await page.evaluate(x => (window as any).__e2e.ann().selectSample(x), id)
  await page.getByTestId('annotation-tab-selection').click()
  await expect(smp(page)).toBeVisible()
}

/** 等都存完、没有被拒的批次。 */
async function saved(page: Page) {
  await expect.poll(() => page.evaluate(() => (window as any).__e2e.ann().flushed().then(() => true))).toBe(true)
  expect(await annOf(page, 'saveError')).toBeNull()
}

/** 截一个元素(整页之外的元素级截图,scale device)。 */
async function shot(page: Page, testInfo: TestInfo, loc: ReturnType<Page['locator']>, name: string) {
  const path = testInfo.outputPath(name)
  await loc.screenshot({ path, scale: 'device' })
  const dir = process.env.PATH2_E2E_SHOTS
  if (dir) {
    mkdirSync(dir, { recursive: true })
    copyFileSync(path, join(dir, name))
  }
}

async function putFixture(b: Backend) {
  const local = (await (await fetch(`${b.base}/annotations`)).json()).fingerprint.local
  for (const f of readdirSync(GROUPING)) {
    const doc = JSON.parse(readFileSync(join(GROUPING, f), 'utf8'))
    writeFileSync(join(b.root, 'annotations', f), JSON.stringify({ ...doc, data_fingerprint: local }))
  }
}

async function postOps(b: Backend, ops: any[]) {
  const r = await fetch(`${b.base}/annotations/batch`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ ops }),
  })
  expect(r.status, await r.clone().text()).toBe(200)
}

/** 一条一行一行写的反馈(note、nodes 由 lines 派生,同后端的规则;新建必带的基准 event 起止只取个合规的形状)。 */
function seed(id: string, day: string, lines: any[], extra: Record<string, unknown> = {}) {
  const nodes: string[] = []
  for (const l of lines) for (const b of l.nodes ?? []) if (!nodes.includes(b.node)) nodes.push(b.node)
  return { kind: 'feedback', id, base: null, value: {
    id, symbol: SYMBOL, pattern: PATTERN, app_id: APP, app_ver: 'v0', source: 'picked', start: day, end: day, target: 'point',
    reference: { node: 'step', spans: [[day, day]] },
    note: lines.map(l => textOf(l.body)).join('\n'), ...(nodes.length ? { nodes } : {}), lines, ...extra } }
}
/** 一个正样本(W底,不收成员框),note 由 lines 派生。 */
function seedSample(id: string, day: string, lines: any[]) {
  return { kind: 'sample', id, base: null, value: {
    id, symbol: SYMBOL, date: day, pattern: PATTERN, judgment: 'pos', members: [],
    note: lines.map(l => textOf(l.body)).join('\n'), lines } }
}

test.use({ viewport: { width: 2560, height: 1440 }, deviceScaleFactor: 2 })

test.describe('逐处退出(new_step + 手写 mapping,CRNC)', () => {
  test.describe.configure({ mode: 'serial' })
  test.setTimeout(300_000)

  test.beforeAll(async ({ browser }) => {
    test.setTimeout(600_000)
    backend = await startBackend(undefined, { [APP]: MAPPING })
    await putFixture(backend)
    const page = await browser.newPage({ viewport: { width: 2560, height: 1440 } })
    await openCompare(page, '2025-01-02')
    const got = await page.evaluate(() => {
      const e2e = (window as any).__e2e
      const days = (e2e.chartSub().getOption().series.find((s: any) => s.name === 'bracket-lines')?.data ?? [])
        .flatMap((d: any) => d.buy_days ?? []) as number[]
      return { days: [...new Set(days)].sort((a, b) => a - b), dates: e2e.chartMain().getOption().xAxis[0].data as string[] }
    })
    await page.close()
    expect(got.days.length, `${SYMBOL} 上 ${APP} 至少要有 4 个买点日`).toBeGreaterThanOrEqual(4)
    const step = Math.max(1, Math.floor(got.days.length / 4))
    const days = [0, 1, 2, 3].map(k => got.days[k * step])
    const quiet = [30, 40].map(k => Math.max(5, got.days[0] - k))
    for (const q of quiet) expect(got.days).not.toContain(q)
    plan = { dates: got.dates, days, quiet }
    const at = (i: number) => got.dates[i]
    const block = (node: string, i: number) => ({ node, seen: [[at(i), at(i)]], ver: 'v0' })
    await postOps(backend, [
      { kind: 'feature', id: FEAT, base: null, value: { id: FEAT, name: '持续阴跌' } },
      seed(E, at(days[0]), [{ body: ['持续放量后又放量，', { atom: '大阴线' }], nodes: [block('step', days[0])] }]),
      seed(G, at(days[1]), [{ body: ['前期', { atom: '持续阴跌' }] }]),
      seed(H1, at(days[2]), [{ body: ['放量不够'], issue: SHARED }]),
      seed(H2, at(days[3]), [{ body: ['放量不够'], issue: SHARED }]),
      seedSample(P, at(quiet[0]), [{ body: ['放量了'] }]),
      seed(BL, at(quiet[1]), [{ body: ['像', { atom: '持续阴跌' }, '又放量'] }], { source: 'random', answer: 'neg', reference: undefined }),
    ])
  })
  test.afterAll(() => { stopBackend(backend); backend = null })

  test('没点过 to text:只改字、存,写出的批次里没有退出、note_exits', async ({ page }) => {
    await openCompare(page, plan.dates[plan.days[0]])
    await selectSample(page, P)
    await caret(page, 'sample', 3)
    await page.keyboard.type('吧')
    await page.keyboard.press('Enter')
    await saved(page)
    const raw = JSON.stringify(newestBatch())
    expect(raw).toContain('放量了吧')
    expect(raw).not.toContain('"exit"')
    expect(raw).not.toContain('note_exits')
  })

  test('盲看标记:在对照窗里逐处退出,只多了 note_exits、后端不拒收;重读后是退出;点它恢复', async ({ page }, testInfo) => {
    const before = recOf((await stored()).state, BL)
    await openCompare(page, plan.dates[plan.days[1]])
    await feedbackTab(page)
    await openRow(page, 'feature:持续阴跌', G)
    await caret(page, 'feedback', 6)
    await panel(page).getByTestId('feedback-places').click()
    const peek = page.getByTestId('peek')
    await expect(peek).toHaveAttribute('data-id', BL)
    const auto = peek.locator('[data-testid="peek-body-auto_matched"]')
    await expect(auto).toHaveAttribute('data-text', '放量')
    await expect(auto).toHaveAttribute('data-click', 'true')
    await expect(peek.locator('[data-testid="peek-body-atom"]')).toHaveAttribute('data-click', 'true')
    await auto.click()
    await saved(page)
    const batch = newestBatch()
    expect(batch.ops).toHaveLength(1)
    const { note_exits: ne, ...rest } = batch.ops[0].value
    const { symbol: _s, ...restNoSymbol } = rest
    expect(restNoSymbol).toEqual(before)                                   // 除 note_exits 外逐键不变
    expect(ne).toEqual([{ line: '像持续阴跌又放量', line_nth: 0, text: '放量', nth: 0 }])
    const after = await stored()
    expect(after.violations ?? []).toEqual([])
    expect(recOf(after.state, BL).lines).toEqual(before.lines)
    await expect(peek.locator('[data-testid="peek-body-exit"]')).toHaveAttribute('data-text', '放量')
    await shot(page, testInfo, peek.getByTestId('peek-lines'), 'exit-blind-peek.png')
    // 重读(刷新页面)后照样是退出;点它恢复
    await page.keyboard.press('Escape')
    await openCompare(page, plan.dates[plan.days[1]])
    await feedbackTab(page)
    await openRow(page, 'feature:持续阴跌', G)
    await caret(page, 'feedback', 6)
    await panel(page).getByTestId('feedback-places').click()
    const exit = peek.locator('[data-testid="peek-body-exit"]')
    await expect(exit).toHaveAttribute('data-text', '放量')
    await exit.click()
    await saved(page)
    expect(recOf((await stored()).state, BL)).toEqual(before)
    await expect(peek.locator('[data-testid="peek-body-auto_matched"]')).toHaveAttribute('data-text', '放量')
  })

  test('自动匹配上的字:to text 这一处退出、别处照认;改旁边的字仍退着;恢复后又照认', async ({ page }, testInfo) => {
    await openCompare(page, plan.dates[plan.days[0]])
    await feedbackTab(page)
    await openRow(page, `feature:大阴线`, E)
    const btn = panel(page).getByTestId('feedback-unmark')
    // 「大阴线」在第一条测试那次保存时补建了特征记录,主动引用整个画线
    expect((await lineState(page, 'feedback')).feats).toEqual(['放量:auto_matched', '放量:auto_matched', '大阴线:marked'])
    await shot(page, testInfo, panel(page).getByTestId('feedback-line').first(), 'exit-three-states-before.png')
    await caret(page, 'feedback', 4)                                       // 紧贴在第一处「放量」后面
    await expect(btn).toBeEnabled()
    await expect(btn).toHaveAttribute('data-target', 'auto_matched')
    await btn.click()
    await expect.poll(() => lineState(page, 'feedback')).toEqual(
      { text: '持续放量后又放量，大阴线', atoms: ['大阴线'], exits: ['放量'], feats: ['放量:auto_matched', '大阴线:marked'] })
    await expect(btn).toHaveAttribute('data-on', 'true')
    await shot(page, testInfo, panel(page).getByTestId('feedback-line').first(), 'exit-three-states.png')
    await shot(page, testInfo, panel(page), 'exit-three-states-panel.png')
    // 改它旁边的字:在前面加两个字
    await caret(page, 'feedback', 0)
    await page.keyboard.type('前期')
    await expect.poll(async () => (await lineState(page, 'feedback')).exits).toEqual(['放量'])
    await page.keyboard.press('Enter')
    await expect(panel(page)).toHaveCount(0)
    await saved(page)
    expect(recOf((await stored()).state, E).lines[0].body).toEqual(['前期持续', { exit: '放量' }, '后又放量，', { atom: '大阴线' }])
    // 重读:这一处仍然退着,别处照认
    await openCompare(page, plan.dates[plan.days[0]])
    await feedbackTab(page)
    await openRow(page, `feature:大阴线`, E)
    await expect.poll(() => lineState(page, 'feedback')).toEqual(
      { text: '前期持续放量后又放量，大阴线', atoms: ['大阴线'], exits: ['放量'], feats: ['放量:auto_matched', '大阴线:marked'] })
    // 恢复:光标落在退出里,按钮是按下的样子,点了照认
    await caret(page, 'feedback', 5)
    await expect(btn).toHaveAttribute('data-on', 'true')
    await btn.click()
    await expect.poll(async () => (await lineState(page, 'feedback')).feats)
      .toEqual(['放量:auto_matched', '放量:auto_matched', '大阴线:marked'])
    await page.keyboard.press('Enter')
    await saved(page)
    expect(recOf((await stored()).state, E).lines[0].body).toEqual(['前期持续放量后又放量，', { atom: '大阴线' }])
    await openCompare(page, plan.dates[plan.days[0]])
    await feedbackTab(page)
    await openRow(page, `feature:大阴线`, E)
    await expect.poll(async () => (await lineState(page, 'feedback')).exits).toEqual([])
  })

  test('主动引用(有同名特征):to text 后字留着、不是主动引用、也没被认回去;Ctrl+Z 恢复;存下 prior atom', async ({ page }) => {
    await openCompare(page, plan.dates[plan.days[1]])
    await feedbackTab(page)
    await openRow(page, 'feature:持续阴跌', G)
    const btn = panel(page).getByTestId('feedback-unmark')
    expect((await lineState(page, 'feedback')).feats).toEqual(['持续阴跌:marked'])
    await caret(page, 'feedback', 6)
    await btn.click()
    await expect.poll(() => lineState(page, 'feedback')).toEqual({ text: '前期持续阴跌', atoms: [], exits: ['持续阴跌'], feats: [] })
    await page.keyboard.press('Control+z')
    await expect.poll(() => lineState(page, 'feedback')).toEqual(
      { text: '前期持续阴跌', atoms: ['持续阴跌'], exits: [], feats: ['持续阴跌:marked'] })
    await caret(page, 'feedback', 6)
    await btn.click()
    await page.keyboard.press('Enter')
    await saved(page)
    expect(recOf((await stored()).state, G).lines).toEqual([{ body: ['前期', { exit: '持续阴跌', prior: 'atom' }] }])
    await openCompare(page, plan.dates[plan.days[1]])
    await feedbackTab(page)
    await openRow(page, `${G}/1`, G)
    await expect.poll(() => lineState(page, 'feedback')).toEqual({ text: '前期持续阴跌', atoms: [], exits: ['持续阴跌'], feats: [] })
  })

  test('共享的一行上退出后保存:问 all / only this,all 两处一批改齐', async ({ page }, testInfo) => {
    await openCompare(page, plan.dates[plan.days[2]])
    await feedbackTab(page)
    await openRow(page, 'feature:放量', H1)                                // 共享的一行写着特征名「放量」:按特征成组
    await caret(page, 'feedback', 2)
    await panel(page).getByTestId('feedback-unmark').click()
    await expect.poll(async () => (await lineState(page, 'feedback')).exits).toEqual(['放量'])
    await page.keyboard.press('Enter')
    await expect(panel(page)).toBeVisible()                                // 退出算内容变了:先问
    await expect(page.getByTestId('feedback-share-count')).toHaveText('shared by 2 places')
    await shot(page, testInfo, panel(page), 'exit-shared-ask.png')
    await page.getByTestId('feedback-share-all').click()
    await expect(panel(page)).toHaveCount(0)
    await saved(page)
    const st = (await stored()).state
    for (const id of [H1, H2]) expect(recOf(st, id).lines, id).toEqual([{ body: [{ exit: '放量' }, '不够'], issue: SHARED }])
  })

  test('正样本 note 里退出、存、重读后是退出', async ({ page }) => {
    await openCompare(page, plan.dates[plan.days[0]])
    await selectSample(page, P)
    await caret(page, 'sample', 1)
    const btn = smp(page).getByTestId('sample-unmark')
    await expect(btn).toHaveAttribute('data-target', 'auto_matched')
    await btn.click()
    await expect.poll(async () => (await lineState(page, 'sample')).exits).toEqual(['放量'])
    await page.keyboard.press('Enter')
    await saved(page)
    expect(recOf((await stored()).state, P).lines).toEqual([{ body: [{ exit: '放量' }, '了吧'] }])
    await openCompare(page, plan.dates[plan.days[0]])
    await selectSample(page, P)
    await expect.poll(() => lineState(page, 'sample')).toEqual({ text: '放量了吧', atoms: [], exits: ['放量'], feats: [] })
  })
})
