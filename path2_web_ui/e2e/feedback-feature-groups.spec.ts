import { test, expect, type Page, type TestInfo } from '@playwright/test'
import { copyFileSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { ITEM_COLLAPSE_KEY, REPO, routeTo, startBackend, stopBackend, type Backend } from './annotateHelpers'

/**
 * 侧栏 feedback 页按特征分组(`.scratch/feature-unification/spec.md` 第 8 节、D1、D9、D30):一处引用了几个特征就同时在
 * 几组,主动引用和自动匹配都算、退出的不算,没有引用的行按行成组;只有自动匹配的特征也成组,`all to text` 只关它的
 * 自动匹配;浏览器里按原子分组时记下的收起状态不读。临时后端加临时标注目录(例子标注 annotation_grouping_v1 打底,
 * 它的特征里有「放量」「派发」),股票 CRNC,在 annotate 下做(W底 没有 app,页头 app null,分组不看状态);写只写在
 * 临时标注目录里。
 *
 * 预置(经后端保存接口写,和页面同一个校验):特征「持续放量」(只有名字);W底 的四条反馈——
 * - P1「{持续放量}之后派发」:主动引用「持续放量」、自动匹配「派发」;
 * - P2「又是持续放量」:自动匹配「持续放量」(最长的名字,里面的「放量」不另算);
 * - P3 第一行「[派发 退出]不算」、第二行「阶跃太短」:退出的不算,两行都按行成组;
 * - P4「平台上放量」:自动匹配「放量」(这个特征只有自动匹配、没有主动引用)。
 *
 * 覆盖:
 * 1. 组与各处:feature:持续放量(P1 主动引用、P2 自动匹配)、feature:派发(P1)、feature:放量(P4)、P3 的两行各一组;P1 同时
 *    在两组、两组的处数各算它;只靠自动匹配的那几处行上写 auto,主动引用的那处没有;退出的 P3 不在派发组里。
 *    截图 feature-groups-sidebar.png;
 * 2. 只有自动匹配的「放量」点组头的 `all to text`:确认行四类都是 0、写 auto_match → false;confirm 一批只关开关,组没了、
 *    P4 按行成组;特征页上「放量」显示 auto_match: false,点了重新打开,组回来;
 * 3. 浏览器里预置按原子分组时的收起状态(基线收起、逐组例外):页面不报错,各组从展开起。
 *
 * 环境变量 PATH2_E2E_SHOTS 给了目录时,截图另复制一份到那里(给人过目)。
 */

const SYMBOL = 'CRNC'
const PATTERN = 'W底'
const APP = 'new_step'
const GROUPING = join(REPO, 'tests/path2_web/fixtures/annotation_grouping_v1/batches')
const GROW = 'w-e2e-90', VOL = 'w-pc-4', DIST = 'w-pc-6'                // 持续放量;例子标注里的放量、派发
const P1 = 'f-e2e-91', P2 = 'f-e2e-92', P3 = 'f-e2e-93', P4 = 'f-e2e-94'

let backend: Backend | null = null
let dates: string[] = []

const textOf = (body: any[]) => body.map(e => (typeof e === 'string' ? e : e.atom ?? e.exit)).join('')
const annOf = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.ann()[key], k)
const group = (page: Page, key: string) => page.locator(`[data-testid="feedback-group"][data-key="${key}"]`)
const rowIn = (page: Page, key: string, id: string) => group(page, key).locator(`[data-testid="feedback-row"][data-id="${id}"]`)
const stored = async (): Promise<any> => (await (await fetch(`${backend!.base}/annotations`)).json())

async function saved(page: Page) {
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

/** 一条一行一行写的反馈(note 由 lines 派生;新建必带的基准 event 起止只取个合规的形状)。 */
function seed(id: string, day: string, lines: any[]) {
  return { kind: 'feedback', id, base: null, value: {
    id, symbol: SYMBOL, pattern: PATTERN, app_id: APP, app_ver: 'v0', source: 'picked', start: day, end: day, target: 'point',
    reference: { node: 'step', spans: [[day, day]] }, note: lines.map(l => textOf(l.body)).join('\n'), lines } }
}

/** 打开 CRNC(annotate),当前 pattern 是 W底,侧栏翻到 feedback 页。 */
async function open(page: Page, opts: { itemsCollapsed?: boolean } = {}) {
  await routeTo(page, backend!, opts)
  await page.goto(`/#symbol=${SYMBOL}&date=${dates[dates.length - 60]}`)
  await expect(page.locator(`.symbol-title-bar [data-symbol="${SYMBOL}"]`)).toBeVisible()
  await expect.poll(() => annOf(page, 'status')).toBe('ready')
  if ((await annOf(page, 'currentPattern')) !== PATTERN) {
    await page.evaluate(p => (window as any).__e2e.ann().setCurrentPattern(p), PATTERN)
  }
  await page.getByTestId('annotation-tab-feedback').click()
  await expect(page.getByTestId('feedback-page')).toBeVisible()
}

/** 各组:组名 → [种类, 处数, 各处(编号、引用方式 data-mention、有没有 auto 标记)] */
const groupsNow = (page: Page) => page.getByTestId('feedback-group').evaluateAll(els => Object.fromEntries(els.map(g => [
  g.getAttribute('data-key'),
  [g.getAttribute('data-kind'), g.getAttribute('data-places'),
   [...g.querySelectorAll('[data-testid="feedback-row"]')].map(r => [r.getAttribute('data-id'), r.getAttribute('data-mention'),
     !!r.querySelector('[data-testid="feedback-row-auto"]')])]])))

test.use({ viewport: { width: 2560, height: 1440 } })

test.describe('侧栏 feedback 页按特征分组(CRNC,annotate)', () => {
  test.describe.configure({ mode: 'serial' })
  test.setTimeout(300_000)

  test.beforeAll(async ({ browser }) => {
    test.setTimeout(600_000)
    backend = await startBackend()
    await putFixture(backend)
    const page = await browser.newPage({ viewport: { width: 2560, height: 1440 } })
    await routeTo(page, backend)
    await page.goto(`/#symbol=${SYMBOL}&date=2025-01-02`)
    await expect.poll(() => page.evaluate(() =>
      ((window as any).__e2e.chartMain().getOption()?.xAxis?.[0]?.data ?? []).length), { timeout: 120_000 }).toBeGreaterThan(100)
    dates = await page.evaluate(() => (window as any).__e2e.chartMain().getOption().xAxis[0].data as string[])
    await page.close()
    const at = (k: number) => dates[dates.length - k]
    await postOps(backend, [
      { kind: 'feature', id: GROW, base: null, value: { id: GROW, name: '持续放量' } },
      seed(P1, at(40), [{ body: [{ atom: '持续放量' }, '之后派发'] }]),
      seed(P2, at(35), [{ body: ['又是持续放量'] }]),
      seed(P3, at(30), [{ body: [{ exit: '派发' }, '不算'] }, { body: ['阶跃太短'] }]),
      seed(P4, at(25), [{ body: ['平台上放量'] }]),
    ])
  })
  test.afterAll(() => { stopBackend(backend); backend = null })

  test('一处引用两个特征同时在两组;自动匹配的处进组、行上写 auto;退出的不进组;没有引用的行按行成组;只有自动匹配的特征成组', async ({ page }, testInfo) => {
    await open(page)
    await expect.poll(() => groupsNow(page).then(g => Object.keys(g).length)).toBe(5)
    expect(await groupsNow(page)).toEqual({
      'feature:持续放量': ['feature', '2', [[P1, 'marked', false], [P2, 'auto_matched', true]]],
      'feature:派发': ['feature', '1', [[P1, 'auto_matched', true]]],
      [`${P3}/1`]: ['line', '1', [[P3, null, false]]],
      [`${P3}/2`]: ['line', '1', [[P3, null, false]]],
      'feature:放量': ['feature', '1', [[P4, 'auto_matched', true]]],
    })
    const head = group(page, 'feature:持续放量')
    await expect(head.getByTestId('feedback-group-kind')).toHaveText('feature')
    await expect(head.getByTestId('feedback-group-text')).toHaveText('持续放量')
    await expect(head.getByTestId('feedback-group-places')).toHaveText('places 2')
    await expect(rowIn(page, 'feature:持续放量', P2).getByTestId('feedback-row-auto')).toHaveText('auto')
    await expect(head.getByTestId('feedback-group-peek')).toHaveCount(1)                 // 特征组都有 places
    await expect(group(page, 'feature:放量').getByTestId('feedback-group-peek')).toHaveCount(1)  // 只靠自动匹配的也有
    await expect(group(page, 'feature:放量').getByTestId('feedback-group-to-text')).toBeEnabled()
    await shot(page, testInfo, 'feature-groups-sidebar.png')
  })

  test('只有自动匹配的特征点 all to text:只关自动匹配,组没了;特征页显示 auto_match: false,重开后组回来', async ({ page }) => {
    await open(page)
    const g = group(page, 'feature:放量')
    await g.getByTestId('feedback-group-to-text').click()
    const row = g.getByTestId('feedback-to-text-confirm')
    for (const [k, t] of [['group', 'group 0'], ['samples', 'samples 0'], ['other', 'other_patterns 0'], ['blind', 'blind_kept 0']]) {
      await expect(row.getByTestId(`feedback-to-text-${k}`)).toHaveText(t)
    }
    await expect(row.getByTestId('feedback-to-text-auto-match')).toHaveText('auto_match → false')
    const before = await stored()
    await row.getByTestId('feedback-to-text-confirm-btn').click()
    await saved(page)
    await expect(g).toHaveCount(0)
    await expect(rowIn(page, `${P4}/1`, P4)).toHaveCount(1)
    const after = await stored()
    expect(after.state.features.find((f: any) => f.id === VOL)).toMatchObject({ name: '放量', auto_match: false })
    const rec = (st: any, id: string) => st.charts.flatMap((c: any) => c.feedback ?? []).find((f: any) => f.id === id)
    for (const id of [P1, P2, P3, P4]) expect(rec(after.state, id)).toEqual(rec(before.state, id))   // 原话一个字不动
    await expect(page.getByTestId('notice-to-text-auto-match')).toHaveText('auto_match: false')
    await page.getByTestId('notice-to-text-ok').click()
    await page.getByTestId('annotation-tab-features').click()
    const off = page.locator('[data-testid="feature-放量"]').getByTestId('feature-auto-match')
    await expect(off).toHaveText('auto_match: false')
    await off.click()
    await saved(page)
    expect((await stored()).state.features.find((f: any) => f.id === VOL).auto_match).toBeUndefined()
    await page.getByTestId('annotation-tab-feedback').click()
    await expect(group(page, 'feature:放量')).toHaveCount(1)
    await expect(rowIn(page, 'feature:放量', P4)).toHaveAttribute('data-mention', 'auto_matched')
    expect((await stored()).state.features.find((f: any) => f.id === DIST).auto_match).toBeUndefined()
  })

  test('浏览器里按原子分组时记下的收起状态不读:页面不报错,各组从展开起', async ({ page }) => {
    const errors: string[] = []
    page.on('pageerror', e => errors.push(String(e)))
    await page.addInitScript((key) => {
      localStorage.setItem(key, JSON.stringify({
        features: { collapsed: false, items: {} },
        feedback: { collapsed: true, items: { W底: { 'atom:持续放量': true, 'f-e2e-93/1': true, 'f-e2e-93/2': false } } },
      }))
    }, ITEM_COLLAPSE_KEY)
    await open(page, { itemsCollapsed: true })
    await expect.poll(() => groupsNow(page).then(g => Object.keys(g).length)).toBe(5)
    const collapsed = await page.getByTestId('feedback-group').evaluateAll(els => els.map(e => e.getAttribute('data-collapsed')))
    expect(collapsed).toEqual(['false', 'false', 'false', 'false', 'false'])
    await expect(page.getByTestId('feedback-row')).toHaveCount(6)
    await expect(page.getByTestId('feedback-collapse-all')).toHaveText('collapse all')
    expect(errors).toEqual([])
  })
})
