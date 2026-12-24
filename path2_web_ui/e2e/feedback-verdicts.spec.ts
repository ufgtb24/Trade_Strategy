import { test, expect, type Browser, type Page, type TestInfo } from '@playwright/test'
import { execFileSync } from 'node:child_process'
import { copyFileSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { HERE, REPO, routeTo, startBackend, stopBackend, type Backend } from './annotateHelpers'

/**
 * 反馈状态按用户的逐天判断定颜色(spec 6.13「状态判法」「图上」「侧栏 feedback 页」「会话账本」逐天判断那一项):
 * 后端判的档与页面画的档、页面牵出的 hit 与后端判法收进来的,对同一组真数据是同一个说法。
 *
 * 用现成的 app new_step 加一份手写的 mapping(pattern W底 → new_step,基准 node step;e2e 后端从临时目录读它,每次请求
 * 重读,所以测试中途改它的会话段就等于会话记了账),标注用 tests/path2_web/fixtures/annotation_grouping_v1 的例子批次。
 * 股票 CRNC,日期不写死:开始前在 compare 里读一遍 hits 行的族,挑买点最多的一族 F,在它第一个买点之前挑三天不是
 * 买点的日子,各放一条整族反馈(存下 F 的基准 event 起止,由 e2e/referenceOf.py 在后端那一头取):
 *   U = 没有逐天判断 → unjudged(同一次形状上 F 的买点日都在范围外、用户没评过);
 *   P = 那几天记「还算」→ matched、朱红;
 *   C = 那几天记「不算」→ unmatched(形状还认得出,改好了)。
 * U、P 共享一个 issue(组头分开数 matched 与 unjudged)。「那几天」先不带逐天判断问一次状态接口取 U 的 unjudged 日子,
 * 再写进 mapping 会话段的 verdicts。
 *
 * 覆盖:状态接口的三档与按天拆开的来由;图上记号三种底色(unjudged 是安全色「5 黄」);记号悬停写来由;侧栏行底三档、
 * 状态文字、unjudged 不挂原因标签、组头分开数;选中各条时页面牵出的 hit 与后端判法收进来的同一批(带逐天判断)。
 * 截图 verdict-strip.png(反馈带连同 hits 行,给人看浅黄记号分不分得开)。
 *
 * 环境变量 PATH2_E2E_SHOTS 给了目录时,截图另复制一份到那里(给人过目)。
 */

const SYMBOL = 'CRNC'
const PATTERN = 'W底'
const APP = 'new_step'
const GROUPING = join(REPO, 'tests/path2_web/fixtures/annotation_grouping_v1/batches')
const U = 'f-e2e-911'
const P = 'f-e2e-912'
const C = 'f-e2e-913'
const ISSUE = 'i-e2e-1'
const HEAD = ['pattern: W底', 'reference: step', 'features:', '  w-pc-3: plateau', ''].join('\n')
const VERMILION = '#E8875A'
const UNJUDGED_FILL = '#F0E442'
/** 账本里没有 skill 判的逐天:状态接口照样带这两组,空着 */
const NO_SKILL = { skill_upheld: [], skill_cleared: [] }

interface Plan {
  dates: string[]
  appVer: string
  famStart: string
  spans: string[][]
  days: { u: string; p: string; c: string }
  /** U 在没有逐天判断时的 unjudged 日子(写进 P、C 的逐天判断) */
  open: string[]
}

let backend: Backend | null = null
let plan: Plan

const fbOf = (page: Page, k: string) => page.evaluate(key => JSON.parse(JSON.stringify((window as any).__e2e.fb()[key] ?? null)), k)
const annOf = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.ann()[key], k)
const view = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.view[key], k)
const runSymbol = (page: Page) => page.evaluate(() => (window as any).__e2e.view.linkedRun?.symbol ?? null)
const pageFeedbackHits = (page: Page, id: string): Promise<string[]> =>
  page.evaluate(x => [...(window as any).__e2e.view.feedbackHitIdsOf(x)], id)

async function waitChart(page: Page) {
  await expect(page.locator(`.symbol-title-bar [data-symbol="${SYMBOL}"]`)).toBeVisible()
  await expect.poll(() => page.evaluate(() =>
    ((window as any).__e2e.chartMain().getOption()?.xAxis?.[0]?.data ?? []).length)).toBeGreaterThan(100)
  await expect.poll(() => annOf(page, 'status')).toBe('ready')
}

/** 打开 CRNC、当前 pattern 设为 W底、进 compare,等反馈状态取到。 */
async function openCompare(page: Page, day: string) {
  await routeTo(page, backend!)
  await page.goto(`/#symbol=${SYMBOL}&date=${day}`)
  await waitChart(page)
  await page.getByTestId('top-pattern-button').click()
  await page.locator(`[data-testid="top-pattern-option"][data-name="${PATTERN}"]`).click()
  await expect.poll(() => annOf(page, 'currentPattern')).toBe(PATTERN)
  await page.getByTestId('mode-compare').click()
  await expect.poll(() => view(page, 'mode')).toBe('compare')
  await expect.poll(() => runSymbol(page), { timeout: 60_000 }).toBe(SYMBOL)
  await expect.poll(() => fbOf(page, 'loading'), { timeout: 120_000 }).toBe(false)
}

/** 图窗缩到 K 线下标 [i0, i1](主副图联动)。 */
async function zoomTo(page: Page, i0: number, i1: number) {
  await page.evaluate(([a, b]) => {
    const main = (window as any).__e2e.chartMain()
    const n = main.getOption().xAxis[0].data.length
    main.dispatchAction({ type: 'dataZoom', start: Math.max(0, a) / n * 100, end: Math.min(n, b + 1) / n * 100 })
  }, [i0, i1] as const)
  await page.waitForTimeout(300)
}

/** 反馈带上各条记号:编号、底色、页面坐标里的范围。 */
async function stripMarks(page: Page): Promise<{ id: string; fill: string; x: number; y: number; w: number; h: number }[]> {
  return page.evaluate(() => {
    const s = (window as any).__e2e.chartSub().getModel().getSeriesByName('feedback-strip')[0]
    if (!s) return []
    const data = s.getData()
    const base = document.querySelector('.sub-inner')!.getBoundingClientRect()
    const out: any[] = []
    for (let i = 0; i < data.count(); i++) {
      const rect = data.getItemGraphicEl(i)?.childAt?.(0)
      if (!rect) continue
      const r = rect.getBoundingRect().clone()
      const m = rect.getComputedTransform ? rect.getComputedTransform() : rect.transform
      if (m) r.applyTransform(m)
      out.push({ id: data.getRawDataItem(i).feedback_id, fill: String(rect.style.fill),
                 x: base.left + r.x, y: base.top + r.y, w: r.width, h: r.height })
    }
    return out
  })
}

/** 后端那一头:族起点为 familyStart 的那一族的基准 event 起止,与反馈 fb 在逐天判断 verdict 下收进来的 hit
 *  (e2e/referenceOf.py,训练段副本上真跑 app)。这个用例的图上不放正样本,所以不带正样本日。 */
function backendReference(familyStart: string, fb: Record<string, unknown>, verdict: unknown = null):
    { family_spans: string[][]; feedback_hits: string[] } {
  const py = process.env.PATH2_E2E_PYTHON ? [process.env.PATH2_E2E_PYTHON] : ['uv', 'run', 'python']
  const out = execFileSync(py[0], [...py.slice(1), join(HERE, 'referenceOf.py'), APP, SYMBOL, 'step', familyStart,
                                   JSON.stringify(fb), JSON.stringify(verdict)], { cwd: REPO, encoding: 'utf8' })
  return JSON.parse(out.trim().split('\n').at(-1)!)
}

async function shot(page: Page, testInfo: TestInfo, name: string, clip: { x: number; y: number; width: number; height: number }) {
  const path = testInfo.outputPath(name)
  await page.screenshot({ path, scale: 'device', clip })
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

/** 会话记账:改写临时 mapping 的会话段(后端每次请求重读)。 */
function writeMapping(b: Backend, verdicts: Record<string, { upheld?: string[]; cleared?: string[] }> | null) {
  const lines = [HEAD]
  if (verdicts) {
    lines.push('session:', '  verdicts:')
    for (const [id, v] of Object.entries(verdicts)) lines.push(`    ${id}: ${JSON.stringify(v)}`)
    lines.push('')
  }
  writeFileSync(join(b.root, 'mappings', `${APP}.yaml`), lines.join('\n'))
}

const statusItems = async (b: Backend) =>
  Object.fromEntries(((await (await fetch(`${b.base}/feedback/status?pattern=${encodeURIComponent(PATTERN)}`)).json()).items as any[])
    .map(i => [i.id, i]))

/** 在 compare 里读一遍 CRNC 上的族,挑 F 与三天(见文件头),写进三条反馈,再按 U 的 unjudged 日子记账。 */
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
  expect(appVer, '单股预览要带回 app_ver').toBeTruthy()
  const fams = (got.fams as { start: number; buys: number[] }[]).filter(f => f.buys.length >= 2)
    .sort((a, b) => b.buys.length - a.buys.length)
  expect(fams.length, `${SYMBOL} 上 ${APP} 至少要有一族两个以上买点`).toBeGreaterThan(0)
  const F = fams[0]
  const buys = new Set((got.fams as { buys: number[] }[]).flatMap(f => f.buys))
  const free: number[] = []
  for (let i = F.start; i < F.buys[0] && free.length < 3; i++) if (!buys.has(i)) free.push(i)
  expect(free.length, 'F 第一个买点之前要有三天不是买点').toBe(3)
  const famStart = dates[F.start]
  const spans = backendReference(famStart, {}).family_spans
  expect(spans.length, 'F 要取得出基准 event 起止').toBeGreaterThan(0)
  const [u, p, c] = free.map(i => dates[i])
  const fb = (id: string, day: string, v: Record<string, unknown>) => ({
    kind: 'feedback', id, base: null,
    value: { id, symbol: SYMBOL, pattern: PATTERN, app_id: APP, app_ver: appVer, source: 'picked', start: day, end: day,
             target: 'family', family_start: famStart, reference: { node: 'step', spans }, ...v },
  })
  await postOps(b, [
    fb(U, u, { note: '阶跃相对旧平台放量不够', issue: ISSUE }),
    fb(P, p, { note: '阶跃相对旧平台放量不够', issue: ISSUE }),
    fb(C, c, { note: '回踩太深' }),
  ])
  const before = await statusItems(b)
  expect(before[U].status, '没有逐天判断时 F 在范围外的买点日都还没评').toBe('unjudged')
  const open = before[U].days.unjudged as string[]
  expect(open.length).toBeGreaterThan(0)
  writeMapping(b, { [P]: { upheld: open }, [C]: { cleared: open } })
  return { dates, appVer, famStart, spans, days: { u, p, c }, open }
}

test.use({ viewport: { width: 2560, height: 1440 } })

test.describe('反馈状态按逐天判断定颜色(new_step + 手写 mapping,CRNC)', () => {
  test.setTimeout(300_000)
  test.beforeAll(async ({ browser }) => {
    test.setTimeout(300_000)
    backend = await startBackend(undefined, { [APP]: HEAD })
    await putFixture(backend)
    plan = await prepare(browser, backend)
  })
  test.afterAll(() => stopBackend(backend))

  test('三档:接口、图上记号、悬停、侧栏同一个说法;牵出的 hit 与后端判法同一批', async ({ page }, testInfo) => {
    const { dates, open } = plan
    const items = await statusItems(backend!)
    expect([U, P, C].map(id => [items[id].status, items[id].red, items[id].tag]))
      .toEqual([['unjudged', false, null], ['matched', true, null], ['unmatched', false, null]])
    expect(items[U].days).toEqual({ in_range: [], upheld: [], unjudged: open, cleared: [], pos_sample: [], ...NO_SKILL })
    expect(items[P].days).toEqual({ in_range: [], upheld: open, unjudged: [], cleared: [], pos_sample: [], ...NO_SKILL })
    expect(items[C].days).toEqual({ in_range: [], upheld: [], unjudged: [], cleared: open, pos_sample: [], ...NO_SKILL })

    await openCompare(page, plan.days.u)
    await expect.poll(async () => {
      const s = await fbOf(page, 'statusById')
      return [U, P, C].map(id => `${s?.[id]?.status}:${s?.[id]?.red}`)
    }, { timeout: 60_000 }).toEqual(['unjudged:false', 'matched:true', 'unmatched:false'])

    // 图上记号:unjudged 黄底、朱红、常色白底
    const i0 = dates.indexOf(plan.days.u)
    const last = dates.indexOf(open[open.length - 1])
    await zoomTo(page, i0 - 6, last + 6)
    await expect.poll(async () => (await stripMarks(page)).map(m => m.id).sort()).toEqual([U, P, C].sort())
    const marks = Object.fromEntries((await stripMarks(page)).map(m => [m.id, m]))
    expect(marks[U].fill.toUpperCase()).toBe(UNJUDGED_FILL)
    expect(marks[P].fill.toUpperCase()).toBe(VERMILION)
    expect(marks[C].fill.toLowerCase()).toBe('#ffffff')

    // 截一张反馈带连同 hits 行(给人看浅黄记号和白底、朱红、hits 区浅黄底分不分得开)
    const top = Math.min(...Object.values(marks).map(m => m.y)) - 160
    const bottom = Math.max(...Object.values(marks).map(m => m.y + m.h)) + 20
    const left = Math.min(...Object.values(marks).map(m => m.x)) - 240
    const right = Math.max(...Object.values(marks).map(m => m.x + m.w)) + 240
    await shot(page, testInfo, 'verdict-strip.png', { x: Math.max(0, left), y: Math.max(0, top),
                                                      width: right - Math.max(0, left), height: bottom - Math.max(0, top) })

    // 悬停写来由
    const hover = async (id: string, has: string) => {
      const m = marks[id]
      await page.mouse.move(m.x + m.w / 2, m.y + m.h / 2)
      const tip = page.locator('body > div').filter({ hasText: has })
      await expect(tip.first()).toBeVisible()
      const text = await tip.first().innerText()
      await page.mouse.move(10, 10)
      return text
    }
    const tipU = await hover(U, 'status: unjudged')
    expect(tipU).toContain('in_range: none')
    expect(tipU).toContain('unjudged: ')
    expect(tipU).toContain(open[0])
    expect(tipU).not.toContain('tag:')
    const tipP = await hover(P, 'status: matched')
    expect(tipP).toContain('upheld: ')
    const tipC = await hover(C, 'cleared: ')
    expect(tipC).toContain('status: unmatched')

    // 牵出的 hit:页面(annotate/feedback.ts 的 feedbackHits,逐天判断取自 mapping 会话段)与后端判法同一批
    const fbRec = (day: string) => ({ start: day, end: day, target: 'family', family_start: plan.famStart,
                                      reference: { node: 'step', spans: plan.spans } })
    const backU = backendReference(plan.famStart, fbRec(plan.days.u)).feedback_hits
    const backP = backendReference(plan.famStart, fbRec(plan.days.p), { upheld: open }).feedback_hits
    const backC = backendReference(plan.famStart, fbRec(plan.days.c), { cleared: open }).feedback_hits
    expect(backU.length).toBeGreaterThan(0)
    // 记了还算的日子只比日期:那几天在买的 hit 不论哪一族都收(同一天可能被两族同时买),所以至少有 U 的那一批
    expect(backP).toEqual(expect.arrayContaining(backU))
    expect(backC).toEqual([])
    expect(await pageFeedbackHits(page, U)).toEqual(backU)
    expect(await pageFeedbackHits(page, P)).toEqual(backP)
    expect(await pageFeedbackHits(page, C)).toEqual(backC)

    // 侧栏:行底三档、状态文字、unjudged 不挂原因标签;U、P 一组,组头分开数
    await page.getByTestId('annotation-tab-feedback').click()
    await expect(page.getByTestId('feedback-loading')).toHaveCount(0)
    const tone = (id: string) => page.locator(`[data-testid="feedback-row"][data-id="${id}"]`)
    await expect(tone(P)).toHaveAttribute('data-tone', 'red')
    await expect(tone(U)).toHaveAttribute('data-tone', 'unjudged')
    await expect(tone(C)).toHaveAttribute('data-tone', 'fixed')
    await expect(tone(U).getByTestId('feedback-row-status')).toHaveText('unjudged')
    await expect(tone(U).getByTestId('feedback-row-tag')).toHaveCount(0)
    expect(await tone(U).getByTestId('feedback-row-status').getAttribute('title')).toContain('unjudged: ')
    const group = page.locator(`[data-testid="feedback-group"][data-key="${ISSUE}"]`)
    await expect(group.getByTestId('feedback-group-matched')).toHaveText('matched 1')
    await expect(group.getByTestId('feedback-group-unjudged')).toHaveText('unjudged 1')
    // 排序:朱红那条所在的组在前
    const keys = await page.getByTestId('feedback-group').evaluateAll(els => els.map(e => e.getAttribute('data-key')))
    expect(keys.indexOf(ISSUE)).toBeLessThan(keys.indexOf(C))
  })
})
