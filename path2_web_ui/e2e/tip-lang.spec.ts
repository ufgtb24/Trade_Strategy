import { test, expect, type Page } from '@playwright/test'
import { mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { REPO, drawOnKline, name, routeTo, startBackend, stopBackend, type Backend } from './annotateHelpers'
import { hitShapes } from '../src/annotate/lineHeads'

/**
 * 顶栏 `tip: en | zh`:只切换悬停说明(i18n/tipText.ts),按钮上的字不变;记在浏览器里,刷新不丢。
 *
 * 标注用 tests/path2_web/fixtures/annotation_grouping_v1 的例子批次(指纹换成测试后端本机副本的),写只写在临时标注目录里。
 * 1. annotate 下 AAPL(样本 s-pc-11 收了三个框):顶栏 box 工具的悬停、标注轨上框的悬停说明(ECharts formatter,悬停时
 *    才取语言)切到 zh 变中文、按钮的字不变;刷新后仍是 zh;切回 en 恢复。对开关那一组截一张元素图(环境变量
 *    PATH2_E2E_SHOTS 给了目录时另复制一份到那里,给人过目)。
 * 2. compare 下 CRNC 的 new_step(W底,基准 node step):对一个 buy point 打开 feedback 面板、挂 step,块上 deny 的悬停
 *    切到 zh 变中文。mapping 里「突破」由 plateau 本身认,「放量」「回踩」各由一条 where 认:副图 node 行、面板的 node 按钮、
 *    框页的 node 一行都把后一种写在 where 后面,悬停分开说。
 */

const GROUPING = join(REPO, 'tests/path2_web/fixtures/annotation_grouping_v1/batches')
const MAPPING = [
  'pattern: W底', 'reference: step', 'features:', '  w-pc-3: plateau', '  w-pc-4: step', '  w-pc-5: new_plat',
  'feature_wheres:', '  w-pc-4: step.step_vol', '  w-pc-5: plateau.settled', 'notes:',
  '  step.step_vol: 平台交界放量', '  old_plat: 旧平台', '  step: 阶跃', '  new_plat: 新平台', '  today: 当天(买点)', '',
].join('\n')
const KEY = 'path2_web_ui.tip_lang.v1'

let backend: Backend | null = null

const annOf = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.ann()[key], k)
const viewOf = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.view[key], k)
const fbOf = (page: Page, k: string) => page.evaluate(key => JSON.parse(JSON.stringify((window as any).__e2e.fb()[key] ?? null)), k)
const hasCjk = (s: string | null) => /[一-鿿]/.test(s ?? '')

async function waitChart(page: Page, symbol: string) {
  await expect(page.locator(`.symbol-title-bar [data-symbol="${symbol}"]`)).toBeVisible()
  await expect.poll(() => page.evaluate(() =>
    ((window as any).__e2e.chartMain().getOption()?.xAxis?.[0]?.data ?? []).length)).toBeGreaterThan(50)
  await expect.poll(() => annOf(page, 'status')).toBe('ready')
}

async function pickPattern(page: Page, name: string) {
  if ((await annOf(page, 'currentPattern')) === name) return
  await page.getByTestId('top-pattern-button').click()
  await page.locator(`[data-testid="top-pattern-option"][data-name="${name}"]`).click()
  await expect.poll(() => annOf(page, 'currentPattern')).toBe(name)
}

/** 标注轨上各个框的悬停(调 'annotation-boxes' 系列的 formatter,和鼠标悬停时走同一个函数) */
const boxTips = (page: Page) => page.evaluate(() => {
  const s = (window as any).__e2e.chartSub().getOption().series.find((x: any) => x.name === 'annotation-boxes')
  return (s?.data ?? []).map((row: any, i: number) => String(s.tooltip.formatter({ dataIndex: i, value: row })))
}) as Promise<string[]>

async function putFixture(b: Backend) {
  const local = (await (await fetch(`${b.base}/annotations`)).json()).fingerprint.local
  for (const f of readdirSync(GROUPING)) {
    const doc = JSON.parse(readFileSync(join(GROUPING, f), 'utf8'))
    writeFileSync(join(b.root, 'annotations', f), JSON.stringify({ ...doc, data_fingerprint: local }))
  }
}

test.use({ viewport: { width: 2560, height: 1440 } })

test.describe('悬停说明的语言开关', () => {
  test.describe.configure({ mode: 'serial' })
  test.setTimeout(300_000)

  test.beforeAll(async () => {
    test.setTimeout(600_000)
    backend = await startBackend(undefined, { new_step: MAPPING })
    await putFixture(backend)
  })
  test.afterAll(() => stopBackend(backend))

  test('annotate:顶栏与标注轨的悬停切到 zh,按钮的字不变;刷新仍是 zh;切回 en 恢复', async ({ page }, testInfo) => {
    await routeTo(page, backend!)
    await page.goto('/#symbol=AAPL&date=2024-03-11')
    await page.evaluate(k => localStorage.removeItem(k), KEY)
    await page.reload()
    await waitChart(page, 'AAPL')
    await pickPattern(page, 'W底')

    const tool = page.getByTestId('tool-box')
    await expect(page.getByTestId('tip-en')).toHaveClass(/\bon\b/)
    await expect(tool).toHaveAttribute('title', /^on: drag on the chart to draw a box/)
    await expect.poll(async () => (await boxTips(page)).join('\n')).toContain('member box of sample')

    await page.getByTestId('tip-zh').click()
    await expect(page.getByTestId('tip-zh')).toHaveClass(/\bon\b/)
    await expect(tool).toHaveAttribute('title', /^点亮后：在图上拖出一个框/)
    await expect(tool).toHaveText('box')
    const zhTips = (await boxTips(page)).join('\n')
    expect(zhTips).toContain('的 member box')
    expect(zhTips).not.toContain('member box of sample')
    expect(await page.evaluate(k => localStorage.getItem(k), KEY)).toBe('zh')

    // 开关那一组的样子(交付时给人看)
    const group = page.getByTestId('tip-group')
    await expect(group).toHaveAttribute('title', /^悬停说明的语言/)
    const shot = testInfo.outputPath('tip-group.png')
    await group.screenshot({ path: shot, scale: 'device' })
    const dir = process.env.PATH2_E2E_SHOTS
    if (dir) { mkdirSync(dir, { recursive: true }); writeFileSync(join(dir, 'tip-group.png'), readFileSync(shot)) }

    await page.reload()
    await waitChart(page, 'AAPL')
    await expect(page.getByTestId('tip-zh')).toHaveClass(/\bon\b/)
    await expect(page.getByTestId('tool-box')).toHaveAttribute('title', /^点亮后：/)

    await page.getByTestId('tip-en').click()
    await expect(page.getByTestId('tool-box')).toHaveAttribute('title', /^on: drag on the chart to draw a box/)
    await expect.poll(async () => (await boxTips(page)).join('\n')).toContain('member box of sample')
    expect(await page.evaluate(k => localStorage.getItem(k), KEY)).toBe('en')
  })

  test('compare:feedback 面板行首上 deny 的悬停切到 zh 变中文,按钮的字不变', async ({ page }) => {
    await routeTo(page, backend!)
    await page.goto('/#symbol=CRNC&date=2025-01-02')
    await waitChart(page, 'CRNC')
    await pickPattern(page, 'W底')
    await page.getByTestId('mode-compare').click()
    await expect.poll(() => viewOf(page, 'mode')).toBe('compare')
    await expect.poll(() => page.evaluate(() => (window as any).__e2e.view.linkedRun?.symbol ?? null), { timeout: 120_000 })
      .toBe('CRNC')
    await expect.poll(() => fbOf(page, 'loading'), { timeout: 120_000 }).toBe(false)

    // 副图的 node 行:node 本身认的直接跟在后面,由 where 认的写在 where 后面;悬停写明是哪条 where
    const rows = () => page.evaluate(() => (window as any).__e2e.chartSub().getOption().graphic[0].elements
      .filter((e: any) => e.type === 'text' && /(plateau|step|new_plat)\}/.test(String(e.style?.text)) && String(e.style.text).startsWith('{n|'))
      .map((e: any) => ({ text: String(e.style.text).replace(/\{\w+\|([^}]*)\}/g, '$1'), tip: String(e.tooltip.formatter()) })))
    await expect.poll(async () => (await rows()).map((r: any) => r.text.replace(/^[├└] /, '')))
      .toEqual(['plateau  突破', 'step  where 放量', 'new_plat  where 回踩'])
    const [plateau, step, newPlat] = await rows()
    expect(plateau.tip).toContain('the 特征 of yours that this node looks for')
    expect(plateau.tip).not.toContain('on gray after where')
    expect(step.tip).toContain('The app checks it with a where (step.step_vol)')
    expect(newPlat.tip).toContain('The app checks it with a where (plateau.settled)')

    // 挑一个 buy point,选中它再按 Enter 打开 feedback 面板
    const got = await page.evaluate(() => {
      const v = (window as any).__e2e.view
      return JSON.parse(JSON.stringify({ a: v.effectiveAnalysis, endNode: v.endNode, barDates: v.barDates }))
    })
    const day = hitShapes(got.a.hits, got.a.events, got.endNode, got.barDates, 'step').flatMap(h => h.buys)[0]
    expect(day, 'CRNC 上 new_step 要有 buy point').toBeTruthy()
    await page.evaluate(d => {
      const e2e = (window as any).__e2e
      const i = (e2e.chartMain().getOption().xAxis[0].data as string[]).indexOf(d)
      const fam = e2e.chartSub().getOption().series.find((s: any) => s.name === 'bracket-lines')
        ?.data.find((x: any) => (x.buy_days ?? []).includes(i))
      e2e.view.clickBuyDay(`hits@${fam.family_start}`, i)
    }, day)
    await page.keyboard.press('Enter')
    const panel = page.getByTestId('feedback-panel')
    await expect(panel).toBeVisible()
    await expect(panel.locator('[data-testid="feedback-node"][data-node="step"]')).toHaveText('stepwhere放量')
    await expect(panel.locator('[data-testid="feedback-node"][data-node="plateau"]')).toHaveText('plateau突破')
    await panel.locator('[data-testid="feedback-node"][data-node="step"]').click()
    const deny = panel.locator('[data-testid="feedback-head-deny"][data-node="step"]').last()
    await expect(deny).toHaveText('deny')
    await expect(deny).toHaveAttribute('title', /^deny: this 事件 should not be here at all/)

    await page.getByTestId('tip-zh').click()
    await expect(deny).toHaveAttribute('title', /^deny：这个事件根本不该出现在这里/)
    await expect(deny).toHaveText('deny')
    const zh = await panel.locator('[title]').evaluateAll(es => es.map(e => e.getAttribute('title')))
    expect(zh.some(hasCjk)).toBe(true)
    expect(zh.join('\n')).not.toMatch(/\[object Object\]|undefined/)

    await page.getByTestId('tip-en').click()
    await expect(deny).toHaveAttribute('title', /^deny: this 事件 should not be here at all/)
    await page.keyboard.press('Escape')
    await expect(panel).toBeHidden()

    // 框页的 node 一行:由 where 认的特征写 node where,后面是那条 where 的说明,不是那一段的
    const at = await page.evaluate(() =>
      ((window as any).__e2e.chartMain().getOption().xAxis[0].data as string[]).indexOf('2025-01-02'))
    await drawOnKline(page, at - 12, at - 4)
    await name(page, '放量')
    await expect(page.getByTestId('box-node')).toHaveText('step where平台交界放量')
    await page.getByTestId('box-delete').click()
  })
})
