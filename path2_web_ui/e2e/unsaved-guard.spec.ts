import { test, expect, type Dialog, type Page } from '@playwright/test'
import { readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { REPO, routeTo, startBackend, stopBackend, type Backend } from './annotateHelpers'
import { openNotice } from './noticeArea'
import { apiBase } from './ports'
import { NEW_STEP_SEED, openSeedChart, smallScanName, useSeedScan } from './smallScan'

/**
 * 刷新页面前,有没存的才由浏览器问一句,没有就一声不吭(src/components/App.vue 的 beforeunload、src/stores/unsaved.ts;每一种
 * 没存的在 tests/stores.unsaved.spec.ts 里逐个走,这里看浏览器真的弹不弹、弹了之后字还在不在)。
 * 1. 反馈面板(compare):打开存过的一条没动——不问,照常刷新;改了字——问,选留下时面板和字都在;点 cancel 放弃了——不问;
 *    再改、按 Enter 存了——不问,刷新后是改过的字。
 * 2. 切法面板:打开没动不问;拨了一天问;点 cancel 放弃了不问。
 * 3. annotate 下焦点还在格里、没离开也没存的:样本 note、pattern 定义、特征定义、框的 note、题的 note——打开(点进去)不问,
 *    打了字问,存了(或离开那一格就存了)不问。
 * 4. 扫描块改过参数、标注这边没有没存的:不问(改动已存进浏览器),刷新后页头照样有 dormant_drafts,restore 装回的就是改过的。
 * 5. 按了 save 却没存成(连不上后端):反馈面板连同写的字又开着、写 not saved,页头 save rejected 说原因;再点 save 存得进去。
 *    这时他已经离开 compare 的,字留在 save rejected 的下拉里。PATH2_E2E_SHOTS 给了目录时另存两张整页图。
 * 页面被点过之后浏览器才肯问,所以每次刷新前都先真点过一下(「不问」才不是因为没点过)。
 *
 * 临时后端加临时标注目录(例子标注 annotation_grouping_v1 打底),现成的 app new_step 加一份手写的 mapping,股票 CRNC;题用接口
 * 转发给一道。不碰主目录的轮次目录与真标注。
 */

const SYMBOL = 'CRNC'
const PATTERN = 'W底'
const APP = 'new_step'
const DAY = '2025-06-02'
const GROUPING = join(REPO, 'tests/path2_web/fixtures/annotation_grouping_v1/batches')
const MAPPING = ['pattern: W底', 'reference: step', 'features:', '  w-pc-3: plateau', ''].join('\n')
const F = 'f-e2e-83', S = 's-e2e-85', B = 'b-e2e-86', X = 'w-e2e-80'
const QUESTION = { schema: 1, id: 'q-e2e-1', pattern: PATTERN, created: '20261222T010203.000Z', machine: 'pc', rank: 1, type: 'cap',
                   topic: '第一题', text: '算不算？', options: ['算', '不算'], recommendation: 'a' }

let backend: Backend | null = null

const view = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.view[key], k)
const annOf = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.ann()[key], k)
const fbOf = (page: Page, k: string) => page.evaluate(key => JSON.parse(JSON.stringify((window as any).__e2e.fb()[key] ?? null)), k)
const stored = async () => (await (await fetch(`${backend!.base}/annotations`)).json()).state

/** 刷新页面,返回浏览器问没问;问了就选留下。调用前页面要被真点过(没点过的页面浏览器从来不问)。 */
async function asks(page: Page): Promise<boolean> {
  let asked = false
  const onDialog = async (d: Dialog) => {
    expect(d.type()).toBe('beforeunload')
    await d.dismiss()
    asked = true
  }
  page.on('dialog', onDialog)
  await page.evaluate(() => { (window as any).__same = true; setTimeout(() => location.reload(), 0) })
  await expect.poll(async () => asked || !(await page.evaluate(() => (window as any).__same).catch(() => true))).toBe(true)
  page.off('dialog', onDialog)
  return asked
}
/** 等都存完、没有被拒的批次。 */
async function saved(page: Page) {
  await page.evaluate(() => (window as any).__e2e.ann().flushed())
  expect(await annOf(page, 'saveError')).toBeNull()
}

/** 打开 CRNC、当前 pattern W底、给定的看法;compare 等 app 跑完。 */
async function openAt(page: Page, mode: 'annotate' | 'compare') {
  await page.goto('about:blank')
  await page.goto(`/#symbol=${SYMBOL}&date=${DAY}`)
  await waitReady(page)
  if ((await annOf(page, 'currentPattern')) !== PATTERN) {
    await page.getByTestId('top-pattern-button').click()
    await page.locator(`[data-testid="top-pattern-option"][data-name="${PATTERN}"]`).click()
    await expect.poll(() => annOf(page, 'currentPattern')).toBe(PATTERN)
  }
  await page.getByTestId(`mode-${mode}`).click()
  await expect.poll(() => view(page, 'mode')).toBe(mode)
  if (mode === 'compare') await appDone(page)
}
async function waitReady(page: Page) {
  await expect(page.locator(`.symbol-title-bar [data-symbol="${SYMBOL}"]`)).toBeVisible()
  await expect.poll(() => page.evaluate(() =>
    ((window as any).__e2e?.chartMain()?.getOption()?.xAxis?.[0]?.data ?? []).length)).toBeGreaterThan(100)
  await expect.poll(() => annOf(page, 'status')).toBe('ready')
}
async function appDone(page: Page) {
  await expect.poll(() => page.evaluate(() => (window as any).__e2e.view.linkedRun?.symbol ?? null), { timeout: 120_000 }).toBe(SYMBOL)
  await expect.poll(() => fbOf(page, 'loading'), { timeout: 120_000 }).toBe(false)
}

test.use({ viewport: { width: 2560, height: 1440 }, permissions: ['clipboard-read', 'clipboard-write'] })

test.describe('刷新前:有没存的才问(new_step + 手写 mapping,CRNC)', () => {
  test.setTimeout(120_000)

  test.beforeAll(async () => {
    test.setTimeout(300_000)
    backend = await startBackend(undefined, { [APP]: MAPPING })
    const { fingerprint, revs } = await (await fetch(`${backend.base}/annotations`)).json()
    for (const f of readdirSync(GROUPING)) {
      const doc = JSON.parse(readFileSync(join(GROUPING, f), 'utf8'))
      writeFileSync(join(backend.root, 'annotations', f), JSON.stringify({ ...doc, data_fingerprint: fingerprint.local }))
    }
    const rev = (await (await fetch(`${backend.base}/annotations`)).json()).revs.pattern?.[PATTERN] ?? revs.pattern?.[PATTERN] ?? null
    const ops = [
      { kind: 'feature', id: X, base: null, value: { id: X, name: '阴跌不止', definition: '一直跌' } },
      { kind: 'box', id: B, base: null, value: { id: B, symbol: SYMBOL, feature: X, start: '2025-05-20', end: '2025-05-28' } },
      { kind: 'sample', id: S, base: null, value: { id: S, symbol: SYMBOL, date: DAY, pattern: PATTERN, judgment: 'pos', members: [],
                                                    note: '放量\n不够' } },
      { kind: 'feedback', id: F, base: null, value: { id: F, symbol: SYMBOL, pattern: PATTERN, app_id: APP, app_ver: 'v0',
        source: 'picked', start: DAY, end: DAY, target: 'point', reference: { node: 'step', spans: [[DAY, DAY]] }, note: '太高了' } },
      { kind: 'pattern', id: PATTERN, base: rev, value: { name: PATTERN, definition: '先跌再突破' } },
    ]
    const r = await fetch(`${backend.base}/annotations/batch`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ ops }) })
    expect(r.status, await r.clone().text()).toBe(200)
  })
  test.afterAll(() => { stopBackend(backend); backend = null })
  test.beforeEach(async ({ page }) => {
    await routeTo(page, backend!)
    await page.route(u => u.href === `${apiBase}/questions`,
                     r => r.fulfill({ json: { questions: [QUESTION], chat_answers: [], problems: [], problems_bi: [] } }))
  })

  test('1. 反馈面板:打开没动不问;改了问,留下时字还在;cancel 了不问;存了不问,刷新后是改过的字', async ({ page }) => {
    const panel = page.getByTestId('feedback-panel')
    const edit = async () => {
      await page.getByTestId('annotation-tab-feedback').click()
      await page.locator(`[data-testid="feedback-row"][data-id="${F}"]`).first().getByTestId('feedback-row-edit').click()
      await expect(panel).toHaveAttribute('data-editing', F)
    }
    await openAt(page, 'compare')
    await edit()
    await page.getByTestId('feedback-note').click()
    expect(await asks(page)).toBe(false)

    await waitReady(page)
    await appDone(page)
    await edit()
    await page.getByTestId('feedback-note').fill('太高了，回落了')
    expect(await asks(page)).toBe(true)
    await expect(panel).toHaveAttribute('data-editing', F)
    await expect(page.getByTestId('feedback-note')).toHaveValue('太高了，回落了')
    await panel.getByTestId('feedback-cancel').click()
    await expect(panel).toHaveCount(0)
    expect(await asks(page)).toBe(false)

    await waitReady(page)
    await appDone(page)
    await edit()
    await expect(page.getByTestId('feedback-note')).toHaveValue('太高了')
    await page.getByTestId('feedback-note').fill('太高了，回落了')
    await page.keyboard.press('Enter')
    await expect(panel).toHaveCount(0)
    await saved(page)
    expect(await asks(page)).toBe(false)
    await waitReady(page)
    expect((await stored()).charts.flatMap((c: any) => c.feedback ?? []).find((f: any) => f.id === F).note).toBe('太高了，回落了')
  })

  test('2. 切法面板:打开没动不问,拨了一天问,cancel 了不问', async ({ page }) => {
    const openCut = async () => {
      const id = await page.evaluate(() => {
        const e2e = (window as any).__e2e
        const ev = e2e.view.effectiveAnalysis.events.filter((e: any) => e.node_id === 'step')[0]
        e2e.view.focusMark([ev.instance_id])
        return ev.instance_id
      })
      expect(id).toBeTruthy()
      await page.keyboard.press('Enter')
      await expect(page.getByTestId('cut-panel')).toBeVisible()
    }
    await openAt(page, 'compare')
    await openCut()
    await page.getByTestId('cut-note').click()
    expect(await asks(page)).toBe(false)
    await waitReady(page)
    await appDone(page)
    await openCut()
    await page.locator('[data-testid="cut-head-date"][data-end="end"]').click()
    await page.keyboard.press('ArrowUp')
    await expect(page.getByTestId('cut-unsaved')).toBeVisible()
    expect(await asks(page)).toBe(true)
    await page.getByTestId('cut-cancel').click()
    await expect(page.getByTestId('cut-panel')).toHaveCount(0)
    expect(await asks(page)).toBe(false)
  })

  // 每一种:打开到能打字的样子;那一格;怎么存(按键,或离开那一格)
  const CASES: { name: string; open: (page: Page) => Promise<void>; tid: string; save: 'Enter' | 'leave' }[] = [
    { name: '样本 note', tid: 'sample-note', save: 'Enter', open: async (page) => {
      await page.getByTestId('annotation-tab-selection').click()
      await page.evaluate(id => (window as any).__e2e.ann().selectSample(id), S)
    } },
    { name: 'pattern 定义', tid: 'pattern-definition-note', save: 'leave', open: async (page) => {
      await page.getByTestId('annotation-tab-pattern').click()
    } },
    { name: '特征定义', tid: 'definition-input', save: 'leave', open: async (page) => {
      await page.getByTestId('annotation-tab-features').click()
      await page.getByTestId('feature-阴跌不止').getByTestId('definition-edit').click()
    } },
    { name: '框的 note', tid: 'box-note', save: 'leave', open: async (page) => {
      await page.getByTestId('annotation-tab-selection').click()
      await page.evaluate(id => (window as any).__e2e.ann().selectBox(id), B)
    } },
    { name: '题的 note', tid: 'question-note', save: 'Enter', open: async (page) => {
      await page.getByTestId('next-open').click()
      await page.getByTestId('question-row').first().getByTestId('question-head-topic').click()
    } },
  ]
  for (const c of CASES) {
    test(`3. ${c.name}:点进去没改不问,打了字问,存了不问`, async ({ page }) => {
      const cell = page.getByTestId(c.tid).first()
      await openAt(page, 'annotate')
      await c.open(page)
      await cell.click()
      expect(await asks(page)).toBe(false)
      await waitReady(page)
      await c.open(page)
      await cell.click()
      await page.keyboard.type('又写了几个字')
      const typed = await cell.inputValue()
      expect(await asks(page)).toBe(true)
      await expect(cell).toHaveValue(typed)
      if (c.save === 'Enter') {
        if (c.tid === 'question-note') await page.getByTestId('question-option-a').click()
        await cell.press('Enter')
      } else await cell.blur()
      await saved(page)
      expect(await asks(page)).toBe(false)
      expect(JSON.stringify(await stored())).toContain('又写了几个字')
    })
  }

  test('5. 没存成:面板和字放回来,再点 save 存得进去;已经离开 compare 的,字留在页头的通知里', async ({ page }) => {
    const panel = page.getByTestId('feedback-panel'), note = page.getByTestId('feedback-note')
    const shot = async (name: string) => {
      if (process.env.PATH2_E2E_SHOTS) await page.screenshot({ path: join(process.env.PATH2_E2E_SHOTS, name), scale: 'device' })
    }
    const edit = async (text: string) => {
      await page.getByTestId('annotation-tab-feedback').click()
      await page.locator(`[data-testid="feedback-row"][data-id="${F}"]`).first().getByTestId('feedback-row-edit').click()
      await note.fill(text)
    }
    await openAt(page, 'compare')
    const batch = (u: URL) => u.pathname.endsWith('/annotations/batch')
    await page.route(batch, r => r.abort())
    await edit('台阶太陡，后面没有企稳')
    await panel.getByTestId('feedback-save').click()
    await expect(page.getByTestId('notice-save-reason')).toHaveText('unreachable')
    await expect(panel).toHaveAttribute('data-editing', F)
    await expect(note).toHaveValue('台阶太陡，后面没有企稳')
    await expect(panel.getByTestId('feedback-blocked')).toHaveText('not saved')
    await shot('not-saved-panel.png')
    await page.unroute(batch)
    await page.getByTestId('notice-save-ok').click()
    await panel.getByTestId('feedback-save').click()
    await saved(page)
    await expect(panel).toHaveCount(0)
    const note1 = async () => (await stored()).charts.find((c: any) => c.symbol === SYMBOL).feedback.find((f: any) => f.id === F).note
    expect(await note1()).toBe('台阶太陡，后面没有企稳')

    let refuse!: () => void
    const held = new Promise<void>(r => { refuse = r })
    await page.route(batch, async r => { await held; await r.abort() })
    await edit('台阶太陡，后面没有企稳。\n这种别买')
    await panel.getByTestId('feedback-save').click()
    await expect(panel).toHaveCount(0)
    await page.getByTestId('mode-annotate').click()
    await expect.poll(() => view(page, 'mode')).toBe('annotate')
    refuse()
    await expect(page.getByTestId('notice-save-words')).toContainText(`${SYMBOL} ${DAY}`)
    await expect(page.getByTestId('notice-save-words')).toContainText('这种别买')
    await expect(panel).toHaveCount(0)
    await page.getByTestId('notice-save-text').click({ clickCount: 3, position: { x: 20, y: 8 } })
    expect(await page.evaluate(() => getSelection()!.toString())).toContain('台阶太陡')            // 选得中
    await page.getByTestId('notice-save-copy').click()
    expect(await page.evaluate(() => navigator.clipboard.readText())).toBe('台阶太陡，后面没有企稳。\n这种别买')
    await page.evaluate(() => getSelection()!.removeAllRanges())
    await shot('not-saved-words.png')
    await page.getByTestId('notice-save-ok').click()
    await expect(page.getByTestId('notice-save-words')).toHaveCount(0)
    await page.unroute(batch)
  })
})

test.describe('刷新前:扫描块改过的参数不拦', () => {
  test.setTimeout(300_000)
  const scan = useSeedScan(NEW_STEP_SEED, smallScanName('unsaved-guard'), 1)

  test('4. 改了参数、标注这边没有没存的:不问;刷新后 dormant_drafts 还在,restore 装回的是改过的', async ({ page }) => {
    const pid = NEW_STEP_SEED.pattern
    const wc = () => page.evaluate(p => {
      const v = (window as any).__e2e.view
      return { dirty: v.wcDirty(p), dict: JSON.parse(JSON.stringify(v.workingCopy[p]?.currentDict ?? null)) }
    }, pid)
    await openSeedChart(page, scan)
    await page.evaluate((p) => {
      const v = (window as any).__e2e.view
      v.forkWorkingCopy(p)
      v.updateWorkingCopy(p, { ...JSON.parse(JSON.stringify(v.workingCopy[p].currentDict)), e2e_edited: { x: 1 } })
    }, pid)
    const before = await wc()
    expect([before.dirty, before.dict.e2e_edited]).toEqual([true, { x: 1 }])
    await page.getByTestId('block-annotation').click()              // 页面真点过,浏览器才肯问
    expect(await asks(page)).toBe(false)
    await openSeedChart(page, scan)
    await expect(page.getByTestId('dormant-banner-chip')).toHaveText('dormant_drafts 1 ▾')
    await (await openNotice(page, 'dormant-banner')).getByTestId(`dormant-restore-${pid}`).click()
    expect(await wc()).toEqual(before)
  })
})
