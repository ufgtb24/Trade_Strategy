import { test, expect, type Locator, type Page, type TestInfo } from '@playwright/test'
import { copyFileSync, mkdirSync } from 'node:fs'
import { join } from 'node:path'
import { routeTo, startBackend, stopBackend, type Backend } from './annotateHelpers'

/**
 * 名字加定义的那一块:四处都能改名、改定义(`.scratch/feature-edit-complete/spec.md` 第二节;实施票 02)。临时后端加临时
 * 标注目录,现成的 app new_step 加一份手写的 mapping(同 e2e/def-in-lines-editor.spec.ts),股票 CRNC,compare 里对一个
 * 买点日打开作答面板写反馈。写下的一律到后端核对(读 GET /annotations),不只看页面。
 *
 * 预置(经后端保存接口写,和页面同一个校验):「派发」(有定义)、「缩量横盘」(没定义)、两条同名的「横盘」(两台机器各建
 * 一条的样子,一条有定义);CRNC 上一个框标「缩量横盘」;W底 一条存下的反馈,原话「{横盘}走平」;一条正样本,原话
 * 「回踩{缩量横盘}」。
 *
 * 覆盖(都是票面验收项;存反馈的只有第 5 条,前面各条开的都是新的一条、都取消):
 * 1. 还没有特征记录的说法:`def` 面板里 `rename` 只换草稿里的字(draft_only),后端没有多出特征,features 页没有它;
 *    光标离开那处引用后面板仍跟着新名字;
 * 2. 定义那一格正写着(还没有记录的说法)时点 `rename`:定义先写给它(建出原来名字的特征),再改的是这个特征;最后只有
 *    新名字的特征、带着定义,features 页没有旧名的;焦点回原话那一行;
 * 3. 定义格里有字、还没离开时直接再点 `def`,或直接点反馈的 `save`(面板关掉时才写入定义,经原话编辑器转交):
 *    定义存下了;
 * 4. features 页、框面板、侧栏组头:features 页名字后面是 `rename`、✎ 只在定义上;框面板 `rename` 与 ⇄ 的悬停各说清(两版),
 *    ⇄ 换特征不改任何特征的名字;侧栏组头 `def` 打开的面板能写能改定义、没有 `rename`,作答面板开着时点它不关作答面板;
 *    同名的有几条时组头 `rename` 灰着、悬停说原因;「[」列表里的面板仍只读、没有 `rename`;
 * 5. 反馈面板开着、原话里标着「派发」:`def` 面板点 `rename`,改名输入框里 Esc 什么都不改、Enter 改成「派发2」,
 *    都不存反馈、不关面板,焦点回原话那一行;草稿里那几处变成「派发2」。第二行刚标的说法同样从 `def` 面板改名(只换草稿)。
 *    存反馈后存下的是「派发2」,第二行的说法建出的是新名字的特征、没有旧名的。
 *
 * 6. 样本原话、pattern 定义里的 `def` 面板同样能改名:草稿改过时草稿跟着换、不存,面板开着;草稿没改过时按存下的重开(换了
 *    一份草稿,def 面板随之关);Enter、Esc 不存、不丢那边的草稿,焦点回原处。
 *
 * 截图(四处入口各一张、框面板两种操作的悬停各一张):环境变量 PATH2_E2E_SHOTS 给了目录时另复制一份到那里。悬停是浏览器
 * 原生的 title,截不到:截图前在按钮下面贴一块写着它的 title 的白底黑框(只为截图,截完拿掉)。
 */

const SYMBOL = 'CRNC'
const PATTERN = 'W底'
const APP = 'new_step'
const FX = 'w-e2e-81', FN = 'w-e2e-83', FH1 = 'w-e2e-85', FH2 = 'w-e2e-86'
const BOX = 'b-e2e-87', F1 = 'f-e2e-88', S1 = 's-e2e-89'
const X = '派发', N = '缩量横盘', H = '横盘'
const MAPPING = [`pattern: ${PATTERN}`, 'reference: step', 'features:', `  ${FN}: step`, 'notes:', '  step: 阶跃', ''].join('\n')
const GRAY = 'rgb(136, 136, 136)'

interface Plan { dates: string[]; days: number[] }
let backend: Backend | null = null
let plan: Plan

const view = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.view[key], k)
const annOf = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.ann()[key], k)
const fbOf = (page: Page, k: string) => page.evaluate(key => JSON.parse(JSON.stringify((window as any).__e2e.fb()[key] ?? null)), k)
const panel = (page: Page) => page.getByTestId('feedback-panel')
const note = (page: Page) => page.getByTestId('feedback-note').first()
const defBtn = (page: Page) => page.getByTestId('feedback-def-btn')
const mdef = (page: Page) => page.getByTestId('feedback-mention-def')
const group = (page: Page, key: string) => page.locator(`[data-testid="feedback-group"][data-key="${key}"]`)

/** 后端眼下存着的状态(全部批次重放出来的) */
async function stored(): Promise<any> {
  return (await (await fetch(`${backend!.base}/annotations`)).json()).state
}
const names = async (): Promise<string[]> => (await stored()).features.map((f: any) => f.name)
const featureNamed = async (name: string) => (await stored()).features.filter((f: any) => f.name === name)

/** 第 0 行原话里光标(或选区)放到 [s, e) */
const select = (page: Page, s: number, e = s) => page.evaluate(([s, e]) => {
  const ta = document.querySelectorAll<HTMLTextAreaElement>('[data-testid="feedback-note"]')[0]
  ta.focus()
  ta.setSelectionRange(s as number, e as number)
  document.dispatchEvent(new Event('selectionchange'))
}, [s, e] as const)
/** 把第 0 行原话里 [s, e) 的字标成特征 */
async function mark(page: Page, s: number, e: number) {
  await select(page, s, e)
  await page.getByTestId('feedback-mark').click()
}
/** 第 0 行草稿:字与原子 */
const draft0 = (page: Page) => page.evaluate(() => {
  const l = (window as any).__e2e.fb().panel?.lines?.[0]
  return l ? JSON.parse(JSON.stringify({ text: l.text, atoms: l.atoms ?? [] })) : null
})
/** 焦点所在的那一行原话:第几行、选区 */
const focusAt = (page: Page) => page.evaluate(() => {
  const a = document.activeElement as HTMLTextAreaElement | null
  if (!a || a.dataset.testid !== 'feedback-note') return null
  return { line: [...document.querySelectorAll('[data-testid="feedback-note"]')].indexOf(a), s: a.selectionStart, e: a.selectionEnd }
})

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
/** 等都存完、没有被拒的批次。 */
async function saved(page: Page) {
  await expect.poll(() => page.evaluate(() => (window as any).__e2e.ann().flushed().then(() => true))).toBe(true)
  expect(await annOf(page, 'saveError')).toBeNull()
}

async function keep(testInfo: TestInfo, name: string) {
  const dir = process.env.PATH2_E2E_SHOTS
  if (!dir) return
  mkdirSync(dir, { recursive: true })
  copyFileSync(testInfo.outputPath(name), join(dir, name))
}
async function shot(testInfo: TestInfo, name: string, element: Locator) {
  await element.screenshot({ path: testInfo.outputPath(name), scale: 'device' })
  await keep(testInfo, name)
}
/** 把几块一起截下来(它们的外接框) */
async function unionShot(page: Page, testInfo: TestInfo, name: string, parts: Locator[]) {
  const bs = await Promise.all(parts.map(async p => (await p.boundingBox())!))
  const x = Math.min(...bs.map(b => b.x)) - 4, y = Math.min(...bs.map(b => b.y)) - 4
  const r = Math.max(...bs.map(b => b.x + b.width)) + 4, btm = Math.max(...bs.map(b => b.y + b.height)) + 4
  await page.screenshot({ path: testInfo.outputPath(name), scale: 'device', clip: { x, y, width: r - x, height: btm - y } })
  await keep(testInfo, name)
}
/** 悬停的截图:在 btn 下面贴一块写着它 title 的白底黑框,截 around 这一块(连同贴的框),截完拿掉 */
async function hoverShot(page: Page, testInfo: TestInfo, name: string, btn: Locator, around: Locator) {
  await btn.evaluate((el) => {
    const r = el.getBoundingClientRect()
    const tip = document.createElement('div')
    tip.id = 'e2e-tip'
    tip.textContent = el.getAttribute('title')
    const left = Math.max(0, Math.min(r.left, window.innerWidth - 440))              // 贴近右边时往左挪,整块在窗口里
    Object.assign(tip.style, { position: 'fixed', left: `${left}px`, top: `${r.bottom + 4}px`, width: '420px', zIndex: '20000000',
      background: '#fff', color: '#000', border: '1px solid #000', padding: '3px 6px', font: '12px system-ui, sans-serif',
      boxSizing: 'border-box',
      whiteSpace: 'normal', boxShadow: '0 2px 6px rgba(0,0,0,0.2)' })
    document.body.appendChild(tip)
  })
  const a = (await around.boundingBox())!
  const t = (await page.locator('#e2e-tip').boundingBox())!
  const x = Math.min(a.x, t.x) - 4, y = Math.min(a.y, t.y) - 4
  await page.screenshot({ path: testInfo.outputPath(name), scale: 'device',
    clip: { x, y, width: Math.max(a.x + a.width, t.x + t.width) - x + 4, height: Math.max(a.y + a.height, t.y + t.height) - y + 4 } })
  await page.evaluate(() => document.getElementById('e2e-tip')?.remove())
  await keep(testInfo, name)
}
/** 悬停说明切到 zh / en(顶栏 tip: en | zh) */
const tipLang = (page: Page, lang: 'en' | 'zh') => page.getByTestId(`tip-${lang}`).click()

async function postOps(b: Backend, ops: any[]) {
  const r = await fetch(`${b.base}/annotations/batch`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ ops }),
  })
  expect(r.status, await r.clone().text()).toBe(200)
}

test.use({ viewport: { width: 2560, height: 1440 } })

test.describe('名字加定义的那一块:四处都能改名、改定义(new_step + 手写 mapping,CRNC)', () => {
  test.describe.configure({ mode: 'serial' })
  test.setTimeout(300_000)
  test.beforeAll(async ({ browser }) => {
    test.setTimeout(300_000)
    backend = await startBackend(undefined, { [APP]: MAPPING })
    const feature = (id: string, name: string, definition?: string) =>
      ({ kind: 'feature', id, base: null, value: { id, name, ...(definition ? { definition } : {}) } })
    await postOps(backend, [
      { kind: 'pattern', id: PATTERN, base: null, value: { name: PATTERN } },
      feature(FX, X, '机构在高位卖出离场'), feature(FN, N), feature(FH1, H, '价格走平'), feature(FH2, H),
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
    const quiet = got.dates[Math.max(5, got.days[0] - 30)]
    const boxAt = got.dates[Math.max(10, got.days[0] - 40)], boxEnd = got.dates[Math.max(12, got.days[0] - 38)]
    await postOps(backend, [
      { kind: 'box', id: BOX, base: null, value: { id: BOX, symbol: SYMBOL, feature: FN, start: boxAt, end: boxEnd } },
      { kind: 'sample', id: S1, base: null, value: { id: S1, symbol: SYMBOL, date: got.dates[got.dates.length - 20], pattern: PATTERN,
        judgment: 'pos', members: [], note: `回踩${N}`, lines: [{ body: ['回踩', { atom: N }] }] } },
      { kind: 'feedback', id: F1, base: null, value: {
        id: F1, symbol: SYMBOL, pattern: PATTERN, app_id: APP, app_ver: 'v0', source: 'picked', start: quiet, end: quiet,
        target: 'point', reference: { node: 'step', spans: [[quiet, quiet]] }, note: `${H}走平`,
        lines: [{ body: [{ atom: H }, '走平'] }] } },
    ])
  })
  test.afterAll(() => stopBackend(backend))

  test('1. 还没有特征记录的说法:def 面板的 rename 只换草稿里的字,后端与 features 页都没有它;面板跟着新名字', async ({ page }) => {
    await openPanel(page)
    await page.keyboard.type('出现新说法了')
    await mark(page, 2, 5)
    await select(page, 5)
    await defBtn(page).click()
    await expect(mdef(page).getByTestId('feedback-mention-def-name')).toHaveText('新说法')
    const before = await names()
    const btn = mdef(page).getByTestId('rename')
    await expect(btn).toBeEnabled()
    await expect(btn).toHaveAttribute('title', /^rename: no 特征 has these words yet/)
    await btn.click()
    const row = mdef(page).getByTestId('rename-row')
    await expect(row).toHaveAttribute('data-unrecorded', 'true')
    await expect(row.getByTestId('rename-draft-only')).toHaveText('draft_only')
    const input = row.getByTestId('rename-input')
    await expect(input).toBeFocused()
    await input.fill('新说法2')
    await input.press('Enter')
    await expect(row).toHaveCount(0)
    await expect(panel(page)).toBeVisible()                                          // 面板没关
    expect(await draft0(page)).toEqual({ text: '出现新说法2了', atoms: [{ s: 2, e: 6 }] })
    expect(await focusAt(page)).toEqual({ line: 0, s: 6, e: 6 })                     // 焦点回原话,光标在原处
    await expect(mdef(page).getByTestId('feedback-mention-def-name')).toHaveText('新说法2')
    await select(page, 0)                                                            // 光标离开那处引用:面板仍是新名字
    await expect(mdef(page).getByTestId('feedback-mention-def-name')).toHaveText('新说法2')
    await saved(page)
    expect(await names()).toEqual(before)                                            // 后端没有多出特征
    await page.getByTestId('annotation-tab-features').click()
    await expect(panel(page)).toBeVisible()
    await expect(page.getByTestId('feature-新说法2')).toHaveCount(0)
    await expect(page.getByTestId('feature-新说法')).toHaveCount(0)
    await cancelFeedback(page)
    expect(await names()).toEqual(before)
  })

  test('2. 定义那一格正写着(还没有记录的说法)时点 rename:定义跟着特征走,只有新名字的特征;焦点回原话', async ({ page }) => {
    await openPanel(page)
    await page.keyboard.type('又见再说法')
    await mark(page, 2, 5)
    await select(page, 5)
    await defBtn(page).click()
    const area = mdef(page).getByTestId('feedback-mention-def-input')
    await area.click()
    await page.keyboard.type('先跌后稳')
    await expect(area).toBeFocused()
    await mdef(page).getByTestId('rename').click()                                   // 那一格还没离开
    const row = mdef(page).getByTestId('rename-row')
    await expect(row).toHaveAttribute('data-unrecorded', 'false')                    // 定义先写下、建出了特征,改的是它
    await row.getByTestId('rename-input').fill('再说法2')
    await row.getByTestId('rename-input').press('Enter')
    await expect(row).toHaveCount(0)
    await expect(panel(page)).toBeVisible()
    expect(await focusAt(page)).toEqual({ line: 0, s: 6, e: 6 })
    await saved(page)
    expect(await featureNamed('再说法')).toEqual([])
    expect((await featureNamed('再说法2')).map((f: any) => f.definition)).toEqual(['先跌后稳'])
    await page.getByTestId('annotation-tab-features').click()
    await expect(page.getByTestId('feature-再说法2').getByTestId('definition-text')).toHaveText('先跌后稳')
    await expect(page.getByTestId('feature-再说法')).toHaveCount(0)
    await cancelFeedback(page)
    expect((await featureNamed('再说法2')).length).toBe(1)                            // 取消反馈也不退(改名、定义都是特征自己的)
  })

  test('3. 定义格里有字、还没离开时直接再点 def 或点 save:定义存下了', async ({ page }) => {
    await openPanel(page, 1)
    await page.keyboard.type(`还是${N}`)
    await mark(page, 2, 2 + N.length)
    await select(page, 2 + N.length)
    await defBtn(page).click()
    await mdef(page).getByTestId('feedback-mention-def-input').click()
    await page.keyboard.type('量缩价平')
    await defBtn(page).click()                                                       // 再点 def:面板关,那一格没离开过
    await expect(mdef(page)).toHaveCount(0)
    await saved(page)
    expect((await featureNamed(N)).map((f: any) => f.definition)).toEqual(['量缩价平'])
    // 再开,✎ 加一条,不离开那一格直接点反馈的 save
    await select(page, 2 + N.length)
    await defBtn(page).click()
    await mdef(page).getByTestId('feedback-mention-def-edit').click()
    const area = mdef(page).getByTestId('feedback-mention-def-input')
    await expect(area).toBeFocused()
    await page.keyboard.press('End')
    await page.keyboard.press('Shift+Enter')
    await page.keyboard.type('1. 在低位')
    await page.getByTestId('feedback-save').click()
    await expect(panel(page)).toHaveCount(0)                                          // 反馈存了、面板关了
    await saved(page)
    expect((await featureNamed(N)).map((f: any) => f.definition)).toEqual(['量缩价平\n1. 在低位'])
  })

  test('4. features 页、框面板、侧栏组头、「[」列表:rename 与 ✎ 各管各的;⇄ 不改名;组头 def 能写能改;列表面板只读', async ({ page }, testInfo) => {
    await openPanel(page)
    // features 页:名字后面 rename,✎ 只在定义上
    await page.getByTestId('annotation-tab-features').click()
    const blk = page.getByTestId(`feature-${X}`)
    await expect(blk.getByTestId('rename')).toHaveText('rename')
    await expect(blk.locator('.fnd-row').getByRole('button', { name: '✎' })).toHaveCount(0)
    await expect(blk.getByTestId('definition-edit')).toHaveText('✎')
    await shot(testInfo, 'features-page.png', blk)
    // 侧栏组头:同名的「横盘」rename 灰、悬停说原因;def 打开的面板能改定义、没有 rename;作答面板开着时点它面板不关
    await page.getByTestId('annotation-tab-feedback').click()
    const g = group(page, `feature:${H}`)
    await expect(g.getByTestId('feedback-group-rename')).toBeDisabled()
    await expect(g.getByTestId('feedback-group-rename')).toHaveCSS('color', GRAY)
    await expect(g.getByTestId('feedback-group-rename')).toHaveAttribute('title',
      'rename: off — more than one 特征 has this name; rename one of them on the features page')
    await g.getByTestId('feedback-group-def').click()
    await expect(panel(page)).toBeVisible()
    const gp = page.getByTestId('feedback-group-def-panel')
    await expect(gp).toHaveAttribute('data-writable', 'true')
    await expect(gp.getByTestId('rename')).toHaveCount(0)
    await expect(gp.getByTestId('feedback-group-def-panel-text')).toHaveText('价格走平')
    await gp.getByTestId('feedback-group-def-panel-edit').click()
    await page.keyboard.press('End')
    await page.keyboard.press('Shift+Enter')
    await page.keyboard.type('1. 振幅收窄')
    await unionShot(page, testInfo, 'feedback-group-def.png', [g.locator('.fb-ghead'), gp])
    await gp.getByTestId('feedback-group-def-panel-close').click()                   // 关面板:正写着的先存
    await expect(gp).toHaveCount(0)
    await expect(panel(page)).toBeVisible()
    await saved(page)
    expect((await stored()).features.find((f: any) => f.id === FH1).definition).toBe('价格走平\n1. 振幅收窄')
    // 「[」列表里的面板:只读、没有 rename
    await note(page).click()
    await page.keyboard.type('[')
    await expect(panel(page).getByTestId('feedback-hints')).toHaveAttribute('data-mode', 'trigger')
    await expect(page.getByTestId('feedback-def')).toBeVisible()
    await expect(page.getByTestId('feedback-def')).toHaveAttribute('data-writable', 'false')
    await expect(page.getByTestId('feedback-def').getByTestId('rename')).toHaveCount(0)
    await cancelFeedback(page)
    // 框面板:rename 与 ⇄ 的悬停(两版);⇄ 换特征不改任何特征的名字
    await page.evaluate(b => (window as any).__e2e.ann().selectBox(b), BOX)
    const bp = page.getByTestId('box-panel')
    await expect(bp.getByTestId('box-feature')).toHaveText(N)
    await shot(testInfo, 'box-panel.png', bp)
    const rn = bp.getByTestId('rename'), sw = bp.getByTestId('box-change-feature')
    await expect(rn).toHaveAttribute('title', /^rename: change the 特征名 of this 特征 everywhere/)
    await expect(sw).toHaveAttribute('title', /^⇄: give this box another 特征 .*no 特征名 changes/)
    await tipLang(page, 'zh')
    await expect(rn).toHaveAttribute('title', /^rename：在各处改这个特征的特征名/)
    await expect(sw).toHaveAttribute('title', /^⇄：给这个框换一个特征.*不改任何特征名/)
    await hoverShot(page, testInfo, 'box-panel-rename-tip.png', rn, bp.locator('.fnd-row'))
    await hoverShot(page, testInfo, 'box-panel-change-tip.png', sw, bp.locator('.fnd-row'))
    await tipLang(page, 'en')
    const before = await names()
    await sw.click()
    await bp.getByTestId(`suggest-${X}`).click()
    await saved(page)
    expect((await stored()).charts.find((c: any) => c.symbol === SYMBOL).boxes.find((b: any) => b.id === BOX).feature).toBe(FX)
    expect(await names()).toEqual(before)
  })

  test('5. 反馈面板开着、原话里标着「派发」:def 面板 rename,Esc 什么都不改、Enter 改成「派发2」,都不存不关、焦点回原行;存后是「派发2」', async ({ page }, testInfo) => {
    await openPanel(page)
    await page.keyboard.type(`${X}后又回落`)
    await mark(page, 0, 2)
    await select(page, 2)
    await defBtn(page).click()
    await expect(mdef(page).getByTestId('feedback-mention-def-name')).toHaveText(X)
    await expect(mdef(page).getByTestId('feedback-mention-def-drag').getByRole('button')).toHaveText(['rename', '✎', '×'])
    await shot(testInfo, 'def-panel.png', mdef(page))
    const was = await stored()
    // Esc:只收起改名,什么都不改
    await mdef(page).getByTestId('rename').click()
    const input = mdef(page).getByTestId('rename-input')
    await expect(input).toBeFocused()
    await input.fill('随便')
    await input.press('Escape')
    await expect(mdef(page).getByTestId('rename-row')).toHaveCount(0)
    await expect(panel(page)).toBeVisible()
    await expect(mdef(page)).toBeVisible()
    expect(await focusAt(page)).toEqual({ line: 0, s: 2, e: 2 })
    await saved(page)
    expect(await stored()).toEqual(was)
    // Enter:改成「派发2」
    await mdef(page).getByTestId('rename').click()
    await mdef(page).getByTestId('rename-input').fill('派发2')
    await mdef(page).getByTestId('rename-input').press('Enter')
    await expect(mdef(page).getByTestId('rename-row')).toHaveCount(0)
    await expect(panel(page)).toBeVisible()
    expect(await draft0(page)).toEqual({ text: '派发2后又回落', atoms: [{ s: 0, e: 3 }] })
    expect(await focusAt(page)).toEqual({ line: 0, s: 3, e: 3 })
    await expect(mdef(page).getByTestId('feedback-mention-def-name')).toHaveText('派发2')
    await saved(page)
    expect(await featureNamed(X)).toEqual([])
    expect((await featureNamed('派发2')).map((f: any) => f.id)).toEqual([FX])
    // 第二行:刚标的说法「新词」,从 def 面板改成「新词2」(只换草稿里的字)
    await page.keyboard.press('End')
    await page.keyboard.press('Shift+Enter')
    await page.keyboard.type('又见新词')
    await page.evaluate(() => {
      const ta = document.querySelectorAll<HTMLTextAreaElement>('[data-testid="feedback-note"]')[1]
      ta.focus()
      ta.setSelectionRange(2, 4)
      document.dispatchEvent(new Event('selectionchange'))
    })
    await page.getByTestId('feedback-mark').click()
    await page.evaluate(() => {                                                       // 光标放到「新词」后面
      const ta = document.querySelectorAll<HTMLTextAreaElement>('[data-testid="feedback-note"]')[1]
      ta.focus()
      ta.setSelectionRange(4, 4)
      document.dispatchEvent(new Event('selectionchange'))
    })
    await expect(mdef(page).getByTestId('feedback-mention-def-name')).toHaveText('新词')    // 面板跟着光标换成它
    await mdef(page).getByTestId('rename').click()
    await expect(mdef(page).getByTestId('rename-row')).toHaveAttribute('data-unrecorded', 'true')
    await mdef(page).getByTestId('rename-input').fill('新词2')
    await mdef(page).getByTestId('rename-input').press('Enter')
    await expect(mdef(page).getByTestId('rename-row')).toHaveCount(0)
    expect(await focusAt(page)).toEqual({ line: 1, s: 5, e: 5 })
    await saved(page)
    expect(await featureNamed('新词2')).toEqual([])                                   // 存反馈之前还没有它
    // 存反馈(Enter):存下的是「派发2」;第二行的说法建出的是新名字的特征
    await page.keyboard.press('Enter')
    await expect(panel(page)).toHaveCount(0)
    await saved(page)
    const fb = (await stored()).charts.find((c: any) => c.symbol === SYMBOL).feedback
      .filter((f: any) => f.start === plan.dates[plan.days[0]])
    expect(fb.map((f: any) => f.lines.map((l: any) => l.body))).toEqual([[[{ atom: '派发2' }, '后又回落'],
                                                                          ['又见', { atom: '新词2' }]]])
    expect(JSON.stringify(fb)).not.toContain(`"${X}"`)
    expect((await featureNamed('新词2')).length).toBe(1)
    expect(await featureNamed('新词')).toEqual([])
  })

  test('6. 样本原话、pattern 定义里的 def 面板:rename 改名(草稿没改过、改过两种),Enter、Esc 不存不丢草稿', async ({ page }) => {
    const sel = (tid: string, k: number, s0: number) => page.evaluate(([tid, k, s0]) => {
      const ta = document.querySelectorAll<HTMLTextAreaElement>(`[data-testid="${tid}-note"]`)[k as number]
      ta.focus()
      ta.setSelectionRange(s0 as number, s0 as number)
      document.dispatchEvent(new Event('selectionchange'))
    }, [tid, k, s0] as const)
    const focusIn = (tid: string) => page.evaluate((t) => {
      const a = document.activeElement as HTMLTextAreaElement | null
      return a && a.dataset.testid === `${t}-note` ? { s: a.selectionStart, e: a.selectionEnd } : (a?.dataset.testid ?? a?.tagName ?? null)
    }, tid)
    await routeTo(page, backend!)
    await page.goto('about:blank')
    await page.goto(`/#symbol=${SYMBOL}&date=${plan.dates[plan.dates.length - 10]}`)
    await waitChart(page)
    await page.evaluate(p => (window as any).__e2e.ann().setCurrentPattern(p), PATTERN)
    await page.evaluate(x => (window as any).__e2e.ann().selectSample(x), S1)
    await page.getByTestId('annotation-tab-selection').click()
    await expect(page.getByTestId('sample-panel')).toBeVisible()
    // 样本:草稿没改过
    await sel('sample', 0, 2 + N.length)
    await page.getByTestId('sample-def-btn').click()
    const sdef = page.getByTestId('sample-mention-def')
    await expect(sdef.getByTestId('sample-mention-def-name')).toHaveText(N)
    await sdef.getByTestId('rename').click()
    await sdef.getByTestId('rename-input').fill('缩量横走')
    await sdef.getByTestId('rename-input').press('Enter')
    await saved(page)
    // 草稿没改过:按存下的重开(换了一份草稿,def 面板随之关);字已是新名字,焦点、光标回原处,样本没多存
    await expect(sdef).toHaveCount(0)
    expect(await focusIn('sample')).toEqual({ s: 6, e: 6 })
    expect(await page.getByTestId('sample-note').first().inputValue()).toBe('回踩缩量横走')
    expect(await page.evaluate(() => (window as any).__e2e.sn().dirty)).toBe(false)
    expect((await stored()).charts.find((c: any) => c.symbol === SYMBOL).samples.find((x: any) => x.id === S1).lines)
      .toEqual([{ body: ['回踩', { atom: '缩量横走' }] }])
    // 样本:草稿改过(末尾打字)
    await sel('sample', 0, 2 + '缩量横走'.length)
    await page.keyboard.press('End')
    await page.keyboard.type('了')
    await sel('sample', 0, 2 + '缩量横走'.length)
    if (!(await sdef.count())) await page.getByTestId('sample-def-btn').click()
    await sdef.getByTestId('rename').click()
    await sdef.getByTestId('rename-input').fill('随便')
    await sdef.getByTestId('rename-input').press('Escape')
    // Esc:只收起改名,面板、草稿都在,焦点回原处
    await expect(sdef.getByTestId('rename-row')).toHaveCount(0)
    await expect(sdef).toHaveCount(1)
    expect(await focusIn('sample')).toEqual({ s: 6, e: 6 })
    expect(await page.getByTestId('sample-note').first().inputValue()).toBe('回踩缩量横走了')
    expect(await page.evaluate(() => (window as any).__e2e.sn().dirty)).toBe(true)
    await sdef.getByTestId('rename').click()
    await sdef.getByTestId('rename-input').fill('缩量横盘')
    await sdef.getByTestId('rename-input').press('Enter')
    await saved(page)
    // 草稿改过:Enter 改名,草稿跟着换、没存,面板开着,焦点回原处
    await expect(sdef).toHaveCount(1)
    expect(await focusIn('sample')).toEqual({ s: 6, e: 6 })
    expect(await page.getByTestId('sample-note').first().inputValue()).toBe('回踩缩量横盘了')
    expect(await page.evaluate(() => (window as any).__e2e.sn().dirty)).toBe(true)
    expect((await featureNamed(N)).map((f: any) => f.id)).toEqual([FN])
    // pattern 定义
    await page.getByTestId('annotation-tab-pattern').click()
    await expect(page.getByTestId('pattern-definition')).toBeVisible()
    await page.getByTestId('pattern-definition-note').first().click()
    await page.keyboard.type('先缩量横盘')
    await page.evaluate(() => {
      const ta = document.querySelectorAll<HTMLTextAreaElement>('[data-testid="pattern-definition-note"]')[0]
      ta.focus(); ta.setSelectionRange(1, 5); document.dispatchEvent(new Event('selectionchange'))
    })
    await page.getByTestId('pattern-definition-mark').click()
    await sel('pattern-definition', 0, 5)
    await page.getByTestId('pattern-definition-def-btn').click()
    const pdef = page.getByTestId('pattern-definition-mention-def')
    await pdef.getByTestId('rename').click()
    await pdef.getByTestId('rename-input').fill('随便')
    await pdef.getByTestId('rename-input').press('Escape')
    // pattern 定义里 Esc:不存、不丢定义的草稿
    await expect(pdef).toHaveCount(1)
    expect(await focusIn('pattern-definition')).toEqual({ s: 5, e: 5 })
    expect(await page.getByTestId('pattern-definition-note').first().inputValue()).toBe('先缩量横盘')
    expect((await stored()).patterns.find((p: any) => p.name === PATTERN).definition).toBeUndefined()
    await pdef.getByTestId('rename').click()
    await pdef.getByTestId('rename-input').fill('缩量横走')
    await pdef.getByTestId('rename-input').press('Enter')
    await saved(page)
    // Enter 改名:定义的草稿跟着换、没存
    await expect(pdef).toHaveCount(1)
    expect(await focusIn('pattern-definition')).toEqual({ s: 5, e: 5 })
    expect(await page.getByTestId('pattern-definition-note').first().inputValue()).toBe('先缩量横走')
    expect((await stored()).patterns.find((p: any) => p.name === PATTERN).definition).toBeUndefined()
    expect((await featureNamed('缩量横走')).map((f: any) => f.id)).toEqual([FN])
    // pattern 定义:存下之后(草稿没改过)再改名
    await page.getByTestId('annotation-tab-features').click()
    await page.getByTestId('annotation-tab-pattern').click()
    await sel('pattern-definition', 0, 5)
    await page.getByTestId('pattern-definition-def-btn').click()
    await pdef.getByTestId('rename').click()
    await pdef.getByTestId('rename-input').fill('缩量横盘')
    await pdef.getByTestId('rename-input').press('Enter')
    await saved(page)
    // 存下之后(草稿没改过)改名:存下的定义换了,重开的草稿是新名字(def 面板随之关),焦点回原处
    await expect(pdef).toHaveCount(0)
    expect(await focusIn('pattern-definition')).toEqual({ s: 5, e: 5 })
    expect(await page.getByTestId('pattern-definition-note').first().inputValue()).toBe('先缩量横盘')
    expect((await stored()).patterns.find((p: any) => p.name === PATTERN).definition).toBe('先缩量横盘')
    expect((await featureNamed(N)).map((f: any) => f.id)).toEqual([FN])
  })
})
