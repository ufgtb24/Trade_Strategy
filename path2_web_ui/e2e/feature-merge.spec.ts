import { test, expect, type Locator, type Page, type TestInfo } from '@playwright/test'
import { copyFileSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { REPO, routeTo, startBackend, stopBackend, type Backend } from './annotateHelpers'

/**
 * 合并带上主动引用;写着旧名的引用照记录认(`.scratch/feature-unification/spec.md` 第 6 节「改成已有的名字就是合并」「写着
 * 旧名的残留主动引用照改名记录认」「名字被再用时让它看得见」,第 13 节动作表里合并、盲看标记、亲手标旧名各行;票 16)。
 * 临时后端加临时标注目录(例子标注 annotation_grouping_v1 打底),股票 CRNC,在 annotate 下做;写只写在临时标注目录里。
 *
 * 预置(经后端保存接口写,和页面同一个校验):
 * - 「连续阴线」(定义「三根以上阴线」):反馈 A「又是{连续阴线}」、正样本 S「回踩{连续阴线}」、盲看标记 BL1「像{连续阴线}」;
 * - 「持续阴跌」(定义「一路往下」,有一个框):反馈 B「{持续阴跌}」;
 * - 「稳定」改名「企稳」之后,预置还写着旧名的反馈 C「没有真的{稳定}」、正样本 S3「回踩{稳定}」和盲看标记 BL2「看着{稳定}」;
 * - 「震荡」先后是两个特征的名字(都已改名),「大阴线」建了又删:反馈 D「{震荡}和{大阴线}」;
 * - 空着 note 的正样本 S2(亲手标旧名那一条用)。
 *
 * 覆盖(串行,后一条用前一条存下的):
 * 1. 特征页把「连续阴线」改名成已有的「持续阴跌」:换成合并的预览,两边的框、属性、主动引用数对,Enter 不并;点 merge:
 *    并成一个,A、S 里的字换成{持续阴跌},BL1 不动、从此没接上(不新建「连续阴线」);名字历史列得出「连续阴线并进了持续阴跌」
 *    (后端从页面写的那一批认出);对照窗里持续阴跌只有 A、B、S 三处(BL1 不算进去);刷新后从特征页 unmerge:各处逐字恢复,「连续阴线」连同定义回来。截图 merge-preview.png、
 *    merge-notice.png。
 * 2. 没有新建「稳定」;C 算在「企稳」那一组、行上标 former_name,组头下 to current 2(C、S3);S3 的 note 里那处标出旧名;对照窗里
 *    盲看标记那一处标出旧名;点 to current:C、S3 成了{企稳},old 没了,BL2 不动。截图 old-name-sidebar.png、
 *    old-name-editor.png、old-name-peek.png。
 * 3. D:「震荡」说不准、「大阴线」只被已删的特征叫过,都显示没接上,存过之后也不新建。
 * 4. 在 S2 的 note 里亲手标「稳定」:选中时先告知 reuse;to feature 先出二选一,use 换成{企稳};再标一个「稳定」选 new:存后多一个
 *    新的「稳定」,BL2 改算它(现名优先,从合并预览的数看出)。截图 former-choice.png。
 *
 * 环境变量 PATH2_E2E_SHOTS 给了目录时,截图另复制一份到那里(给人过目)。
 */

const SYMBOL = 'CRNC'
const PATTERN = 'W底'
const APP = 'new_step'
const GROUPING = join(REPO, 'tests/path2_web/fixtures/annotation_grouping_v1/batches')
const LIAN = 'w-e2e-81', CHI = 'w-e2e-82', QI = 'w-e2e-83', HP1 = 'w-e2e-90', HP2 = 'w-e2e-91', DY = 'w-e2e-94'
const BOX = 'b-e2e-80'
const A = 'f-e2e-84', B = 'f-e2e-85', S = 's-e2e-86', BL1 = 'f-e2e-87', C = 'f-e2e-88', BL2 = 'f-e2e-89', D = 'f-e2e-92'
const S2 = 's-e2e-93', S3 = 's-e2e-95'

let backend: Backend | null = null
let dates: string[] = []

const textOf = (body: any[]) => body.map(e => (typeof e === 'string' ? e : e.atom ?? e.exit)).join('')
const annOf = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.ann()[key], k)
const group = (page: Page, key: string) => page.locator(`[data-testid="feedback-group"][data-key="${key}"]`)
const featureBlock = (page: Page, name: string) => page.locator(`[data-testid="feature-${name}"]`)
const smp = (page: Page) => page.getByTestId('sample-panel')

async function stored(): Promise<any> {
  return (await (await fetch(`${backend!.base}/annotations`)).json())
}
const recOf = (st: any, id: string) => st.charts.flatMap((c: any) => [...(c.feedback ?? []), ...c.samples]).find((x: any) => x.id === id)
const featureOf = (st: any, id: string) => st.features.find((f: any) => f.id === id)
const names = (st: any) => st.features.map((f: any) => f.name)
const files = () => readdirSync(join(backend!.root, 'annotations')).length

async function saved(page: Page) {
  await expect.poll(() => page.evaluate(() => (window as any).__e2e.ann().flushed().then(() => true))).toBe(true)
  expect(await annOf(page, 'saveError')).toBeNull()
}

async function shot(page: Page, testInfo: TestInfo, target: Locator, name: string) {
  const path = testInfo.outputPath(name)
  await target.screenshot({ path, scale: 'device' })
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
const revOf = async (kind: string, id: string) => (await stored()).revs[kind][id]
const feature = (id: string, name: string, definition?: string, base: string | null = null) =>
  ({ kind: 'feature', id, base, value: { id, name, ...(definition ? { definition } : {}) } })

/** 一条一行一行写的反馈(note 由 lines 派生;新建必带的基准 event 起止只取个合规的形状)。 */
function seed(id: string, day: string, lines: any[], extra: Record<string, unknown> = {}) {
  return { kind: 'feedback', id, base: null, value: {
    id, symbol: SYMBOL, pattern: PATTERN, app_id: APP, app_ver: 'v0', source: 'picked', start: day, end: day, target: 'point',
    reference: { node: 'step', spans: [[day, day]] }, note: lines.map(l => textOf(l.body)).join('\n'), lines, ...extra } }
}
const blind = (id: string, day: string, lines: any[]) =>
  seed(id, day, lines, { source: 'random', answer: 'neg', reference: undefined })
function sample(id: string, day: string, lines: any[] | null) {
  return { kind: 'sample', id, base: null, value: { id, symbol: SYMBOL, date: day, pattern: PATTERN, judgment: 'pos', members: [],
    ...(lines ? { note: lines.map(l => textOf(l.body)).join('\n'), lines } : {}) } }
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

/** 预置时的样子(之后比它) */
let before: any = null

test.use({ viewport: { width: 2560, height: 1440 } })

test.describe('合并带上主动引用;写着旧名的引用(CRNC,annotate)', () => {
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
      feature(LIAN, '连续阴线', '三根以上阴线'), feature(CHI, '持续阴跌', '一路往下'), feature(QI, '稳定'),
      feature(HP1, '震荡'), feature(DY, '大阴线'),
      { kind: 'box', id: BOX, base: null, value: { id: BOX, symbol: SYMBOL, feature: CHI, start: at(40), end: at(38) } },
      seed(A, at(30), [{ body: ['又是', { atom: '连续阴线' }] }]),
      seed(B, at(28), [{ body: [{ atom: '持续阴跌' }] }]),
      sample(S, at(20), [{ body: ['回踩', { atom: '连续阴线' }] }]),
      blind(BL1, at(18), [{ body: ['像', { atom: '连续阴线' }] }]),
      sample(S2, at(12), null),
    ])
    await postOps(backend, [feature(QI, '企稳', undefined, await revOf('feature', QI)),
                            feature(HP1, '箱体', undefined, await revOf('feature', HP1))])
    await postOps(backend, [feature(HP2, '震荡'), { kind: 'feature', id: DY, base: await revOf('feature', DY), value: null }])
    await postOps(backend, [feature(HP2, '平台', undefined, await revOf('feature', HP2))])
    await postOps(backend, [
      seed(C, at(26), [{ body: ['没有真的', { atom: '稳定' }] }]),
      blind(BL2, at(16), [{ body: ['看着', { atom: '稳定' }] }]),
      sample(S3, at(14), [{ body: ['回踩', { atom: '稳定' }] }]),
      seed(D, at(24), [{ body: [{ atom: '震荡' }, '和', { atom: '大阴线' }] }]),
    ])
    before = (await stored()).state
  })
  test.afterAll(() => { stopBackend(backend); backend = null })

  test('改名成已有的名字是合并:预览两边的数;并后原话里的字换掉、盲看标记没接上;名字历史认出并进了谁;刷新后拆回逐字恢复',
    async ({ page }, testInfo) => {
      await open(page)
      await page.getByTestId('annotation-tab-features').click()
      await featureBlock(page, '连续阴线').getByTestId('rename').click()
      const row = featureBlock(page, '连续阴线').getByTestId('rename-row')
      await row.getByTestId('rename-input').fill('持续阴跌')
      const pv = row.getByTestId('merge-preview')
      await expect(pv.getByTestId('merge-from-boxes')).toHaveText('box×0 · attr×0')
      await expect(pv.getByTestId('merge-from-marked')).toHaveText('marked×3')
      await expect(pv.getByTestId('merge-from-blind')).toHaveText('blind_kept×1')
      await expect(pv.getByTestId('merge-into-boxes')).toHaveText('box×1 · attr×0')
      await expect(pv.getByTestId('merge-into-marked')).toHaveText('marked×1')
      await expect(row.getByTestId('rename-confirm')).toHaveCount(0)
      const n0 = files()
      await row.getByTestId('rename-input').press('Enter')
      await saved(page)
      expect(files()).toBe(n0)
      await shot(page, testInfo, featureBlock(page, '连续阴线'), 'merge-preview.png')
      await pv.getByTestId('merge-apply').click()
      await saved(page)
      const r = await stored()
      const st = r.state
      expect(featureOf(st, LIAN)).toBeUndefined()
      expect(featureOf(st, CHI)).toEqual(featureOf(before, CHI))
      expect(recOf(st, A).lines).toEqual([{ body: ['又是', { atom: '持续阴跌' }] }])
      expect(recOf(st, A).note).toBe('又是持续阴跌')
      expect(recOf(st, S).lines).toEqual([{ body: ['回踩', { atom: '持续阴跌' }] }])
      expect(recOf(st, BL1)).toEqual(recOf(before, BL1))
      expect(names(st)).not.toContain('连续阴线')
      expect(r.name_history.features).toContainEqual({ id: LIAN, former_names: ['连续阴线'], deleted: true, survivor: CHI })
      const [m] = r.merges.filter((x: any) => x.feature.id === LIAN)
      expect(m.into).toBe(CHI)
      expect(m.texts.map((t: any) => t.id).sort()).toEqual([A, S].sort())
      const note = page.getByTestId('notice-merge')
      await expect(note.getByTestId('notice-merge-from')).toHaveText('连续阴线')
      await expect(note.getByTestId('notice-merge-into')).toHaveText('持续阴跌')
      await expect(note.getByTestId('notice-merge-places')).toHaveText('places 2')
      await shot(page, testInfo, note, 'merge-notice.png')
      // 盲看标记 BL1 写着的{连续阴线}不认成持续阴跌:它那几处只有 A、B、S
      await page.getByTestId('annotation-tab-feedback').click()
      await group(page, 'feature:持续阴跌').getByTestId('feedback-group-peek').click()
      await expect(page.getByTestId('peek-count')).toHaveText(/\/3$/)
      await page.getByTestId('peek-close').click()

      // 刷新后从特征页拆回
      await open(page)
      await page.getByTestId('annotation-tab-features').click()
      const merged = featureBlock(page, '持续阴跌').getByTestId('merged-连续阴线')
      await expect(merged.getByTestId('merged-places')).toHaveText('places 2')
      await merged.getByTestId('unmerge').click()
      await saved(page)
      const back = (await stored()).state
      for (const id of [A, B, S, BL1]) expect(recOf(back, id), id).toEqual(recOf(before, id))
      expect(featureOf(back, LIAN)).toEqual(featureOf(before, LIAN))
      await expect(featureBlock(page, '连续阴线')).toHaveCount(1)
    })

  test('写着旧名{稳定}的反馈:不新建、算在企稳上并标 former_name;对照窗里盲看标记那处标出旧名;to current 换成现名', async ({ page }, testInfo) => {
    await open(page)
    expect(names((await stored()).state)).not.toContain('稳定')
    await page.getByTestId('annotation-tab-feedback').click()
    const g = group(page, 'feature:企稳')
    const rowC = g.locator(`[data-testid="feedback-row"][data-id="${C}"]`)
    await expect(rowC.getByTestId('feedback-row-former')).toHaveText('former_name')
    await expect(g.getByTestId('feedback-group-to-current')).toHaveText('to current 2')
    await shot(page, testInfo, g, 'old-name-sidebar.png')
    // 样本 S3 的 note 里那个{稳定}标出旧名(原子虚线框),认到企稳
    await page.evaluate(x => (window as any).__e2e.ann().selectSample(x), S3)
    await page.getByTestId('annotation-tab-selection').click()
    const feat = smp(page).locator('[data-testid="sample-feature"][data-former="true"]')
    await expect(feat).toHaveAttribute('data-feature', '企稳')
    await expect(feat).toHaveText('稳定')
    await shot(page, testInfo, smp(page).getByTestId('sample-lines'), 'old-name-editor.png')
    await page.getByTestId('annotation-tab-feedback').click()
    // 对照窗:翻到盲看标记那一处,{稳定} 标出旧名
    await g.getByTestId('feedback-group-peek').click()
    const peek = page.getByTestId('peek')
    await expect(peek).toBeVisible()
    for (let k = 0; k < 3 && (await peek.getByTestId('peek-meta').getAttribute('data-kind')) !== 'blind'; k++) {
      await peek.getByTestId('peek-next').click()
    }
    await expect(peek.getByTestId('peek-meta')).toHaveAttribute('data-kind', 'blind')
    const atom = peek.locator('[data-testid="peek-body-atom"]')
    await expect(atom).toHaveAttribute('data-link', 'former')
    await expect(atom).toHaveAttribute('title', /^old name: these words are an earlier name of a 特征 that is now called 企稳/)
    await shot(page, testInfo, peek, 'old-name-peek.png')
    await peek.getByTestId('peek-close').click()
    // to current
    await g.getByTestId('feedback-group-to-current').click()
    await saved(page)
    const st = (await stored()).state
    expect(recOf(st, C).lines).toEqual([{ body: ['没有真的', { atom: '企稳' }] }])
    expect(recOf(st, S3).lines).toEqual([{ body: ['回踩', { atom: '企稳' }] }])
    expect(recOf(st, BL2)).toEqual(recOf(before, BL2))
    expect(names(st)).not.toContain('稳定')
    await expect(rowC.getByTestId('feedback-row-former')).toHaveCount(0)
    await expect(g.getByTestId('feedback-group-to-current')).toHaveCount(0)
    await expect(page.getByTestId('notice-to-text-kind')).toHaveText('to current')
  })

  test('说不准的旧名、只被已删特征叫过的名字:没接上,存过之后也不新建、不代认', async ({ page }) => {
    await open(page)
    const st = (await stored()).state
    expect(names(st)).not.toContain('震荡')
    expect(names(st)).not.toContain('大阴线')
    await page.getByTestId('annotation-tab-feedback').click()
    for (const w of ['震荡', '大阴线']) {
      const rename = group(page, `feature:${w}`).getByTestId('feedback-group-rename')
      await expect(rename).toBeDisabled()
      await expect(rename).toHaveAttribute('title', /not connected to any 特征/)
    }
    await group(page, 'feature:震荡').getByTestId('feedback-group-peek').click()
    await expect(page.getByTestId('peek').locator('[data-testid="peek-body-atom"][data-text="震荡"]'))
      .toHaveAttribute('data-link', 'unlinked')
  })

  test('样本 note 里亲手标{稳定}:先告知、二选一;use 换成企稳;new 存后多一个新的稳定,盲看标记改算它', async ({ page }, testInfo) => {
    await open(page)
    await page.evaluate(x => (window as any).__e2e.ann().selectSample(x), S2)
    await page.getByTestId('annotation-tab-selection').click()
    await expect(smp(page)).toBeVisible()
    const ta = smp(page).getByTestId('sample-note').first()
    await ta.click()
    await page.keyboard.type('没有真的稳定')
    const select = (s: number, e: number) => ta.evaluate((el, [s, e]) => {
      const t = el as HTMLTextAreaElement
      t.focus()
      t.setSelectionRange(s, e)
      document.dispatchEvent(new Event('selectionchange'))
    }, [s, e] as const)
    await select(4, 6)
    await expect(smp(page).getByTestId('sample-mark-seen-reuse')).toContainText('words×1')
    await smp(page).getByTestId('sample-mark').click()
    const choice = smp(page).getByTestId('sample-former')
    await expect(choice).toHaveAttribute('data-now', '企稳')
    await shot(page, testInfo, smp(page), 'former-choice.png')
    await choice.getByTestId('sample-former-use').click()
    await expect(ta).toHaveValue('没有真的企稳')
    await ta.press('End')
    await page.keyboard.type('，又稳定')
    await select(8, 10)
    await smp(page).getByTestId('sample-mark').click()
    await choice.getByTestId('sample-former-new').click()
    await ta.press('Enter')
    await saved(page)
    const st = (await stored()).state
    expect(recOf(st, S2).lines).toEqual([{ body: ['没有真的', { atom: '企稳' }, '，又', { atom: '稳定' }] }])
    const made = st.features.filter((f: any) => f.name === '稳定')
    expect(made).toHaveLength(1)
    expect(made[0].id).not.toBe(QI)
    // 现名优先:盲看标记 BL2 的{稳定}改算新的那个(合并预览里它那边 marked×2、blind_kept×1)
    await page.getByTestId('annotation-tab-features').click()
    await featureBlock(page, '稳定').getByTestId('merge-select').selectOption({ label: '企稳' })
    const pv = featureBlock(page, '稳定').getByTestId('merge-preview')
    await expect(pv.getByTestId('merge-from-marked')).toHaveText('marked×2')
    await expect(pv.getByTestId('merge-from-blind')).toHaveText('blind_kept×1')
    await pv.getByTestId('merge-cancel').click()
  })
})
