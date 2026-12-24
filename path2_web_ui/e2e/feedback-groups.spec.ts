import { test, expect, type Page, type TestInfo } from '@playwright/test'
import { copyFileSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { REPO, annState, routeTo, startBackend, stopBackend, type Backend } from './annotateHelpers'

/**
 * 侧栏 feedback 页的分组(`.scratch/feature-unification/spec.md` 第 8 节:按特征;这里的说法都还没有特征记录,
 * 按主动引用的字成组,和补建之后那个特征的组同名;自动匹配、退出、只有自动匹配的特征见 e2e/feedback-feature-groups.spec.ts)。临时后端加临时标注目录,
 * 用现成的 app new_step 加一份手写的 mapping(同 e2e/feedback-hints.spec.ts),股票 CRNC,开跑前在 compare 里
 * 读一遍图上的买点日现挑。
 *
 * 预置(经后端保存接口写,和页面同一个校验),都在 CRNC 上、一行一行写的:
 * - 951(第 1 个买点日,app 还在买 → 朱红):第一行原子「持续放量」挂 step,第二行原子「回吐过半」;
 * - 952(第 2 个买点日):原子「持续放量」挂在 plateau 上(同一个原子挂在别的 node 上,仍是同一组);
 * - 953(一个不是买点日的日子,状态照接口):原子「回吐过半」;
 * - 954、955(第 3、4 个买点日):共享 i-e2e-70 的一行「阶跃太短」,没有原子(954 挂 step,955 不挂)。
 *
 * 覆盖:
 * 1. 组头:feature:持续放量(951、952)、feature:回吐过半(951、953)、i-e2e-70(954、955)三组;特征组写 feature 与名字,
 *    按行成的组写 line 与那一行的字;三个计数(places / matched / unjudged)与组里各处的状态对得上,还红着的 951
 *    两组都算进 matched;有朱红的组排前;组里不写行首挂的 node。截图 feedback-groups-sidebar.png;
 * 2. 点行跳 compare:从 AAPL 的 annotate 出发,点 feature:回吐过半 组里 953 那一行,切进 compare 打开 CRNC、选中 953,
 *    当前日竖线停在它的起点;
 * 3. 组内「各处一起改」(票 16 的机制):点 i-e2e-70 组里 954 那一行的 edit,打开它的面板,改字后问
 *    shared by 2 places 与 all / only this,选 all,两处一批改齐(各自的行首不动),侧栏还是一组、组头的字跟着变。
 * 4. 收起与展开:初始各组都展开;collapse all 全收、只留组头(字与计数照常);选中一处(它在两个特征组里),两组都不展开、都描粗边;
 *    小三角点开一组,刷新后还开着;开着面板点小三角、页头按钮,面板不关;expand all / collapse all 全展全收,
 *    刷新后照旧。截图 feedback-groups-collapsed.png。
 * 5. 颜色的小色块:四块的底色、边色和那一档的行相同,四种底两两不同;侧栏往下滚时这一行停在页签下面、悬停得到;
 *    滚回一组时组头不被它盖住。截图 feedback-legend.png、feedback-legend-scrolled.png(状态在页面里改成四档都有)。
 * 断言里的记录都在刷新后对后端重放出的标注做,并确认没有被拒的批次。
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
const A = 'f-e2e-951', B = 'f-e2e-952', C = 'f-e2e-953', D = 'f-e2e-954', E = 'f-e2e-955'
const SHARED = 'i-e2e-70'

interface Plan { dates: string[]; days: number[]; quiet: number }
let backend: Backend | null = null
let plan: Plan

const textOf = (body: any[]) => body.map(e => (typeof e === 'string' ? e : e.atom)).join('')
const view = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.view[key], k)
const annOf = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.ann()[key], k)
const fbOf = (page: Page, k: string) => page.evaluate(key => JSON.parse(JSON.stringify((window as any).__e2e.fb()[key] ?? null)), k)
const panel = (page: Page) => page.getByTestId('feedback-panel')
const group = (page: Page, key: string) => page.locator(`[data-testid="feedback-group"][data-key="${key}"]`)
const rowIn = (page: Page, key: string, id: string) => group(page, key).locator(`[data-testid="feedback-row"][data-id="${id}"]`)
const byId = async (page: Page, id: string) =>
  ((await annState(page)).charts.find((c: any) => c.symbol === SYMBOL)?.feedback ?? []).find((f: any) => f.id === id)

async function waitChart(page: Page, symbol: string) {
  await expect(page.locator(`.symbol-title-bar [data-symbol="${symbol}"]`)).toBeVisible()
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
async function openCompare(page: Page, day: string, opts: { itemsCollapsed?: boolean } = {}) {
  await routeTo(page, backend!, opts)
  await page.goto(`/#symbol=${SYMBOL}&date=${day}`)
  await waitChart(page, SYMBOL)
  await pickPattern(page)
  if ((await view(page, 'mode')) !== 'compare') {
    await page.getByTestId('mode-compare').click()
    await expect.poll(() => view(page, 'mode')).toBe('compare')
  }
  await expect.poll(() => page.evaluate(() => (window as any).__e2e.view.linkedRun?.symbol ?? null), { timeout: 60_000 })
    .toBe(SYMBOL)
  await expect.poll(() => fbOf(page, 'loading'), { timeout: 120_000 }).toBe(false)
}

/** 侧栏翻到 feedback 页,等各处的状态都取到。 */
async function feedbackTab(page: Page) {
  await page.getByTestId('annotation-tab-feedback').click()
  await expect.poll(async () => {
    const st = await fbOf(page, 'statusById')
    return [A, B, C, D, E].every(id => st?.[id]?.status)
  }, { timeout: 120_000 }).toBe(true)
}

/** 一组的组头与各处:种类、字、三个计数、各处(编号、状态、行底档)。 */
async function groupHead(page: Page, key: string) {
  return group(page, key).evaluate((g) => {
    const one = (id: string) => [...g.querySelectorAll(`[data-testid="${id}"]`)].map(x => x.textContent!.trim())
    return {
      kind: one('feedback-group-kind'), text: one('feedback-group-text'), nodes: one('feedback-row-node'),
      counts: [...one('feedback-group-places'), ...one('feedback-group-matched'), ...one('feedback-group-unjudged')],
      rows: [...g.querySelectorAll('[data-testid="feedback-row"]')].map(r => [r.getAttribute('data-id'),
        r.querySelector('[data-testid="feedback-row-status"]')!.textContent!.trim(), r.getAttribute('data-tone')]),
    }
  })
}

async function saved(page: Page) {
  await expect(panel(page)).toHaveCount(0)
  await expect.poll(() => page.evaluate(() => (window as any).__e2e.ann().flushed().then(() => true))).toBe(true)
  expect(await annOf(page, 'saveError')).toBeNull()
}

async function shot(page: Page, testInfo: TestInfo, name: string) {
  const path = testInfo.outputPath(name)
  await page.getByTestId('feedback-page').screenshot({ path, scale: 'device' })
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
function seed(id: string, day: string, lines: any[]) {
  const nodes: string[] = []
  for (const l of lines) for (const b of l.nodes ?? []) if (!nodes.includes(b.node)) nodes.push(b.node)
  return { kind: 'feedback', id, base: null, value: {
    id, symbol: SYMBOL, pattern: PATTERN, app_id: APP, app_ver: 'v0', source: 'picked', start: day, end: day, target: 'point',
    reference: { node: 'step', spans: [[day, day]] },
    note: lines.map(l => textOf(l.body)).join('\n'), ...(nodes.length ? { nodes } : {}), lines } }
}

test.use({ viewport: { width: 2560, height: 1440 } })

test.describe('侧栏 feedback 页按特征分组(new_step + 手写 mapping,CRNC)', () => {
  test.setTimeout(300_000)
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
      return { days: [...new Set(days)].sort((a, b) => a - b), dates: e2e.chartMain().getOption().xAxis[0].data as string[] }
    })
    await page.close()
    expect(got.days.length, `${SYMBOL} 上 ${APP} 至少要有 4 个买点日`).toBeGreaterThanOrEqual(4)
    const step = Math.max(1, Math.floor(got.days.length / 4))
    const days = [0, 1, 2, 3].map(k => got.days[k * step])
    // 不是买点日的一天:第一个买点日之前隔开一段的那天
    const quiet = Math.max(5, got.days[0] - 30)
    expect(got.days).not.toContain(quiet)
    plan = { dates: got.dates, days, quiet }
    const at = (i: number) => got.dates[i]
    const block = (node: string, i: number) => ({ node, seen: [[at(i), at(i)]], ver: 'v0' })
    await postOps(backend, [
      seed(A, at(days[0]), [{ body: [{ atom: '持续放量' }, '后回落'], nodes: [block('step', days[0])] },
                            { body: ['又', { atom: '回吐过半' }] }]),
      seed(B, at(days[1]), [{ body: ['平台上', { atom: '持续放量' }], nodes: [block('plateau', days[1])] }]),
      seed(C, at(quiet), [{ body: [{ atom: '回吐过半' }] }]),
      seed(D, at(days[2]), [{ body: ['阶跃太短'], nodes: [block('step', days[2])], issue: SHARED }]),
      seed(E, at(days[3]), [{ body: ['阶跃太短'], issue: SHARED }]),
    ])
  })
  test.afterAll(() => { stopBackend(backend); backend = null })

  test('组头:特征组写 feature 与名字,按行成的组写 line 与那一行的字;三个计数按处算,还红着的一处两组都算', async ({ page }, testInfo) => {
    await openCompare(page, plan.dates[plan.days[0]])
    await feedbackTab(page)
    const keys = await page.getByTestId('feedback-group').evaluateAll(els => els.map(e => e.getAttribute('data-key')))
    expect([...keys].sort()).toEqual(['feature:回吐过半', 'feature:持续放量', SHARED].sort())
    const heads = {
      grow: await groupHead(page, 'feature:持续放量'), back: await groupHead(page, 'feature:回吐过半'), line: await groupHead(page, SHARED),
    }
    expect(heads.grow).toMatchObject({ kind: ['feature'], text: ['持续放量'], nodes: [] })
    expect(heads.back).toMatchObject({ kind: ['feature'], text: ['回吐过半'], nodes: [] })
    expect(heads.line).toMatchObject({ kind: ['line'], text: ['阶跃太短'], nodes: [] })
    expect(heads.grow.rows.map(r => r[0]).sort()).toEqual([A, B])       // 同一个说法挂在 step、plateau 上:一组
    expect(heads.back.rows.map(r => r[0]).sort()).toEqual([A, C])
    expect(heads.line.rows.map(r => r[0]).sort()).toEqual([D, E])
    // 951 的范围里 app 还在买:朱红,在它所在的两组里都排第一、都算进 matched
    for (const h of [heads.grow, heads.back]) expect(h.rows[0]).toEqual([A, 'matched', 'red'])
    // 三个计数和组里各处的状态逐个对得上
    for (const h of Object.values(heads)) {
      const n = (s: string) => h.rows.filter(r => r[1] === s).length
      expect(h.counts).toEqual([`places ${h.rows.length}`, `matched ${n('matched')}`, `unjudged ${n('unjudged')}`])
    }
    expect(heads.grow.counts).toEqual(['places 2', 'matched 2', 'unjudged 0'])
    expect(heads.back.counts[1]).not.toBe('matched 0')
    // 有朱红的组排前:两个特征组(都有 951)在 i-e2e-70 前面,除非它也有朱红
    if (heads.line.rows.every(r => r[2] !== 'red')) expect(keys.at(-1)).toBe(SHARED)
    await shot(page, testInfo, 'feedback-groups-sidebar.png')
  })

  test('点行跳 compare:从 AAPL 的 annotate 点 feature:回吐过半 组里那一处,切进 compare 打开 CRNC、选中它', async ({ page }) => {
    await routeTo(page, backend!)
    await page.goto(`/#symbol=${OTHER}&date=2024-03-11`)
    await waitChart(page, OTHER)
    await pickPattern(page)
    expect(await view(page, 'mode')).toBe('annotate')
    await feedbackTab(page)
    const row = rowIn(page, 'feature:回吐过半', C)
    await row.click()
    await waitChart(page, SYMBOL)
    await expect.poll(() => view(page, 'mode')).toBe('compare')
    await expect.poll(() => fbOf(page, 'selectedId')).toBe(C)
    const crnc: string[] = await page.evaluate(() => (window as any).__e2e.chartMain().getOption().xAxis[0].data)
    await expect.poll(() => view(page, 'currentDay')).toBe(crnc.indexOf(plan.dates[plan.quiet]))
    await expect(row).toHaveClass(/\bon\b/)
    await expect(panel(page)).toHaveCount(0)                    // 点行只跳过去并选中,不开面板
  })

  test('收起与展开:初始都展开;全收后选中的一处在收起的组里不展开、描粗边;点开的一组刷新后还开着;开着面板点它不关面板;全展全收', async ({ page }, testInfo) => {
    await openCompare(page, plan.dates[plan.days[0]], { itemsCollapsed: true })
    await feedbackTab(page)
    const groups = page.getByTestId('feedback-group')
    const rows = page.getByTestId('feedback-row')
    const all = page.getByTestId('feedback-collapse-all')
    const tri = (key: string) => group(page, key).getByTestId('feedback-group-collapse')
    const collapsedOf = () => groups.evaluateAll(els => Object.fromEntries(els.map(e =>
      [e.getAttribute('data-key'), e.getAttribute('data-collapsed')])))
    // ── 初始:三组都展开;collapse all 全收,只留组头 ──
    await expect(groups).toHaveCount(3)
    await expect(rows).toHaveCount(6)
    expect(Object.values(await collapsedOf())).toEqual(['false', 'false', 'false'])
    await expect(all).toHaveText('collapse all')
    await all.click()
    await expect(rows).toHaveCount(0)
    expect(await collapsedOf()).toEqual({ 'feature:持续放量': 'true', 'feature:回吐过半': 'true', [SHARED]: 'true' })
    expect((await groupHead(page, 'feature:持续放量')).counts[0]).toBe('places 2')
    expect((await groupHead(page, SHARED)).text).toEqual([expect.stringContaining('阶跃太短')])
    await expect(all).toHaveText('expand all')
    // ── 选中 951(在两个特征组里):两组都不展开、都描粗边;共享行那组不描 ──
    await page.evaluate(id => (window as any).__e2e.fb().select(id), A)
    const outline = (key: string) => group(page, key).evaluate(el => getComputedStyle(el).outlineStyle)
    await expect.poll(() => outline('feature:持续放量')).toBe('solid')
    expect(await outline('feature:回吐过半')).toBe('solid')
    expect(await outline(SHARED)).toBe('none')
    await expect(rows).toHaveCount(0)
    await shot(page, testInfo, 'feedback-groups-collapsed.png')
    // ── 小三角点开一组:只这一组展开,选中的那一行自己描边、组不再描 ──
    await tri('feature:持续放量').click()
    await expect(group(page, 'feature:持续放量').getByTestId('feedback-row')).toHaveCount(2)
    await expect(rows).toHaveCount(2)
    await expect(rowIn(page, 'feature:持续放量', A)).toHaveClass(/\bon\b/)
    expect(await outline('feature:持续放量')).toBe('none')
    // ── 开着面板点小三角、页头按钮:面板不关 ──
    await rowIn(page, 'feature:持续放量', A).getByTestId('feedback-row-edit').click()
    await expect(panel(page)).toBeVisible()
    await tri('feature:回吐过半').click()
    await expect(group(page, 'feature:回吐过半').getByTestId('feedback-row')).toHaveCount(2)
    await tri('feature:回吐过半').click()
    await expect(panel(page)).toBeVisible()
    await page.keyboard.press('Escape')
    await expect(panel(page)).toHaveCount(0)
    // ── 刷新:点开的那一组还开着,别的还收着 ──
    await page.reload()
    await waitChart(page, SYMBOL)
    await feedbackTab(page)
    expect(await collapsedOf()).toEqual({ 'feature:持续放量': 'false', 'feature:回吐过半': 'true', [SHARED]: 'true' })
    await expect(all).toHaveText('collapse all')
    // ── 全展、全收,刷新后照旧 ──
    await all.click()
    await expect(all).toHaveText('expand all')
    await expect(rows).toHaveCount(0)
    await all.click()
    await expect(rows).toHaveCount(6)
    expect(Object.values(await collapsedOf())).toEqual(['false', 'false', 'false'])
    await page.reload()
    await waitChart(page, SYMBOL)
    await feedbackTab(page)
    await expect(rows).toHaveCount(6)
    await expect(all).toHaveText('collapse all')
  })

  test('颜色的小色块:和那一档的行同色;往下滚时停在页签下面;滚回一组时组头不被盖住', async ({ page }, testInfo) => {
    await openCompare(page, plan.dates[plan.days[0]])
    await feedbackTab(page)
    // 四档都要有:只在页面里把状态整份换掉(不改后端;store 里是 shallowRef,改里面的值不触发重画)
    await page.evaluate(([a, b, c, d]) => {
      const fb = (window as any).__e2e.fb(), st = fb.statusById
      fb.statusById = {
        ...st,
        [a]: { ...st[a], status: 'matched', red: true, tag: null },
        [b]: { ...st[b], status: 'unjudged', red: false, tag: null },
        [c]: { ...st[c], status: 'unmatched', red: false, tag: null },
        [d]: { ...st[d], status: 'unmatched', red: false, tag: 'unhandled' },
      }
    }, [A, B, C, D])
    for (const [id, tone] of [[A, 'red'], [B, 'unjudged'], [C, 'fixed'], [D, 'unsure']]) {
      await expect(page.locator(`[data-testid="feedback-row"][data-id="${id}"]`).first()).toHaveAttribute('data-tone', tone)
    }
    const look = (sel: string) => page.locator(sel).first().evaluate((el) => {
      const cs = getComputedStyle(el)
      return [cs.backgroundColor, cs.borderTopColor]
    })
    const bgs: string[] = []
    for (const tone of ['red', 'unjudged', 'unsure', 'fixed']) {
      const swatch = await look(`[data-testid="feedback-legend"][data-tone="${tone}"]`)
      expect(swatch).toEqual(await look(`[data-testid="feedback-row"][data-tone="${tone}"]`))
      bgs.push(swatch[0])
    }
    expect(new Set(bgs).size).toBe(4)
    await page.mouse.move(10, 10)
    await shot(page, testInfo, 'feedback-legend.png')
    // ── 窗口压矮,侧栏滚到底:这一行紧贴页签下沿,色块悬停得到(最上面的就是它) ──
    await page.setViewportSize({ width: 1400, height: 330 })
    const side = page.getByTestId('annotation-sidebar')
    await side.evaluate((el) => { el.scrollTop = el.scrollHeight })
    expect(await side.evaluate(el => el.scrollTop)).toBeGreaterThan(40)
    const tabs = (await side.locator('.tabs').boundingBox())!, bar = (await page.getByTestId('feedback-bar').boundingBox())!
    expect(Math.abs(bar.y - (tabs.y + tabs.height))).toBeLessThan(1)
    await page.locator('[data-testid="feedback-legend"][data-tone="unsure"]').hover()
    const path = testInfo.outputPath('feedback-legend-scrolled.png')
    await side.screenshot({ path, scale: 'device' })
    // ── 滚回第一组(同 locate 的滚法):组头在这一行下面,不被盖住 ──
    const first = page.getByTestId('feedback-group').first()
    await first.evaluate(el => el.scrollIntoView({ block: 'nearest' }))
    expect((await first.boundingBox())!.y).toBeGreaterThanOrEqual(bar.y + bar.height - 1)
  })

  test('组内「各处一起改」:点共享行那组里一处的 edit,改字选 all,两处一批改齐,还是一组、组头的字跟着变', async ({ page }) => {
    await openCompare(page, plan.dates[plan.days[2]])
    await feedbackTab(page)
    const before = { e: await byId(page, E) }
    await rowIn(page, SHARED, D).getByTestId('feedback-row-edit').click()
    await expect(panel(page)).toBeVisible()
    await expect(panel(page)).toHaveAttribute('data-editing', D)
    const note = panel(page).getByTestId('feedback-note').first()
    await note.click()
    await page.keyboard.press('End')
    await page.keyboard.type('了')
    await expect(panel(page).getByTestId('feedback-hint')).toHaveCount(0)   // 没有筛得中的提示:Enter 就是保存
    await page.keyboard.press('Enter')
    await expect(panel(page)).toBeVisible()
    await expect(page.getByTestId('feedback-share-count')).toHaveText('shared by 2 places')
    await page.getByTestId('feedback-share-all').click()
    await saved(page)
    await page.reload()
    await waitChart(page, SYMBOL)
    await feedbackTab(page)
    const d = await byId(page, D), e = await byId(page, E)
    expect(d.lines).toHaveLength(1)
    expect(d.lines[0]).toMatchObject({ body: ['阶跃太短了'], issue: SHARED })
    expect(d.lines[0].nodes.map((b: any) => b.node)).toEqual(['step'])
    expect(e.lines).toEqual([{ ...before.e.lines[0], body: ['阶跃太短了'] }])     // 别处只换那一行的字,行首不动
    expect([d.note, e.note]).toEqual(['阶跃太短了', '阶跃太短了'])
    const head = await groupHead(page, SHARED)
    expect(head).toMatchObject({ kind: ['line'], text: ['阶跃太短了'] })
    expect(head.rows.map(r => r[0]).sort()).toEqual([D, E])
  })
})
