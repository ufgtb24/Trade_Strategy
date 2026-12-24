import { test, expect, type CDPSession, type Page, type TestInfo } from '@playwright/test'
import { copyFileSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { REPO, annState, routeTo, startBackend, stopBackend, type Backend } from './annotateHelpers'

/**
 * 提示列表、整行挑选与共享的一行(原子反馈 spec 第 1 节「提示」「按键」,第 4 节「整行挑选在反馈之间是共享」
 * 「挑来时」,第 5 节共享标识,D1、D13、D17)。临时后端加临时标注目录,用现成的 app new_step 加一份手写的 mapping
 * (同 e2e/feedback-atoms.spec.ts),股票 CRNC,日子开始前在 compare 里读一遍图上的买点日现挑。
 *
 * 预置(经后端保存接口写,和页面同一个校验):AAPL 上几条一行一行写的反馈——
 * - 901、902:原子「放量突破」,行首挂 step;903:原子「缩量横盘」挂 step;904:「03-01→03-05 阶跃太短，【缩量横盘】」
 *   挂 step(一行带着 AAPL 的日期、还没和谁共享过);905、906:共享 i-e2e-50 的一行「阶跃后【放量突破】又跌回」
 *   (905 挂 step、906 挂 plateau);908:原子「量能不足」挂 plateau(别的 node,step 的列表里不该有);
 * - CRNC 第四个买点日上 907:带 i-e2e-60 的一行「孤零零的一行」(只有这一处);
 * 词表照 annotation_grouping_v1 的(含「缩量」「横盘」「放量」等特征)。
 *
 * 覆盖:
 * 1. 提示(一列特征,票 13):点 step 按钮、话还空着就弹出 step 下用过的特征,按处数排(放量突破 4 处、缩量横盘 2 处,
 *    这两个还没有特征记录、下次保存补建;plateau 下的不列);悬停写处数和最近用过的那一处(AAPL 与日期),点它是挑、
 *    不换股票不跳页;敲字就地筛(筛中的那一段加粗;特征「缩量」「横盘」只写在主动引用「缩量横盘」里面,不算用过,
 *    排在后面);↓↑ 移、Enter 插入主动引用,面板不关、不存;点一个特征同样插成主动引用;Esc 先收起提示(面板还开着),
 *    同一段里接着打字不再弹,Enter 这才存;存下的原话与主动引用逐个对。截图 feedback-hints-list.png;
 * 2. 从另一只股票挑一整行:敲「阶跃太短」弹出那一行,Enter 挑来——字连同原子换成那一行的,行首挂 step、段取 CRNC
 *    这一版的(不是 AAPL 存下的),话里 AAPL 的两个日期标出、行下写 dates from AAPL;存的时候还没共享过的取一个新的
 *    共享标识,同一批给 AAPL 那一行也带上(行首不动),这一行记下 from;重开改掉一个日期,只剩一个标着;改了字出
 *    shared by 2 places 与 all / only this(Enter 不存),选 only this 这一处另立、不带共享标识,AAPL 那一处不动。
 *    截图 feedback-hints-dates.png;
 * 3. 共享的一行:挑 i-e2e-50 那一行,没改直接存、带上 i-e2e-50;重开改字,shared by 3 places,选 all 各处一批改齐
 *    (AAPL 两处只换那一行的原话,各自的行首不动);再打开不改直接 Enter:不问、照常关;
 * 4. 只有这一处的共享行(907):改字直接存,共享标识留着、不问;顺带模拟输入法(CDP 组字、上屏,同
 *    e2e/feedback-atoms.spec.ts):组字中不弹提示,上屏后才按上屏的字筛。
 * 断言都在刷新后对后端重放出的标注做,并确认没有被拒的批次(页面上的乐观状态会掩盖拒收)。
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

interface Plan { dates: string[]; days: number[] }
let backend: Backend | null = null
let plan: Plan

/** AAPL 上预置的块(AAPL 那一版存下的段,挑到 CRNC 时不该跟过来) */
const AAPL_STEP = { node: 'step', seen: [['2024-03-01', '2024-03-05']], ver: 'v0' }
const AAPL_PLAT = { node: 'plateau', seen: [['2024-02-01', '2024-03-20']], ver: 'v0' }
const textOf = (body: any[]) => body.map(e => (typeof e === 'string' ? e : e.atom)).join('')

const view = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.view[key], k)
const annOf = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.ann()[key], k)
const fbOf = (page: Page, k: string) => page.evaluate(key => JSON.parse(JSON.stringify((window as any).__e2e.fb()[key] ?? null)), k)
const panel = (page: Page) => page.getByTestId('feedback-panel')
const note = (page: Page, k = 0) => panel(page).getByTestId('feedback-note').nth(k)
const hints = (page: Page) => panel(page).getByTestId('feedback-hint')
const feedbackOf = (st: any, symbol = SYMBOL): any[] => st.charts.find((c: any) => c.symbol === symbol)?.feedback ?? []
const onDay = async (page: Page, d: string) => feedbackOf(await annState(page)).filter((f: any) => f.start === d && f.end === d)
const byId = async (page: Page, id: string, symbol = OTHER) => feedbackOf(await annState(page), symbol).find((f: any) => f.id === id)
/** 列表里每条:种类(看得见已有的写 same_name / contained)、字、处数 */
const listed = (page: Page) => hints(page).evaluateAll(els => els.map(e =>
  [e.getAttribute('data-seen') || e.getAttribute('data-kind'), e.getAttribute('data-text'), Number(e.getAttribute('data-places'))]))
/** 第 k 行原话现在的样子:字、高亮层里的原子、标出的日期 */
const lineState = (page: Page, k = 0) => page.evaluate((k) => {
  const ta = document.querySelectorAll<HTMLTextAreaElement>('[data-testid="feedback-note"]')[k]
  const hl = document.querySelectorAll('[data-testid="feedback-atoms"]')[k]
  return { text: ta.value, atoms: [...hl.querySelectorAll('[data-testid="feedback-atom"]')].map(a => a.getAttribute('data-atom')),
           dates: [...hl.querySelectorAll('[data-testid="feedback-foreign-date"]')].map(a => a.textContent) }
}, k)
const clickNode = (page: Page, node: string) => panel(page).locator(`[data-testid="feedback-node"][data-node="${node}"]`).click()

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

/** 面板关了、动作都存完、没有被拒的批次。 */
/** 模拟输入法(Chromium 的 CDP):组字、上屏。 */
function ime(cdp: CDPSession, page: Page) {
  return {
    compose: async (t: string) => {
      await cdp.send('Input.imeSetComposition', { text: t, selectionStart: t.length, selectionEnd: t.length })
      await page.waitForTimeout(30)
    },
    commit: async (t: string) => {
      await cdp.send('Input.insertText', { text: t })
      await page.waitForTimeout(60)
    },
  }
}

async function saved(page: Page) {
  await expect(panel(page)).toHaveCount(0)
  await expect.poll(() => page.evaluate(() => (window as any).__e2e.ann().flushed().then(() => true))).toBe(true)
  expect(await annOf(page, 'saveError')).toBeNull()
}

/** 刷新页面(标注从后端重放),回到 compare。 */
async function reload(page: Page) {
  await page.reload()
  await readyCompare(page)
}

/** 面板截图;提示列表弹着时连它一起截(它浮在面板外)。 */
async function shot(page: Page, testInfo: TestInfo, name: string) {
  const path = testInfo.outputPath(name)
  const a = (await panel(page).boundingBox())!
  const list = panel(page).getByTestId('feedback-hints')
  const b = (await list.count()) ? (await list.boundingBox())! : a
  const x = Math.min(a.x, b.x), y = Math.min(a.y, b.y)
  await page.screenshot({ path, scale: 'device', clip: { x, y, width: Math.max(a.x + a.width, b.x + b.width) - x,
                                                          height: Math.max(a.y + a.height, b.y + b.height) - y } })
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

test.describe('提示列表、整行挑选与共享的一行(new_step + 手写 mapping,CRNC)', () => {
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
    plan = { dates: got.dates, days: [0, 1, 2, 3].map(k => got.days[k * step]) }
    await postOps(backend, [
      seed('f-e2e-901', OTHER, '2024-03-11', [{ body: [{ atom: '放量突破' }, '后三天回落'], nodes: [AAPL_STEP] }]),
      seed('f-e2e-902', OTHER, '2024-03-12', [{ body: [{ atom: '放量突破' }], nodes: [AAPL_STEP] }]),
      seed('f-e2e-903', OTHER, '2024-03-13', [{ body: [{ atom: '缩量横盘' }], nodes: [AAPL_STEP] }]),
      seed('f-e2e-904', OTHER, '2024-03-14', [{ body: ['03-01→03-05 阶跃太短，', { atom: '缩量横盘' }], nodes: [AAPL_STEP] }]),
      seed('f-e2e-905', OTHER, '2024-03-15', [{ body: ['阶跃后', { atom: '放量突破' }, '又跌回'], nodes: [AAPL_STEP],
                                                issue: 'i-e2e-50' }]),
      seed('f-e2e-906', OTHER, '2024-03-18', [{ body: ['别的话'] },
                                                { body: ['阶跃后', { atom: '放量突破' }, '又跌回'], nodes: [AAPL_PLAT],
                                                  issue: 'i-e2e-50' }]),
      seed('f-e2e-907', SYMBOL, plan.dates[plan.days[3]], [{ body: ['孤零零的一行'], issue: 'i-e2e-60' }]),
      seed('f-e2e-908', OTHER, '2024-03-19', [{ body: [{ atom: '量能不足' }], nodes: [AAPL_PLAT] }]),
    ])
  })
  test.afterAll(() => stopBackend(backend))

  test('提示:挂上 node 弹出用过的特征并按处数排;悬停只显示信息、点它是挑;敲字就地筛;↓ + Enter 插入不存;点特征插成主动引用;Esc 先收提示', async ({ page }, testInfo) => {
    const d = plan.dates[plan.days[0]]
    await openCompare(page, d)
    await openOnDay(page, plan.days[0])
    await clickNode(page, 'step')
    // 话还空着:step 下用过的特征,按处数排(plateau 下的「量能不足」不列)
    await expect(hints(page)).toHaveCount(2)
    expect(await listed(page)).toEqual([['feature', '放量突破', 4], ['feature', '缩量横盘', 2]])
    await expect(panel(page).getByTestId('feedback-hints')).toHaveAttribute('data-mode', 'node')
    // 悬停:处数与最近用过的那一处(906,AAPL 2024-03-18)
    await hints(page).first().hover()
    await expect(hints(page).first()).toHaveAttribute('title',
      'feature: no 定义 yet\nused at 4 places in feedback words (feedback and blind marks of every pattern); latest AAPL 2024-03-18\n'
      + 'click to put it here as a 主动引用 (marked by hand)')
    await shot(page, testInfo, 'feedback-hints-list.png')
    // 点它是挑:插成主动引用,不换股票、不关面板
    await hints(page).first().click()
    expect(await lineState(page)).toMatchObject({ text: '放量突破', atoms: ['放量突破'] })
    await expect(hints(page)).toHaveCount(0)
    expect(await view(page, 'symbol')).toBe(SYMBOL)
    await expect(panel(page)).toBeVisible()
    // 敲字:就地筛,筛中的那一段加粗;↓↑ 移、Enter 插入主动引用(面板不关、不存)。特征「缩量」只写在主动引用
    // 「缩量横盘」里面,不算用过(认引用的规则:主动引用里面套着的短名字不另算),排在后面
    await page.keyboard.type('，缩')
    expect(await listed(page)).toEqual([['feature', '缩量横盘', 2], ['feature', '缩量', 0]])
    await expect(hints(page).nth(1).locator('b')).toHaveText('缩')
    await page.keyboard.press('ArrowDown')
    await expect(hints(page).nth(1)).toHaveAttribute('data-on', 'true')
    await page.keyboard.press('ArrowUp')
    await expect(hints(page).nth(0)).toHaveAttribute('data-on', 'true')
    await page.keyboard.press('Enter')
    await expect(panel(page)).toBeVisible()
    expect(await lineState(page)).toMatchObject({ text: '放量突破，缩量横盘', atoms: ['放量突破', '缩量横盘'] })
    expect(await onDay(page, d)).toEqual([])
    // 点一个有定义的特征:同样插成主动引用;悬停写释义
    await page.keyboard.type('，横')
    // 903、904 的「横盘」写在主动引用「缩量横盘」里面,不算用过这个特征
    expect(await listed(page)).toEqual([['feature', '缩量横盘', 2], ['feature', '横盘', 0]])
    await expect(hints(page).nth(1)).toHaveAttribute('title',
      'feature: 价格在一段窄区间里来回\nused at 0 places in feedback words (feedback and blind marks of every pattern)\n'
      + 'click to put it here as a 主动引用 (marked by hand)')
    await hints(page).nth(1).click()
    expect(await lineState(page)).toMatchObject({ text: '放量突破，缩量横盘，横盘', atoms: ['放量突破', '缩量横盘', '横盘'] })
    // Esc 先收起提示,面板还开着;同一段里接着打字不再弹;这时 Enter 才存
    await page.keyboard.type('，放')
    await expect(hints(page).first()).toBeVisible()
    await page.keyboard.press('Escape')
    await expect(hints(page)).toHaveCount(0)
    await expect(panel(page)).toBeVisible()
    await page.keyboard.type('量')
    await expect(hints(page)).toHaveCount(0)
    await page.keyboard.press('Enter')
    await saved(page)
    await reload(page)
    const [rec] = await onDay(page, d)
    expect(rec.lines).toHaveLength(1)
    expect(rec.lines[0].body).toEqual([{ atom: '放量突破' }, '，', { atom: '缩量横盘' }, '，', { atom: '横盘' }, '，放量'])
    expect(rec.lines[0].nodes.map((b: any) => b.node)).toEqual(['step'])
    expect(['issue' in rec.lines[0], 'from' in rec.lines[0]]).toEqual([false, false])
  })

  test('从另一只股票挑一整行:行首取这一处的段、别的股票的日期标出;头一回共享两处一起带上;改字出 all / only this,only this 另立', async ({ page }, testInfo) => {
    const d = plan.dates[plan.days[1]]
    await openCompare(page, d)
    await openOnDay(page, plan.days[1])
    await note(page).click()
    await page.keyboard.type('阶跃太短')
    expect(await listed(page)).toEqual([['line', '03-01→03-05 阶跃太短，缩量横盘', 1]])
    await expect(hints(page).first()).toHaveAttribute('title',
      'line: the whole line, shared with the places using it (each place keeps its own 行首)\nused at 1 place; latest AAPL 2024-03-14')
    await page.keyboard.press('Enter')
    await expect(panel(page)).toBeVisible()
    expect(await lineState(page)).toEqual({ text: '03-01→03-05 阶跃太短，缩量横盘', atoms: ['缩量横盘'], dates: ['03-01', '03-05'] })
    await expect(panel(page).getByTestId('feedback-foreign')).toContainText('dates from')
    await expect(panel(page).getByTestId('feedback-foreign-symbol')).toHaveText(OTHER)
    // 行首:step,段是 CRNC 这一版的(来自 hit),不是 AAPL 存下的
    const block = (await fbOf(page, 'panel')).lines[0].nodes[0]
    expect(block.node).toBe('step')
    expect(block.seen_from).toBe('hit')
    expect(block.seen).not.toEqual(AAPL_STEP.seen)
    expect(block.seen.every(([a, b]: string[]) => a >= '2015-01-01' && b <= '2025-12-31' && a <= b)).toBe(true)
    await shot(page, testInfo, 'feedback-hints-dates.png')
    // 还没共享过:存的时候不问,两处一起带上同一个新的共享标识
    await page.keyboard.press('Enter')
    await saved(page)
    await reload(page)
    const [rec] = await onDay(page, d)
    const V = rec.lines[0].issue
    expect(V).toMatch(/^i-e2e-\d+$/)
    expect(['i-e2e-50', 'i-e2e-60']).not.toContain(V)
    expect(rec.lines[0]).toMatchObject({ body: ['03-01→03-05 阶跃太短，', { atom: '缩量横盘' }], from: 'f-e2e-904' })
    expect(rec.lines[0].nodes[0]).toEqual(block)
    const src = await byId(page, 'f-e2e-904')
    expect(src.lines).toEqual([{ body: ['03-01→03-05 阶跃太短，', { atom: '缩量横盘' }], nodes: [AAPL_STEP], issue: V }])
    // 重开:日期照样标着;改掉一个日期,只剩一个标着;改了字要先选 all / only this(Enter 不存)
    await openOnDay(page, plan.days[1])
    expect((await lineState(page)).dates).toEqual(['03-01', '03-05'])
    await page.evaluate(() => {
      const ta = document.querySelector<HTMLTextAreaElement>('[data-testid="feedback-note"]')!
      ta.focus()
      ta.setSelectionRange(6, 11)
    })
    await page.keyboard.type('01-17')
    expect(await lineState(page)).toMatchObject({ text: '03-01→01-17 阶跃太短，缩量横盘', dates: ['03-01'] })
    await page.keyboard.press('Enter')
    await expect(panel(page)).toBeVisible()
    await expect(page.getByTestId('feedback-share-count')).toHaveText('shared by 2 places')
    await expect(page.locator('[data-testid="feedback-problems"] [data-problem]')).toHaveText(['all | only this'])
    await page.getByTestId('feedback-share-only').click()
    await saved(page)
    await reload(page)
    const [mine] = await onDay(page, d)
    expect(mine.lines[0]).toMatchObject({ body: ['03-01→01-17 阶跃太短，', { atom: '缩量横盘' }], from: 'f-e2e-904' })
    expect('issue' in mine.lines[0]).toBe(false)
    expect((await byId(page, 'f-e2e-904')).lines[0]).toEqual(src.lines[0])            // 那一处不动
  })

  test('共享的一行:挑来没改直接存;改字后 all 各处一批改齐(行首各管各的);内容没变不问', async ({ page }) => {
    const d = plan.dates[plan.days[2]]
    await openCompare(page, d)
    await openOnDay(page, plan.days[2])
    await note(page).click()
    await page.keyboard.type('又跌回')
    expect(await listed(page)).toEqual([['line', '阶跃后放量突破又跌回', 2]])
    await hints(page).first().click()
    expect(await lineState(page)).toMatchObject({ text: '阶跃后放量突破又跌回', atoms: ['放量突破'], dates: [] })
    await page.keyboard.press('Enter')
    await saved(page)
    await reload(page)
    const [rec] = await onDay(page, d)
    expect(rec.lines[0]).toMatchObject({ body: ['阶跃后', { atom: '放量突破' }, '又跌回'], issue: 'i-e2e-50', from: 'f-e2e-905' })
    // 重开改字:shared by 3 places;all 各处一批改齐
    await openOnDay(page, plan.days[2])
    await note(page).click()
    await page.keyboard.press('End')
    await page.keyboard.type('一半')
    await expect(hints(page)).toHaveCount(0)
    await page.keyboard.press('Enter')
    await expect(page.getByTestId('feedback-share-count')).toHaveText('shared by 3 places')
    await page.getByTestId('feedback-share-all').click()
    await saved(page)
    await reload(page)
    const body = ['阶跃后', { atom: '放量突破' }, '又跌回一半']
    expect((await onDay(page, d))[0].lines[0]).toMatchObject({ body, issue: 'i-e2e-50' })
    const a = await byId(page, 'f-e2e-905'), b = await byId(page, 'f-e2e-906')
    expect(a.lines).toEqual([{ body, nodes: [AAPL_STEP], issue: 'i-e2e-50' }])
    expect(b.lines).toEqual([{ body: ['别的话'] }, { body, nodes: [AAPL_PLAT], issue: 'i-e2e-50' }])
    expect(b.note).toBe('别的话\n阶跃后放量突破又跌回一半')
    // 内容没变:不问,Enter 照常存、关
    await openOnDay(page, plan.days[2])
    await page.keyboard.press('Enter')
    await saved(page)
  })

  test('只有这一处的共享行:改字直接存,共享标识留着、不问;组字中不弹提示,上屏后才弹', async ({ page }) => {
    const d = plan.dates[plan.days[3]]
    await openCompare(page, d)
    await openOnDay(page, plan.days[3])
    await expect(panel(page)).toHaveAttribute('data-editing', 'f-e2e-907')
    await note(page).click()
    await page.keyboard.press('End')
    await page.keyboard.type('，')
    const k = ime(await page.context().newCDPSession(page), page)
    await k.compose('f'); await k.compose('fang')
    await expect(hints(page)).toHaveCount(0)                    // 组字中:拼音还在输入法里,不弹
    await k.commit('放')
    await expect(hints(page).first()).toBeVisible()              // 上屏:按「放」筛
    expect((await listed(page)).map(([, t]) => t)).toContain('放量突破')
    await page.keyboard.press('Escape')
    await expect(hints(page)).toHaveCount(0)
    await expect(panel(page)).toBeVisible()
    await page.keyboard.type('了')
    await expect(hints(page)).toHaveCount(0)
    await page.keyboard.press('Enter')
    await saved(page)
    await reload(page)
    expect((await onDay(page, d))[0].lines).toEqual([{ body: ['孤零零的一行，放了'], issue: 'i-e2e-60' }])
  })
})
