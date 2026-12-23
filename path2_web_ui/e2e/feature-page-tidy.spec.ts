import { test, expect, type Page, type TestInfo } from '@playwright/test'
import { copyFileSync, mkdirSync } from 'node:fs'
import { join } from 'node:path'
import { routeTo, startBackend, stopBackend, type Backend } from './annotateHelpers'

/**
 * 特征页收拾(`.scratch/feature-unification/spec.md` 第 5、8 节,D2、D15、D17;票 11):删空着的特征、按用在哪分段。
 * 临时后端加临时标注目录,现成的 app new_step 加一份手写的 mapping(只写了「平台」),股票 CRNC,在 annotate 下做;
 * 写只写在临时标注目录里。
 *
 * 预置(经后端保存接口写,和页面同一个校验):横盘有框;缩量当过属性;派发有定义;持续阴跌在反馈 F1 里主动引用(盲看标记里
 * 没有);平台写进了 mapping;标错了什么都没有;一个正样本 S1(原话一行「回踩」)。
 *
 * 覆盖(串行,后一条用前一条存下的):
 * 1. 分段:box / attr ×2(横盘、缩量)、words ×3(派发、持续阴跌、平台)、empty ×1(标错了),空着的在最后
 *    (截图 features-segments.png)。
 * 2. 有框、当过属性、有定义、有主动引用、对到 node 的各一例:都没有 delete(各在 box / attr、words 段);空着的有、点得了。
 * 3. 空着的删:点 delete,存下的记录里没有它,特征页、提示里都没有它;页头撤销那一行 deleted feature 标错了(截图
 *    deleted-feature-notice.png);undo 后原样回来(同一编号、同一个值),还在 empty 段。
 * 4. 对持续阴跌 all to text 后它落进 empty 段、能删;删了再在 S1 里标同样的字并保存:建的是一条新特征(新编号),自动匹配
 *    开着(没标的同样的字画线);这时 deleted … undo 点不了(名字已被新的那条用了)。
 * 5. 顶上新建一个:填名字按 Enter 就建(只有名字),它那一块滚进来、光标落在定义那一格,写下离开就存(截图 features-new.png)。
 *
 * 环境变量 PATH2_E2E_SHOTS 给了目录时,截图另复制一份到那里(给人过目)。
 */

const SYMBOL = 'CRNC'
const PATTERN = 'W底'
const APP = 'new_step'
const BOXED = 'w-e2e-61', ATTR = 'w-e2e-62', DEFINED = 'w-e2e-63', MARKED = 'w-e2e-64', MAPPED = 'w-e2e-65', EMPTY = 'w-e2e-66'
const F1 = 'f-e2e-69', S1 = 's-e2e-70'
const DOWN = '持续阴跌'
const MAPPING = [
  `pattern: ${PATTERN}`,
  'reference: step',
  'features:',
  `  ${MAPPED}: plateau`,
  '',
].join('\n')

let backend: Backend | null = null
let dates: string[] = []

const textOf = (body: any[]) => body.map(e => (typeof e === 'string' ? e : e.atom ?? e.exit)).join('')
const annOf = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.ann()[key], k)
const smp = (page: Page) => page.getByTestId('sample-panel')
const featureBlock = (page: Page, name: string) => page.locator(`[data-testid="feature-${name}"]`)
const del = (page: Page, name: string) => featureBlock(page, name).getByTestId('feature-delete')
/** 样本面板第 k 行原话现在的样子:字、主动引用、画线的特征名(连同状态) */
const lineState = (page: Page, k = 0) => page.evaluate((k) => {
  const ta = document.querySelectorAll<HTMLTextAreaElement>('[data-testid="sample-note"]')[k]
  const hl = document.querySelectorAll('[data-testid="sample-atoms"]')[k]
  return { text: ta.value, atoms: [...hl.querySelectorAll('[data-testid="sample-atom"]')].map(a => a.getAttribute('data-atom')),
           feats: [...hl.querySelectorAll('[data-testid="sample-feature"]')].map(a => `${a.textContent}:${a.getAttribute('data-state')}`) }
}, k)
/** 把样本面板第 k 行的选区放到 [s, e) */
const select = (page: Page, s: number, e: number, k = 0) => page.evaluate(([s, e, k]) => {
  const ta = document.querySelectorAll<HTMLTextAreaElement>('[data-testid="sample-note"]')[k]
  ta.focus()
  ta.setSelectionRange(s, e)
  document.dispatchEvent(new Event('selectionchange'))
}, [s, e, k] as const)

async function stored(): Promise<any> {
  return (await (await fetch(`${backend!.base}/annotations`)).json())
}
const featureOf = (st: any, id: string) => st.features.find((f: any) => f.id === id)
const featureNamed = (st: any, name: string) => st.features.filter((f: any) => f.name === name)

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

async function postOps(b: Backend, ops: any[]) {
  const r = await fetch(`${b.base}/annotations/batch`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ ops }),
  })
  expect(r.status, await r.clone().text()).toBe(200)
}

/** 打开 CRNC(annotate),当前 pattern 是 W底,mapping 已读到。 */
async function open(page: Page) {
  await routeTo(page, backend!)
  await page.goto('about:blank')
  await page.goto(`/#symbol=${SYMBOL}&date=${dates[dates.length - 60]}`)
  await expect(page.locator(`.symbol-title-bar [data-symbol="${SYMBOL}"]`)).toBeVisible()
  await expect.poll(() => annOf(page, 'status')).toBe('ready')
  if ((await annOf(page, 'currentPattern')) !== PATTERN) {
    await page.evaluate(p => (window as any).__e2e.ann().setCurrentPattern(p), PATTERN)
  }
}

async function featuresTab(page: Page) {
  await page.getByTestId('annotation-tab-features').click()
  await expect(page.getByTestId('features-panel')).toBeVisible()
  await expect(page.getByTestId('features-segment').first()).toBeVisible()
}

async function selectSample(page: Page, id: string) {
  await page.evaluate(x => (window as any).__e2e.ann().selectSample(x), id)
  await page.getByTestId('annotation-tab-selection').click()
  await expect(smp(page)).toBeVisible()
}

/** 样本 S1 末尾另起一行,打 words(不存);返回新行是第几行 */
async function typeNewLine(page: Page, words: string) {
  await selectSample(page, S1)
  const n = (await page.locator('[data-testid="sample-note"]').count())
  const end = (await lineState(page, n - 1)).text.length
  await select(page, end, end, n - 1)
  await page.keyboard.press('Shift+Enter')
  await page.keyboard.type(words)
  return n
}

/** 丢掉样本面板里没存的改动(先收起提示) */
async function discard(page: Page) {
  await page.keyboard.press('Escape')
  await page.keyboard.press('Escape')
  await expect.poll(() => page.evaluate(() => (window as any).__e2e.sn().dirty)).toBe(false)
}

test.use({ viewport: { width: 2560, height: 1440 } })

test.describe('特征页收拾(CRNC,annotate)', () => {
  test.describe.configure({ mode: 'serial' })
  test.setTimeout(300_000)

  test.beforeAll(async ({ browser }) => {
    test.setTimeout(600_000)
    backend = await startBackend(undefined, { [APP]: MAPPING })
    const page = await browser.newPage({ viewport: { width: 2560, height: 1440 } })
    await routeTo(page, backend)
    await page.goto(`/#symbol=${SYMBOL}&date=2025-01-02`)
    await expect.poll(() => page.evaluate(() =>
      ((window as any).__e2e.chartMain().getOption()?.xAxis?.[0]?.data ?? []).length), { timeout: 120_000 }).toBeGreaterThan(100)
    dates = await page.evaluate(() => (window as any).__e2e.chartMain().getOption().xAxis[0].data as string[])
    await page.close()
    const at = (k: number) => dates[dates.length - k]
    const feature = (id: string, name: string, extra: Record<string, unknown> = {}) =>
      ({ kind: 'feature', id, base: null, value: { id, name, ...extra } })
    await postOps(backend, [
      { kind: 'pattern', id: PATTERN, base: null, value: { name: PATTERN } },
      feature(BOXED, '横盘'), feature(ATTR, '缩量'), feature(DEFINED, '派发', { definition: '机构在高位卖出离场' }),
      feature(MARKED, DOWN), feature(MAPPED, '平台'), feature(EMPTY, '标错了'),
      { kind: 'box', id: 'b-e2e-67', base: null, value: { id: 'b-e2e-67', symbol: SYMBOL, feature: BOXED, start: at(40), end: at(38) } },
      { kind: 'box', id: 'b-e2e-68', base: null,
        value: { id: 'b-e2e-68', symbol: SYMBOL, feature: null, start: at(36), end: at(34), attrs: { [ATTR]: true } } },
    ])
    const lines = [{ body: ['又', { atom: DOWN }] }]
    await postOps(backend, [
      { kind: 'feedback', id: F1, base: null, value: {
        id: F1, symbol: SYMBOL, pattern: PATTERN, app_id: APP, app_ver: 'v0', source: 'picked', start: at(30), end: at(30),
        target: 'point', reference: { node: 'step', spans: [[at(30), at(30)]] }, note: textOf(lines[0].body), lines } },
      { kind: 'sample', id: S1, base: null, value: { id: S1, symbol: SYMBOL, date: at(20), pattern: PATTERN, judgment: 'pos',
        members: [], note: '回踩', lines: [{ body: ['回踩'] }] } },
    ])
  })
  test.afterAll(() => { stopBackend(backend); backend = null })

  test('分段:box / attr、words、empty,空着的在最后', async ({ page }, testInfo) => {
    await open(page)
    await featuresTab(page)
    await expect(page.getByTestId('features-segment')).toHaveText(['box / attr×2', 'words×3', 'empty×1'])
    const order = await page.locator('[data-segment]').evaluateAll(xs => xs.map(x =>
      `${x.getAttribute('data-segment')}:${x.getAttribute('data-testid')!.slice('feature-'.length)}`))
    expect(order).toEqual(['box_attr:横盘', 'box_attr:缩量', 'words:派发', `words:${DOWN}`, 'words:平台', 'empty:标错了'])
    await shot(page, testInfo, 'features-panel', 'features-segments.png')
  })

  test('有框、当过属性、有定义、有主动引用、对到 node 的:都删不了(没有 delete);空着的点得了', async ({ page }) => {
    await open(page)
    await featuresTab(page)
    for (const name of ['横盘', '缩量', '派发', DOWN, '平台']) {
      await expect(featureBlock(page, name), name).toBeVisible()
      await expect(del(page, name), name).toHaveCount(0)
    }
    await expect(del(page, '标错了')).toBeEnabled()
    await expect(del(page, '标错了')).toHaveAttribute('title', /^delete: remove this 特征 \(nothing uses it\)/)
  })

  test('空着的删掉:存下的、特征页、提示里都没有它;undo 原样回来', async ({ page }, testInfo) => {
    const before = featureOf((await stored()).state, EMPTY)
    await open(page)
    // 删之前,敲「标错」时提示里有它
    await typeNewLine(page, '标错')
    const hint = smp(page).locator('[data-testid="sample-hint"][data-kind="feature"][data-text="标错了"]')
    await expect(hint).toHaveCount(1)
    await discard(page)
    await featuresTab(page)
    await del(page, '标错了').click()
    await saved(page)
    expect(featureOf((await stored()).state, EMPTY)).toBeUndefined()
    await expect(featureBlock(page, '标错了')).toHaveCount(0)
    await expect(page.locator('[data-testid="features-segment"][data-key="empty"]')).toHaveCount(0)
    const notice = page.getByTestId('notice-undo')
    await expect(notice).toHaveAttribute('data-kind', 'feature')
    await expect(notice).toContainText('deleted')
    await expect(notice.locator('.biz')).toHaveText('标错了')
    await shot(page, testInfo, 'notice-undo', 'deleted-feature-notice.png')
    const k = await typeNewLine(page, '标错')
    await expect.poll(async () => (await lineState(page, k)).text).toBe('标错')
    await page.evaluate(() => new Promise(r => requestAnimationFrame(() => r(null))))
    await expect(hint).toHaveCount(0)
    await discard(page)
    await page.getByTestId('notice-undo-btn').click()
    await saved(page)
    expect(featureOf((await stored()).state, EMPTY)).toEqual(before)
    await featuresTab(page)
    await expect(featureBlock(page, '标错了')).toHaveAttribute('data-segment', 'empty')
  })

  test('all to text 之后删掉,再标同样的字并保存:建的是新特征,自动匹配开着;deleted … undo 点不了', async ({ page }) => {
    await open(page)
    await page.getByTestId('annotation-tab-feedback').click()
    const g = page.locator(`[data-testid="feedback-group"][data-key="feature:${DOWN}"]`)
    await g.getByTestId('feedback-group-to-text').click()
    await g.getByTestId('feedback-to-text-confirm-btn').click()
    await saved(page)
    expect(featureOf((await stored()).state, MARKED)).toEqual({ id: MARKED, name: DOWN, auto_match: false })
    await featuresTab(page)
    await expect(featureBlock(page, DOWN)).toHaveAttribute('data-segment', 'empty')
    await expect(del(page, DOWN)).toBeEnabled()
    await del(page, DOWN).click()
    await saved(page)
    expect(featureOf((await stored()).state, MARKED)).toBeUndefined()
    await expect(page.getByTestId('notice-to-text')).toHaveCount(0)                  // 和 all to text 共用同一份「最近一次」
    await expect(page.getByTestId('notice-undo').locator('.biz')).toHaveText(DOWN)
    // 在 S1 里亲手标同样的字并保存
    const k = await typeNewLine(page, `又${DOWN}`)
    await select(page, 1, 1 + DOWN.length, k)
    await smp(page).getByTestId('sample-mark').click()
    await expect.poll(async () => (await lineState(page, k)).atoms).toEqual([DOWN])
    // F1 那一行(all to text 后是普通的字「又持续阴跌」)会作为整行出现在提示里:先收起提示,Enter 才是存
    if (await smp(page).getByTestId('sample-hint').count()) await page.keyboard.press('Escape')
    await expect(smp(page).getByTestId('sample-hint')).toHaveCount(0)
    await page.keyboard.press('Enter')
    await saved(page)
    const now = featureNamed((await stored()).state, DOWN)
    expect(now).toHaveLength(1)
    expect(now[0].id).not.toBe(MARKED)
    expect(Object.keys(now[0])).toEqual(['id', 'name'])                              // 自动匹配开着(不带 auto_match)
    // 没标的同样的字画线(自动匹配)
    const k2 = await typeNewLine(page, `再${DOWN}`)
    await expect.poll(async () => (await lineState(page, k2)).feats).toEqual([`${DOWN}:auto_matched`])
    await discard(page)
    const undo = page.getByTestId('notice-undo-btn')
    await expect(undo).toBeDisabled()
    await expect(undo).toHaveAttribute('title', /^undo: off — another 特征 now has this name/)
  })

  test('顶上新建:填名字按 Enter 就建,那一块滚进来、光标在定义那一格,写下就存', async ({ page }, testInfo) => {
    await open(page)
    await page.getByTestId('annotation-tab-features').click()
    await page.getByTestId('feature-new-name').fill('高点出货')
    await shot(page, testInfo, 'features-panel', 'features-new.png')
    await page.getByTestId('feature-new-name').press('Enter')
    await saved(page)
    const made = featureNamed((await stored()).state, '高点出货')
    expect(made.map((f: any) => Object.keys(f))).toEqual([['id', 'name']])
    const def = featureBlock(page, '高点出货').getByTestId('definition-input')
    await expect(def).toBeFocused()
    await expect(def).toBeInViewport()
    await page.keyboard.type('冲高之后放量下跌')
    await def.blur()
    await saved(page)
    expect(featureNamed((await stored()).state, '高点出货')[0]).toMatchObject({ id: made[0].id, definition: '冲高之后放量下跌' })
    await expect(featureBlock(page, '高点出货')).toHaveAttribute('data-segment', 'words')
  })
})
