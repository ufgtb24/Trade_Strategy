import { test, expect, type Page, type TestInfo } from '@playwright/test'
import { copyFileSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { REPO, routeTo, startBackend, stopBackend, type Backend } from './annotateHelpers'

/**
 * 原子退回普通文字(原子反馈 spec 第 1 节「原子退回普通文字」、第 7 节侧栏 `feedback` 页的 `all to text`;一处的 `to text`
 * 自 `.scratch/feature-unification/spec.md` 第 4 节起留下一处退出,自动匹配上的字的那一半见 e2e/feedback-exit-one-place.spec.ts)。临时后端加
 * 临时标注目录,现成的 app new_step 加一份手写的 mapping(同 e2e/feedback-groups.spec.ts),股票 CRNC,开跑前在 compare
 * 里读一遍图上的买点日现挑。写只写在临时标注目录里。
 *
 * 预置(经后端保存接口写,和页面同一个校验),都在 CRNC 上、一行一行写的:
 * - 原子 X(全部退回用):当前 pattern W底 的 A、B 两条反馈,第一行共享 i-e2e-90(A 的那一行挂 step,A 第二行也用 X);
 *   W底 的一个正样本 S;别的 pattern(旗形)的一条反馈 O;一条盲看标记 BL(来源 random);
 * - 原子 Z(一处退回用):W底 的 C、D 两条反馈共享 i-e2e-91 的一行「阶跃【Z】」;W底 的一个正样本 T「【Z】了」。
 *
 * 覆盖(串行,后一条用前一条存下的):
 * 1. 反馈面板里 to text:从侧栏 edit 打开 C,光标没挨着原子时 `to text` 是灰的;挨着时点它,高亮层里这个原子没了、
 *    换成一处退出,文本区的字不变;Ctrl+Z 恢复成原子;再点、Enter,共享的一行问 shared by 2 places、all / only this,
 *    选 only this;刷新后 C 那一行是字串加退出({exit, prior: atom})、不再带共享标识、note 不变,D 不动。截图
 *    atom-to-text-panel.png;
 * 2. 正样本 note 里 to text:选中 T,光标挨着原子点 `to text`,Enter 存;刷新后原子换成退出、note 不变;
 * 3. all to text:反馈面板开着时按钮点不了(悬停写先存或关掉);关掉后点了出确认行,group 2 · samples 1 ·
 *    other_patterns 1 · blind_kept 1(截图 atom-to-text-confirm.png);confirm 一批存完、没有被拒;重读标注:盲看标记之外
 *    各处都没有 X、原话逐字不变、共享的那一行各处仍一样且共享标识不变;提示列表里 X 只剩盲看那一处;侧栏 X 那一组没了,
 *    原来的各处按各自那一行成组;图上方一行 to text … undo;
 * 4. undo:各处恢复成原子(重读标注逐条和退回之前一样),那一组回来;再退一次、点 ok,没有 undo。
 * 5. locate 与 rename(用还带着原子 Z 的 D):从侧栏 edit 打开 D,把 Z 那一组收起、侧栏翻到别的页;光标挨着原子点工具行的
 *    `locate`,侧栏回到 feedback 页、那一组展开并标出来,面板还开着;面板开着时组头的 rename 点不了;关掉面板后点 rename,
 *    输入框先填着原来的字,打新字、confirm,一批存完、没有被拒;重读标注:D 的原子换成新字、note 跟着变,别的记录不动;
 *    侧栏换成新字的那一组并标出来,图上方一行 rename 旧 → 新(截图 atom-rename.png);undo 逐条换回。
 *
 * 环境变量 PATH2_E2E_SHOTS 给了目录时,截图另复制一份到那里(给人过目)。
 */

const SYMBOL = 'CRNC'
const PATTERN = 'W底'
const OTHER_PATTERN = '旗形'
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
const X = '阴跌不止'
const Z = '量能萎缩'
const A = 'f-e2e-971', B = 'f-e2e-972', O = 'f-e2e-974', BL = 'f-e2e-975', C = 'f-e2e-976', D = 'f-e2e-977'
const S = 's-e2e-973', T = 's-e2e-978'
const SHARED_X = 'i-e2e-90', SHARED_Z = 'i-e2e-91'
const PICKED_HERE = [A, B, C, D]

interface Plan { dates: string[]; days: number[] }
let backend: Backend | null = null
let plan: Plan

const textOf = (body: any[]) => body.map(e => (typeof e === 'string' ? e : e.atom ?? e.exit)).join('')
const atomsOf = (rec: any): string[] => (rec.lines ?? []).flatMap((l: any) => l.body.filter((e: any) => typeof e !== 'string' && 'atom' in e)
  .map((e: any) => e.atom))
const view = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.view[key], k)
const annOf = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.ann()[key], k)
const fbOf = (page: Page, k: string) => page.evaluate(key => JSON.parse(JSON.stringify((window as any).__e2e.fb()[key] ?? null)), k)
const panel = (page: Page) => page.getByTestId('feedback-panel')
const smp = (page: Page) => page.getByTestId('sample-panel')
const group = (page: Page, key: string) => page.locator(`[data-testid="feedback-group"][data-key="${key}"]`)
const rowIn = (page: Page, key: string, id: string) => group(page, key).locator(`[data-testid="feedback-row"][data-id="${id}"]`)
/** 面板(prefix 为 feedback 或 sample)里第 k 行原话现在的样子:字、高亮层里的原子 */
const lineState = (page: Page, prefix: string, k = 0) => page.evaluate(([p, k]) => {
  const ta = document.querySelectorAll<HTMLTextAreaElement>(`[data-testid="${p}-note"]`)[k as number]
  const hl = document.querySelectorAll(`[data-testid="${p}-atoms"]`)[k as number]
  return { text: ta.value, atoms: [...hl.querySelectorAll(`[data-testid="${p}-atom"]`)].map(a => a.getAttribute('data-atom')) }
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
  await expect.poll(() => fbOf(page, 'loading')).toBe(false)
}

/** 侧栏翻到 feedback 页,等各处的状态都取到。 */
async function feedbackTab(page: Page) {
  await page.getByTestId('annotation-tab-feedback').click()
  await expect.poll(async () => {
    const st = await fbOf(page, 'statusById')
    return PICKED_HERE.every(id => st?.[id]?.status)
  }, { timeout: 120_000 }).toBe(true)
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

async function shot(page: Page, testInfo: TestInfo, testid: string, name: string) {
  const path = testInfo.outputPath(name)
  await page.getByTestId(testid).screenshot({ path, scale: 'device' })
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

test.use({ viewport: { width: 2560, height: 1440 } })

test.describe('原子退回普通文字(new_step + 手写 mapping,CRNC)', () => {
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
    // 不是买点日的几天:第一个买点日之前隔开一段(放样本、盲看标记)
    const quiet = [30, 40, 50].map(k => Math.max(5, got.days[0] - k))
    for (const q of quiet) expect(got.days).not.toContain(q)
    plan = { dates: got.dates, days }
    const at = (i: number) => got.dates[i]
    const block = (node: string, i: number) => ({ node, seen: [[at(i), at(i)]], ver: 'v0' })
    await postOps(backend, [
      seed(A, at(days[0]), [{ body: [{ atom: X }, '后又回落'], nodes: [block('step', days[0])], issue: SHARED_X },
                            { body: ['第二行', { atom: X }] }]),
      seed(B, at(days[1]), [{ body: [{ atom: X }, '后又回落'], issue: SHARED_X }]),
      seedSample(S, at(quiet[0]), [{ body: ['回踩', { atom: X }] }]),
      seed(O, at(days[0]), [{ body: [{ atom: X }] }], { pattern: OTHER_PATTERN }),
      seed(BL, at(quiet[1]), [{ body: ['像', { atom: X }] }], { source: 'random', answer: 'neg', reference: undefined }),   // 盲看标记不带 reference
      seed(C, at(days[2]), [{ body: ['阶跃', { atom: Z }], issue: SHARED_Z }]),
      seed(D, at(days[3]), [{ body: ['阶跃', { atom: Z }], issue: SHARED_Z }]),
      seedSample(T, at(quiet[2]), [{ body: [{ atom: Z }, '了'] }]),
    ])
  })
  test.afterAll(() => { stopBackend(backend); backend = null })

  test('反馈面板里 to text:挨着原子才点得了,字不变、Ctrl+Z 恢复;共享的一行存时问 all / only this', async ({ page }, testInfo) => {
    await openCompare(page, plan.dates[plan.days[2]])
    await feedbackTab(page)
    await rowIn(page, `atom:${Z}`, C).getByTestId('feedback-row-edit').click()
    await expect(panel(page)).toBeVisible()
    await expect(panel(page)).toHaveAttribute('data-editing', C)
    const btn = panel(page).getByTestId('feedback-unmark')
    await expect(btn).toHaveText('to text')
    await caret(page, 'feedback', 1)
    await expect(btn).toBeDisabled()                                       // 没挨着原子:灰的
    await expect(btn).toHaveAttribute('title', /^to text: with the cursor next to a 原子/)
    await caret(page, 'feedback', 2)                                       // 紧贴在原子前面
    await expect(btn).toBeEnabled()
    await shot(page, testInfo, 'feedback-panel', 'atom-to-text-panel.png')
    await btn.click()
    await expect.poll(() => lineState(page, 'feedback')).toEqual({ text: `阶跃${Z}`, atoms: [] })
    await page.keyboard.press('Control+z')
    await expect.poll(() => lineState(page, 'feedback')).toEqual({ text: `阶跃${Z}`, atoms: [Z] })
    await caret(page, 'feedback', 2 + Z.length)                            // 紧贴在原子后面
    await btn.click()
    await expect.poll(() => lineState(page, 'feedback')).toEqual({ text: `阶跃${Z}`, atoms: [] })
    await page.keyboard.press('Enter')
    await expect(panel(page)).toBeVisible()                                // 原子没了算内容变了:先问
    await expect(page.getByTestId('feedback-share-count')).toHaveText('shared by 2 places')
    await page.getByTestId('feedback-share-only').click()
    await expect(panel(page)).toHaveCount(0)
    await saved(page)
    const st = (await stored()).state
    const c = recOf(st, C), d = recOf(st, D)
    expect(c.lines).toEqual([{ body: ['阶跃', { exit: Z, prior: 'atom' }] }])  // 留下一处退出,另立(不带共享标识)
    expect(c.note).toBe(`阶跃${Z}`)
    expect(d.lines).toEqual([{ body: ['阶跃', { atom: Z }], issue: SHARED_Z }])
  })

  test('正样本 note 里 to text:原子换成退出,note 不变', async ({ page }) => {
    await openCompare(page, plan.dates[plan.days[2]])
    await selectSample(page, T)
    const btn = smp(page).getByTestId('sample-unmark')
    await caret(page, 'sample', Z.length)
    await expect(btn).toBeEnabled()
    await btn.click()
    await expect.poll(() => lineState(page, 'sample')).toEqual({ text: `${Z}了`, atoms: [] })
    await page.keyboard.press('Enter')
    await saved(page)
    const t = recOf((await stored()).state, T)
    expect(t.lines).toEqual([{ body: [{ exit: Z, prior: 'atom' }, '了'] }])
    expect(t.note).toBe(`${Z}了`)
  })

  test('all to text:面板开着点不了;确认行分四类数;一批存完、盲看标记照原样;提示列表与侧栏跟着变;undo 换回;ok 后撤不了', async ({ page }, testInfo) => {
    const before = (await stored()).state
    await openCompare(page, plan.dates[plan.days[0]])
    await feedbackTab(page)
    const btn = group(page, `atom:${X}`).getByTestId('feedback-group-to-text')
    // 反馈面板开着:点不了,悬停写先存或关掉
    await rowIn(page, `atom:${X}`, B).getByTestId('feedback-row-edit').click()
    await expect(panel(page)).toBeVisible()
    await expect(btn).toBeDisabled()
    await expect(btn).toHaveAttribute('title', /^save or close first: the feedback panel/)
    await page.keyboard.press('Escape')
    await expect(panel(page)).toHaveCount(0)
    await expect(btn).toBeEnabled()
    // 确认行
    await btn.click()
    const row = group(page, `atom:${X}`).getByTestId('feedback-to-text-confirm')
    await expect(row).toBeVisible()
    const counts = await row.locator('.ann-k').allTextContents()
    expect(counts).toEqual(['group 2', 'samples 1', 'other_patterns 1', 'blind_kept 1'])
    await shot(page, testInfo, 'feedback-page', 'atom-to-text-confirm.png')
    await row.getByTestId('feedback-to-text-confirm-btn').click()
    await saved(page)
    // 重读标注:盲看标记之外各处都没有 X,原话逐字不变,共享的一行各处仍一样、共享标识不变
    const after = (await stored())
    expect(after.violations ?? []).toEqual([])
    const st = after.state
    for (const id of [A, B, S, O]) {
      expect(atomsOf(recOf(st, id)), id).not.toContain(X)
      expect(recOf(st, id).note, id).toBe(recOf(before, id).note)
      expect(recOf(st, id).lines.map((l: any) => textOf(l.body)), id).toEqual(recOf(before, id).lines.map((l: any) => textOf(l.body)))
    }
    expect(recOf(st, A).lines[0]).toEqual({ ...recOf(before, A).lines[0], body: [`${X}后又回落`] })   // 行首、共享标识不动
    expect(recOf(st, B).lines[0]).toEqual({ ...recOf(before, B).lines[0], body: [`${X}后又回落`] })
    expect(recOf(st, A).lines[1].body).toEqual([`第二行${X}`])
    expect(recOf(st, BL)).toEqual(recOf(before, BL))                     // 盲看标记照原样
    for (const id of [C, D, T]) expect(recOf(st, id)).toEqual(recOf(before, id))
    // 侧栏:X 那一组没了,原来的各处按各自那一行成组
    await expect(group(page, `atom:${X}`)).toHaveCount(0)
    await expect.poll(async () => (await rowIn(page, SHARED_X, A).count()) + (await rowIn(page, SHARED_X, B).count())).toBe(2)
    await expect(rowIn(page, `${A}/2`, A)).toHaveCount(1)
    // 图上方一行 to text … undo
    const note = page.getByTestId('notice-to-text')
    await expect(note).toBeVisible()
    await expect(note.getByTestId('notice-to-text-atom')).toHaveText(X)
    // 提示列表里 X 只剩盲看那一处(在样本 note 里打触发字看,看完丢掉不存)
    await selectSample(page, S)
    await caret(page, 'sample', 0)
    await page.keyboard.type('[')
    const hint = smp(page).locator(`[data-testid="sample-hint-col"][data-col="atom"] [data-testid="sample-hint"][data-text="${X}"]`)
    await expect(hint).toHaveAttribute('data-places', '1')
    await page.keyboard.press('Escape')
    await page.keyboard.press('Escape')
    await expect.poll(() => page.evaluate(() => (window as any).__e2e.sn().dirty)).toBe(false)
    // undo:各处恢复成原子(逐条和退回之前一样),那一组回来
    await page.getByTestId('annotation-tab-feedback').click()
    await expect(note.getByTestId('notice-to-text-undo')).toBeEnabled()
    await note.getByTestId('notice-to-text-undo').click()
    await saved(page)
    await expect(note).toHaveCount(0)
    const back = (await stored()).state
    for (const id of [A, B, S, O, BL, C, D, T]) expect(recOf(back, id), id).toEqual(recOf(before, id))
    await expect(group(page, `atom:${X}`)).toHaveCount(1)
    // 再退一次、点 ok:没有 undo
    await group(page, `atom:${X}`).getByTestId('feedback-group-to-text').click()
    await group(page, `atom:${X}`).getByTestId('feedback-to-text-confirm-btn').click()
    await saved(page)
    await expect(note).toBeVisible()
    await note.getByTestId('notice-to-text-ok').click()
    await expect(page.getByTestId('notice-to-text-undo')).toHaveCount(0)
    expect(atomsOf(recOf((await stored()).state, A))).not.toContain(X)
  })

  test('locate:从面板定位到侧栏那一组,面板不关;rename:所有用到的地方一起换字,可撤', async ({ page }, testInfo) => {
    const NEW = '成交萎缩'
    await openCompare(page, plan.dates[plan.days[3]])
    await feedbackTab(page)
    const before = (await stored()).state
    expect(atomsOf(recOf(before, D))).toEqual([Z])
    const gz = group(page, `atom:${Z}`)
    await rowIn(page, `atom:${Z}`, D).getByTestId('feedback-row-edit').click()
    await expect(panel(page)).toHaveAttribute('data-editing', D)
    // 没挨着原子:locate 是灰的;把那一组收起、侧栏翻到别的页,再挨着原子点 locate
    await caret(page, 'feedback', 0)
    const locate = panel(page).getByTestId('feedback-locate')
    await expect(locate).toBeDisabled()
    await gz.getByTestId('feedback-group-collapse').click()
    await expect(gz).toHaveAttribute('data-collapsed', 'true')
    await page.evaluate(() => { (window as any).__e2e.ann().tab = 'selection' })
    await expect(page.getByTestId('feedback-page')).toHaveCount(0)
    await caret(page, 'feedback', '阶跃'.length + Z.length)
    await expect(locate).toBeEnabled()
    await expect(locate).toHaveAttribute('data-atom', Z)
    await locate.click()
    await expect(gz).toBeVisible()
    await expect(gz).toHaveAttribute('data-collapsed', 'false')
    await expect(gz).toHaveAttribute('data-located', 'true')
    await expect(gz).toBeInViewport()
    await expect(panel(page)).toHaveAttribute('data-editing', D)                  // 面板还开着
    expect((await lineState(page, 'feedback')).atoms).toEqual([Z])
    await expect(gz).toHaveAttribute('data-located', 'false', { timeout: 10_000 })   // 闪一下就没
    // 面板开着:rename 点不了;关掉面板后点
    const rename = gz.getByTestId('feedback-group-rename')
    await expect(rename).toBeDisabled()
    await page.keyboard.press('Escape')
    await expect(panel(page)).toHaveCount(0)
    await expect(rename).toBeEnabled()
    await rename.click()
    const input = gz.getByTestId('feedback-rename-input')
    await expect(input).toHaveValue(Z)
    await expect(input).toBeFocused()
    await expect(gz.getByTestId('feedback-rename-confirm')).toBeDisabled()        // 字没变
    await input.fill(NEW)
    await expect(gz.getByTestId('feedback-rename-group')).toHaveText('group 1')
    await expect(gz.getByTestId('feedback-rename-blind')).toHaveText('blind_kept 0')
    await expect(gz.getByTestId('feedback-rename-merge')).toHaveCount(0)
    await shot(page, testInfo, 'feedback-page', 'atom-rename.png')
    await gz.getByTestId('feedback-rename-confirm').click()
    await saved(page)
    const after = (await stored()).state
    expect(atomsOf(recOf(after, D))).toEqual([NEW])
    expect(recOf(after, D).note).toBe(`阶跃${NEW}`)
    expect(recOf(after, D).lines[0].issue).toBe(recOf(before, D).lines[0].issue)
    for (const id of [A, B, S, O, BL, C, T]) expect(recOf(after, id), id).toEqual(recOf(before, id))
    await expect(group(page, `atom:${Z}`)).toHaveCount(0)
    await expect(group(page, `atom:${NEW}`)).toHaveAttribute('data-places', '1')
    await expect(group(page, `atom:${NEW}`)).toHaveAttribute('data-collapsed', 'false')
    const note = page.getByTestId('notice-to-text')
    await expect(note.getByTestId('notice-to-text-kind')).toHaveText('rename')
    await expect(note.getByTestId('notice-to-text-atom')).toHaveText(Z)
    await expect(note.getByTestId('notice-to-text-to')).toHaveText(NEW)
    // undo:逐条换回
    await note.getByTestId('notice-to-text-undo').click()
    await saved(page)
    const back = (await stored()).state
    for (const id of [A, B, S, O, BL, C, D, T]) expect(recOf(back, id), id).toEqual(recOf(before, id))
    await expect(group(page, `atom:${Z}`)).toHaveCount(1)
  })
})
