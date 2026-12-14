import { test, expect, type Page, type TestInfo } from '@playwright/test'
import { execFileSync } from 'node:child_process'
import { copyFileSync, mkdirSync, readdirSync } from 'node:fs'
import { join } from 'node:path'
import { HERE, MACHINE, REPO, routeTo, startBackend, stopBackend, type Backend } from './annotateHelpers'

/**
 * 特征定义和框的 note 里的自动匹配看得见,定义里能逐处退出(票 18;`.scratch/feature-unification/spec.md` 第 2 节五种文字
 * 那张表的后两行、「特征定义不认自己」,第 4 节末,D11、D35;第 13 节「站上新平台的定义」「派发的定义里出现的『派发』8 处」
 * 「框的 note 里写『放量不够』」三行)。临时后端加临时标注目录,股票 CRNC,在 annotate 下做;写只写在临时标注目录里。
 *
 * 预置(经后端保存接口写,和页面同一个校验):特征 稳定、站上新平台(定义「稳定到一个比之前稳定价位更高的价位」)、
 * 派发(定义里写了 4 次派发、1 次放量)、放量(有定义)、横盘;pattern P18;横盘的框 b-e2e-86,note「放量不够」;P18 的
 * 正样本 s-e2e-87 收着这个框(会话只读样本收的框的 note)。
 *
 * 覆盖(串行,后一条用前一条存下的):
 * 1. features 页:站上新平台的定义里两处「稳定」画线;派发的定义里写到它自己的一处都不画、「放量」画线。会话那一头
 *    (e2e/featureDigestOf.py,会话摘要「按特征分组」一节)稳定一组自动匹配 2 处,都在站上新平台的定义里。
 * 2. 点第一处「稳定」(to text):这一处退出、另一处照认;存下的定义逐字不变、只多 definition_exits,后端没拒;刷新后照旧;
 *    会话那一头稳定只剩 1 处。截图 definition-exit.png。点退出的字恢复:存下的不再带 definition_exits,会话那一头回到 2 处。
 * 3. 点 ✎ 打开改定义的格:格里不画线、没有退出。
 * 4. 框的 note「放量不够」:输入框下面一行里「放量」画线;点它不写任何东西(没有退出的入口)。会话那一头放量一组列出
 *    框的 note 这一处,三种次数都是 0。截图 box-note-marks.png。
 *
 * 环境变量 PATH2_E2E_SHOTS 给了目录时,截图另复制一份到那里(给人过目)。
 */

const SYMBOL = 'CRNC'
const PATTERN = 'P18'
const STEADY = 'w-e2e-81', PLAT = 'w-e2e-82', DUMP = 'w-e2e-83', VOL = 'w-e2e-84', FLAT = 'w-e2e-85'
const BOX = 'b-e2e-86', SAMPLE = 's-e2e-87'
const PLAT_DEF = '稳定到一个比之前稳定价位更高的价位'
const DUMP_DEF = '机构派发离场\n都要有：\n1. 派发时常见放量\n  出处：f-pc-9「派发就是派发」'

let backend: Backend | null = null

const annOf = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.ann()[key], k)
const block = (page: Page, name: string) => page.locator(`[data-testid="feature-${name}"]`)

async function stored(): Promise<any> {
  return (await (await fetch(`${backend!.base}/annotations`)).json())
}
const featureOf = (st: any, id: string) => st.features.find((f: any) => f.id === id)
const batchCount = () => readdirSync(join(backend!.root, 'annotations')).filter(f => f.endsWith('.json')).length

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

/** 会话摘要「按特征分组」一节里某个特征那一组(### 编号 名字 起,到下一个 ### 为止);没有这一组为 null */
function digestGroup(fid: string, name: string): string | null {
  const py = process.env.PATH2_E2E_PYTHON ? [process.env.PATH2_E2E_PYTHON] : ['uv', 'run', 'python']
  const text = execFileSync(py[0], [...py.slice(1), join(HERE, 'featureDigestOf.py'), join(backend!.root, 'annotations'),
                                    MACHINE, PATTERN], { cwd: REPO, encoding: 'utf8' })
  expect(text).toContain('## 按特征分组')
  const head = `### \`${fid}\` ${name}`
  const at = text.indexOf(head)
  if (at < 0) return null
  const rest = text.slice(at + head.length)
  const end = rest.search(/\n###? /)
  return head + (end < 0 ? rest : rest.slice(0, end))
}

/** 打开 CRNC(annotate),当前 pattern 是 P18 */
async function open(page: Page) {
  await routeTo(page, backend!)
  await page.goto('about:blank')
  await page.goto(`/#symbol=${SYMBOL}&date=2025-06-02`)
  await expect(page.locator(`.symbol-title-bar [data-symbol="${SYMBOL}"]`)).toBeVisible()
  await expect.poll(() => annOf(page, 'status')).toBe('ready')
  await page.evaluate(p => (window as any).__e2e.ann().setCurrentPattern(p), PATTERN)
}
async function featuresTab(page: Page) {
  await page.getByTestId('annotation-tab-features').click()
  await expect(page.getByTestId('features-panel')).toBeVisible()
}
/** 一块特征定义的只读显示里:画线的字(字:指的特征:状态)、退出的字 */
const marksOf = (page: Page, name: string) => block(page, name).evaluate((b) => ({
  feats: [...b.querySelectorAll('[data-testid="definition-feature"]')]
    .map(e => `${e.textContent}:${e.getAttribute('data-feature')}:${e.getAttribute('data-state')}`),
  exits: [...b.querySelectorAll('[data-testid="definition-exit"]')].map(e => e.textContent),
  text: b.querySelector('[data-testid="definition-text"]')?.textContent ?? null,
}))

test.use({ viewport: { width: 2560, height: 1440 } })

test.describe('特征定义和框的 note 里的自动匹配(CRNC,annotate)', () => {
  test.describe.configure({ mode: 'serial' })
  test.setTimeout(300_000)

  test.beforeAll(async ({ browser }) => {
    test.setTimeout(600_000)
    backend = await startBackend()
    const page = await browser.newPage({ viewport: { width: 2560, height: 1440 } })
    await routeTo(page, backend)
    await page.goto(`/#symbol=${SYMBOL}&date=2025-01-02`)
    await expect.poll(() => page.evaluate(() =>
      ((window as any).__e2e.chartMain().getOption()?.xAxis?.[0]?.data ?? []).length), { timeout: 120_000 }).toBeGreaterThan(100)
    const dates: string[] = await page.evaluate(() => (window as any).__e2e.chartMain().getOption().xAxis[0].data as string[])
    await page.close()
    const at = (k: number) => dates[dates.length - k]
    const feature = (id: string, name: string, extra: Record<string, unknown> = {}) =>
      ({ kind: 'feature', id, base: null, value: { id, name, ...extra } })
    await postOps(backend, [
      { kind: 'pattern', id: PATTERN, base: null, value: { name: PATTERN } },
      feature(STEADY, '稳定'), feature(PLAT, '站上新平台', { definition: PLAT_DEF }), feature(DUMP, '派发', { definition: DUMP_DEF }),
      feature(VOL, '放量', { definition: '成交量比前几天大' }), feature(FLAT, '横盘'),
      { kind: 'box', id: BOX, base: null, value: { id: BOX, symbol: SYMBOL, feature: FLAT, start: at(40), end: at(38), note: '放量不够' } },
    ])
    await postOps(backend, [
      { kind: 'sample', id: SAMPLE, base: null,
        value: { id: SAMPLE, symbol: SYMBOL, date: at(20), pattern: PATTERN, judgment: 'pos', members: [BOX] } },
    ])
  })
  test.afterAll(() => { stopBackend(backend); backend = null })

  test('1. 站上新平台的定义里两处「稳定」画线;派发的定义里写到它自己的不画;会话那一头稳定 2 处', async ({ page }) => {
    await open(page)
    await featuresTab(page)
    expect(await marksOf(page, '站上新平台')).toEqual({ feats: ['稳定:稳定:auto_matched', '稳定:稳定:auto_matched'], exits: [],
                                                     text: PLAT_DEF })
    expect(await marksOf(page, '派发')).toEqual({ feats: ['放量:放量:auto_matched'], exits: [], text: DUMP_DEF })
    const g = digestGroup(STEADY, '稳定')!
    expect(g).toContain('- 自动匹配（2 处）：')
    expect(g.match(new RegExp(`特征定义 \`${PLAT}\` 站上新平台 第 1 行「稳定」`, 'g'))).toHaveLength(2)
    expect(digestGroup(DUMP, '派发')).toBeNull()                  // 派发只写在它自己的定义里:不算被引用,不成组
  })

  test('2. 点第一处「稳定」退出:另一处照认,定义逐字不变、只多 definition_exits;刷新后照旧;会话那一头 1 处;点它恢复',
    async ({ page }, testInfo) => {
      await open(page)
      await featuresTab(page)
      await block(page, '站上新平台').getByTestId('definition-feature').first().click()
      await saved(page)
      const exit = { line: PLAT_DEF, line_nth: 0, text: '稳定', nth: 0 }
      expect(featureOf((await stored()).state, PLAT)).toEqual({ id: PLAT, name: '站上新平台', definition: PLAT_DEF,
                                                                 definition_exits: [exit] })
      const after = { feats: ['稳定:稳定:auto_matched'], exits: ['稳定'], text: PLAT_DEF }
      expect(await marksOf(page, '站上新平台')).toEqual(after)
      await open(page)
      await featuresTab(page)
      expect(await marksOf(page, '站上新平台')).toEqual(after)
      await shot(page, testInfo, `feature-站上新平台`, 'definition-exit.png')
      const g = digestGroup(STEADY, '稳定')!
      expect(g).toContain('- 自动匹配（1 处）：')
      expect(g.match(new RegExp(`特征定义 \`${PLAT}\` 站上新平台 第 1 行「稳定」`, 'g'))).toHaveLength(1)

      await block(page, '站上新平台').getByTestId('definition-exit').click()
      await saved(page)
      expect(featureOf((await stored()).state, PLAT)).toEqual({ id: PLAT, name: '站上新平台', definition: PLAT_DEF })
      expect(await marksOf(page, '站上新平台')).toEqual({ feats: ['稳定:稳定:auto_matched', '稳定:稳定:auto_matched'],
                                                       exits: [], text: PLAT_DEF })
      expect(digestGroup(STEADY, '稳定')).toContain('- 自动匹配（2 处）：')
    })

  test('3. 改定义的格里不画线、没有退出', async ({ page }) => {
    await open(page)
    await featuresTab(page)
    await block(page, '站上新平台').getByTestId('definition-edit').click()
    await expect(block(page, '站上新平台').getByTestId('definition-input')).toBeVisible()
    expect(await marksOf(page, '站上新平台')).toEqual({ feats: [], exits: [], text: null })
    await block(page, '站上新平台').getByTestId('definition-input').press('Escape')
    await expect(block(page, '站上新平台').getByTestId('definition-text')).toBeVisible()
  })

  test('4. 框的 note「放量不够」:「放量」画线、点了不写;会话那一头只列出、三种次数都是 0', async ({ page }, testInfo) => {
    await open(page)
    await page.evaluate(id => (window as any).__e2e.ann().selectBox(id), BOX)
    await page.getByTestId('annotation-tab-selection').click()
    await expect(page.getByTestId('box-panel')).toBeVisible()
    await expect(page.getByTestId('box-note')).toHaveValue('放量不够')
    await expect(page.getByTestId('box-note-marks')).toHaveText('放量不够')
    const feat = page.getByTestId('box-note-feature')
    await expect(feat).toHaveCount(1)
    expect([await feat.textContent(), await feat.getAttribute('data-feature'), await feat.getAttribute('data-state')])
      .toEqual(['放量', '放量', 'auto_matched'])
    await shot(page, testInfo, 'box-panel', 'box-note-marks.png')
    const before = batchCount()
    await feat.click()
    await saved(page)
    expect(batchCount()).toBe(before)
    await expect(page.getByTestId('box-note-feature')).toHaveCount(1)
    const g = digestGroup(VOL, '放量')!
    expect(g).toContain('- 次数：样本上有它 0 个框；因它失败 0 条 feedback；sample 原话里说到 0 个 sample')
    expect(g).toContain(`框的 note ${BOX}（${SYMBOL} `)
    expect(g).toContain('第 1 行「放量」：「放量不够」')
  })
})
