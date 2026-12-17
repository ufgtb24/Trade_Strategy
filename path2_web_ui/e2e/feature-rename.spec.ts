import { test, expect, type Page, type TestInfo } from '@playwright/test'
import { copyFileSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { REPO, routeTo, startBackend, stopBackend, type Backend } from './annotateHelpers'

/**
 * 特征改名一次改全(`.scratch/feature-unification/spec.md` 第 6 节「改名一次改全」「只换主动引用里面的字」「改名前报两个数」,
 * 第 13 节「把『稳定』改名『企稳』」一行;票 15)。临时后端加临时标注目录(例子标注 annotation_grouping_v1 打底),
 * 股票 CRNC,在 annotate 下做;写只写在临时标注目录里。
 *
 * 预置(经后端保存接口写,和页面同一个校验):特征「稳定」(有一个框)、「出货」(定义「高位不稳定的出货」);W底 的两条
 * 反馈 A、B 共享一行「没有真的{稳定}」(A 另有一行没标的「价格稳定了」、一行退出了的「稳定不算」);正样本 S「回踩{稳定}」;
 * 盲看标记 BL「像{稳定}，又稳定」。
 *
 * 覆盖(串行,后一条用前一条存下的):
 * 1. 侧栏「稳定」那一组的 rename:确认里 feedback 2 · samples 1 · blind_kept 1 · unmarked 3 · fixed 2,mark_first 1(截图
 *    rename-confirm.png);改成「企稳」confirm:一批存完、后端没拒;A、B 共享的一行都成了「没有真的{企稳}」、note 重连,
 *    没标的「价格稳定了」、退出的那一处、出货的定义、盲看标记逐字不变;框跟着显示新名(特征页那一块叫企稳、box×1);
 *    侧栏定位到「企稳」那一组;页头撤销那一行 rename 稳定 → 企稳 places 3(截图 rename-notice.png);undo:各处逐字恢复、特征名回到
 *    「稳定」。
 * 2. 特征页的 rename 打开同一块;按下 mark_first 后数变成 feedback 3 · unmarked 2(截图 rename-features-page.png);confirm:
 *    「价格稳定了」也成了「价格{企稳}了」;undo 后逐字恢复。
 * 3. 改成已有的名字「出货」:换成合并的预览(没有 confirm),Enter 不并;cancel 收回,什么都不存(合并本身见
 *    e2e/feature-merge.spec.ts)。
 *
 * 环境变量 PATH2_E2E_SHOTS 给了目录时,截图另复制一份到那里(给人过目)。
 */

const SYMBOL = 'CRNC'
const PATTERN = 'W底'
const APP = 'new_step'
const GROUPING = join(REPO, 'tests/path2_web/fixtures/annotation_grouping_v1/batches')
const STABLE = 'w-e2e-81', DIST = 'w-e2e-82', BOX = 'b-e2e-80'
const A = 'f-e2e-83', B = 'f-e2e-84', S = 's-e2e-85', BL = 'f-e2e-86'
const SHARED = 'i-e2e-87'

let backend: Backend | null = null
let dates: string[] = []

const textOf = (body: any[]) => body.map(e => (typeof e === 'string' ? e : e.atom ?? e.exit)).join('')
const annOf = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.ann()[key], k)
const group = (page: Page, key: string) => page.locator(`[data-testid="feedback-group"][data-key="${key}"]`)
const featureBlock = (page: Page, name: string) => page.locator(`[data-testid="feature-${name}"]`)
const counts = (row: ReturnType<Page['locator']>) =>
  row.locator('[data-testid="rename-feedback"], [data-testid="rename-samples"], [data-testid="rename-blind-kept"], '
    + '[data-testid="rename-unmarked"], [data-testid="rename-fixed"]')

async function stored(): Promise<any> {
  return (await (await fetch(`${backend!.base}/annotations`)).json())
}
const recOf = (st: any, id: string) => st.charts.flatMap((c: any) => [...(c.feedback ?? []), ...c.samples]).find((x: any) => x.id === id)
const featureOf = (st: any, id: string) => st.features.find((f: any) => f.id === id)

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

/** 预置时各条记录与两个特征的样子(之后各条比它) */
let before: any = null
const IDS = [A, B, S, BL]

test.use({ viewport: { width: 2560, height: 1440 } })

test.describe('特征改名一次改全(CRNC,annotate)', () => {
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
      { kind: 'feature', id: DIST, base: null, value: { id: DIST, name: '出货', definition: '高位不稳定的出货' } },
      { kind: 'box', id: BOX, base: null, value: { id: BOX, symbol: SYMBOL, feature: STABLE, start: at(40), end: at(38) } },
      seed(A, at(30), [{ body: ['没有真的', { atom: '稳定' }], issue: SHARED }, { body: ['价格稳定了'] },
                       { body: [{ exit: '稳定' }, '不算'] }]),
      seed(B, at(25), [{ body: ['没有真的', { atom: '稳定' }], issue: SHARED }]),
      { kind: 'sample', id: S, base: null, value: { id: S, symbol: SYMBOL, date: at(20), pattern: PATTERN, judgment: 'pos',
        members: [], note: '回踩稳定', lines: [{ body: ['回踩', { atom: '稳定' }] }] } },
      seed(BL, at(15), [{ body: ['像', { atom: '稳定' }, '，又稳定'] }], { source: 'random', answer: 'neg', reference: undefined }),
    ])
    before = (await stored()).state
  })
  test.afterAll(() => { stopBackend(backend); backend = null })

  test('侧栏组头的 rename:报两个数;改名一批存完,只换主动引用里的字;框跟着显示新名;undo 逐字恢复', async ({ page }, testInfo) => {
    await open(page)
    await page.getByTestId('annotation-tab-feedback').click()
    const g = group(page, 'feature:稳定')
    await g.getByTestId('feedback-group-rename').click()
    const row = g.getByTestId('rename-row')
    await expect(counts(row)).toHaveText(['feedback 2', 'samples 1', 'blind_kept 1', 'unmarked 3', 'fixed 2'])
    await expect(row.getByTestId('rename-mark-first')).toHaveText('mark_first 1')
    await row.getByTestId('rename-input').fill('企稳')
    await shot(page, testInfo, 'feedback-page', 'rename-confirm.png')
    await row.getByTestId('rename-confirm').click()
    await saved(page)
    const st = (await stored()).state
    expect(featureOf(st, STABLE)).toEqual({ id: STABLE, name: '企稳' })
    expect(recOf(st, A).lines).toEqual([{ body: ['没有真的', { atom: '企稳' }], issue: SHARED }, { body: ['价格稳定了'] },
                                       { body: [{ exit: '稳定' }, '不算'] }])
    expect(recOf(st, A).note).toBe('没有真的企稳\n价格稳定了\n稳定不算')
    expect(recOf(st, B).lines).toEqual([{ body: ['没有真的', { atom: '企稳' }], issue: SHARED }])
    expect(recOf(st, S).note).toBe('回踩企稳')
    expect(recOf(st, BL)).toEqual(recOf(before, BL))
    expect(featureOf(st, DIST)).toEqual(featureOf(before, DIST))
    await expect(group(page, 'feature:企稳')).toHaveAttribute('data-located', 'true')
    await expect(group(page, 'feature:稳定')).toHaveCount(0)
    const note = page.getByTestId('notice-to-text')
    await expect(note.getByTestId('notice-to-text-kind')).toHaveText('rename')
    await expect(note.getByTestId('notice-to-text-atom')).toHaveText('稳定')
    await expect(note.getByTestId('notice-to-text-to')).toHaveText('企稳')
    await expect(note.getByTestId('notice-to-text-places')).toHaveText('places 3')
    await shot(page, testInfo, 'notice-to-text', 'rename-notice.png')
    await page.getByTestId('annotation-tab-features').click()
    await expect(featureBlock(page, '企稳').getByTestId('usage')).toHaveText('box×1 · attr×0')
    // undo:各处逐字恢复,特征名回到原来的
    await note.getByTestId('notice-to-text-undo').click()
    await saved(page)
    const back = (await stored()).state
    for (const id of IDS) expect(recOf(back, id), id).toEqual(recOf(before, id))
    expect(featureOf(back, STABLE)).toEqual(featureOf(before, STABLE))
    await expect(featureBlock(page, '稳定')).toHaveCount(1)
  })

  test('特征页的 rename 是同一块:mark_first 先把能标的标上,数跟着变;confirm 后那一处也换;undo 逐字恢复', async ({ page }, testInfo) => {
    await open(page)
    await page.getByTestId('annotation-tab-features').click()
    await featureBlock(page, '稳定').getByTestId('rename').click()
    const row = featureBlock(page, '稳定').getByTestId('rename-row')
    await expect(counts(row)).toHaveText(['feedback 2', 'samples 1', 'blind_kept 1', 'unmarked 3', 'fixed 2'])
    await row.getByTestId('rename-mark-first').click()
    await expect(row.getByTestId('rename-mark-first')).toHaveAttribute('data-on', 'true')
    await expect(counts(row)).toHaveText(['feedback 3', 'samples 1', 'blind_kept 1', 'unmarked 2', 'fixed 2'])
    await row.getByTestId('rename-input').fill('企稳')
    await shot(page, testInfo, 'features-panel', 'rename-features-page.png')
    await row.getByTestId('rename-confirm').click()
    await saved(page)
    let st = (await stored()).state
    expect(recOf(st, A).lines[1]).toEqual({ body: ['价格', { atom: '企稳' }, '了'] })
    expect(recOf(st, A).note).toBe('没有真的企稳\n价格企稳了\n稳定不算')
    expect(recOf(st, BL)).toEqual(recOf(before, BL))
    expect(featureOf(st, DIST)).toEqual(featureOf(before, DIST))
    await expect(page.getByTestId('notice-to-text-places')).toHaveText('places 4')
    await page.getByTestId('notice-to-text-undo').click()
    await saved(page)
    st = (await stored()).state
    for (const id of IDS) expect(recOf(st, id), id).toEqual(recOf(before, id))
    expect(featureOf(st, STABLE)).toEqual(featureOf(before, STABLE))
  })

  test('改成已有的名字:换成合并的预览,Enter 不并,cancel 什么都不存', async ({ page }) => {
    const n0 = readdirSync(join(backend!.root, 'annotations')).length
    await open(page)
    await page.getByTestId('annotation-tab-features').click()
    await featureBlock(page, '稳定').getByTestId('rename').click()
    const row = featureBlock(page, '稳定').getByTestId('rename-row')
    await row.getByTestId('rename-input').fill('出货')
    await expect(row.getByTestId('merge-preview')).toBeVisible()
    await expect(row.getByTestId('merge-into')).toContainText('出货')
    await expect(row.getByTestId('rename-confirm')).toHaveCount(0)
    await row.getByTestId('rename-input').press('Enter')
    await expect(row.getByTestId('merge-preview')).toBeVisible()
    await row.getByTestId('merge-cancel').click()
    await expect(featureBlock(page, '稳定').getByTestId('rename-row')).toHaveCount(0)
    await saved(page)
    expect(readdirSync(join(backend!.root, 'annotations')).length).toBe(n0)
  })
})
