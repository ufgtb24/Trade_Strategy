import { test, expect, type Page } from '@playwright/test'
import { readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { REPO, routeTo, startBackend, stopBackend, type Backend } from './annotateHelpers'

/**
 * 写着草稿时改名,草稿跟着换(`.scratch/feature-edit-complete/spec.md` 第一节;实施票 01)。临时后端加临时标注目录
 * (例子标注 annotation_grouping_v1 打底),现成的 app new_step 加一份手写的 mapping,股票 CRNC;写只写在临时标注目录里。
 *
 * 预置(经后端保存接口写,和页面同一个校验):特征 X「阴跌不止」、Z「量能萎缩」;W底 的两条反馈 A、B 共享一行「{X}后又回落」
 * (A 另有一行没标的「价格阴跌不止了」、一行退出了的「阴跌不止不算」);正样本 S「回踩{X}」;W底 的定义「先{X}再突破」。
 *
 * 覆盖(串行,后一条用前一条存下的):
 * 1. 反馈面板开着(改 A,第二行另标一处 X),光标在第一行原子后面:侧栏 X 组头的 rename 点得了,点它、在改名那一块里打字、按
 *    Enter 面板都不关、没存;草稿里那几处换成新名字 X2(没标的、退出的字不变),焦点回到第一行、光标在原子后面;存反馈
 *    (Enter)不问 all / only this,标注里 A 只有新名字,B 那一行和 A 的仍一样,没有多出叫 X 的特征。
 * 2. 改名输入框里 Esc:面板不关、草稿不丢、什么都不存,焦点回原行;改名后又在第二行接着打字,点页头撤销那一行的 undo(面板不关):
 *    存下的与草稿都换回 X2,第二行打的字还在;改名后取消反馈(Esc 关面板):特征仍是新名字。
 * 3. 草稿开着时打一个已有的名字 Z:换成合并的预览,merge 灰、点不了,悬停写先存或关掉 feedback 面板;all to text 照旧灰。
 * 4. 样本 note 有没存的改动、反馈面板又开着:改名后两样都换(浏览器里摆得出的组合)。
 * 5. 正写着 pattern 定义时去 features 页点 rename 改名:焦点离开先存下的那一批和改名不打架,定义里最后只有新名字。
 * 6. 反馈面板开着时翻到 features 页(点页签面板不关),点 rename 改名:面板不关、草稿跟着换,焦点回到原话原来那一行。
 * 7. 反馈写到一半去 features 页新建特征、写它的定义:面板不关,没存的字还在。
 */

const SYMBOL = 'CRNC'
const PATTERN = 'W底'
const APP = 'new_step'
const GROUPING = join(REPO, 'tests/path2_web/fixtures/annotation_grouping_v1/batches')
const MAPPING = ['pattern: W底', 'reference: step', 'features:', '  w-pc-3: plateau', ''].join('\n')
const X = '阴跌不止', Z = '量能萎缩'
const FX = 'w-e2e-80', FZ = 'w-e2e-81'
const A = 'f-e2e-83', B = 'f-e2e-84', S = 's-e2e-85'
const SHARED = 'i-e2e-87'
const PICKED_HERE = [A, B]
const GRAY = 'rgb(136, 136, 136)'

interface Plan { dates: string[]; days: number[]; quiet: number }
let backend: Backend | null = null
let plan: Plan

const textOf = (body: any[]) => body.map(e => (typeof e === 'string' ? e : e.atom ?? e.exit)).join('')
const view = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.view[key], k)
const annOf = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.ann()[key], k)
const fbOf = (page: Page, k: string) => page.evaluate(key => JSON.parse(JSON.stringify((window as any).__e2e.fb()[key] ?? null)), k)
const panel = (page: Page) => page.getByTestId('feedback-panel')
const group = (page: Page, key: string) => page.locator(`[data-testid="feedback-group"][data-key="${key}"]`)
const rowIn = (page: Page, key: string, id: string) => group(page, key).locator(`[data-testid="feedback-row"][data-id="${id}"]`)
/** 草稿(prefix 为 feedback、sample 或 pattern-definition)各行的原话:字串与 {atom}、{exit} 交替 */
const draftBodies = (page: Page, which: 'fb' | 'sn' | 'pd') => page.evaluate((w) => {
  const e2e = (window as any).__e2e
  const lines = w === 'fb' ? e2e.fb().panel?.lines : w === 'sn' ? e2e.sn().draft?.lines : null
  return JSON.parse(JSON.stringify((lines ?? []).map((l: any) => ({ text: l.text, atoms: l.atoms ?? [], exits: l.exits ?? [] }))))
}, which)
/** 焦点所在的那一行原话:是哪个编辑器的第几行、选区 */
const focusAt = (page: Page) => page.evaluate(() => {
  const a = document.activeElement as HTMLTextAreaElement | null
  if (!a || a.tagName !== 'TEXTAREA') return null
  const all = [...document.querySelectorAll<HTMLTextAreaElement>(`[data-testid="${a.dataset.testid}"]`)]
  return { tid: a.dataset.testid, line: all.indexOf(a), s: a.selectionStart, e: a.selectionEnd }
})
/** 把光标放到某个编辑器第 k 行的 at 处 */
const caret = (page: Page, tid: string, at: number, k = 0) => page.evaluate(([t, at, k]) => {
  const ta = document.querySelectorAll<HTMLTextAreaElement>(`[data-testid="${t}"]`)[k as number]
  ta.focus()
  ta.setSelectionRange(at as number, at as number)
  document.dispatchEvent(new Event('selectionchange'))
}, [tid, at, k] as const)

async function stored(): Promise<any> {
  return (await (await fetch(`${backend!.base}/annotations`)).json())
}
const recOf = (st: any, id: string) => st.charts.flatMap((c: any) => [...(c.feedback ?? []), ...c.samples]).find((x: any) => x.id === id)
const bodiesOf = (rec: any) => rec.lines.map((l: any) => l.body)
const namesOf = (st: any) => st.features.map((f: any) => f.name)

async function waitChart(page: Page) {
  await expect(page.locator(`.symbol-title-bar [data-symbol="${SYMBOL}"]`)).toBeVisible()
  await expect.poll(() => page.evaluate(() =>
    ((window as any).__e2e.chartMain().getOption()?.xAxis?.[0]?.data ?? []).length)).toBeGreaterThan(100)
  await expect.poll(() => annOf(page, 'status')).toBe('ready')
}

/** 当前 pattern 是 W底、在 compare 里、CRNC 的 app 跑完了。 */
async function openCompare(page: Page, day: string) {
  await routeTo(page, backend!)
  await page.goto('about:blank')
  await page.goto(`/#symbol=${SYMBOL}&date=${day}`)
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
  await expect.poll(() => page.evaluate(() => (window as any).__e2e.view.linkedRun?.symbol ?? null), { timeout: 120_000 })
    .toBe(SYMBOL)
  await expect.poll(() => fbOf(page, 'loading'), { timeout: 120_000 }).toBe(false)
}

/** 侧栏翻到 feedback 页,等各处的状态都取到。 */
async function feedbackTab(page: Page) {
  await page.getByTestId('annotation-tab-feedback').click()
  await expect.poll(async () => {
    const st = await fbOf(page, 'statusById')
    return PICKED_HERE.every(id => st?.[id]?.status)
  }, { timeout: 120_000 }).toBe(true)
}

/** 从侧栏 edit 打开 id 那条的面板(它在 name 那一组里)。 */
async function editIn(page: Page, name: string, id: string) {
  await rowIn(page, `feature:${name}`, id).getByTestId('feedback-row-edit').click()
  await expect(panel(page)).toHaveAttribute('data-editing', id)
}

/** 等都存完、没有被拒的批次。 */
async function saved(page: Page) {
  await expect.poll(() => page.evaluate(() => (window as any).__e2e.ann().flushed().then(() => true))).toBe(true)
  expect(await annOf(page, 'saveError')).toBeNull()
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

function seed(id: string, day: string, lines: any[]) {
  return { kind: 'feedback', id, base: null, value: {
    id, symbol: SYMBOL, pattern: PATTERN, app_id: APP, app_ver: 'v0', source: 'picked', start: day, end: day, target: 'point',
    reference: { node: 'step', spans: [[day, day]] }, note: lines.map(l => textOf(l.body)).join('\n'), lines } }
}

/** 改名:在侧栏 name 那一组的组头点 rename,打 to,按 Enter(或给 key 别的键)。 */
async function renameFromGroup(page: Page, name: string, to: string, key = 'Enter') {
  const g = group(page, `feature:${name}`)
  const btn = g.getByTestId('feedback-group-rename')
  await expect(btn).toBeEnabled()
  await btn.click()
  const input = g.getByTestId('rename-input')
  await expect(input).toBeFocused()
  await input.fill(to)
  await input.press(key)
  await expect(g.getByTestId('rename-row')).toHaveCount(0)
}

test.use({ viewport: { width: 2560, height: 1440 } })

test.describe('写着草稿时改名(new_step + 手写 mapping,CRNC)', () => {
  test.describe.configure({ mode: 'serial' })
  test.setTimeout(300_000)

  test.beforeAll(async ({ browser }) => {
    test.setTimeout(600_000)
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
    expect(got.days.length, `${SYMBOL} 上 ${APP} 至少要有 2 个买点日`).toBeGreaterThanOrEqual(2)
    const quiet = Math.max(5, got.days[0] - 30)
    expect(got.days).not.toContain(quiet)
    plan = { dates: got.dates, days: got.days.slice(0, 2), quiet }
    const at = (i: number) => got.dates[i]
    const rev = (await stored()).revs.pattern?.[PATTERN] ?? null
    await postOps(backend, [
      { kind: 'feature', id: FX, base: null, value: { id: FX, name: X } },
      { kind: 'feature', id: FZ, base: null, value: { id: FZ, name: Z } },
      seed(A, at(plan.days[0]), [{ body: [{ atom: X }, '后又回落'], issue: SHARED }, { body: [`价格${X}了`] },
                                 { body: [{ exit: X }, '不算'] }]),
      seed(B, at(plan.days[1]), [{ body: [{ atom: X }, '后又回落'], issue: SHARED }]),
      { kind: 'sample', id: S, base: null, value: { id: S, symbol: SYMBOL, date: at(quiet), pattern: PATTERN, judgment: 'pos',
        members: [], note: `回踩${X}`, lines: [{ body: ['回踩', { atom: X }] }] } },
      { kind: 'pattern', id: PATTERN, base: rev, value: { name: PATTERN, definition: `先${X}再突破`,
        definition_lines: [{ body: ['先', { atom: X }, '再突破'] }] } },
    ])
  })
  test.afterAll(() => { stopBackend(backend); backend = null })

  const X2 = '持续阴跌下行'

  test('1. 面板开着时组头 rename:草稿跟着换、面板不关、Enter 只管改名、焦点回原行;存时不问 all / only this', async ({ page }) => {
    await openCompare(page, plan.dates[plan.days[0]])
    await feedbackTab(page)
    await editIn(page, X, A)
    // 第二行末尾另标一处 X(打字、选中、to feature)
    const second = `价格${X}了`
    await caret(page, 'feedback-note', second.length, 1)
    await page.keyboard.type(`又${X}`)
    await page.evaluate(([s, e]) => {                                                 // 选中刚打的 X(提示列表随之收起)
      const ta = document.querySelectorAll<HTMLTextAreaElement>('[data-testid="feedback-note"]')[1]
      ta.focus()
      ta.setSelectionRange(s, e)
      document.dispatchEvent(new Event('selectionchange'))
    }, [second.length + 1, second.length + 1 + X.length] as const)
    await page.keyboard.press('Alt+KeyM')
    await expect.poll(async () => (await draftBodies(page, 'fb'))[1].atoms).toEqual([{ s: second.length + 1, e: second.length + 1 + X.length }])
    await caret(page, 'feedback-note', X.length, 0)                                   // 第一行原子后面
    await renameFromGroup(page, X, X2)
    await expect(panel(page)).toHaveAttribute('data-editing', A)                      // 面板没关、没存
    expect(await draftBodies(page, 'fb')).toEqual([
      { text: `${X2}后又回落`, atoms: [{ s: 0, e: X2.length }], exits: [] },
      { text: `价格${X}了又${X2}`, atoms: [{ s: second.length + 1, e: second.length + 1 + X2.length }], exits: [] },
      { text: `${X}不算`, atoms: [], exits: [{ s: 0, e: X.length }] },
    ])
    expect(await focusAt(page)).toEqual({ tid: 'feedback-note', line: 0, s: X2.length, e: X2.length })
    await saved(page)
    let st = (await stored()).state
    expect(namesOf(st)).toContain(X2)
    expect(namesOf(st)).not.toContain(X)
    expect(bodiesOf(recOf(st, B))).toEqual([[{ atom: X2 }, '后又回落']])
    // 存反馈:不问 all / only this,面板关掉
    await page.keyboard.press('Enter')
    await expect(panel(page)).toHaveCount(0)
    await saved(page)
    st = (await stored()).state
    expect(bodiesOf(recOf(st, A))).toEqual([[{ atom: X2 }, '后又回落'], [`价格${X}了又`, { atom: X2 }], [{ exit: X }, '不算']])
    expect(recOf(st, A).lines[0].issue).toBe(SHARED)
    expect(bodiesOf(recOf(st, B))).toEqual([[{ atom: X2 }, '后又回落']])
    expect(namesOf(st)).not.toContain(X)                                              // 没有按旧名另建
  })

  test('2. Esc 取消不存、焦点回原行;改名后 undo:存下的与草稿都换回,又打的字还在;改名后取消反馈:特征仍是新名字', async ({ page }) => {
    await openCompare(page, plan.dates[plan.days[0]])
    await feedbackTab(page)
    await editIn(page, X2, A)
    await caret(page, 'feedback-note', X2.length, 0)
    const before = await draftBodies(page, 'fb')
    const was = (await stored()).state
    await renameFromGroup(page, X2, '随便', 'Escape')
    await expect(panel(page)).toHaveAttribute('data-editing', A)
    expect(await draftBodies(page, 'fb')).toEqual(before)
    expect(await focusAt(page)).toEqual({ tid: 'feedback-note', line: 0, s: X2.length, e: X2.length })
    await saved(page)
    expect((await stored()).state).toEqual(was)
    // 改名成 X3,之后在第二行末尾接着打字,再点页头撤销那一行的 undo
    const X3 = '一路下跌'
    await renameFromGroup(page, X2, X3)
    expect((await draftBodies(page, 'fb'))[0].text).toBe(`${X3}后又回落`)
    const second = (await draftBodies(page, 'fb'))[1].text
    await caret(page, 'feedback-note', second.length, 1)
    await page.keyboard.type('吧')
    await saved(page)
    const undo = page.getByTestId('notice-to-text-undo')
    await expect(undo).toBeEnabled()
    await undo.click()
    await expect(panel(page)).toHaveAttribute('data-editing', A)                      // 点 undo 面板不关
    const back = await draftBodies(page, 'fb')
    expect(back.map(l => l.text)).toEqual([`${X2}后又回落`, `价格${X}了又${X2}吧`, `${X}不算`])
    await saved(page)
    let st = (await stored()).state
    expect(namesOf(st)).toContain(X2)
    expect(bodiesOf(recOf(st, B))).toEqual([[{ atom: X2 }, '后又回落']])
    // 改名后取消这条反馈(Esc 关面板,不存):特征仍是新名字
    await renameFromGroup(page, X2, X3)
    await caret(page, 'feedback-note', 0, 0)
    await page.keyboard.press('Escape')
    await expect(panel(page)).toHaveCount(0)
    await saved(page)
    st = (await stored()).state
    expect(namesOf(st)).toContain(X3)
    expect(bodiesOf(recOf(st, A))[0]).toEqual([{ atom: X3 }, '后又回落'])
  })

  test('3. 草稿开着时打已有的名字:merge 灰、悬停写先存或关掉;all to text 照旧灰', async ({ page }) => {
    const X3 = '一路下跌'
    await openCompare(page, plan.dates[plan.days[1]])
    await feedbackTab(page)
    await editIn(page, X3, B)
    const g = group(page, `feature:${X3}`)
    await g.getByTestId('feedback-group-rename').click()
    await g.getByTestId('rename-input').fill(Z)
    const merge = g.getByTestId('merge-apply')
    await expect(merge).toBeDisabled()
    await expect(merge).toHaveCSS('color', GRAY)
    await expect(merge).toHaveAttribute('title', /^save or close first: the feedback panel \(its draft was taken from the words saved when it opened and does not follow this change; only a rename does\)/)
    await expect(g.getByTestId('feedback-group-to-text')).toBeDisabled()
    await g.getByTestId('rename-input').press('Escape')
    await expect(panel(page)).toHaveAttribute('data-editing', B)
    await page.keyboard.press('Escape')
    await expect(panel(page)).toHaveCount(0)
  })

  test('4. 样本 note 有没存的改动、反馈面板又开着:改名后两样都换', async ({ page }) => {
    const X3 = '一路下跌', X4 = '阴跌回落'
    await openCompare(page, plan.dates[plan.days[1]])
    await page.evaluate(x => (window as any).__e2e.ann().selectSample(x), S)
    await page.getByTestId('annotation-tab-selection').click()
    await expect(page.getByTestId('sample-panel')).toBeVisible()
    await caret(page, 'sample-note', `回踩${X3}`.length, 0)
    await page.keyboard.type('了')
    await expect.poll(() => page.evaluate(() => (window as any).__e2e.sn().dirty)).toBe(true)
    await feedbackTab(page)
    await editIn(page, X3, B)
    const arranged = await page.evaluate(() => {
      const e2e = (window as any).__e2e
      return { sample: e2e.ann().selectedSampleId, dirty: e2e.sn().dirty }
    })
    expect(arranged).toEqual({ sample: S, dirty: true })
    await renameFromGroup(page, X3, X4)
    expect((await draftBodies(page, 'fb'))[0].text).toBe(`${X4}后又回落`)
    expect(await draftBodies(page, 'sn')).toEqual([{ text: `回踩${X4}了`, atoms: [{ s: 2, e: 2 + X4.length }], exits: [] }])
    await saved(page)
    await page.keyboard.press('Escape')
    await expect(panel(page)).toHaveCount(0)
  })

  test('5. 正写着 pattern 定义时去 features 页改名:先存下的那份和改名不打架,定义里最后只有新名字', async ({ page }) => {
    const X4 = '阴跌回落', X5 = '回落阴跌了'
    await openCompare(page, plan.dates[plan.days[1]])
    await page.getByTestId('annotation-tab-pattern').click()
    await expect(page.getByTestId('pattern-definition')).toBeVisible()
    await caret(page, 'pattern-definition-note', `先${X4}再突破`.length, 0)
    await page.keyboard.type('吧')
    await page.getByTestId('annotation-tab-features').click()                        // 焦点离开:定义先存
    const block = page.getByTestId(`feature-${X4}`)
    await block.getByTestId('rename').click()
    await block.getByTestId('rename-input').fill(X5)
    await block.getByTestId('rename-confirm').click()
    await saved(page)
    const p = (await stored()).state.patterns.find((x: any) => x.name === PATTERN)
    expect([p.definition, p.definition_lines]).toEqual([`先${X5}再突破吧`, [{ body: ['先', { atom: X5 }, '再突破吧'] }]])
    expect(JSON.stringify(p)).not.toContain(X4)
    await page.getByTestId('annotation-tab-pattern').click()
    await expect.poll(() => page.evaluate(() =>
      (document.querySelector('[data-testid="pattern-definition-note"]') as HTMLTextAreaElement).value)).toBe(`先${X5}再突破吧`)
  })

  test('6. 面板开着时翻到 features 页点 rename 改名:面板不关、草稿跟着换、焦点回原行', async ({ page }) => {
    const X5 = '回落阴跌了', X6 = '阴跌'
    await openCompare(page, plan.dates[plan.days[0]])
    await feedbackTab(page)
    await editIn(page, X5, A)
    await caret(page, 'feedback-note', X5.length, 0)
    await page.getByTestId('annotation-tab-features').click()
    await expect(panel(page)).toHaveAttribute('data-editing', A)                      // 翻页签面板不关
    const block = page.getByTestId(`feature-${X5}`)
    await block.getByTestId('rename').click()
    await expect(panel(page)).toHaveAttribute('data-editing', A)
    const input = block.getByTestId('rename-input')
    await expect(input).toBeFocused()
    await input.fill(X6)
    await input.press('Enter')
    await expect(page.getByTestId('rename-row')).toHaveCount(0)
    await expect(panel(page)).toHaveAttribute('data-editing', A)
    expect((await draftBodies(page, 'fb'))[0]).toEqual({ text: `${X6}后又回落`, atoms: [{ s: 0, e: X6.length }], exits: [] })
    expect(await focusAt(page)).toEqual({ tid: 'feedback-note', line: 0, s: X6.length, e: X6.length })
    await saved(page)
    expect(namesOf((await stored()).state)).toContain(X6)
    await page.keyboard.press('Escape')
    await expect(panel(page)).toHaveCount(0)
  })

  test('7. 面板开着、写到一半时去 features 页新建特征、写它的定义:面板不关,没存的字还在', async ({ page }) => {
    const NEW = '高点出货'
    await openCompare(page, plan.dates[plan.days[0]])
    await feedbackTab(page)
    await editIn(page, '阴跌', A)
    await caret(page, 'feedback-note', 0, 0)
    await page.keyboard.type('没存的字')
    const typed = await draftBodies(page, 'fb')
    expect(typed[0].text).toMatch(/^没存的字/)
    await page.getByTestId('annotation-tab-features').click()
    await page.getByTestId('feature-new-name').click()
    await expect(panel(page)).toHaveAttribute('data-editing', A)
    await page.keyboard.type(NEW)
    await page.getByTestId('feature-new-create').click()
    const def = page.getByTestId(`feature-${NEW}`).getByTestId('definition-input')
    await expect(def).toBeFocused()
    await def.click()
    await page.keyboard.type('冲高之后放量下跌')
    const side = (await page.getByTestId('annotation-sidebar').boundingBox())!
    await page.mouse.click(side.x + side.width / 2, side.y + side.height - 8)           // 点栏里的空白:离开定义那一格就存
    await saved(page)
    await expect(panel(page)).toHaveAttribute('data-editing', A)
    expect((await stored()).state.features.find((f: any) => f.name === NEW)).toMatchObject({ definition: '冲高之后放量下跌' })
    await page.getByTestId(`feature-${NEW}`).getByTestId('feature-collapse').click()
    await expect(panel(page)).toHaveAttribute('data-editing', A)
    expect(await draftBodies(page, 'fb')).toEqual(typed)
    // 别的页、图上也一样;不要了按 Esc
    await page.getByTestId('annotation-tab-pattern').click()
    await page.mouse.click(side.x + side.width / 2, side.y + side.height - 8)
    await page.waitForTimeout(200)
    await expect(panel(page)).toHaveAttribute('data-editing', A)
    await page.keyboard.press('Escape')
    await expect(panel(page)).toHaveCount(0)
  })
})
