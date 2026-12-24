import { test, expect, type Locator, type Page, type TestInfo } from '@playwright/test'
import { copyFileSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { REPO, routeTo, startBackend, stopBackend, type Backend } from './annotateHelpers'

/**
 * 对照窗、`places`、`locate` 按特征(`.scratch/feature-unification/spec.md` 第 8 节「对照窗、`places`、`locate`」,D3)。
 * 临时后端加临时标注目录,现成的 app new_step 加一份手写的 mapping(同 e2e/feedback-atom-peek.spec.ts),主图股票 CRNC,
 * 开跑前在 compare 里读一遍图上的买点日现挑。写只写在临时标注目录里。
 *
 * 预置(经后端保存接口写,和页面同一个校验):特征 F「缩量阴跌」(有特征记录,所以没标的同样的字自动匹配上它),
 * 当前 pattern W底:
 * - A:CRNC 第一个买点日的反馈,两行——第一行「【F】后又回落」挂 step、声明了现象时段,第二行「第二行」(没引用 F,不列);
 * - B:CRNC 第二个买点日的反馈,一行「【F】再跌」(主动引用);
 * - C:AAPL 2025-03-03 的反馈,一行「又见F」挂 step(存下一批候选),F 没标、是自动匹配;
 * - S:CRNC 一个不是买点日的正样本,一行「回踩F」,自动匹配;
 * - E:CRNC 第三个买点日的反馈,一行「又F」,F 退出了({exit});
 * - 框 K:CRNC 上画成 F 的框,压着 B 那一天。
 * 即两处主动引用(A、B)、两处自动匹配(C、S)、一处退出(E)。
 *
 * 覆盖(串行,后一条用前一条存下的):
 * 1. 翻得到四处、`places 4`,退出的 E 不在;每一处只列引用它的那句原话、图上只标这一处的范围;框 K 不画进窗里。
 *    截图 feature-peek-auto.png(翻到自动匹配的 C);
 * 2. 三个入口各打开同一个特征的窗:光标挨着自动匹配上的字时的 `places n`、提示列表里特征那一条的处数、侧栏特征组
 *    组头的 `places`(只靠自动匹配也有);光标挨着自动匹配上的字时 `locate` 把侧栏那一组展开、滚到看得见;
 * 3. 盲看标记(再加一条 BL「像F」,自动匹配):在窗里退掉它这一处,`places` 少一处,BL 照旧列在窗里(划线);
 *    关窗重开它还在,点它恢复,`places` 加回。截图 feature-peek-blind.png。
 *
 * 环境变量 PATH2_E2E_SHOTS 给了目录时,截图另复制一份到那里(给人过目)。
 */

const SYMBOL = 'CRNC'
const OTHER = 'AAPL'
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
const F = '缩量阴跌'
const FEAT = 'w-e2e-70'
const A = 'f-e2e-971', B = 'f-e2e-972', C = 'f-e2e-973', E = 'f-e2e-974', BL = 'f-e2e-975', S = 's-e2e-976', K = 'b-e2e-977'
const C_DAY = '2025-03-03'
const C_FAMILY: [string, string][] = [['2025-02-24', '2025-02-27'], ['2025-02-24', '2025-02-28']]

interface Plan { dates: string[]; days: number[]; quiet: number[]; aStretch: { start: string; end: string } }
let backend: Backend | null = null
let plan: Plan

const textOf = (body: any[]) => body.map(e => (typeof e === 'string' ? e : e.atom ?? e.exit)).join('')
const view = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.view[key], k)
const annOf = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.ann()[key], k)
const fbOf = (page: Page, k: string) => page.evaluate(key => JSON.parse(JSON.stringify((window as any).__e2e.fb()[key] ?? null)), k)
const panel = (page: Page) => page.getByTestId('feedback-panel')
const peek = (page: Page) => page.getByTestId('peek')
const group = (page: Page, key: string) => page.locator(`[data-testid="feedback-group"][data-key="${key}"]`)
const rowIn = (page: Page, key: string, id: string) => group(page, key).locator(`[data-testid="feedback-row"][data-id="${id}"]`)
/** 把光标放到面板第 k 行的 at 处 */
const caret = (page: Page, at: number, k = 0) => page.evaluate(([at, k]) => {
  const ta = document.querySelectorAll<HTMLTextAreaElement>('[data-testid="feedback-note"]')[k as number]
  ta.focus()
  ta.setSelectionRange(at as number, at as number)
  document.dispatchEvent(new Event('selectionchange'))
}, [at, k] as const)
/** 小图上:各标记(小字、起止、实线与否)、样本三角的日子、各系列的名字;小图还没画出来(K 线在取)时为 null */
const peekChart = (page: Page) => page.evaluate(() => {
  const opt = (window as any).__e2ePeek?.chart()?.getOption()
  if (!opt) return null
  const dates: string[] = opt.xAxis[0].data
  const series = (name: string) => opt.series.find((s: any) => s.name === name)
  const marks = series('peek-marks')
  return {
    marks: (marks?.data ?? []).map((d: number[], i: number) =>
      ({ label: marks.labels[i], start: dates[d[0]], end: dates[d[1]], solid: d[3] === 1 })),
    samples: (series('annotation-samples')?.data ?? []).map((d: number[]) => dates[d[0]]),
    names: opt.series.map((s: any) => s.name as string),
  }
})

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
    return [A, B, C].every(id => st?.[id]?.status)
  }, { timeout: 120_000 }).toBe(true)
}

/** 从侧栏 edit 打开 B 的面板。 */
async function editB(page: Page) {
  await rowIn(page, `feature:${F}`, B).getByTestId('feedback-row-edit').click()
  await expect(panel(page)).toBeVisible()
  await expect(panel(page)).toHaveAttribute('data-editing', B)
}

/** 窗里从现在这一处一直往后翻,翻到 id 为止(最多翻一圈)。 */
async function stepTo(page: Page, id: string) {
  for (let k = 0; k < 8 && (await peek(page).getAttribute('data-id')) !== id; k++) await page.getByTestId('peek-next').click()
  await expect(peek(page)).toHaveAttribute('data-id', id)
}

/** 窗里翻一圈,各处的编号。 */
async function allIds(page: Page): Promise<string[]> {
  const n = Number((await page.getByTestId('peek-count').textContent())!.split('/')[1])
  const out: string[] = []
  for (let k = 0; k < n; k++) {
    out.push((await peek(page).getAttribute('data-id'))!)
    await page.getByTestId('peek-next').click()
  }
  return out
}

async function shot(page: Page, testInfo: TestInfo, target: Locator | null, name: string) {
  const path = testInfo.outputPath(name)
  if (target) await target.screenshot({ path, scale: 'device' })
  else await page.screenshot({ path, fullPage: true, scale: 'device' })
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
function seed(id: string, symbol: string, day: string, lines: any[], extra: Record<string, unknown> = {}) {
  const nodes: string[] = []
  for (const l of lines) for (const b of l.nodes ?? []) if (!nodes.includes(b.node)) nodes.push(b.node)
  return { kind: 'feedback', id, base: null, value: {
    id, symbol, pattern: PATTERN, app_id: APP, app_ver: 'v0', source: 'picked', start: day, end: day, target: 'point',
    reference: { node: 'step', spans: [[day, day]] },
    note: lines.map(l => textOf(l.body)).join('\n'), ...(nodes.length ? { nodes } : {}), lines, ...extra } }
}

test.use({ viewport: { width: 2560, height: 1440 } })

test.describe('对照窗、places、locate 按特征(new_step + 手写 mapping,CRNC 与 AAPL)', () => {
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
    expect(got.days.length, `${SYMBOL} 上 ${APP} 至少要有 3 个买点日`).toBeGreaterThanOrEqual(3)
    const step = Math.max(1, Math.floor(got.days.length / 3))
    const days = [0, 1, 2].map(k => got.days[k * step])
    const quiet = [30, 40].map(k => Math.max(5, got.days[0] - k))
    for (const q of quiet) expect(got.days).not.toContain(q)
    const at = (i: number) => got.dates[i]
    plan = { dates: got.dates, days, quiet, aStretch: { start: at(days[0] - 4), end: at(days[0] - 3) } }
    await postOps(backend, [
      { kind: 'feature', id: FEAT, base: null, value: { id: FEAT, name: F } },
      seed(A, SYMBOL, at(days[0]), [
        { body: [{ atom: F }, '后又回落'], nodes: [{ node: 'step', seen: [[at(days[0] - 6), at(days[0] - 2)]], ver: 'v0' }],
          stretch: plan.aStretch },
        { body: ['第二行'] }]),
      seed(B, SYMBOL, at(days[1]), [{ body: [{ atom: F }, '再跌'] }]),
      seed(C, OTHER, C_DAY, [{ body: [`又见${F}`], nodes: [{ node: 'step', seen: C_FAMILY, ver: 'v0' }] }]),
      seed(E, SYMBOL, at(days[2]), [{ body: ['又', { exit: F }] }]),
      { kind: 'sample', id: S, base: null, value: {
        id: S, symbol: SYMBOL, date: at(quiet[0]), pattern: PATTERN, judgment: 'pos', members: [], note: `回踩${F}`,
        lines: [{ body: [`回踩${F}`] }] } },
      { kind: 'box', id: K, base: null, value: { id: K, symbol: SYMBOL, feature: FEAT, start: at(days[1] - 3), end: at(days[1] + 1) } },
    ])
  })
  test.afterAll(() => { stopBackend(backend); backend = null })

  test('翻得到两处主动引用、两处自动匹配,退出的那处不在,places 4;每处只列引用它的那句、图上只标这一处的范围;框不画进窗里', async ({ page }, testInfo) => {
    await openCompare(page, plan.dates[plan.days[1]])
    await feedbackTab(page)
    await editB(page)
    await caret(page, F.length)
    const places = panel(page).getByTestId('feedback-places')
    await expect(places).toHaveText('places 4')
    await places.click()
    await expect(peek(page)).toHaveAttribute('data-feature', F)
    await expect(page.getByTestId('peek-feature')).toHaveText(F)
    await expect(page.getByTestId('peek-count')).toHaveText('1/4')
    expect((await allIds(page)).sort()).toEqual([A, B, C, S].sort())          // E(退出的)不在
    // C:自动匹配(画线、不能点);标行首 step 那批候选合成的一段
    await stepTo(page, C)
    await expect(page.getByTestId('peek-body')).toHaveText([`又见${F}`])
    await expect(page.getByTestId('peek-body-auto_matched')).toHaveText([F])
    await expect(page.getByTestId('peek-body-auto_matched')).toHaveAttribute('data-click', 'false')
    await expect.poll(async () => (await peekChart(page))?.marks).toEqual(
      [{ label: 'step', start: C_FAMILY[1][0], end: C_FAMILY[1][1], solid: false }])
    await shot(page, testInfo, peek(page), 'feature-peek-auto.png')
    // S:自动匹配的正样本,标样本日那一天
    await stepTo(page, S)
    await expect(page.getByTestId('peek-body')).toHaveText([`回踩${F}`])
    await expect.poll(async () => (await peekChart(page))?.marks).toEqual(
      [{ label: 'range', start: plan.dates[plan.quiet[0]], end: plan.dates[plan.quiet[0]], solid: false }])
    await expect.poll(async () => (await peekChart(page))?.samples).toEqual([plan.dates[plan.quiet[0]]])
    // A:两行里只列引用 F 的那一行;声明了现象时段,只标它
    await stepTo(page, A)
    await expect(page.getByTestId('peek-line')).toHaveCount(1)
    await expect(page.getByTestId('peek-body')).toHaveText([`${F}后又回落`])
    await expect(page.getByTestId('peek-body-atom')).toHaveText([F])
    await expect.poll(async () => (await peekChart(page))?.marks).toEqual(
      [{ label: 'stretch', start: plan.aStretch.start, end: plan.aStretch.end, solid: true }])
    // B:框 K 压着这一天,窗里只有 B 的日期范围,没有画框的系列
    await stepTo(page, B)
    await expect.poll(async () => (await peekChart(page))?.marks).toEqual(
      [{ label: 'range', start: plan.dates[plan.days[1]], end: plan.dates[plan.days[1]], solid: false }])
    const names = (await peekChart(page))!.names
    expect(names).toContain('peek-marks')
    expect(names).not.toContain('annotation-boxes')
    await page.getByTestId('peek-close').click()
    await expect(peek(page)).toHaveCount(0)
  })

  test('三个入口打开同一个特征的窗:光标挨着自动匹配上的字、提示列表里特征那一条、侧栏特征组组头;locate 展开那一组', async ({ page }) => {
    await openCompare(page, plan.dates[plan.days[1]])
    await feedbackTab(page)
    await editB(page)
    // 一:在 B 的面板里打一段自动匹配上 F 的字,光标挨着它
    const typed = `${F}再跌又${F}`
    await caret(page, `${F}再跌`.length)
    await page.keyboard.type(`又${F}`)
    const hints = panel(page).getByTestId('feedback-hints')
    await caret(page, typed.length)
    if (await hints.count()) await page.keyboard.press('Escape')               // 收起提示(它浮在工具行上面);面板不关
    await expect(hints).toHaveCount(0)
    await expect(panel(page)).toBeVisible()
    const feats = panel(page).locator('[data-testid="feedback-feature"]')
    await expect(feats).toHaveCount(2)
    await expect(feats.nth(1)).toHaveAttribute('data-state', 'auto_matched')
    const places = panel(page).getByTestId('feedback-places')
    await expect(places).toHaveText('places 4')
    await expect(places).toHaveAttribute('data-word', F)
    await places.click()
    await expect(peek(page)).toHaveAttribute('data-feature', F)
    await expect(page.getByTestId('peek-count')).toHaveText('1/4')
    await page.getByTestId('peek-close').click()
    // locate:先把那一组收起,光标挨着自动匹配上的字点 locate,那一组展开、滚到看得见、闪一下
    const g = group(page, `feature:${F}`)
    await g.getByTestId('feedback-group-collapse').click()
    await expect(g).toHaveAttribute('data-collapsed', 'true')
    await caret(page, typed.length)
    const locate = panel(page).getByTestId('feedback-locate')
    await expect(locate).toBeEnabled()
    await expect(locate).toHaveAttribute('data-word', F)
    await locate.click()
    await expect(g).toHaveAttribute('data-collapsed', 'false')
    await expect(g).toHaveAttribute('data-located', 'true')
    await expect(g).toBeInViewport()
    // 二:提示列表(打 `[`)里 F 那一条右边的处数
    await caret(page, typed.length)
    await page.keyboard.type('[')
    await expect(hints).toHaveAttribute('data-mode', 'trigger')
    const row = hints.locator(`[data-testid="feedback-hint"][data-text="${F}"]`)
    await expect(row).toHaveAttribute('data-places', '4')
    await row.getByTestId('feedback-hint-places').click()
    await expect(peek(page)).toHaveAttribute('data-feature', F)
    await expect(page.getByTestId('peek-count')).toHaveText('1/4')
    await page.keyboard.press('Escape')                                        // 收提示
    await page.keyboard.press('Escape')                                        // 关窗
    await expect(peek(page)).toHaveCount(0)
    // 三:侧栏特征组组头的 places(面板开着照样点得了)
    await g.getByTestId('feedback-group-peek').click()
    await expect(peek(page)).toHaveAttribute('data-feature', F)
    await expect(page.getByTestId('peek-count')).toHaveText('1/4')
    await expect(panel(page)).toBeVisible()
  })

  test('盲看标记:窗里退掉这一处,places 少一处、它照旧列在窗里;关窗重开还在,点它恢复,places 加回', async ({ page }, testInfo) => {
    await postOps(backend!, [
      seed(BL, SYMBOL, plan.dates[plan.quiet[1]], [{ body: [`像${F}`] }], { source: 'random', answer: 'neg', reference: undefined }),
    ])
    await openCompare(page, plan.dates[plan.days[1]])
    await feedbackTab(page)
    await editB(page)
    await caret(page, F.length)
    const places = panel(page).getByTestId('feedback-places')
    await expect(places).toHaveText('places 5')
    await places.click()
    await expect(page.getByTestId('peek-count')).toContainText('/5')
    await stepTo(page, BL)
    const auto = peek(page).locator('[data-testid="peek-body-auto_matched"]')
    await expect(auto).toHaveAttribute('data-click', 'true')
    await auto.click()
    const exit = peek(page).locator('[data-testid="peek-body-exit"]')
    await expect(exit).toHaveAttribute('data-text', F)
    await expect(peek(page)).toHaveAttribute('data-id', BL)                     // 照旧列在窗里
    await expect(page.getByTestId('peek-count')).toContainText('/5')
    await shot(page, testInfo, peek(page), 'feature-peek-blind.png')
    await expect.poll(async () => {
      const st = (await (await fetch(`${backend!.base}/annotations`)).json()).state
      return st.charts.flatMap((c: any) => c.feedback ?? []).find((f: any) => f.id === BL)?.note_exits ?? null
    }).toEqual([{ line: `像${F}`, line_nth: 0, text: F, nth: 0 }])
    await caret(page, F.length)
    await expect(places).toHaveText('places 4')                                // 不算处数了
    // 关窗重开:它还在,点它恢复
    await page.getByTestId('peek-close').click()
    await caret(page, F.length)
    await places.click()
    await expect(page.getByTestId('peek-count')).toContainText('/5')
    await stepTo(page, BL)
    await exit.click()
    await expect(auto).toHaveAttribute('data-text', F)
    await caret(page, F.length)
    await expect(places).toHaveText('places 5')
  })
})
