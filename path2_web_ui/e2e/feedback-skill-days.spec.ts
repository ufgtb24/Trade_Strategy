import { test, expect, type Browser, type Page, type TestInfo } from '@playwright/test'
import { execFileSync } from 'node:child_process'
import { copyFileSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { HERE, REPO, routeTo, startBackend, stopBackend, type Backend } from './annotateHelpers'

/**
 * skill 判的逐天(spec §3.4、§7.1;票 11):skill 拿他标的那天比着判过的日子单列、不和他亲口说的并成同一种样子、
 * 不算改好了;他在反馈面板上点一下就改判,成了他说的。
 *
 * 用现成的 app new_step 加一份手写的 mapping(同 feedback-verdicts.spec.ts:pattern W底 → new_step,基准 node step;
 * e2e 后端每次请求重读,测试中途改它的会话段就等于会话记了账),标注用 tests/path2_web/fixtures/annotation_grouping_v1
 * 的例子批次。股票 CRNC,日期不写死:在 compare 里挑买点最多的一族 F,在它第一个买点之前挑两天不是买点的日子,各放
 * 一条整族反馈(存下 F 的基准 event 起止):
 *   S = F 范围外的买点日都由 skill 判(第一天 skill_upheld,其余 skill_cleared),他一天没说过;
 *   C = 同样那几天他在对话里说「不算」(账本 user.places)。
 * 新格式的会话段(format 2)。
 *
 * 覆盖:状态接口里 S 的日子拆成 skill_upheld / skill_cleared、状态照旧 unjudged、不朱红;C 是 unmatched(改好了);
 * 侧栏行底 S 是 unjudged、C 是 fixed(「改好了」不含 skill 判的);悬停里 skill 判的单列;面板里 skill 一行点 upheld →
 * 存成 question 为 null、带反馈编号与日期的回答记录,那天成了他说的 upheld、S 变朱红,skill 一行少了那天;undo 撤回。
 * 截图 skill-days-panel.png(面板里 skill 那一行)。
 *
 * 环境变量 PATH2_E2E_SHOTS 给了目录时,截图另复制一份到那里(给人过目)。
 */

const SYMBOL = 'CRNC'
const PATTERN = 'W底'
const APP = 'new_step'
const GROUPING = join(REPO, 'tests/path2_web/fixtures/annotation_grouping_v1/batches')
const S = 'f-e2e-931'
const C = 'f-e2e-932'
const HEAD = ['pattern: W底', 'reference: step', 'features:', '  w-pc-3: plateau', ''].join('\n')
const AT = '2026-12-15T09:00:00Z'

interface Plan { open: string[] }

let backend: Backend | null = null
let plan: Plan

const fbOf = (page: Page, k: string) => page.evaluate(key => JSON.parse(JSON.stringify((window as any).__e2e.fb()[key] ?? null)), k)
const annOf = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.ann()[key], k)
const panel = (page: Page) => page.getByTestId('feedback-panel')
const row = (page: Page, id: string) => page.locator(`[data-testid="feedback-row"][data-id="${id}"]`).first()

async function openCompare(page: Page, day: string) {
  await routeTo(page, backend!)
  await page.goto(`/#symbol=${SYMBOL}&date=${day}`)
  await expect(page.locator(`.symbol-title-bar [data-symbol="${SYMBOL}"]`)).toBeVisible()
  await expect.poll(() => page.evaluate(() =>
    ((window as any).__e2e.chartMain().getOption()?.xAxis?.[0]?.data ?? []).length)).toBeGreaterThan(100)
  await expect.poll(() => annOf(page, 'status')).toBe('ready')
  await page.getByTestId('top-pattern-button').click()
  await page.locator(`[data-testid="top-pattern-option"][data-name="${PATTERN}"]`).click()
  await expect.poll(() => annOf(page, 'currentPattern')).toBe(PATTERN)
  await page.getByTestId('mode-compare').click()
  await expect.poll(() => page.evaluate(() => (window as any).__e2e.view.linkedRun?.symbol ?? null), { timeout: 60_000 })
    .toBe(SYMBOL)
  await expect.poll(() => fbOf(page, 'loading')).toBe(false)
}

/** 族起点为 familyStart 的那一族的基准 event 起止(e2e/referenceOf.py,后端那一头在训练段副本上真跑 app)。 */
function familySpans(familyStart: string): string[][] {
  const py = process.env.PATH2_E2E_PYTHON ? [process.env.PATH2_E2E_PYTHON] : ['uv', 'run', 'python']
  const out = execFileSync(py[0], [...py.slice(1), join(HERE, 'referenceOf.py'), APP, SYMBOL, 'step', familyStart, '{}', 'null'],
                           { cwd: REPO, encoding: 'utf8' })
  return JSON.parse(out.trim().split('\n').at(-1)!).family_spans
}

async function postOps(b: Backend, ops: any[]) {
  const r = await fetch(`${b.base}/annotations/batch`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ ops }),
  })
  expect(r.status, await r.clone().text()).toBe(200)
}

async function putFixture(b: Backend) {
  const local = (await (await fetch(`${b.base}/annotations`)).json()).fingerprint.local
  for (const f of readdirSync(GROUPING)) {
    const doc = JSON.parse(readFileSync(join(GROUPING, f), 'utf8'))
    writeFileSync(join(b.root, 'annotations', f), JSON.stringify({ ...doc, data_fingerprint: local }))
  }
}

/** 会话记账:新格式的会话段,skill 判 S 的那几天(第一天还带、其余不带),他说 C 的那几天不算。 */
function writeMapping(b: Backend, open: string[]) {
  const skill = open.map((d, i) => `        '${d}': {value: ${i === 0 ? 'upheld' : 'cleared'}, at: '${AT}', why: 比着他标的那天判}`)
  const said = open.map(d => `      days ${C} ${d}: {value: cleared, quote: 这几天不算回踩太深, at: '${AT}'}`)
  const text = [HEAD, 'session:', '  format: 2', '  by_session:', '    days:', `      ${S}:`, ...skill,
                '  user:', '    places:', ...said, ''].join('\n')
  writeFileSync(join(b.root, 'mappings', `${APP}.yaml`), text)
}

const statusItems = async (b: Backend) =>
  Object.fromEntries(((await (await fetch(`${b.base}/feedback/status?pattern=${encodeURIComponent(PATTERN)}`)).json()).items as any[])
    .map(i => [i.id, i]))

/** 挑 F 与两天(见文件头),写进两条反馈,取 S 在没人判时的 unjudged 日子,再记账。 */
async function prepare(browser: Browser, b: Backend): Promise<Plan> {
  const page = await browser.newPage({ viewport: { width: 2560, height: 1440 } })
  await openCompare(page, '2025-01-02')
  const got = await page.evaluate(() => {
    const e2e = (window as any).__e2e
    const fams = (e2e.chartSub().getOption().series.find((s: any) => s.name === 'bracket-lines')?.data ?? [])
      .map((d: any) => ({ start: d.family_start as number, buys: [...(d.buy_days ?? [])].sort((a: number, b: number) => a - b) }))
    return { fams, dates: e2e.chartMain().getOption().xAxis[0].data as string[], appVer: e2e.view.linkedRun?.scan?.app_ver ?? null }
  })
  await page.close()
  const { dates, appVer } = got
  const fams = (got.fams as { start: number; buys: number[] }[]).filter(f => f.buys.length >= 3)
    .sort((a, b) => b.buys.length - a.buys.length)
  expect(fams.length, `${SYMBOL} 上 ${APP} 至少要有一族三个以上买点`).toBeGreaterThan(0)
  const F = fams[0]
  const buys = new Set((got.fams as { buys: number[] }[]).flatMap(f => f.buys))
  const free: number[] = []
  for (let i = F.start; i < F.buys[0] && free.length < 2; i++) if (!buys.has(i)) free.push(i)
  expect(free.length, 'F 第一个买点之前要有两天不是买点').toBe(2)
  const famStart = dates[F.start]
  const spans = familySpans(famStart)
  expect(spans.length, 'F 要取得出基准 event 起止').toBeGreaterThan(0)
  const fb = (id: string, day: string, note: string) => ({
    kind: 'feedback', id, base: null,
    value: { id, symbol: SYMBOL, pattern: PATTERN, app_id: APP, app_ver: appVer, source: 'picked', start: day, end: day,
             target: 'family', family_start: famStart, note,
             reference: { node: 'step', spans } },
  })
  await postOps(b, [fb(S, dates[free[0]], '阶跃相对旧平台放量不够'), fb(C, dates[free[1]], '回踩太深')])
  const before = await statusItems(b)
  expect(before[S].status, '没人判时 F 在范围外的买点日都还没评').toBe('unjudged')
  const open = before[S].days.unjudged as string[]
  expect(open.length, '要两天以上:一天 skill_upheld、其余 skill_cleared').toBeGreaterThan(1)
  writeMapping(b, open)
  return { open }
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

test.use({ viewport: { width: 2560, height: 1440 } })

test.describe('skill 判的逐天(new_step + 手写 mapping,CRNC)', () => {
  test.setTimeout(300_000)
  test.beforeAll(async ({ browser }) => {
    test.setTimeout(300_000)
    backend = await startBackend(undefined, { [APP]: HEAD })
    await putFixture(backend)
    plan = await prepare(browser, backend)
  })
  test.afterAll(() => stopBackend(backend))

  test('单列、不算改好了;点一下改判成了他说的;undo 撤回', async ({ page }, testInfo) => {
    const { open } = plan
    const [first, ...rest] = open
    const items = await statusItems(backend!)
    expect([items[S].status, items[S].red]).toEqual(['unjudged', false])
    expect(items[S].days).toEqual({ in_range: [], upheld: [], unjudged: [], cleared: [], pos_sample: [],
                                    skill_upheld: [first], skill_cleared: rest })
    expect([items[C].status, items[C].red]).toEqual(['unmatched', false])
    expect(items[C].days).toEqual({ in_range: [], upheld: [], unjudged: [], cleared: open, pos_sample: [],
                                    skill_upheld: [], skill_cleared: [] })

    // 侧栏:skill 判的那条照旧浅黄(还没评),他说了不算的那条是改好了;悬停里两种分开写
    await openCompare(page, first)
    await page.getByTestId('annotation-tab-feedback').click()
    await expect.poll(async () => {
      const st = await fbOf(page, 'statusById')
      return [S, C].map(id => st?.[id]?.status ?? null)
    }, { timeout: 60_000 }).toEqual(['unjudged', 'unmatched'])
    await expect(row(page, S)).toHaveAttribute('data-tone', 'unjudged')
    await expect(row(page, C)).toHaveAttribute('data-tone', 'fixed')
    const tipS = (await row(page, S).getByTestId('feedback-row-status').getAttribute('title')) ?? ''
    const tipC = (await row(page, C).getByTestId('feedback-row-status').getAttribute('title')) ?? ''
    expect(tipS).toContain(`skill_upheld: ${first}`)
    expect(tipS).toContain('skill_cleared: ')
    expect(tipS.split('\n').some(l => l.startsWith('cleared: '))).toBe(false)
    expect(tipC.split('\n').some(l => l.startsWith('cleared: '))).toBe(true)
    expect(tipC).not.toContain('skill_')

    // 面板:skill 一行列出 skill 判的每一天
    await row(page, S).getByTestId('feedback-row-edit').click()
    await expect(panel(page)).toHaveAttribute('data-editing', S)
    const days = panel(page).getByTestId('feedback-skill-day')
    await expect(days).toHaveCount(open.length)
    await expect(panel(page).locator(`[data-testid="feedback-skill-day"][data-date="${first}"]`))
      .toHaveAttribute('data-value', 'skill_upheld')
    await shot(page, testInfo, 'skill-days-panel.png')

    // 点一下改判:skill 判不带的那天,他说还算 → 成了他说的,这条反馈朱红;skill 一行少了那一天
    const d = rest[0]
    await panel(page).locator(`[data-testid="feedback-skill-day"][data-date="${d}"]`).getByTestId('feedback-say-upheld').click()
    await expect(panel(page).getByTestId('feedback-said')).toBeVisible()
    await expect.poll(async () => (await statusItems(backend!))[S]?.days?.upheld ?? null, { timeout: 30_000 }).toEqual([d])
    const now = await statusItems(backend!)
    expect([now[S].status, now[S].red]).toEqual(['matched', true])
    expect(now[S].days.skill_cleared).toEqual(rest.slice(1))
    const replies = ((await (await fetch(`${backend!.base}/annotations`)).json()).state.replies ?? []) as any[]
    expect(replies.map(r => [r.question, r.value, r.feedback, r.date])).toEqual([[null, 'upheld', S, d]])
    await expect(days).toHaveCount(open.length - 1)
    await expect(row(page, S)).toHaveAttribute('data-tone', 'red')

    // undo:撤回,那天回到 skill 判的不带
    await panel(page).getByTestId('feedback-said-undo').click()
    await expect.poll(async () => (await statusItems(backend!))[S]?.days?.skill_cleared ?? null, { timeout: 30_000 })
      .toEqual(rest)
    await expect(days).toHaveCount(open.length)
    await expect(row(page, S)).toHaveAttribute('data-tone', 'unjudged')
  })
})
