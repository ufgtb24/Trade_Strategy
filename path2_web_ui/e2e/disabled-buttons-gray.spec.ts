import { test, expect, type Locator, type Page, type TestInfo } from '@playwright/test'
import { execFileSync } from 'node:child_process'
import { copyFileSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { HERE, REPO, routeTo, startBackend, stopBackend, type Backend } from './annotateHelpers'
import { openDisplay } from './displayPopover'
import type { HitShape } from '../src/annotate/lineHeads'

/**
 * 点不了的按钮变灰(规格 .scratch/def-nearby-gray-disabled/spec.md 第四节,D14～D17):全界面一种样子(App.vue 的
 * button:disabled:字与按钮里的字 --ink-off、边框 --line、白底、指针不是手形),悬停照旧说原因,点了无事发生。
 *
 * 用现成的 app new_step 加一份手写的 mapping(pattern W底 → new_step,基准 node step;e2e 后端从临时目录读它),
 * 标注用 tests/path2_web/fixtures/annotation_grouping_v1 的例子批次(指纹换成测试后端本机副本的),另经批次接口预置
 * 一条反馈:原话里亲手标了一个没有特征记录的说法(侧栏 feedback 页上没接上特征的那一组)。写只写在临时标注目录里。
 *
 * 覆盖:
 * 1. 侧栏 feedback 页没接上特征的那一组:组头 rename 灰、点不了,悬停写原因。截图 feedback-page-rename-gray.png(及灰度版)。
 * 2. 反馈面板、原话空着:工具行各按钮(含 +line)与 save 都灰;强行点 +line、save 无事发生(行数不变、不标缺什么、
 *    面板开着、光标留在原话里);打一个字后 save 与 +line 变黑能点;再点 +line 多出一行空的,+line 又灰(D16)、
 *    save 仍能点;灰着的 save 按 Enter 照旧试存、标出缺什么(D17)。截图 feedback-panel-empty-gray.png、
 *    feedback-panel-typed.png(及灰度版)。
 * 3. 显示栏的 feedback(没选中东西时)、副图缩放的 ↺(已在复位值上)、框面板的 + attr(输入框空着时)也灰,悬停说原因。
 * 以上各场景里,页面上所有禁用的按钮(连同按钮里的字)逐个取计算后的样式,都是统一的那一种;能点的按钮的字是黑的。
 *
 * 环境变量 PATH2_E2E_SHOTS 给了目录时,截图另复制一份到那里(给人过目)。
 */

const SYMBOL = 'CRNC'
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
/** 没有特征记录的说法(例子批次里没有这个名字的特征) */
const UNLINKED = '假突破'
const SEEDED = 'f-e2e-951'

/** 统一的「点不了」样子(shared/theme.css 的 :root:--ink-off #888888、--line #d1d5db) */
const GRAY = 'rgb(136, 136, 136)'
const LINE = 'rgb(209, 213, 219)'
const INK = 'rgb(17, 17, 17)'

interface Plan { dates: string[]; appVer: string; days: number[] }
let backend: Backend | null = null
let plan: Plan

const view = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.view[key], k)
const annOf = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.ann()[key], k)
const fbOf = (page: Page, k: string) => page.evaluate(key => JSON.parse(JSON.stringify((window as any).__e2e.fb()[key] ?? null)), k)
const panel = (page: Page) => page.getByTestId('feedback-panel')

async function readyCompare(page: Page) {
  await expect(page.locator(`.symbol-title-bar [data-symbol="${SYMBOL}"]`)).toBeVisible()
  await expect.poll(() => page.evaluate(() =>
    ((window as any).__e2e.chartMain().getOption()?.xAxis?.[0]?.data ?? []).length)).toBeGreaterThan(100)
  await expect.poll(() => annOf(page, 'status')).toBe('ready')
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

async function openCompare(page: Page, day: string) {
  await routeTo(page, backend!)
  await page.goto(`/#symbol=${SYMBOL}&date=${day}`)
  await readyCompare(page)
}

/** 对一个买点日打开作答面板(选中那一天再按 Enter) */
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

/** 截图(clip 到 target 外扩 40px),再截一张整页灰度的同一块(看灰与黑在只有深浅时还分不分得开) */
async function shot(page: Page, testInfo: TestInfo, target: Locator, name: string) {
  const box = (await target.boundingBox())!
  const vp = page.viewportSize()!
  const x = Math.max(0, box.x - 40), y = Math.max(0, box.y - 40)
  const clip = { x, y, width: Math.min(vp.width, box.x + box.width + 40) - x, height: Math.min(vp.height, box.y + box.height + 40) - y }
  const gray = name.replace(/\.png$/, '-grayscale.png')
  await page.screenshot({ path: testInfo.outputPath(name), scale: 'device', clip })
  const tag = await page.addStyleTag({ content: 'html { filter: grayscale(1) !important; }' })
  await page.screenshot({ path: testInfo.outputPath(gray), scale: 'device', clip })
  await tag.evaluate(el => el.remove())
  const dir = process.env.PATH2_E2E_SHOTS
  if (dir) {
    mkdirSync(dir, { recursive: true })
    for (const n of [name, gray]) copyFileSync(testInfo.outputPath(n), join(dir, n))
  }
}

/** 页面上所有禁用的按钮:testid(没有的写文字)、按钮与按钮里各元素计算后的字色、边框色、指针 */
async function disabledLooks(page: Page) {
  return page.locator('button:disabled').evaluateAll(els => els.map(el => {
    const cs = getComputedStyle(el)
    return {
      id: el.getAttribute('data-testid') ?? (el.textContent ?? '').trim().slice(0, 20),
      color: cs.color, border: cs.borderTopColor, cursor: cs.cursor, bg: cs.backgroundColor,
      inner: [...new Set([...el.querySelectorAll('*')].map(c => getComputedStyle(c).color))],
      title: el.getAttribute('title') ?? '',
    }
  }))
}
/** 各场景查过的禁用按钮(给 PATH2_E2E_SHOTS 留一份 disabled-sweep.json:查法的结果) */
const sweep: Record<string, Awaited<ReturnType<typeof disabledLooks>>> = {}
/** 每一个禁用的按钮都是统一的样子(按钮里的字也灰)、带悬停;返回看过的按钮 */
async function expectUniform(page: Page, label: string): Promise<string[]> {
  const looks = await disabledLooks(page)
  sweep[label] = looks
  for (const l of looks) {
    expect({ id: l.id, color: l.color, border: l.border, cursor: l.cursor, bg: l.bg, inner: l.inner, titled: l.title !== '' })
      .toEqual({ id: l.id, color: GRAY, border: LINE, cursor: 'default', bg: 'rgb(255, 255, 255)',
                 inner: l.inner.length ? [GRAY] : [], titled: true })                // 悬停照旧说原因
  }
  return looks.map(l => l.id)
}

/** 后端那一头:这只股票每个 hit 的四样(e2e/headShapesOf.py,训练段副本上真跑 app)。 */
function backendShapes(): HitShape[] {
  const py = process.env.PATH2_E2E_PYTHON ? [process.env.PATH2_E2E_PYTHON] : ['uv', 'run', 'python']
  const out = execFileSync(py[0], [...py.slice(1), join(HERE, 'headShapesOf.py'), APP, SYMBOL, 'step'],
                           { cwd: REPO, encoding: 'utf8' })
  return JSON.parse(out.trim().split('\n').at(-1)!)
}

async function putFixture(b: Backend) {
  const local = (await (await fetch(`${b.base}/annotations`)).json()).fingerprint.local
  for (const f of readdirSync(GROUPING)) {
    const doc = JSON.parse(readFileSync(join(GROUPING, f), 'utf8'))
    writeFileSync(join(b.root, 'annotations', f), JSON.stringify({ ...doc, data_fingerprint: local }))
  }
}

/** 预置一条反馈:原话里亲手标了 UNLINKED(没有特征记录),经后端的批次接口写进临时标注目录 */
async function seed(b: Backend, pl: Plan, shapes: HitShape[]) {
  const d = pl.dates[pl.days[1]]
  const reference = { node: 'step', spans: [...new Map(shapes.filter(h => h.buys.includes(d))
    .flatMap(h => h.refs).map(s => [s.join('|'), s] as const)).values()].sort() }
  const ops = [{ kind: 'feedback', id: SEEDED, base: null, value: {
    id: SEEDED, symbol: SYMBOL, pattern: PATTERN, app_id: APP, app_ver: pl.appVer, start: d, end: d, target: 'point',
    source: 'picked', reference, note: `${UNLINKED}又来了`, lines: [{ body: [{ atom: UNLINKED }, '又来了'] }] } }]
  const r = await fetch(`${b.base}/annotations/batch`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ ops }) })
  expect(r.status, await r.clone().text()).toBe(200)
}

test.use({ viewport: { width: 2560, height: 1440 } })

test.describe('点不了的按钮变灰(new_step + 手写 mapping,CRNC)', () => {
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
      return { days: [...new Set(days)].sort((a, b) => a - b), dates: e2e.chartMain().getOption().xAxis[0].data as string[],
               appVer: e2e.view.linkedRun?.scan?.app_ver ?? null }
    })
    await page.close()
    expect(got.appVer, '单股预览要带回 app_ver').toBeTruthy()
    expect(got.days.length, `${SYMBOL} 上 ${APP} 至少要有 2 个买点日`).toBeGreaterThanOrEqual(2)
    // 隔开挑两天:0 打开新面板,1 放预置的反馈
    const step = Math.max(1, Math.floor(got.days.length / 2))
    plan = { dates: got.dates, appVer: got.appVer, days: [got.days[0], got.days[step]] }
    await seed(backend, plan, backendShapes())
  })
  test.afterAll(() => {
    stopBackend(backend)
    backend = null
    const dir = process.env.PATH2_E2E_SHOTS
    if (dir) {
      mkdirSync(dir, { recursive: true })
      writeFileSync(join(dir, 'disabled-sweep.json'), JSON.stringify(sweep, null, 1))
    }
  })

  test('1. 侧栏 feedback 页没接上特征的组:组头 rename 灰、点不了,悬停写原因;页面上禁用的按钮都是统一的样子', async ({ page }, testInfo) => {
    await openCompare(page, plan.dates[plan.days[1]])
    await page.getByTestId('annotation-tab-feedback').click()
    const g = page.locator('[data-testid="feedback-group"]').filter({
      has: page.locator('[data-testid="feedback-group-text"]', { hasText: UNLINKED }) })
    await expect(g).toHaveCount(1)
    const rename = g.getByTestId('feedback-group-rename')
    await expect(rename).toBeDisabled()
    await expect(rename).toHaveAttribute('title', /^rename: off — these words are not connected to any 特征/)
    await expect(rename).toHaveCSS('color', GRAY)
    await expect(g.getByTestId('feedback-group-to-text')).toHaveCSS('color', INK)        // 同一行能点的照旧黑
    await rename.click({ force: true })                                                    // 强行点:无事发生
    await expect(g.getByTestId('rename-row')).toHaveCount(0)
    const seen = await expectUniform(page, '1 feedback 页')
    expect(seen).toContain('feedback-group-rename')
    await shot(page, testInfo, g, 'feedback-page-rename-gray.png')
  })

  test('2. 反馈面板原话空着:工具行与 save 灰、点了无事发生;打字后 save 与 +line 变黑;+line 加一行空的后又灰、save 仍能点', async ({ page }, testInfo) => {
    await openCompare(page, plan.dates[plan.days[0]])
    await openOnDay(page, plan.days[0])
    const note = panel(page).getByTestId('feedback-note')
    await expect(note).toHaveCount(1)
    await expect(note).toHaveValue('')
    await note.click()
    await expect(note).toBeFocused()
    const tools = ['feedback-add-line', 'feedback-mark', 'feedback-unmark', 'feedback-def-btn', 'feedback-places', 'feedback-locate']
    for (const t of [...tools, 'feedback-save']) {
      await expect(panel(page).getByTestId(t)).toBeDisabled()
      await expect(panel(page).getByTestId(t)).toHaveCSS('color', GRAY)
    }
    await expect(panel(page).getByTestId('feedback-add-line'))
      .toHaveAttribute('title', '+line: a line is still empty (no words, nothing on its 行首); write in that one first')
    await expect(panel(page).getByTestId('feedback-save'))
      .toHaveAttribute('title', 'cannot save yet: write something on at least one line first')
    await expect(panel(page).getByTestId('feedback-stretch')).toHaveCSS('color', INK)     // 能点的照旧黑
    const seen = await expectUniform(page, '2a 反馈面板 原话空着')
    for (const t of [...tools, 'feedback-save']) expect(seen).toContain(t)
    await shot(page, testInfo, panel(page), 'feedback-panel-empty-gray.png')

    // 强行点灰的 +line、save:行数不变、不标缺什么、面板开着,光标留在原话里
    for (const t of ['feedback-add-line', 'feedback-save']) {
      await panel(page).getByTestId(t).click({ force: true })
      await expect(panel(page).getByTestId('feedback-line')).toHaveCount(1)
      await expect(page.getByTestId('feedback-problems')).toHaveCount(0)
      await expect(panel(page)).toBeVisible()
      await expect(note).toBeFocused()
    }

    // 打一个字:save 与 +line 变黑能点
    await page.keyboard.type('高')
    for (const t of ['feedback-add-line', 'feedback-save']) {
      await expect(panel(page).getByTestId(t)).toBeEnabled()
      await expect(panel(page).getByTestId(t)).toHaveCSS('color', INK)
    }
    // 再点 +line:多出一行空的,+line 又灰(D16),save 仍能点
    await panel(page).getByTestId('feedback-add-line').click()
    await expect(panel(page).getByTestId('feedback-line')).toHaveCount(2)
    await expect(panel(page).getByTestId('feedback-add-line')).toBeDisabled()
    await expect(panel(page).getByTestId('feedback-save')).toBeEnabled()
    await expect(panel(page).getByTestId('feedback-note').nth(1)).toBeFocused()
    await expectUniform(page, '2b 反馈面板 打了字、加了一行空的')
    await shot(page, testInfo, panel(page), 'feedback-panel-typed.png')

    // 删光字:save 又灰;按 Enter 照旧试存、标出缺字(D17),面板开着
    await panel(page).getByTestId('feedback-note').nth(0).fill('')
    await expect(panel(page).getByTestId('feedback-save')).toBeDisabled()
    await panel(page).getByTestId('feedback-note').nth(0).focus()
    await page.keyboard.press('Enter')
    await expect(page.locator('[data-testid="feedback-problems"] [data-problem]')).toHaveText(['text'])
    await expect(panel(page)).toBeVisible()
  })

  test('3. 别处的灰:显示栏 feedback(没选中东西时)、副图缩放的 ↺(已在复位值上)、框面板的 + attr(输入框空着时);禁用的按钮都是统一的样子、带悬停', async ({ page }) => {
    await openCompare(page, plan.dates[plan.days[0]])
    await expect(page.getByTestId('sel-feedback')).toBeDisabled()
    await openDisplay(page)                                                               // 副图缩放在图头 display 弹层里
    await expect(page.getByTestId('band-zoom-reset')).toBeDisabled()                     // 副图缩放在复位值上:↺ 灰、悬停说已经是
    await expect(page.getByTestId('band-zoom-reset')).toHaveAttribute('title', /^already at /)
    expect(await expectUniform(page, '3a compare 没选中东西')).toContain('sel-feedback')
    // 例子批次里的框在 AAPL 上:选中一个,框面板的 + attr 在输入框空着时灰
    await page.goto('/#symbol=AAPL&date=2024-03-11')
    await expect(page.locator('.symbol-title-bar [data-symbol="AAPL"]')).toBeVisible()
    await expect.poll(() => annOf(page, 'status')).toBe('ready')
    await page.evaluate(() => (window as any).__e2e.ann().selectBox('b-pc-8'))
    await expect(page.getByTestId('box-panel')).toBeVisible()
    const add = page.getByTestId('attr-add')
    await expect(add).toBeDisabled()
    await expect(add).toHaveAttribute('title', 'type the name of an attribute in the input first')
    expect(await expectUniform(page, '3b 框面板')).toContain('attr-add')
    await page.getByTestId('attr-input').fill('放量')                     // 只看能不能点,不点(不写标注)
    await expect(add).toBeEnabled()
    await expect(add).toHaveCSS('color', INK)
  })
})
