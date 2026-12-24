import { test, expect, type Page, type TestInfo } from '@playwright/test'
import { copyFileSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { REPO, routeTo, startBackend, stopBackend, type Backend } from './annotateHelpers'
import { apiBase } from './ports'

/**
 * 对照窗的窗本身与几个入口(`.scratch/feature-unification/spec.md` 第 8 节「对照窗、`places`、`locate`」;按特征认、
 * 自动匹配与退出见 e2e/feature-peek.spec.ts)。这里的 X 只在原话里标了、没有特征记录,按它的字认。临时后端加临时标注
 * 目录,现成的 app new_step 加一份手写的 mapping(同 e2e/feedback-atom-to-text.spec.ts),主图股票 CRNC,开跑前在 compare
 * 里读一遍图上的买点日现挑。写只写在临时标注目录里。
 *
 * 预置(经后端保存接口写,和页面同一个校验):一个说法 X 主动引用在两只股票的三处反馈和一张正样本里,都在当前 pattern W底:
 * - A:CRNC 第一个买点日的反馈,两行——第一行「X后又回落」挂 step(存下的见到的段)与一段现象时段,第二行「第二行」
 *   (没有 X,窗里不列);
 * - B:CRNC 第二个买点日的反馈,一行「X再跌」,行首什么都没挂;
 * - C:AAPL 2025-03-03 的反馈,一行「又见X」挂 step(存下一批候选两段:02-24 → 02-27、02-24 → 02-28),没声明现象时段;
 * - S:CRNC 一个不是买点日的正样本,一行「回踩X」。
 * 图上标的范围逐级退:A 是现象时段(实线)、C 是 step 那批候选合成的一段(虚线)、B 与 S 是日期范围(虚线)。
 * 窗里的次序(当前 pattern 的在前、再按股票、日期):C、S、A、B。
 *
 * 覆盖(串行):
 * 1. 不打扰:从侧栏 edit 打开 B 的面板,挂 step、打半行字、拨一头,光标放回第一行原子后面;点 `places 4` 打开对照窗
 *    (先翻到别处:C),页头一行、只列引用 X 的那句原话、图上标的范围逐处和预置的对上,窗里大半是图;‹ › 翻遍(含 AAPL、正样本)、到头绕回,
 *    窗取得焦点时 ← / → 也翻;× 关掉——面板还开着,草稿(各行的字、原子、行首、拨过的头、当前行)和打开前一样,主图股票
 *    没变,这期间只发过读 K 线的请求(没有让 app 重跑的)。截图 peek-over-subchart.png(默认盖在副图上、主图 K 线可见);
 * 2. 三个入口与 Esc:提示列表(打 `[`)里 X 那一条的处数打开同一个窗、没挑中那一条,之后照常能挑;敲字时同样;
 *    侧栏组头 `places` 打开同一个窗、面板不关;Esc 先收提示、再关窗、再关面板;
 * 3. 拖页头移动、拖右下角调大小、滚轮缩放(看得见的根数变了)、拖动平移(看得见的日期变了);关掉重开、刷新后重开,
 *    位置与大小照旧。截图 peek-enlarged.png;
 * 4. 读不到行情:AAPL 的 K 线请求失败时窗里写 bars load_failed(悬停写原因),面板照旧开着,翻到别处照常画图。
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
const X = '缩量阴跌'
const A = 'f-e2e-981', B = 'f-e2e-982', C = 'f-e2e-983', S = 's-e2e-984'
const C_DAY = '2025-03-03'
const C_SEEN: [string, string] = ['2025-02-24', '2025-02-28']
/** C 的 step 存下的一批候选(同一个起点,终点一天天往后);图上合成一段 C_SEEN */
const C_FAMILY: [string, string][] = [['2025-02-24', '2025-02-27'], C_SEEN]

interface Plan { dates: string[]; days: number[]; quiet: number; aSeen: [string, string]; aStretch: { start: string; end: string } }
let backend: Backend | null = null
let plan: Plan

const textOf = (body: any[]) => body.map(e => (typeof e === 'string' ? e : e.atom)).join('')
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
/** 小图上:各标记(小字、起止、实线与否)、样本三角的日子、K 线区上沿离图顶几像素;小图还没画出来(K 线在取)时为 null */
const peekChart = (page: Page) => page.evaluate(() => {
  const opt = (window as any).__e2ePeek?.chart()?.getOption()
  if (!opt) return null
  const dates: string[] = opt.xAxis[0].data
  const series = (name: string) => opt.series.find((s: any) => s.name === name)
  const marks = series('peek-marks')
  return {
    marks: (marks?.data ?? []).map((d: number[], i: number) =>
      ({ label: marks.labels[i], start: dates[d[0]], end: dates[d[1]], solid: d[3] === 1 })),
    gridTop: opt.grid[0].top as number,
    samples: (series('annotation-samples')?.data ?? []).map((d: number[]) => dates[d[0]]),
  }
})
const shown = async (page: Page) => {
  const c = page.getByTestId('peek-chart')
  return { from: await c.getAttribute('data-shown-from'), to: await c.getAttribute('data-shown-to'),
           bars: Number(await c.getAttribute('data-shown-bars')) }
}
const box = async (page: Page) => (await peek(page).boundingBox())!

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
async function openCompare(page: Page, day: string, route = true) {
  if (route) await routeTo(page, backend!)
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
  await rowIn(page, `feature:${X}`, B).getByTestId('feedback-row-edit').click()
  await expect(panel(page)).toBeVisible()
  await expect(panel(page)).toHaveAttribute('data-editing', B)
}

async function shot(page: Page, testInfo: TestInfo, name: string) {
  const path = testInfo.outputPath(name)
  await page.screenshot({ path, fullPage: true, scale: 'device' })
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
function seed(id: string, symbol: string, day: string, lines: any[]) {
  const nodes: string[] = []
  for (const l of lines) for (const b of l.nodes ?? []) if (!nodes.includes(b.node)) nodes.push(b.node)
  return { kind: 'feedback', id, base: null, value: {
    id, symbol, pattern: PATTERN, app_id: APP, app_ver: 'v0', source: 'picked', start: day, end: day, target: 'point',
    reference: { node: 'step', spans: [[day, day]] },
    note: lines.map(l => textOf(l.body)).join('\n'), ...(nodes.length ? { nodes } : {}), lines } }
}

test.use({ viewport: { width: 2560, height: 1440 } })

test.describe('对照窗(new_step + 手写 mapping,CRNC 与 AAPL)', () => {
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
    expect(got.days.length, `${SYMBOL} 上 ${APP} 至少要有 2 个买点日`).toBeGreaterThanOrEqual(2)
    const days = [got.days[0], got.days[Math.max(1, Math.floor(got.days.length / 2))]]
    const quiet = Math.max(10, got.days[0] - 30)
    expect(got.days).not.toContain(quiet)
    const at = (i: number) => got.dates[i]
    plan = { dates: got.dates, days, quiet, aSeen: [at(days[0] - 6), at(days[0] - 2)],
             aStretch: { start: at(days[0] - 4), end: at(days[0] - 3) } }
    await postOps(backend, [
      seed(A, SYMBOL, at(days[0]), [
        { body: [{ atom: X }, '后又回落'], nodes: [{ node: 'step', seen: [plan.aSeen], ver: 'v0' }], stretch: plan.aStretch },
        { body: ['第二行'] }]),
      seed(B, SYMBOL, at(days[1]), [{ body: [{ atom: X }, '再跌'] }]),
      seed(C, OTHER, C_DAY, [{ body: ['又见', { atom: X }], nodes: [{ node: 'step', seen: C_FAMILY, ver: 'v0' }] }]),
      { kind: 'sample', id: S, base: null, value: {
        id: S, symbol: SYMBOL, date: at(quiet), pattern: PATTERN, judgment: 'pos', members: [], note: `回踩${X}`,
        lines: [{ body: ['回踩', { atom: X }] }] } },
    ])
  })
  test.afterAll(() => { stopBackend(backend); backend = null })

  test('不打扰:翻遍各处再关掉,面板、草稿、主图股票都和打开前一样,没有让 app 重跑;页头、原话、图上的标记逐处对上', async ({ page }, testInfo) => {
    await openCompare(page, plan.dates[plan.days[1]])
    await feedbackTab(page)
    await editB(page)
    // +line 另起一行、挂 step(点 node 只挂当前行,不另起)、打半行字、拨一头,光标放回第一行原子后面
    await panel(page).getByTestId('feedback-add-line').click()
    await panel(page).locator('[data-testid="feedback-node"][data-node="step"]').click()
    await page.keyboard.type('半行')
    const start = panel(page).locator('[data-testid="feedback-line"]').nth(1)
      .locator('[data-testid="feedback-head-date"][data-node="step"][data-end="start"]')
    await start.click()
    await page.keyboard.press('ArrowUp')
    await expect(start).toHaveAttribute('data-state', 'moved')
    await caret(page, X.length)
    const before = await fbOf(page, 'panel')
    expect(before.cur).toBe(0)
    const statusC = await rowIn(page, `feature:${X}`, C).getByTestId('feedback-row-status').textContent()
    // 打开(先翻到别处:C)
    const reqs: string[] = []
    const onReq = (r: any) => { if (r.url().startsWith(apiBase)) reqs.push(`${r.method()} ${r.url().slice(apiBase.length)}`) }
    page.on('request', onReq)
    const places = panel(page).getByTestId('feedback-places')
    await expect(places).toHaveText('places 4')
    await places.click()
    await expect(peek(page)).toBeVisible()
    await expect(peek(page)).toHaveAttribute('data-feature', X)
    // C(AAPL)
    await expect(peek(page)).toHaveAttribute('data-id', C)
    await expect(page.getByTestId('peek-count')).toHaveText('1/4')
    await expect(page.getByTestId('peek-symbol')).toHaveText(OTHER)
    await expect(page.getByTestId('peek-range')).toHaveText(C_DAY)
    // 种类、pattern、状态收在股票与日期的悬停里(页头只一行);当前 pattern 的不写 pattern
    const meta = page.getByTestId('peek-meta')
    await expect(meta).toHaveAttribute('data-kind', 'feedback')
    await expect(meta).toHaveAttribute('data-status', statusC!)
    await expect(meta).toHaveAttribute('title', new RegExp(`status ${statusC}`))
    await expect(meta).not.toHaveAttribute('title', /pattern /)
    await expect(page.getByTestId('peek-body')).toHaveText([`又见${X}`])
    await expect(page.getByTestId('peek-body-atom')).toHaveText([X])
    await expect(peek(page)).not.toContainText('step')                            // 行首挂的 node 不列成文字
    await expect(page.getByTestId('peek-chart')).toBeVisible()
    // 没声明现象时段:标行首 step 那批候选合成的一段(虚线),不是一段一条
    await expect.poll(async () => (await peekChart(page))?.marks).toEqual(
      [{ label: 'step', start: C_SEEN[0], end: C_SEEN[1], solid: false }])
    const sh = await shown(page)
    expect(sh.from! <= C_SEEN[0] && sh.to! >= C_DAY).toBe(true)                   // 默认图窗包住范围与标记
    // 窗里大半是图:K 线区贴着图顶,图占窗高的八成以上
    expect((await peekChart(page))!.gridTop).toBeLessThan(12)
    const chartBox = (await page.getByTestId('peek-chart').boundingBox())!
    expect(chartBox.height / (await box(page)).height).toBeGreaterThan(0.8)
    await shot(page, testInfo, 'peek-over-subchart.png')
    // 窗默认盖在副图那一带,不遮主图的 K 线区
    const sub = (await page.locator('.sub-outer').boundingBox())!
    const kline = await page.evaluate(() => {
      const g = (window as any).__e2e.chartMain().getOption().grid[0]
      return document.querySelector('.main-chart')!.getBoundingClientRect().top + g.top + g.height
    })
    const r0 = await box(page)
    expect(r0.y).toBeGreaterThanOrEqual(kline)
    expect(r0.y).toBeLessThan(sub.y + sub.height)
    // S(正样本)
    await page.getByTestId('peek-next').click()
    await expect(peek(page)).toHaveAttribute('data-id', S)
    await expect(page.getByTestId('peek-count')).toHaveText('2/4')
    await expect(page.getByTestId('peek-symbol')).toHaveText(SYMBOL)
    await expect(page.getByTestId('peek-range')).toHaveText(plan.dates[plan.quiet])
    await expect(meta).toHaveAttribute('data-kind', 'sample')
    await expect(meta).toHaveAttribute('data-judgment', 'pos')
    await expect(meta).toHaveAttribute('data-status', '')
    await expect(page.getByTestId('peek-body')).toHaveText([`回踩${X}`])
    // 什么都没挂:标样本日那一天
    await expect.poll(async () => (await peekChart(page))?.marks).toEqual(
      [{ label: 'range', start: plan.dates[plan.quiet], end: plan.dates[plan.quiet], solid: false }])
    await expect.poll(async () => (await peekChart(page))?.samples).toEqual([plan.dates[plan.quiet]])
    // A(两行里只列含 X 的那一行;声明了现象时段:只标它,实线,行首的 step 不标)
    await page.getByTestId('peek-next').click()
    await expect(peek(page)).toHaveAttribute('data-id', A)
    await expect(page.getByTestId('peek-body')).toHaveText([`${X}后又回落`])
    await expect.poll(async () => (await peekChart(page))?.marks).toEqual(
      [{ label: 'stretch', start: plan.aStretch.start, end: plan.aStretch.end, solid: true }])
    // B(存下的那一版,不是面板里的草稿),再往后绕回 C
    await page.getByTestId('peek-next').click()
    await expect(peek(page)).toHaveAttribute('data-id', B)
    await expect(page.getByTestId('peek-body')).toHaveText([`${X}再跌`])
    await expect.poll(async () => (await peekChart(page))?.marks).toEqual(
      [{ label: 'range', start: plan.dates[plan.days[1]], end: plan.dates[plan.days[1]], solid: false }])
    await page.getByTestId('peek-next').click()
    await expect(peek(page)).toHaveAttribute('data-id', C)
    // 窗取得焦点时 ← / →
    await page.getByTestId('peek-count').click()
    await page.keyboard.press('ArrowLeft')
    await expect(peek(page)).toHaveAttribute('data-id', B)
    await expect(page.getByTestId('peek-count')).toHaveText('4/4')
    await page.keyboard.press('ArrowRight')
    await expect(peek(page)).toHaveAttribute('data-id', C)
    // 关掉
    await page.getByTestId('peek-close').click()
    await expect(peek(page)).toHaveCount(0)
    page.off('request', onReq)
    await expect(panel(page)).toBeVisible()
    expect(await fbOf(page, 'panel')).toEqual(before)
    expect(await view(page, 'symbol')).toBe(SYMBOL)
    expect(reqs.filter(r => !/^GET \/ohlc\?symbol=[A-Z]+$/.test(r)), reqs.join('\n')).toEqual([])
    expect(reqs).toContain(`GET /ohlc?symbol=${OTHER}`)
  })

  test('三个入口打开同一个窗;从提示列表的处数打开不挑中那一条、之后照常能挑;Esc 先收提示、再关窗、再关面板', async ({ page }) => {
    await openCompare(page, plan.dates[plan.days[1]])
    await feedbackTab(page)
    await editB(page)
    const line = () => page.evaluate(() => document.querySelector<HTMLTextAreaElement>('[data-testid="feedback-note"]')!.value)
    // 触发字:一列特征
    await caret(page, X.length + 2)
    await page.keyboard.type('[')
    const hints = panel(page).getByTestId('feedback-hints')
    await expect(hints).toHaveAttribute('data-mode', 'trigger')
    const row = hints.locator(`[data-testid="feedback-hint"][data-text="${X}"]`)
    await expect(row).toHaveAttribute('data-places', '4')
    await row.getByTestId('feedback-hint-places').click()
    await expect(peek(page)).toHaveAttribute('data-feature', X)
    await expect(page.getByTestId('peek-count')).toHaveText('1/4')
    expect(await line()).toBe(`${X}再跌[`)                                         // 没挑
    await expect(hints).toBeVisible()
    await row.click()                                                              // 之后照常能挑
    await expect.poll(line).toBe(`${X}再跌${X}`)
    await expect(peek(page)).toBeVisible()
    await page.getByTestId('peek-close').click()
    // 敲字
    await caret(page, `${X}再跌${X}`.length)
    await page.keyboard.type(X.slice(0, 2))
    await expect(hints).toHaveAttribute('data-mode', 'typed')
    await hints.locator(`[data-testid="feedback-hint"][data-kind="feature"][data-text="${X}"]`).getByTestId('feedback-hint-places').click()
    await expect(peek(page)).toHaveAttribute('data-feature', X)
    await expect(page.getByTestId('peek-count')).toHaveText('1/4')
    // Esc:先收提示、再关窗、再关面板
    await page.keyboard.press('Escape')
    await expect(hints).toHaveCount(0)
    await expect(peek(page)).toBeVisible()
    await page.keyboard.press('Escape')
    await expect(peek(page)).toHaveCount(0)
    await expect(panel(page)).toBeVisible()
    await page.keyboard.press('Escape')
    await expect(panel(page)).toHaveCount(0)
    // 侧栏组头 places:面板开着点它不关面板;窗取得焦点
    await editB(page)
    await group(page, `feature:${X}`).getByTestId('feedback-group-peek').click()
    await expect(peek(page)).toHaveAttribute('data-feature', X)
    await expect(page.getByTestId('peek-count')).toHaveText('1/4')
    await expect(panel(page)).toBeVisible()
    await expect.poll(() => page.evaluate(() => document.activeElement?.getAttribute('data-testid'))).toBe('peek')
    await page.keyboard.press('ArrowRight')
    await expect(page.getByTestId('peek-count')).toHaveText('2/4')
    await page.keyboard.press('Escape')                                            // 面板开着:由面板的逐层退关窗
    await expect(peek(page)).toHaveCount(0)
    await expect(panel(page)).toBeVisible()
  })

  test('拖页头移动、拖右下角调大小、滚轮缩放、拖动平移;关掉重开、刷新后重开,位置与大小照旧', async ({ page }, testInfo) => {
    await openCompare(page, plan.dates[plan.days[1]])
    await feedbackTab(page)
    const open = async () => {
      await group(page, `feature:${X}`).getByTestId('feedback-group-peek').click()
      await expect(page.getByTestId('peek-chart')).toBeVisible()
    }
    await open()
    const r0 = await box(page)
    const hdr = (await page.getByTestId('peek-count').boundingBox())!
    await page.mouse.move(hdr.x + hdr.width / 2, hdr.y + hdr.height / 2)
    await page.mouse.down()
    await page.mouse.move(hdr.x + 60, hdr.y - 120, { steps: 5 })
    await page.mouse.move(hdr.x + 160, hdr.y - 300, { steps: 5 })
    await page.mouse.up()
    const r1 = await box(page)
    expect(r1.x - r0.x).toBeGreaterThan(100)
    expect(r1.y - r0.y).toBeLessThan(-250)
    expect([r1.width, r1.height]).toEqual([r0.width, r0.height])
    const grip = (await page.getByTestId('peek-resize').boundingBox())!
    await page.mouse.move(grip.x + grip.width / 2, grip.y + grip.height / 2)
    await page.mouse.down()
    await page.mouse.move(grip.x + 150, grip.y + 100, { steps: 5 })
    await page.mouse.move(grip.x + 300, grip.y + 200, { steps: 5 })
    await page.mouse.up()
    const r2 = await box(page)
    expect(r2.width).toBeGreaterThan(r1.width + 250)
    expect(r2.height).toBeGreaterThan(r1.height + 150)
    expect([r2.x, r2.y]).toEqual([r1.x, r1.y])
    await shot(page, testInfo, 'peek-enlarged.png')
    // 滚轮缩放:看得见的根数变了;拖动平移:看得见的日期变了
    await expect.poll(async () => (await shown(page)).bars).toBeGreaterThan(20)
    const c = (await page.getByTestId('peek-chart').boundingBox())!
    const cx = c.x + c.width / 2, cy = c.y + c.height * 0.4
    const s0 = await shown(page)
    await page.mouse.move(cx, cy)
    await page.mouse.wheel(0, -400)
    await expect.poll(async () => (await shown(page)).bars).toBeLessThan(s0.bars)
    const s1 = await shown(page)
    await page.mouse.move(cx, cy)
    await page.mouse.down()
    await page.mouse.move(cx + 80, cy, { steps: 4 })
    await page.mouse.move(cx + 200, cy, { steps: 4 })
    await page.mouse.up()
    await expect.poll(async () => (await shown(page)).from).not.toBe(s1.from)
    expect((await shown(page)).from! < s1.from!).toBe(true)                        // 往右拖看更早的
    // 关掉重开:位置大小照旧
    await page.getByTestId('peek-close').click()
    await expect(peek(page)).toHaveCount(0)
    await open()
    expect(await box(page)).toEqual(r2)
    // 刷新后重开:照旧(记在本浏览器里)
    await page.reload()
    await openCompare(page, plan.dates[plan.days[1]], false)
    await feedbackTab(page)
    await open()
    expect(await box(page)).toEqual(r2)
  })

  test('读不到行情:窗里写明原因,面板照旧开着;翻到别处照常画图', async ({ page }) => {
    await openCompare(page, plan.dates[plan.days[1]])
    await page.route(u => u.href.startsWith(`${apiBase}/ohlc?symbol=${OTHER}`),
                     r => r.fulfill({ status: 500, body: 'no bars here' }))
    await feedbackTab(page)
    await editB(page)
    await caret(page, X.length)
    await panel(page).getByTestId('feedback-places').click()
    await expect(peek(page)).toHaveAttribute('data-id', C)
    const problem = page.getByTestId('peek-problem')
    await expect(problem).toHaveAttribute('data-problem', 'bars_load_failed')
    await expect(problem).toHaveText('bars load_failed')
    await expect(problem).toHaveAttribute('title', /no bars here/)
    await expect(page.getByTestId('peek-body')).toHaveText([`又见${X}`])            // 原话照样写
    await expect(panel(page)).toBeVisible()
    await page.getByTestId('peek-next').click()
    await expect(peek(page)).toHaveAttribute('data-id', S)
    await expect(page.getByTestId('peek-chart')).toBeVisible()
    await expect(panel(page)).toBeVisible()
  })
})
