import { test, expect, type Locator, type Page, type TestInfo } from '@playwright/test'
import { copyFileSync, mkdirSync } from 'node:fs'
import { join } from 'node:path'
import { routeTo, startBackend, stopBackend, type Backend } from './annotateHelpers'

/**
 * 原话里的引用用定义面板看、写、改定义(规格 `.scratch/def-nearby-gray-disabled/spec.md` 第三节,D9～D13)。临时后端加临时
 * 标注目录,现成的 app new_step 加一份手写的 mapping(同 e2e/definition-panel.spec.ts),股票 CRNC:compare 里对一个买点日
 * 打开作答面板写反馈;annotate 下给一个预置的正样本写原话;pattern 页写 pattern 定义。写下的定义一律到后端核对(读
 * GET /annotations),不只看页面。
 *
 * 预置(经后端保存接口写,和页面同一个校验):「派发」(定义多行、长过面板)、「缩量横盘」(没定义)、「放量」(没定义);
 * pattern W底(没定义);CRNC 上 W底 的一条正样本,原话「看图」。
 *
 * 覆盖(都是票面验收项;存反馈的两条放在最后,前面各条在同一个买点日上开的都是新的一条):
 * 1. 反馈里新标「缩量横走」,点 `def`,面板里一格可写(截图 panel-writable.png);写两行(格里 Enter 是换行,不存反馈),
 *    点回原话:后端已有这个特征、定义就是那两行,反馈没存。取消反馈:特征和定义都在,features 页在 words 段,「[」挑得到;
 * 2. 新标一个说法、点开 `def` 不写、取消反馈:后端特征清单一字不差;
 * 3. 光标没挨着引用、面板没开:`def` 点不了,悬停写原因。自动匹配上的「派发」(已有长定义):只读显示全文、滚得到最后
 *    一行、带 ✎、没有可写的格(截图 panel-readonly.png);光标挪到「缩量横盘」旁:面板换成它,一格可写,写了、离开那一格
 *    后它有了定义;拖开面板后在原话里打字:字进了原话,面板没动、没关;点 ✎(截图 panel-edit.png)加一条、离开那一格;
 *    再点 ✎ 改一下按 Esc:定义一字不差,作答面板还开着;取消反馈:两处改动都还在。亲手标的「派发」同样只读带 ✎;
 * 4. D13:新标的字和已有特征「放量」同名:面板显示的就是它,写下的定义落在它上面,没有多建;
 * 5. 样本原话、pattern 定义的编辑器里同样有 `def`:新标的说法写下定义就建出特征;格里 Enter、Esc 不存、不丢那边的草稿;
 * 6. 不写定义照常保存(另一个买点日):补建的特征只有名字;
 * 7. 重做 1 并保存反馈:这个名字的特征仍只有一条(没有因为补建多出一条同名的)。
 *
 * 环境变量 PATH2_E2E_SHOTS 给了目录时,截图另复制一份到那里(给人过目、做证据)。
 */

const SYMBOL = 'CRNC'
const PATTERN = 'W底'
const APP = 'new_step'
const LONG = 'w-e2e-81', NODEF = 'w-e2e-83', VOL = 'w-e2e-84'
const SAMPLE = 's-e2e-85'
const LONG_DEF = ['机构在高位卖出离场', '都要有：', ...Array.from({ length: 24 }, (_, k) => `${k + 1}. 第 ${k + 1} 条：高位放量滞涨`),
                  '最后一行'].join('\n')
const MAPPING = [`pattern: ${PATTERN}`, 'reference: step', 'features:', `  ${NODEF}: step`, 'notes:', '  step: 阶跃', ''].join('\n')

interface Plan { dates: string[]; days: number[] }
let backend: Backend | null = null
let plan: Plan

const view = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.view[key], k)
const annOf = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.ann()[key], k)
const fbOf = (page: Page, k: string) => page.evaluate(key => JSON.parse(JSON.stringify((window as any).__e2e.fb()[key] ?? null)), k)
const panel = (page: Page) => page.getByTestId('feedback-panel')
const note = (page: Page, tid = 'feedback') => page.getByTestId(`${tid}-note`).first()
const defBtn = (page: Page, tid = 'feedback') => page.getByTestId(`${tid}-def-btn`)
const mdef = (page: Page, tid = 'feedback') => page.getByTestId(`${tid}-mention-def`)
const input = (page: Page, tid = 'feedback') => mdef(page, tid).getByTestId(`${tid}-mention-def-input`)
const rectOf = (loc: Locator) => loc.evaluate(e => {
  const r = e.getBoundingClientRect()
  return { left: r.left, right: r.right, top: r.top, bottom: r.bottom }
})

/** 后端眼下存着的状态(全部批次重放出来的) */
async function stored(): Promise<any> {
  return (await (await fetch(`${backend!.base}/annotations`)).json()).state
}
const featuresNamed = async (name: string) => (await stored()).features.filter((f: any) => f.name === name)
const feedbackOn = async (symbol: string) => (await stored()).charts.find((c: any) => c.symbol === symbol)?.feedback ?? []

/** 第 0 行原话里光标(或选区)放到 [s, e) */
const select = (page: Page, tid: string, s: number, e = s) => page.evaluate(([tid, s, e]) => {
  const ta = document.querySelectorAll<HTMLTextAreaElement>(`[data-testid="${tid}-note"]`)[0]
  ta.focus()
  ta.setSelectionRange(s as number, e as number)
  document.dispatchEvent(new Event('selectionchange'))
}, [tid, s, e] as const)
/** 把第 0 行原话里 [s, e) 的字标成特征 */
async function mark(page: Page, tid: string, s: number, e: number) {
  await select(page, tid, s, e)
  await page.getByTestId(`${tid}-mark`).click()
}

async function waitChart(page: Page) {
  await expect(page.locator(`.symbol-title-bar [data-symbol="${SYMBOL}"]`)).toBeVisible()
  await expect.poll(() => page.evaluate(() =>
    ((window as any).__e2e.chartMain().getOption()?.xAxis?.[0]?.data ?? []).length), { timeout: 120_000 }).toBeGreaterThan(100)
  await expect.poll(() => annOf(page, 'status')).toBe('ready')
}

/** 当前 pattern 是 W底、在 compare 里、这只股票的 app 跑完了。 */
async function readyCompare(page: Page) {
  await waitChart(page)
  if ((await annOf(page, 'currentPattern')) !== PATTERN) {
    await page.evaluate(p => (window as any).__e2e.ann().setCurrentPattern(p), PATTERN)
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

/** 打开 CRNC 的 compare,对第 k 个买点日打开作答面板,光标放进第 0 行原话。 */
async function openPanel(page: Page, k = 0) {
  await routeTo(page, backend!)
  await page.goto('about:blank')
  await page.goto(`/#symbol=${SYMBOL}&date=${plan.dates[plan.days[k]]}`)
  await readyCompare(page)
  await page.evaluate(d => {
    const v = (window as any).__e2e.view
    const fam = (window as any).__e2e.chartSub().getOption().series.find((s: any) => s.name === 'bracket-lines')
      ?.data.find((x: any) => (x.buy_days ?? []).includes(d))
    v.clickBuyDay(`hits@${fam.family_start}`, d)
  }, plan.days[k])
  await page.keyboard.press('Enter')
  await expect(panel(page)).toBeVisible()
  await note(page).click()
}
/** 取消这条反馈:焦点放回原话,Esc 逐层退(提示列表、def 打开的面板),直到作答面板关掉 */
async function cancelFeedback(page: Page) {
  await note(page).click()
  for (let k = 0; k < 4 && await panel(page).count(); k++) await page.keyboard.press('Escape')
  await expect(panel(page)).toHaveCount(0)
}

async function shot(page: Page, testInfo: TestInfo, name: string, element: Locator) {
  const path = testInfo.outputPath(name)
  await element.screenshot({ path, scale: 'device' })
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

test.use({ viewport: { width: 2560, height: 1440 }, launchOptions: { ignoreDefaultArgs: ['--hide-scrollbars'] } })

test.describe('原话里的引用:在定义面板里看、写、改定义(new_step + 手写 mapping,CRNC)', () => {
  test.describe.configure({ mode: 'serial' })
  test.setTimeout(300_000)
  test.beforeAll(async ({ browser }) => {
    test.setTimeout(300_000)
    backend = await startBackend(undefined, { [APP]: MAPPING })
    const feature = (id: string, name: string, definition?: string) =>
      ({ kind: 'feature', id, base: null, value: { id, name, ...(definition ? { definition } : {}) } })
    await postOps(backend, [
      { kind: 'pattern', id: PATTERN, base: null, value: { name: PATTERN } },
      feature(LONG, '派发', LONG_DEF), feature(NODEF, '缩量横盘'), feature(VOL, '放量'),
    ])
    const page = await browser.newPage({ viewport: { width: 2560, height: 1440 } })
    await routeTo(page, backend)
    await page.goto(`/#symbol=${SYMBOL}&date=2025-01-02`)
    await readyCompare(page)
    const got = await page.evaluate(() => {
      const e2e = (window as any).__e2e
      const days = (e2e.chartSub().getOption().series.find((s: any) => s.name === 'bracket-lines')?.data ?? [])
        .flatMap((d: any) => d.buy_days ?? []) as number[]
      return { days: [...new Set(days)].sort((a, b) => a - b), dates: e2e.chartMain().getOption().xAxis[0].data as string[] }
    })
    await page.close()
    expect(got.days.length, `${SYMBOL} 上 ${APP} 至少要有 2 个买点日`).toBeGreaterThanOrEqual(2)
    plan = got
    await postOps(backend, [{ kind: 'sample', id: SAMPLE, base: null, value: {
      id: SAMPLE, symbol: SYMBOL, date: got.dates[got.dates.length - 20], pattern: PATTERN, judgment: 'pos', members: [],
      note: '看图', lines: [{ body: ['看图'] }] } }])
  })
  test.afterAll(() => stopBackend(backend))

  test('1. 新标的说法写下定义就建出特征,反馈没存;取消反馈后特征与定义都在(words 段、[ 挑得到)', async ({ page }, testInfo) => {
    await openPanel(page)
    await page.keyboard.type('又是缩量横走')
    await mark(page, 'feedback', 2, 6)
    await expect(panel(page).getByTestId('feedback-atom')).toHaveAttribute('data-atom', '缩量横走')
    await select(page, 'feedback', 6)
    await defBtn(page).click()
    await expect(mdef(page)).toHaveAttribute('data-feature', '缩量横走')
    await expect(mdef(page)).toHaveAttribute('data-writable', 'true')
    await expect(input(page)).toHaveValue('')
    await expect(note(page)).toBeFocused()                                   // 点 def 不抢焦点
    await shot(page, testInfo, 'panel-writable.png', mdef(page))
    await input(page).click()
    await page.keyboard.type('横着走的几天')
    await page.keyboard.press('Enter')                                       // 格里 Enter 换行,不存反馈
    await page.keyboard.type('量比前一段小')
    await expect(panel(page)).toBeVisible()
    await note(page).click()
    await expect.poll(async () => (await featuresNamed('缩量横走')).map((f: any) => f.definition))
      .toEqual(['横着走的几天\n量比前一段小'])
    expect(await feedbackOn(SYMBOL)).toEqual([])                             // 反馈还没存
    await expect(mdef(page)).toHaveAttribute('data-defined', 'true')        // 面板换成只读、带 ✎
    await expect(mdef(page).getByTestId('feedback-mention-def-edit')).toBeVisible()
    await cancelFeedback(page)
    expect((await featuresNamed('缩量横走')).map((f: any) => f.definition)).toEqual(['横着走的几天\n量比前一段小'])
    expect(await feedbackOn(SYMBOL)).toEqual([])
    // features 页:在 words 段
    await page.getByTestId('annotation-tab-features').click()
    await expect(page.locator('[data-testid="feature-缩量横走"]')).toHaveAttribute('data-segment', 'words')
    // 打 [ 挑得到
    await openPanel(page)
    await page.keyboard.type('[')
    await expect(panel(page).getByTestId('feedback-hints')).toHaveAttribute('data-mode', 'trigger')
    expect(await panel(page).getByTestId('feedback-hint').evaluateAll(els => els.map(e => e.getAttribute('data-text'))))
      .toContain('缩量横走')
    await cancelFeedback(page)
  })

  test('2. 新标、点开 def 不写、取消:特征清单一字不差;正写着定义时点 cancel,这次写的也不要', async ({ page }) => {
    const before = JSON.stringify((await stored()).features)
    await openPanel(page)
    await page.keyboard.type('试标一下')
    await mark(page, 'feedback', 0, 2)
    await select(page, 'feedback', 2)
    await defBtn(page).click()
    await expect(input(page)).toHaveValue('')
    await input(page).click()
    await note(page).click()
    await cancelFeedback(page)
    expect(JSON.stringify((await stored()).features)).toBe(before)
    await openPanel(page)
    await page.keyboard.type('试标一下')
    await mark(page, 'feedback', 0, 2)
    await select(page, 'feedback', 2)
    await defBtn(page).click()
    await input(page).click()
    await page.keyboard.type('写到一半的定义')
    await panel(page).getByTestId('feedback-cancel').click()
    await expect(panel(page)).toHaveCount(0)
    await page.waitForTimeout(300)
    expect(JSON.stringify((await stored()).features)).toBe(before)
  })

  test('3. 只读带 ✎、滚到最后一行;换到别处引用;写没定义的;拖开后打字;✎ 加一条;Esc 放弃;取消反馈后改动都在', async ({ page }, testInfo) => {
    await openPanel(page)
    await page.keyboard.type('派发，之后缩量横盘')
    // 光标没挨着引用、面板没开:点不了,悬停写原因
    await select(page, 'feedback', 3)
    await expect(defBtn(page)).toBeDisabled()
    await expect(defBtn(page)).toHaveAttribute('title', /def: with the cursor next to a 引用/)
    // 自动匹配上的「派发」:只读、全文、带 ✎、没有可写的格
    await select(page, 'feedback', 1)
    await defBtn(page).click()
    await expect(mdef(page)).toHaveAttribute('data-feature', '派发')
    await expect(mdef(page).getByTestId('feedback-mention-def-input')).toHaveCount(0)
    await expect(mdef(page).getByTestId('feedback-mention-def-edit')).toBeVisible()
    expect(await mdef(page).getByTestId('feedback-mention-def-text').evaluate(e => e.textContent)).toBe(LONG_DEF)
    const body = mdef(page).getByTestId('feedback-mention-def-body')
    const bb = (await body.boundingBox())!
    await page.mouse.move(bb.x + bb.width / 2, bb.y + bb.height / 2)
    await page.mouse.wheel(0, 4000)
    await expect.poll(() => body.evaluate(e => Math.ceil(e.scrollTop + e.clientHeight) >= e.scrollHeight)).toBe(true)
    expect(await body.evaluate((e) => {
      const t = e.querySelector('[data-testid="feedback-mention-def-text"]')!
      const node = [...t.childNodes].reverse().find(n => n.nodeType === Node.TEXT_NODE && n.textContent!.includes('最后一行'))!
      const range = document.createRange()
      range.setStart(node, node.textContent!.lastIndexOf('最后一行'))
      range.setEnd(node, node.textContent!.length)
      const r = range.getBoundingClientRect(), b = e.getBoundingClientRect()
      return r.top >= b.top - 0.5 && r.bottom <= b.bottom + 0.5
    })).toBe(true)
    await expect(note(page)).toBeFocused()
    await shot(page, testInfo, 'panel-readonly.png', mdef(page))
    // 光标挪到「缩量横盘」旁:面板换成它,一格可写;写了、离开那一格,它有了定义
    await select(page, 'feedback', 6)
    await expect(mdef(page)).toHaveAttribute('data-feature', '缩量横盘')
    await input(page).click()
    await page.keyboard.type('跌完横着走')
    await note(page).click()
    await expect.poll(async () => (await featuresNamed('缩量横盘')).map((f: any) => [f.id, f.definition]))
      .toEqual([[NODEF, '跌完横着走']])
    // 回到「派发」;按住页头拖开,再在原话里打字:字进了原话,面板没动、没关
    await select(page, 'feedback', 1)
    await expect(mdef(page)).toHaveAttribute('data-feature', '派发')
    const hdr = (await mdef(page).getByTestId('feedback-mention-def-drag').boundingBox())!
    await page.mouse.move(hdr.x + 20, hdr.y + hdr.height / 2)
    await page.mouse.down()
    await page.mouse.move(hdr.x + 220, hdr.y + 300, { steps: 8 })
    await page.mouse.up()
    await expect(mdef(page)).toHaveAttribute('data-dragged', 'true')
    const at = await rectOf(mdef(page))
    await select(page, 'feedback', 3)
    await page.keyboard.type('再说')
    expect(await note(page).inputValue()).toBe('派发，再说之后缩量横盘')
    await expect(mdef(page)).toHaveAttribute('data-feature', '派发')
    expect(await rectOf(mdef(page))).toEqual(at)
    // 点 ✎:带着原来的定义的一格;在末尾加一条,离开那一格
    await mdef(page).getByTestId('feedback-mention-def-edit').click()
    await expect(input(page)).toBeFocused()
    await expect(input(page)).toHaveValue(LONG_DEF)
    await shot(page, testInfo, 'panel-edit.png', mdef(page))
    await page.keyboard.press('Control+End')
    await page.keyboard.press('Enter')
    await page.keyboard.type('25. 新加一条')
    await select(page, 'feedback', 3)
    const added = `${LONG_DEF}\n25. 新加一条`
    await expect.poll(async () => (await featuresNamed('派发')).map((f: any) => f.definition)).toEqual([added])
    // 再点 ✎ 改一下按 Esc:一字不差,作答面板还开着
    await mdef(page).getByTestId('feedback-mention-def-edit').click()
    await page.keyboard.type('乱写')
    await page.keyboard.press('Escape')
    await expect(input(page)).toHaveCount(0)
    await expect(panel(page)).toBeVisible()
    await expect(mdef(page)).toBeVisible()
    expect(await mdef(page).getByTestId('feedback-mention-def-text').evaluate(e => e.textContent)).toBe(added)
    expect((await featuresNamed('派发')).map((f: any) => f.definition)).toEqual([added])
    // 取消反馈:两处改动都还在
    await cancelFeedback(page)
    expect((await featuresNamed('派发')).map((f: any) => f.definition)).toEqual([added])
    expect((await featuresNamed('缩量横盘')).map((f: any) => f.definition)).toEqual(['跌完横着走'])
    expect(await feedbackOn(SYMBOL)).toEqual([])
    // 亲手标的「派发」同样只读带 ✎
    await openPanel(page)
    await page.keyboard.type('派发')
    await mark(page, 'feedback', 0, 2)
    await select(page, 'feedback', 2)
    await defBtn(page).click()
    await expect(mdef(page)).toHaveAttribute('data-feature', '派发')
    await expect(mdef(page).getByTestId('feedback-mention-def-edit')).toBeVisible()
    await expect(mdef(page).getByTestId('feedback-mention-def-input')).toHaveCount(0)
    await cancelFeedback(page)
  })

  test('4. D13:新标的字和已有特征同名,面板就是它,写下的定义落在它上面,没有多建', async ({ page }) => {
    await openPanel(page)
    await page.keyboard.type('又放量')
    await mark(page, 'feedback', 1, 3)
    await select(page, 'feedback', 3)
    await defBtn(page).click()
    await expect(mdef(page)).toHaveAttribute('data-feature', '放量')
    await input(page).click()
    await page.keyboard.type('量比放大')
    await note(page).click()
    await expect.poll(async () => (await featuresNamed('放量')).map((f: any) => [f.id, f.definition]))
      .toEqual([[VOL, '量比放大']])
    await cancelFeedback(page)
  })

  test('5a. 样本原话里同样有 def:新标的说法写下定义就建出特征;格里 Enter、Esc 不存、不丢样本的草稿', async ({ page }) => {
    await routeTo(page, backend!)
    await page.goto('about:blank')
    await page.goto(`/#symbol=${SYMBOL}&date=${plan.dates[plan.dates.length - 10]}`)
    await waitChart(page)
    await page.evaluate(x => (window as any).__e2e.ann().selectSample(x), SAMPLE)
    await page.getByTestId('annotation-tab-selection').click()
    const smp = page.getByTestId('sample-panel')
    await expect(smp).toBeVisible()
    await note(page, 'sample').click()
    await page.keyboard.press('End')
    await page.keyboard.type('，样本新说法')
    await mark(page, 'sample', 3, 8)
    await select(page, 'sample', 8)
    await defBtn(page, 'sample').click()
    await expect(mdef(page, 'sample')).toHaveAttribute('data-feature', '样本新说法')
    await input(page, 'sample').click()
    await page.keyboard.type('先写一句')
    await page.keyboard.press('Escape')                                     // 格里 Esc:放弃这次改动,样本的草稿还在
    await expect(input(page, 'sample')).toHaveValue('')
    await expect(smp.getByTestId('sample-note-unsaved')).toBeVisible()
    await input(page, 'sample').click()
    await page.keyboard.type('第一行')
    await page.keyboard.press('Enter')                                      // 格里 Enter:换行,不存样本
    await page.keyboard.type('第二行')
    await expect(smp.getByTestId('sample-note-unsaved')).toBeVisible()
    await note(page, 'sample').click()
    await expect.poll(async () => (await featuresNamed('样本新说法')).map((f: any) => f.definition)).toEqual(['第一行\n第二行'])
    await expect(smp.getByTestId('sample-note-unsaved')).toBeVisible()
    const s = (await stored()).charts.find((c: any) => c.symbol === SYMBOL).samples.find((x: any) => x.id === SAMPLE)
    expect(s.note).toBe('看图')                                              // 样本没存
    expect(await note(page, 'sample').inputValue()).toBe('看图，样本新说法')
  })

  test('5b. pattern 定义里同样有 def:新标的说法写下定义就建出特征;格里 Enter、Esc 不存、不丢定义的草稿', async ({ page }) => {
    await routeTo(page, backend!)
    await page.goto('about:blank')
    await page.goto(`/#symbol=${SYMBOL}&date=2025-06-02`)
    await expect(page.locator(`.symbol-title-bar [data-symbol="${SYMBOL}"]`)).toBeVisible()
    await expect.poll(() => annOf(page, 'status')).toBe('ready')
    await page.evaluate(p => (window as any).__e2e.ann().setCurrentPattern(p), PATTERN)
    await page.getByTestId('annotation-tab-pattern').click()
    await expect(page.getByTestId('pattern-definition')).toBeVisible()
    await note(page, 'pattern-definition').click()
    await page.keyboard.type('要有定义新说法')
    await mark(page, 'pattern-definition', 2, 7)
    await select(page, 'pattern-definition', 7)
    await defBtn(page, 'pattern-definition').click()
    await expect(mdef(page, 'pattern-definition')).toHaveAttribute('data-feature', '定义新说法')
    await input(page, 'pattern-definition').click()
    await page.keyboard.type('先写一句')
    await page.keyboard.press('Escape')
    await expect(input(page, 'pattern-definition')).toHaveValue('')
    expect(await note(page, 'pattern-definition').inputValue()).toBe('要有定义新说法')
    await input(page, 'pattern-definition').click()
    await page.keyboard.type('第一行')
    await page.keyboard.press('Enter')
    await page.keyboard.type('第二行')
    await note(page, 'pattern-definition').click()
    await expect.poll(async () => (await featuresNamed('定义新说法')).map((f: any) => f.definition)).toEqual(['第一行\n第二行'])
    expect((await stored()).patterns.find((p: any) => p.name === PATTERN).definition).toBeUndefined()   // pattern 定义没存
    expect(await note(page, 'pattern-definition').inputValue()).toBe('要有定义新说法')
  })

  test('6. 不写定义照常保存:补建的特征只有名字', async ({ page }) => {
    await openPanel(page, 1)
    await page.keyboard.type('只标名字')
    await mark(page, 'feedback', 0, 4)
    await page.keyboard.press('Enter')
    await expect(panel(page)).toHaveCount(0)
    await expect.poll(async () => (await featuresNamed('只标名字')).map((f: any) => Object.keys(f).sort()))
      .toEqual([['id', 'name']])
  })

  test('7. 重做 1 并保存反馈:这个名字的特征仍只有一条', async ({ page }) => {
    await openPanel(page)
    await page.keyboard.type('又是缩量横走')
    await mark(page, 'feedback', 2, 6)
    await select(page, 'feedback', 6)
    await defBtn(page).click()
    await expect(mdef(page)).toHaveAttribute('data-defined', 'true')
    await note(page).click()
    await page.keyboard.press('Enter')
    await expect(panel(page)).toHaveCount(0)
    await expect.poll(async () => (await feedbackOn(SYMBOL)).filter((f: any) => f.note === '又是缩量横走').length).toBe(1)
    expect((await featuresNamed('缩量横走')).length).toBe(1)
  })
})
