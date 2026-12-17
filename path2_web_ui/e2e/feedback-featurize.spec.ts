import { test, expect, type Page, type TestInfo } from '@playwright/test'
import { openNotice } from './noticeArea'
import { copyFileSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { REPO, routeTo, startBackend, stopBackend, type Backend } from './annotateHelpers'

/**
 * 特征化(`.scratch/feature-unification/spec.md` 第 4、5、8 节;票 10):保存时补建特征记录、全部特征自动匹配、`all to text`
 * 连同关掉自动匹配、特征页的 `auto_match: false` 与 merge、侧栏组头的 `rename` 能点、升级时的同名提示。临时后端加临时标注
 * 目录(例子标注 annotation_grouping_v1 打底,它的特征「放量」当过属性),股票 CRNC,在 annotate 下做;写只写在临时
 * 标注目录里。
 *
 * 预置(经后端保存接口写,和页面同一个校验;都是旧版里标下的样子,没有给原话里的说法建特征记录):
 * - 「稳定」建好后改名「企稳」(名字历史里「稳定」是它以前的名字);「连续阴线」建好后删掉(只被已删的特征叫过);
 *   两条同名的「平台」(两台机器各建一条的样子);「缩量突破」一条,有框、原话里没人引用;
 * - W底 的两条反馈:F1「平台上{持续阴跌}又{放量}」、F2「{持续阴跌}了」;一个正样本 S1「回踩{稳定}，{平台}」;一条盲看标记
 *   BL「像{连续阴线}{持续阴跌}{大阴线}」。
 *
 * 覆盖(串行,后一条用前一条存下的):
 * 1. 第一次读到:页头通知区 same_name 点开列出「放量 places 1」(只算有框、属性或定义的特征;截图 same-name-notice.png);ok 后
 *    收起,刷新不再出现。
 * 2. 第一次保存(新建一个 pattern):同一批恰好补建「持续阴跌」「大阴线」两条只有名字的特征;写着旧名的「稳定」、只被
 *    已删特征叫过的「连续阴线」、同名两条的「平台」都不建;各条记录的原话和主动引用逐字不变;再存一次不再新增。
 * 3. 新标一个还没有的说法:S1 里打字、选中、点 `to feature`、存,多一条只有名字的特征;只改字再存,不再新增。
 * 4. 特征页:列出全部特征(含只有名字的);有主动引用的(持续阴跌、写着旧名的企稳)和没有的(缩量突破)merge 都能选
 *    (合并带上主动引用,见 e2e/feature-merge.spec.ts);侧栏特征组组头的 rename 能点(特征改名,见 e2e/feature-rename.spec.ts)。
 * 5. `all to text`(持续阴跌):确认行 group 2 · samples 0 · other_patterns 0 · pattern_definition 0 · blind_kept 1 · auto_match → false(截图
 *    all-to-text-confirm.png);confirm
 *    一批存完:F1、F2 里退回普通的字,特征上 auto_match: false,盲看标记原样;S1 里新写的「持续阴跌」没标不画线,亲手标了
 *    才画线;undo:主动引用与开关一起恢复。再退一次:特征页显示 auto_match: false(截图 feature-auto-match-off.png),点了重新
 *    打开,没标的「持续阴跌」又画线。
 *
 * 环境变量 PATH2_E2E_SHOTS 给了目录时,截图另复制一份到那里(给人过目)。
 */

const SYMBOL = 'CRNC'
const PATTERN = 'W底'
const APP = 'new_step'
const GROUPING = join(REPO, 'tests/path2_web/fixtures/annotation_grouping_v1/batches')
const STABLE = 'w-e2e-71', GONE = 'w-e2e-72', PLAT1 = 'w-e2e-73', PLAT2 = 'w-e2e-74', LONE = 'w-e2e-75'
const F1 = 'f-e2e-76', F2 = 'f-e2e-77', S1 = 's-e2e-78', BL = 'f-e2e-79', BOX = 'b-e2e-70'
const DOWN = '持续阴跌'

let backend: Backend | null = null
let dates: string[] = []

const textOf = (body: any[]) => body.map(e => (typeof e === 'string' ? e : e.atom ?? e.exit)).join('')
const annOf = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.ann()[key], k)
const smp = (page: Page) => page.getByTestId('sample-panel')
const group = (page: Page, key: string) => page.locator(`[data-testid="feedback-group"][data-key="${key}"]`)
const featureBlock = (page: Page, name: string) => page.locator(`[data-testid="feature-${name}"]`)
/** 样本面板第 k 行原话现在的样子:字、原子、画线的特征名(连同状态) */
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
const recOf = (st: any, id: string) => st.charts.flatMap((c: any) => [...(c.feedback ?? []), ...c.samples]).find((x: any) => x.id === id)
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
function seed(id: string, day: string, lines: any[], extra: Record<string, unknown> = {}) {
  return { kind: 'feedback', id, base: null, value: {
    id, symbol: SYMBOL, pattern: PATTERN, app_id: APP, app_ver: 'v0', source: 'picked', start: day, end: day, target: 'point',
    reference: { node: 'step', spans: [[day, day]] }, note: lines.map(l => textOf(l.body)).join('\n'), lines, ...extra } }
}

/** 打开 CRNC(annotate),当前 pattern 是 W底。 */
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

async function selectSample(page: Page, id: string) {
  await page.evaluate(x => (window as any).__e2e.ann().selectSample(x), id)
  await page.getByTestId('annotation-tab-selection').click()
  await expect(smp(page)).toBeVisible()
}

/** 样本 S1 末尾另起一行,打 words(不存) */
async function typeNewLine(page: Page, words: string) {
  await selectSample(page, S1)
  const n = (await page.locator('[data-testid="sample-note"]').count())
  await select(page, (await lineState(page, n - 1)).text.length, (await lineState(page, n - 1)).text.length, n - 1)
  await page.keyboard.press('Shift+Enter')
  await page.keyboard.type(words)
  return n
}

test.use({ viewport: { width: 2560, height: 1440 } })

test.describe('特征化(CRNC,annotate)', () => {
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
      { kind: 'feature', id: STABLE, base: null, value: { id: STABLE, name: '稳定' } },
      { kind: 'feature', id: GONE, base: null, value: { id: GONE, name: '连续阴线' } },
      { kind: 'feature', id: PLAT1, base: null, value: { id: PLAT1, name: '平台' } },
      { kind: 'feature', id: PLAT2, base: null, value: { id: PLAT2, name: '平台' } },
      { kind: 'feature', id: LONE, base: null, value: { id: LONE, name: '缩量突破' } },
      { kind: 'box', id: BOX, base: null, value: { id: BOX, symbol: SYMBOL, feature: LONE, start: at(40), end: at(38) } },
    ])
    const revs = (await stored()).revs.feature
    await postOps(backend, [
      { kind: 'feature', id: STABLE, base: revs[STABLE], value: { id: STABLE, name: '企稳' } },
      { kind: 'feature', id: GONE, base: revs[GONE], value: null },
    ])
    await postOps(backend, [
      seed(F1, at(30), [{ body: ['平台上', { atom: DOWN }, '又', { atom: '放量' }] }]),
      seed(F2, at(25), [{ body: [{ atom: DOWN }, '了'] }]),
      { kind: 'sample', id: S1, base: null, value: { id: S1, symbol: SYMBOL, date: at(20), pattern: PATTERN, judgment: 'pos',
        members: [], note: '回踩稳定，平台', lines: [{ body: ['回踩', { atom: '稳定' }, '，', { atom: '平台' }] }] } },
      seed(BL, at(15), [{ body: ['像', { atom: '连续阴线' }, { atom: DOWN }, { atom: '大阴线' }] }],
           { source: 'random', answer: 'neg', reference: undefined }),
    ])
  })
  test.afterAll(() => { stopBackend(backend); backend = null })

  test('第一次读到:same_name 列出已有特征的同名处数;ok 后刷新不再出现', async ({ page }, testInfo) => {
    await open(page)
    const box = page.getByTestId('notice-same-name')
    await expect(box).toBeVisible()
    await expect(page.getByTestId('notice-same-name-chip')).toHaveText('same_name 1 ▾')
    const rows = (await openNotice(page, 'notice-same-name')).getByTestId('notice-same-name-row')
    await expect(rows).toHaveCount(1)
    await expect(rows.getByTestId('notice-same-name-feature')).toHaveText('放量')
    await expect(rows.getByTestId('notice-same-name-places')).toHaveText('places 1')
    await shot(page, testInfo, 'notice-same-name-list', 'same-name-notice.png')
    await box.getByTestId('notice-same-name-ok').click()
    await expect(box).toHaveCount(0)
    await page.reload()
    await expect.poll(() => annOf(page, 'status')).toBe('ready')
    await expect(page.getByTestId('notice-same-name')).toHaveCount(0)
  })

  test('第一次保存:同一批只补建持续阴跌、大阴线;旧名、已删的名字、同名两条都不建;原话不动;再存不再新增', async ({ page }) => {
    const before = (await stored()).state
    await open(page)
    await page.evaluate(() => (window as any).__e2e.ann().setCurrentPattern('临时一'))
    await saved(page)
    const after = (await stored()).state
    const added = after.features.filter((f: any) => !before.features.some((g: any) => g.id === f.id))
    expect(added.map((f: any) => [f.name, Object.keys(f)])).toEqual([[DOWN, ['id', 'name']], ['大阴线', ['id', 'name']]])
    expect(featureNamed(after, '稳定')).toEqual([])
    expect(featureNamed(after, '连续阴线')).toEqual([])
    expect(featureNamed(after, '平台').length).toBe(2)
    for (const id of [F1, F2, S1, BL]) expect(recOf(after, id), id).toEqual(recOf(before, id))
    await page.evaluate(() => (window as any).__e2e.ann().setCurrentPattern('临时二'))
    await saved(page)
    expect((await stored()).state.features.length).toBe(after.features.length)
  })

  test('新标一个还没有的说法:存时多一条只有名字的特征;只改字再存不再新增', async ({ page }) => {
    const n0 = (await stored()).state.features.length
    await open(page)
    const k = await typeNewLine(page, '又缩量横住')
    await select(page, 1, 5, k)
    await smp(page).getByTestId('sample-mark').click()
    await expect.poll(async () => (await lineState(page, k)).atoms).toEqual(['缩量横住'])
    await page.keyboard.press('Enter')
    await saved(page)
    const st = (await stored()).state
    expect(st.features.length).toBe(n0 + 1)
    expect(featureNamed(st, '缩量横住').map((f: any) => Object.keys(f))).toEqual([['id', 'name']])
    await selectSample(page, S1)
    await select(page, 0, 0, k)
    await page.keyboard.type('后来')
    await page.keyboard.press('Enter')
    await saved(page)
    expect((await stored()).state.features.length).toBe(n0 + 1)
  })

  test('特征页列出全部、有没有主动引用的 merge 都能选;侧栏组头的 rename 能点', async ({ page }) => {
    const st = (await stored()).state
    await open(page)
    await page.getByTestId('annotation-tab-features').click()
    await expect(page.locator('[data-testid^="feature-"][data-collapsed]')).toHaveCount(st.features.length)
    for (const name of [DOWN, '企稳', '缩量突破']) {
      await expect(featureBlock(page, name).getByTestId('merge-select')).toBeEnabled()
    }
    await page.getByTestId('annotation-tab-feedback').click()
    const rename = group(page, `feature:${DOWN}`).getByTestId('feedback-group-rename')
    await expect(rename).toBeEnabled()
    await expect(rename).toHaveAttribute('title', /^rename: change the 特征名 of this 特征 everywhere/)
  })

  test('all to text:确认行各类处数;主动引用退回、自动匹配关掉、盲看标记原样;没标的不算、亲手标了才算;undo 一起恢复;特征页重新打开', async ({ page }, testInfo) => {
    const before = (await stored()).state
    const down = featureNamed(before, DOWN)[0]
    await open(page)
    await page.getByTestId('annotation-tab-feedback').click()
    const g = group(page, `feature:${DOWN}`)
    await g.getByTestId('feedback-group-to-text').click()
    const row = g.getByTestId('feedback-to-text-confirm')
    await expect(row.locator('.ann-k')).toHaveText(['group 2', 'samples 0', 'other_patterns 0', 'pattern_definition 0', 'blind_kept 1',
                                                    'auto_match → false'])
    await shot(page, testInfo, 'feedback-page', 'all-to-text-confirm.png')
    await row.getByTestId('feedback-to-text-confirm-btn').click()
    await saved(page)
    let st = (await stored()).state
    expect(recOf(st, F1).lines[0].body).toEqual([`平台上${DOWN}又`, { atom: '放量' }])
    expect(recOf(st, F2).lines[0].body).toEqual([`${DOWN}了`])
    expect(recOf(st, BL)).toEqual(recOf(before, BL))
    expect(st.features.find((f: any) => f.id === down.id)).toEqual({ ...down, auto_match: false })
    await expect(page.getByTestId('notice-to-text-auto-match')).toHaveText('auto_match: false')
    // 之后新写的同样的字:没标不画线,亲手标了才画线(不存)
    const k = await typeNewLine(page, `又${DOWN}`)
    await expect.poll(async () => (await lineState(page, k)).feats).toEqual([])
    await select(page, 1, 1 + DOWN.length, k)
    await smp(page).getByTestId('sample-mark').click()
    await expect.poll(async () => (await lineState(page, k)).feats).toEqual([`${DOWN}:marked`])
    await page.keyboard.press('Escape')
    await page.keyboard.press('Escape')
    await expect.poll(() => page.evaluate(() => (window as any).__e2e.sn().dirty)).toBe(false)
    // undo:主动引用与开关一起恢复
    await page.getByTestId('notice-to-text-undo').click()
    await saved(page)
    st = (await stored()).state
    for (const id of [F1, F2, S1, BL]) expect(recOf(st, id), id).toEqual(recOf(before, id))
    expect(st.features.find((f: any) => f.id === down.id)).toEqual(down)
    // 再退一次,在特征页重新打开:没标的字又画线
    await page.getByTestId('annotation-tab-feedback').click()
    await g.getByTestId('feedback-group-to-text').click()
    await g.getByTestId('feedback-to-text-confirm-btn').click()
    await saved(page)
    await page.getByTestId('notice-to-text-ok').click()
    await page.getByTestId('annotation-tab-features').click()
    const off = featureBlock(page, DOWN).getByTestId('feature-auto-match')
    await expect(off).toHaveText('auto_match: false')
    await shot(page, testInfo, `feature-${DOWN}`, 'feature-auto-match-off.png')
    await off.click()
    await saved(page)
    await expect(off).toHaveCount(0)
    expect((await stored()).state.features.find((f: any) => f.id === down.id)).toEqual(down)
    const k2 = await typeNewLine(page, `又${DOWN}`)
    await expect.poll(async () => (await lineState(page, k2)).feats).toEqual([`${DOWN}:auto_matched`])
  })
})
