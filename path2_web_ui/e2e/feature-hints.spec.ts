import { test, expect, type Locator, type Page, type TestInfo } from '@playwright/test'
import { copyFileSync, mkdirSync } from 'node:fs'
import { join } from 'node:path'
import { drawOnKline, routeTo, startBackend, stopBackend, type Backend } from './annotateHelpers'

/**
 * 提示列表并成一列特征,另起之前看得见已有的(`.scratch/feature-unification/spec.md` 第 7 节,D4～D6、D32;票 13)。
 * 临时后端加临时标注目录,一份手写的 mapping(W底 对到「平台」),股票 CRNC,在 annotate 下做;写只写在临时标注目录里。
 *
 * 预置(经后端保存接口写,和页面同一个校验):W底 的样本 S0 收着框 B(框「横盘」、属性「缩量」);W底 的两条反馈 F1
 * (亲手标「持续阴跌」)、F2(没标的「持续阴跌」,自动匹配);旗形 的三条反馈写了「稳定」「不稳定」「稳定了」(稳定
 * 原话里 3 处,W底 没用到);「回踩」谁都没用;W底 的正样本 S1、新形 的正样本 S2,原话都是「看图」。
 *
 * 覆盖(串行,后一条用前一条存下的):
 * 1. 给新画的框起名:候选按 W底 用到没有排,用到的里只在反馈原话里用到的「持续阴跌」排在有框、属性、mapping 的后面;
 *    敲「不稳定」输入框下面看得到「稳定」(contained)和它在框里、原话里各用了几处(截图 box-naming-seen.png);
 *    敲的字含着全部 6 个特征的名字时只列 5 条;
 *    敲「持续阴跌」看得到它在原话里用过 2 处(same_name),回车后框用的就是它,特征没有多一条。
 * 2. 写样本原话时(S1 的 note,打 `[`):一列特征,种类都是 feature,W底 用到的在前,用到的里只在反馈原话里用到的
 *    「持续阴跌」排在有框、属性、mapping 的后面(同起名);同档按框数、属性数加样本原话里的处数(上一条给新框起名
 *    「持续阴跌」后它有 1 个框)、最近用过;新形 什么都没用过(S2):全部特征按全局这些处数排。
 * 3. 敲「持续」挑「持续阴跌」:插进去的是主动引用;敲「不稳定」:列出「稳定」(contained)和 box×0 · attr×0 · words×3,
 *    它只是信息,移不到、Enter 不挑(截图 feature-hints-seen.png);选中「不稳定」这几个字(要标成特征时)工具行下面
 *    同样列出它、不盖住 to feature(截图 mark-seen.png);
 *    Enter 存:S1 存下的原话里是主动引用「持续阴跌」和普通的字「，不稳定」,特征没有多一条。
 *
 * 环境变量 PATH2_E2E_SHOTS 给了目录时,截图另复制一份到那里(给人过目)。
 */

const SYMBOL = 'CRNC'
const PATTERN = 'W底'
const FLAG = '旗形'
const FRESH = '新形'
const APP = 'new_step'
const BOXED = 'w-e2e-61', ATTR = 'w-e2e-62', DOWN = 'w-e2e-63', STABLE = 'w-e2e-64', MAPPED = 'w-e2e-65', IDLE = 'w-e2e-66'
const BOX = 'b-e2e-67'
const F1 = 'f-e2e-70', F2 = 'f-e2e-71', S0 = 's-e2e-75', S1 = 's-e2e-76', S2 = 's-e2e-77'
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
const hints = (page: Page) => smp(page).getByTestId('sample-hint')
/** 列表各条:[种类(看得见已有的写 same_name / contained), 字, 处数] */
const listed = (page: Page) => hints(page).evaluateAll(els => els.map(e =>
  [e.getAttribute('data-seen') || e.getAttribute('data-kind'), e.getAttribute('data-text'), Number(e.getAttribute('data-places'))]))
const texts = (page: Page) => hints(page).evaluateAll(els => els.map(e => e.getAttribute('data-text')))
/** 样本面板第 k 行原话现在的样子:字、主动引用 */
const lineState = (page: Page, k = 0) => page.evaluate((k) => {
  const ta = document.querySelectorAll<HTMLTextAreaElement>('[data-testid="sample-note"]')[k]
  const hl = document.querySelectorAll('[data-testid="sample-atoms"]')[k]
  return { text: ta.value, atoms: [...hl.querySelectorAll('[data-testid="sample-atom"]')].map(a => a.getAttribute('data-atom')) }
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
const recOf = (st: any, id: string) => st.charts.flatMap((c: any) => [...(c.feedback ?? []), ...c.samples]).find((x: any) => x.id === id)

async function saved(page: Page) {
  await expect.poll(() => page.evaluate(() => (window as any).__e2e.ann().flushed().then(() => true))).toBe(true)
  expect(await annOf(page, 'saveError')).toBeNull()
}

async function shot(page: Page, testInfo: TestInfo, el: Locator, name: string) {
  const path = testInfo.outputPath(name)
  await el.screenshot({ path, scale: 'device' })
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

/** 打开 CRNC(annotate),当前 pattern 是 pattern,图窗缩到最后 200 根。 */
async function open(page: Page, pattern = PATTERN) {
  await routeTo(page, backend!)
  await page.goto('about:blank')
  await page.goto(`/#symbol=${SYMBOL}&date=${dates[dates.length - 10]}`)
  await expect(page.locator(`.symbol-title-bar [data-symbol="${SYMBOL}"]`)).toBeVisible()
  await expect.poll(() => page.evaluate(() =>
    ((window as any).__e2e.chartMain().getOption()?.xAxis?.[0]?.data ?? []).length), { timeout: 120_000 }).toBeGreaterThan(100)
  await expect.poll(() => annOf(page, 'status')).toBe('ready')
  // 先在 W底 下等 mapping 读到(compare 点得了):排「用到没有」时 mapping 写了的「平台」也算用到
  if ((await annOf(page, 'currentPattern')) !== PATTERN) {
    await page.evaluate(p => (window as any).__e2e.ann().setCurrentPattern(p), PATTERN)
  }
  await expect(page.getByTestId('mode-compare')).toBeEnabled({ timeout: 60_000 })
  if (pattern !== PATTERN) await page.evaluate(p => (window as any).__e2e.ann().setCurrentPattern(p), pattern)
  await page.evaluate(() => {
    const main = (window as any).__e2e.chartMain()
    const n = main.getOption().xAxis[0].data.length
    main.dispatchAction({ type: 'dataZoom', start: ((n - 200) / n) * 100, end: 100 })
  })
}

async function selectSample(page: Page, id: string) {
  await page.evaluate(x => (window as any).__e2e.ann().selectSample(x), id)
  await page.getByTestId('annotation-tab-selection').click()
  await expect(smp(page)).toBeVisible()
}

/** 样本第 0 行末尾打 words(不存) */
async function typeAtEnd(page: Page, id: string, words: string) {
  await selectSample(page, id)
  const end = (await lineState(page)).text.length
  await select(page, end, end)
  await page.keyboard.type(words)
}

/** 丢掉样本面板里没存的改动(先收起提示) */
async function discard(page: Page) {
  await page.keyboard.press('Escape')
  await page.keyboard.press('Escape')
  await expect.poll(() => page.evaluate(() => (window as any).__e2e.sn().dirty)).toBe(false)
}

test.use({ viewport: { width: 2560, height: 1440 } })

test.describe('提示列表一列特征、看得见已有的(CRNC,annotate)', () => {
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
    const feature = (id: string, name: string) => ({ kind: 'feature', id, base: null, value: { id, name } })
    const feedback = (id: string, pattern: string, k: number, body: any[]) => ({ kind: 'feedback', id, base: null, value: {
      id, symbol: SYMBOL, pattern, app_id: APP, app_ver: 'v0', source: 'picked', start: at(k), end: at(k), target: 'point',
      reference: { node: 'step', spans: [[at(k), at(k)]] }, note: textOf(body), lines: [{ body }] } })
    const sample = (id: string, pattern: string, k: number, members: string[]) => ({ kind: 'sample', id, base: null, value: {
      id, symbol: SYMBOL, date: at(k), pattern, judgment: 'pos', members, note: '看图', lines: [{ body: ['看图'] }] } })
    await postOps(backend, [
      { kind: 'pattern', id: PATTERN, base: null, value: { name: PATTERN } },
      { kind: 'pattern', id: FLAG, base: null, value: { name: FLAG } },
      { kind: 'pattern', id: FRESH, base: null, value: { name: FRESH } },
      feature(BOXED, '横盘'), feature(ATTR, '缩量'), feature(DOWN, '持续阴跌'), feature(STABLE, '稳定'), feature(MAPPED, '平台'),
      feature(IDLE, '回踩'),
      { kind: 'box', id: BOX, base: null,
        value: { id: BOX, symbol: SYMBOL, feature: BOXED, start: at(40), end: at(38), attrs: { [ATTR]: true } } },
    ])
    await postOps(backend, [
      feedback(F1, PATTERN, 34, ['又', { atom: '持续阴跌' }]),
      feedback(F2, PATTERN, 33, ['还是持续阴跌']),
      feedback('f-e2e-72', FLAG, 32, ['稳定']),
      feedback('f-e2e-73', FLAG, 31, ['不稳定']),
      feedback('f-e2e-74', FLAG, 30, ['稳定了']),
      sample(S0, PATTERN, 29, [BOX]),
      sample(S1, PATTERN, 28, []),
      sample(S2, FRESH, 27, []),
    ])
  })
  test.afterAll(() => { stopBackend(backend); backend = null })

  test('给框起名:按 W底 用到没有排、只在反馈里用到的排在有框或属性的后面;敲的字含着、或就是已有特征的名字时看得到它', async ({ page }, testInfo) => {
    await open(page)
    const n = dates.length
    const box = await drawOnKline(page, n - 15, n - 12)
    const panel = page.getByTestId('box-panel')
    await expect(panel.getByTestId('feature-input')).toBeFocused()
    const suggestions = () => panel.getByTestId('feature-suggestions').locator('button').allTextContents()
    expect(await suggestions()).toEqual(['横盘', '缩量', '平台', '持续阴跌', '稳定', '回踩'])
    const seen = panel.getByTestId('feature-seen-row')
    await panel.getByTestId('feature-input').fill('不稳定')
    await expect(seen).toHaveCount(1)
    await expect(seen).toHaveAttribute('data-seen', 'contained')
    await expect(seen.getByTestId('feature-seen-pick')).toHaveText('稳定')
    await expect(seen.getByTestId('feature-seen-boxes')).toHaveText('box×0 · attr×0')
    await expect(seen.getByTestId('feature-seen-words')).toHaveText('words×3')
    await shot(page, testInfo, panel, 'box-naming-seen.png')
    await panel.getByTestId('feature-input').fill('横盘缩量平台持续阴跌稳定回踩')
    await expect(seen).toHaveCount(5)
    await panel.getByTestId('feature-input').fill('持续阴跌')
    await expect(seen).toHaveAttribute('data-seen', 'same_name')
    await expect(seen.getByTestId('feature-seen-words')).toHaveText('words×2')
    await panel.getByTestId('feature-input').press('Enter')
    await expect(panel.getByTestId('box-feature')).toHaveText('持续阴跌')
    await saved(page)
    const st = (await stored()).state
    expect(st.charts[0].boxes.find((b: any) => b.id === box).feature).toBe(DOWN)
    expect(st.features.map((f: any) => f.name).sort()).toEqual(['回踩', '平台', '持续阴跌', '横盘', '稳定', '缩量'].sort())
  })

  test('写样本原话时:一列特征,W底 用到的在前、只在反馈里用到的排后,同档按样本这边的处数与最近用过;什么都没用过的 pattern 按全局样本这边的处数排', async ({ page }) => {
    await open(page)
    await typeAtEnd(page, S1, '，[')
    await expect(smp(page).getByTestId('sample-hints')).toHaveAttribute('data-mode', 'trigger')
    expect(await hints(page).evaluateAll(els => els.map(e => e.getAttribute('data-kind')))).toEqual(Array(6).fill('feature'))
    expect(await texts(page)).toEqual(['横盘', '缩量', '平台', '持续阴跌', '稳定', '回踩'])
    await discard(page)
    await open(page, FRESH)
    await typeAtEnd(page, S2, '，[')
    expect(await texts(page)).toEqual(['持续阴跌', '横盘', '缩量', '稳定', '回踩', '平台'])
    await discard(page)
  })

  test('挑一个特征插进去的是主动引用;敲「不稳定」看得到「稳定」和它各用了几处,它只是信息;Enter 照常存,特征不多一条', async ({ page }, testInfo) => {
    await open(page)
    await typeAtEnd(page, S1, '，持续')
    expect(await listed(page)).toEqual([['feature', '持续阴跌', 2]])
    await page.keyboard.press('Enter')
    expect(await lineState(page)).toEqual({ text: '看图，持续阴跌', atoms: ['持续阴跌'] })
    await page.keyboard.type('，不稳定')
    expect(await listed(page)).toEqual([['contained', '稳定', 3]])
    const row = hints(page).first()
    await expect(row.getByTestId('sample-hint-boxes')).toHaveText('box×0 · attr×0')
    await expect(row.getByTestId('sample-hint-words')).toHaveText('words×3')
    await expect(row).toHaveAttribute('data-on', 'false')
    await shot(page, testInfo, smp(page), 'feature-hints-seen.png')
    // 选中「不稳定」这几个字(要标成特征时):工具行下面同样列出「稳定」,不盖住 to feature
    const text = (await lineState(page)).text
    await select(page, text.length - 3, text.length)
    await expect(hints(page)).toHaveCount(0)
    const markSeen = smp(page).getByTestId('sample-mark-seen-row')
    await expect(markSeen).toHaveCount(1)
    await expect(markSeen).toHaveAttribute('data-seen', 'contained')
    await expect(markSeen.getByTestId('sample-mark-seen-name')).toHaveText('稳定')
    await expect(markSeen.getByTestId('sample-mark-seen-words')).toHaveText('words×3')
    await expect(smp(page).getByTestId('sample-mark')).toBeEnabled()
    await shot(page, testInfo, smp(page), 'mark-seen.png')
    await select(page, text.length, text.length)
    await expect(markSeen).toHaveCount(0)
    await page.keyboard.press('Enter')
    await saved(page)
    await expect.poll(() => page.evaluate(() => (window as any).__e2e.sn().dirty)).toBe(false)
    const st = (await stored()).state
    expect(recOf(st, S1).lines).toEqual([{ body: ['看图，', { atom: '持续阴跌' }, '，不稳定'] }])
    expect(st.features.filter((f: any) => f.name === '持续阴跌').map((f: any) => f.id)).toEqual([DOWN])
    expect(st.features).toHaveLength(6)
  })
})
