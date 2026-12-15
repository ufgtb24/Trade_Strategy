import { test, expect, type Browser, type Page, type TestInfo } from '@playwright/test'
import { copyFileSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { REPO, routeTo, startBackend, stopBackend, type Backend } from './annotateHelpers'

/**
 * 他在对话里对整天下的判断(「这天就该买」)和页面上放的样本同样算数(spec §2.3 最后一条、D13;票 14):
 * 会话把它记进账本(user.places 的 `sample <股票> <日期>`),页面上画成样本、标出来自对话,对照里算 ✓ / ✗。
 *
 * 用现成的 app new_step 加一份手写的 mapping(同 feedback-skill-days.spec.ts:pattern W底 → new_step,基准 node step;
 * e2e 后端每次请求重读,写 mapping 的会话段就等于会话记了账),标注用 tests/path2_web/fixtures/annotation_grouping_v1
 * 的例子批次(CRNC 上没有样本)。日期不写死:在 compare 里挑买点最多的一族,取它的第一个、中间一个、最后一个买点日
 * A、B、C(隔开些,截图里分得清):
 *   A = 对话里说「这天就该买」,页面上没有样本 → 画成样本、写 said、悬停带原话,对照 matched(✓);
 *   B = 页面上先放了负样本,对话里后来说「这天就该买」(更晚)→ 对话那条算,页面那张画淡、不挂 ✓ / ✗、悬停写明被盖掉;
 *   C = 对话里先说过「这天就该买」,页面上后来又放了正样本(更晚)→ 以页面为准,不另画 said,一天只算一份。
 * 另一例:AMD 上页面一样没标(标注里没有这只股票),只在对话里说过一天 → 照样画成样本、写 said。
 * 新格式的会话段(format 2)。截图 said-samples.png(图窗缩到这一族前后:主图的三角与副图 user 行)。
 *
 * 环境变量 PATH2_E2E_SHOTS 给了目录时,截图另复制一份到那里(给人过目)。
 */

const SYMBOL = 'CRNC'
const PATTERN = 'W底'
const APP = 'new_step'
const GROUPING = join(REPO, 'tests/path2_web/fixtures/annotation_grouping_v1/batches')
const HEAD = ['pattern: W底', 'reference: step', 'features:', '  w-pc-3: plateau', ''].join('\n')
const EARLY = '2026-01-05T09:00:00Z'      // 比页面上现在放的样本早
const LATE = '2099-01-05T09:00:00Z'       // 比页面上现在放的样本晚
const QUOTE = '这天就该买'
const BARE = 'AMD'                        // 标注里没有的股票
const BARE_DAY = '2024-06-03'

let backend: Backend | null = null
let days: { A: string; B: string; C: string }

const annOf = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.ann()[key], k)

async function openCompare(page: Page, day: string, symbol = SYMBOL) {
  await routeTo(page, backend!)
  await page.goto(`/#symbol=${symbol}&date=${day}`)
  await expect(page.locator(`.symbol-title-bar [data-symbol="${symbol}"]`)).toBeVisible()
  await expect.poll(() => page.evaluate(() =>
    ((window as any).__e2e.chartMain().getOption()?.xAxis?.[0]?.data ?? []).length)).toBeGreaterThan(100)
  await expect.poll(() => annOf(page, 'status')).toBe('ready')
  await page.getByTestId('top-pattern-button').click()
  await page.locator(`[data-testid="top-pattern-option"][data-name="${PATTERN}"]`).click()
  await expect.poll(() => annOf(page, 'currentPattern')).toBe(PATTERN)
  await page.getByTestId('mode-compare').click()
  await expect.poll(() => page.evaluate(() => (window as any).__e2e.view.linkedRun?.symbol ?? null), { timeout: 60_000 })
    .toBe(symbol)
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

const sample = (id: string, date: string, judgment: 'pos' | 'neg') => ({
  kind: 'sample', id, base: null,
  value: { id, symbol: SYMBOL, date, pattern: PATTERN, judgment, members: [] },
})

/** 会话记账:A、B、C 三天他在对话里说的整天判断(B 比页面上那张晚,A、C 早),和 AMD 的一天。 */
function writeMapping(b: Backend) {
  const place = (d: string, at: string, sym = SYMBOL) => `      sample ${sym} ${d}: {value: pos, quote: ${QUOTE}, at: '${at}'}`
  const text = [HEAD, 'session:', '  format: 2', '  user:', '    places:',
                place(BARE_DAY, EARLY, BARE), place(days.A, EARLY), place(days.B, LATE), place(days.C, EARLY), ''].join('\n')
  writeFileSync(join(b.root, 'mappings', `${APP}.yaml`), text)
}

/** 挑 A、B、C(见文件头),页面上放 B 的负样本、C 的正样本,再记账。 */
async function prepare(browser: Browser, b: Backend) {
  const page = await browser.newPage({ viewport: { width: 2560, height: 1440 } })
  await openCompare(page, '2025-01-02')
  const got = await page.evaluate(() => {
    const e2e = (window as any).__e2e
    const fams = (e2e.chartSub().getOption().series.find((s: any) => s.name === 'bracket-lines')?.data ?? [])
      .map((d: any) => [...(d.buy_days ?? [])].sort((a: number, b: number) => a - b) as number[])
    return { fams, dates: e2e.chartMain().getOption().xAxis[0].data as string[] }
  })
  await page.close()
  const fams = (got.fams as number[][]).filter(f => f.length >= 3).sort((a, b) => b.length - a.length)
  expect(fams.length, `${SYMBOL} 上 ${APP} 至少要有一族三个以上买点`).toBeGreaterThan(0)
  const f = fams[0]
  days = { A: got.dates[f[0]], B: got.dates[f[Math.floor(f.length / 2)]], C: got.dates[f[f.length - 1]] }
  await postOps(b, [sample('s-e2e-901', days.B, 'neg'), sample('s-e2e-902', days.C, 'pos')])
  writeMapping(b)
}

/** 副图 bracket 轨上各样本的悬停(ECharts 的 formatter,当前悬停语言)。 */
const bracketTips = (page: Page) => page.evaluate(() => {
  const s = (window as any).__e2e.chartSub().getOption().series.find((x: any) => x.name === 'annotation-brackets')
  return (s?.data ?? []).map((_: unknown, i: number) => String(s.tooltip.formatter({ dataIndex: i })))
}) as Promise<string[]>

/** 样本日那根 K 线下方三角的中心(页面坐标;同 annotate-samples.spec.ts)。 */
async function trianglePos(page: Page, day: string): Promise<[number, number]> {
  return page.evaluate((day) => {
    const main = (window as any).__e2e.chartMain()
    const i = (main.getOption().xAxis[0].data as string[]).indexOf(day)
    const low = main.getOption().series.find((s: any) => s.type === 'candlestick').data[i][2]
    const [x, y] = main.convertToPixel({ xAxisIndex: 0, yAxisIndex: 0 }, [i, low])
    const r = document.querySelector('.main-chart')!.getBoundingClientRect()
    return [r.left + x, r.top + y + 12] as [number, number]
  }, day)
}

async function shot(page: Page, testInfo: TestInfo, name: string) {
  const path = testInfo.outputPath(name)
  await page.screenshot({ path, scale: 'device' })
  const dir = process.env.PATH2_E2E_SHOTS
  if (dir) {
    mkdirSync(dir, { recursive: true })
    copyFileSync(path, join(dir, name))
  }
}

test.use({ viewport: { width: 2560, height: 1440 } })

test.describe('对话里的整天判断(new_step + 手写 mapping,CRNC)', () => {
  test.setTimeout(300_000)
  test.beforeAll(async ({ browser }) => {
    test.setTimeout(300_000)
    backend = await startBackend(undefined, { [APP]: HEAD })
    await putFixture(backend)
    await prepare(browser, backend)
  })
  test.afterAll(() => stopBackend(backend))

  test('画成样本、写 said、悬停带原话;对照里算 ✓;盖掉的页面样本画淡;同一天页面更晚时不另算', async ({ page }, testInfo) => {
    const { A, B, C } = days
    // 后端:现在作数的只有 A、B;B 盖掉了页面上那张负样本;C 以页面为准
    const [m] = ((await (await fetch(`${backend!.base}/mappings`)).json()) as any[]).filter(x => x.app === APP)
    expect(m.said_samples.map((s: any) => [s.symbol, s.date, s.judgment, s.covers])).toEqual(
      [[BARE, BARE_DAY, 'pos', []], [SYMBOL, A, 'pos', []], [SYMBOL, B, 'pos', ['s-e2e-901']]])

    await openCompare(page, A)
    const SAID_TIP = 'said: you said this in the conversation'
    await expect.poll(async () => (await bracketTips(page)).filter(t => t.includes(SAID_TIP)).length, { timeout: 60_000 })
      .toBe(2)
    const tips = await bracketTips(page)
    const said = tips.filter(t => t.includes(SAID_TIP))
    expect(said).toHaveLength(2)
    for (const d of [A, B]) {
      const t = said.find(x => x.includes(` ${d}<br>`))
      expect(t, `${d} 的对话样本`).toBeDefined()
      expect(t).toContain(`${QUOTE}</span>`)
      expect(t).toContain(d === B ? LATE : EARLY)               // 他说的时刻
      expect(t).toMatch(/matched · buy [+-]?\d+/)            // 对照里算:和买点比出 matched(买点日上说该买 → ✓)
      expect(t).not.toContain('unmatched')
      expect(t.includes('covers your sample on this day: s-e2e-901')).toBe(d === B)   // 盖掉了哪张写在它的悬停里
    }
    // B:页面上那张负样本被盖掉 → 画淡、不挂 ✓ / ✗,悬停写明;C:页面上的正样本照常(✓),不另画 said
    const covered = tips.filter(t => t.includes('what you said later in the conversation'))
    expect(covered).toHaveLength(1)
    expect(covered[0]).toContain(B)
    expect(covered[0]).not.toMatch(/matched/)
    expect(tips.filter(t => t.includes(` ${C}<br>`))).toHaveLength(1)
    expect(tips.find(t => t.includes(` ${C}<br>`))).not.toContain(SAID_TIP)
    expect(tips).toHaveLength(4)                              // A、B(said)+ B、C(页面上的):一天只算一份
    await page.evaluate(({ a, c }) => {                       // 图窗缩到这一族前后截图
      const e2e = (window as any).__e2e
      const dates = e2e.chartMain().getOption().xAxis[0].data as string[]
      const [i, j] = [dates.indexOf(a), dates.indexOf(c)]
      e2e.chartMain().dispatchAction({ type: 'dataZoom', startValue: Math.max(0, i - 25), endValue: Math.min(dates.length - 1, j + 25) })
    }, { a: A, c: C })
    await page.waitForTimeout(500)
    await shot(page, testInfo, 'said-samples.png')

    // 只读:点主图上页面样本的三角选中它;点对话样本的三角不选中它
    await page.mouse.click(...await trianglePos(page, C))
    await expect.poll(() => annOf(page, 'selectedSampleId')).toBe('s-e2e-902')
    await page.mouse.click(...await trianglePos(page, A))
    await page.waitForTimeout(300)
    expect(await annOf(page, 'selectedSampleId')).not.toBe(`sample ${SYMBOL} ${A}`)
  })

  test('页面上一样没标的股票:只在对话里说过,照样画成样本、写 said', async ({ page }) => {
    await openCompare(page, BARE_DAY, BARE)
    expect(await page.evaluate((sym) => !!(window as any).__e2e.ann().state.charts.find((c: any) => c.symbol === sym), BARE))
      .toBe(false)
    await expect.poll(async () => (await bracketTips(page)).filter(t => t.includes('said: you said this in the conversation')),
                      { timeout: 60_000 }).toHaveLength(1)
    const [t] = (await bracketTips(page)).filter(x => x.includes('said: you said'))
    expect(t).toContain(` ${BARE_DAY}<br>`)
    expect(t).toContain(`${QUOTE}</span>`)
    const marks = await page.evaluate(() => {
      const main = (window as any).__e2e.chartMain()
      return (main.getOption().series.find((s: any) => s.name === 'annotation-samples')?.data ?? []).length
    })
    expect(marks).toBe(1)                                    // 主图上画了它的三角
  })
})
