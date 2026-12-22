import { test, expect, type Page, type TestInfo } from '@playwright/test'
import { copyFileSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { REPO, drag, routeTo, startBackend, stopBackend, type Backend } from './annotateHelpers'
import { apiBase } from './ports'
import { NEW_STEP_SEED, openSeedChart, smallScanName, useSeedScan } from './smallScan'
import { CHART_ONE_ROW_MIN, PAGE_ONE_ROW_MIN, chartHeaderFit, type ChartFold } from '../src/components/headerFit'

/**
 * 页头、图头的高度只看宽度(src/components/headerFit.ts):
 * 1. 用户的宽度(1640×850,左栏定在 220 宽,右栏照默认)下两条头都是一行,annotate 下 K 线区上沿 ≤ 71(页头 + 图头 +
 *    留白,纵向的底线);annotate、compare、app 来回切,来了 same_name、conflict、save rejected、撤销那一行,开关 peaks,
 *    开关拓扑浮窗:每种看法里 K 线区(主图的 grid)的上沿与高度每次都一样;三种看法之间两条头的行数与高度、图头收起多少、
 *    K 线那一块(.kline-wrap-v2)的上沿与高度都一样(主图顶上的留白 annotate 8、compare / app 40,是看法本身定的,不比;
 *    compare 有标注侧栏、app 默认没有右栏,图那一列不一样宽,三种看法都按其中最窄的那一列收起)。标注侧栏拖宽到
 *    compare 那一列只剩 965 宽时三种看法照样都是一行、一样高,都收起 app 名(app 那一列自己放得下全露,也照 compare 那一列收);
 * 2. 扫描块同样量一遍:开关拓扑浮窗、来了休眠草稿、点亮 brush、开显示设置,K 线区不动;两条头和 K 线那一块与标注块一样高;
 * 3. 收窄:页头到 PAGE_ONE_ROW_MIN 以下整条两行、第二行是通知区和 tip;图那一列(左右栏收起,宽度就是图头的宽度)跨过
 *    各条界线时依次收起 app 名、mode / tool 键名、改两行;同一宽度下三种看法收起的一样多、图头一样高;两条头一起按宽度
 *    变,K 线那一块的上沿随之移动;
 * 4. 最长的内容(很长的 pattern 名、round 两位数、questions 三位数、tool_noted、tool_needs_you 两位数、四种通知;最宽的五个字母的
 *    股票代码、12 个字符的 app 名、运行状态和 peaks 都是 load_failed)在界线上刚好排成一行,不叠、不出界,undo、ok 露着;
 * 5. 三种看法的图那一列不一样宽(标注侧栏开着、诊断侧栏收着):compare 那一列跨过界线时 app 那一列还宽,三种看法仍收起
 *    一样多、一样高,都按最窄的 compare 那一列算;
 * 6. 诊断侧栏开着且比标注侧栏宽:app 那一列最窄,三种看法都按它收起(只按 compare 那一列算会把 app 判成一行全露、
 *    放不下),app 下图头各组不叠、不出界;换到没有 app 的 pattern(compare、app 都点不了),诊断侧栏不算,annotate
 *    按标注侧栏那一列收起,换回有 app 的又按最窄的那一列。
 * 通知用 __e2e.ann() 直接放进标注 store,长内容用接口转发改写 /progress、/questions、/mappings,让 /preview、/peaks 失败。
 * 截图挂在测试结果里(heights-*.png);PATH2_E2E_SHOTS 给了目录时另复制一份。
 *
 * 后端是 e2e/annotationBackend.py 起的测试后端(标注在临时目录,用 tests/path2_web/fixtures/annotation_grouping_v1
 * 的例子批次,mapping 手写:pattern W底 → bo_only,基准 node bo);扫描块用现扫的 new_step 种子。
 */

const GROUPING = join(REPO, 'tests/path2_web/fixtures/annotation_grouping_v1/batches')
const MAPPING = 'pattern: W底\nreference: bo\nfeatures:\n  w-pc-3: bo\n  w-pc-1: pk\n'
const PANELS_KEY = 'path2_web_ui.panels.v1'
const SYMBOL = 'AAPL'

async function putFixture(b: Backend) {
  const local = (await (await fetch(`${b.base}/annotations`)).json()).fingerprint.local
  for (const f of readdirSync(GROUPING)) {
    const doc = JSON.parse(readFileSync(join(GROUPING, f), 'utf8'))
    writeFileSync(join(b.root, 'annotations', f), JSON.stringify({ ...doc, data_fingerprint: local }))
  }
}

async function shot(page: Page, testInfo: TestInfo, name: string) {
  const path = testInfo.outputPath(name)
  await page.screenshot({ path, scale: 'device' })
  await testInfo.attach(name, { path, contentType: 'image/png' })
  const dir = process.env.PATH2_E2E_SHOTS
  if (dir) { mkdirSync(dir, { recursive: true }); copyFileSync(path, join(dir, name)) }
}

/** 两条头的行数、图头收起多少与两条头的高度,K 线那一块(.kline-wrap-v2)与主图 K 线区(grid)的上沿(页面坐标)和高度 */
const layout = (page: Page) => page.evaluate(() => {
  const bar = document.querySelector('[data-testid="top-bar"]') as HTMLElement
  const head = document.querySelector('[data-testid="chart-header"]') as HTMLElement
  const wrap = document.querySelector('.kline-wrap-v2')!.getBoundingClientRect()
  const main = document.querySelector('.main-chart')!.getBoundingClientRect()
  const g = (window as any).__e2e.chartMain().getOption().grid[0]
  return {
    rows: bar.dataset.rows, bar: bar.getBoundingClientRect().height,
    fold: head.dataset.fold, headRows: head.dataset.rows, head: head.getBoundingClientRect().height,
    wrapTop: wrap.top, wrapHeight: wrap.height, klineTop: main.top + g.top, klineHeight: g.height as number,
  }
})
type Layout = Awaited<ReturnType<typeof layout>>
/** 只比两条头的行数、高度和 K 线那一块(看法之间比这些) */
const frame = (l: Layout) => ({ rows: l.rows, bar: l.bar, headRows: l.headRows, head: l.head, wrapTop: l.wrapTop, wrapHeight: l.wrapHeight })
/** 等页面画好(通知区按宽度重试、图表重排)再量,量到和 want 一样为止 */
const expectLayout = (page: Page, want: Layout) => expect.poll(() => layout(page)).toEqual(want)

const viewOf = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.view[key], k)
const headWidth = async (page: Page) => (await page.getByTestId('chart-header').boundingBox())!.width
/** 图头里露着的各样(代码、mode、tool、app 名、运行状态、display)都在图头里面,两两不叠 */
const headPartsFit = (page: Page) => page.evaluate(() => {
  const head = document.querySelector('[data-testid="chart-header"]')!.getBoundingClientRect()
  const sel = ['.symbol-title-bar', 'mode-group', 'tool-group', 'linked-app', 'app-status', 'display-group']
    .map(t => (t.startsWith('.') ? `[data-testid="chart-header"] ${t}` : `[data-testid="${t}"]`)).join(', ')
  const parts = [...document.querySelectorAll(sel)].map(e => e.getBoundingClientRect()).filter(r => r.width > 0)
  const inside = parts.every(r => r.left >= head.left - 0.5 && r.right <= head.right + 0.5
                                  && r.top >= head.top - 0.5 && r.bottom <= head.bottom + 0.5)
  const apart = parts.every((a, i) => parts.every((b, j) => j <= i || a.right <= b.left + 0.5 || b.right <= a.left + 0.5
                                                                     || a.bottom <= b.top + 0.5 || b.bottom <= a.top + 0.5))
  return { parts: parts.length, inside, apart }
})

/** 放进 / 清掉四种通知(直接写标注 store):same_name、conflict、撤销那一行(最近一次删除)、save rejected */
const putNotices = (page: Page) => page.evaluate(() => {
  const ann = (window as any).__e2e.ann()
  ann.sameName = [{ fid: 'w-pc-1', name: '放量', places: 2 }]
  ann.server = { ...ann.server, conflicts: [{ kind: 'pattern', id: 'W底', base: null,
    later: { ref: 'e2e-later', machine: 'upc', ts: '20261216T010203.000Z' },
    earlier: { ref: 'e2e-earlier', machine: 'pc', ts: '20261215T010203.000Z' } }] }
  ann.lastDeletion = { intent: () => [], removed: [{ kind: 'box', id: 'b-e2e-1',
    value: { id: 'b-e2e-1', symbol: 'AAPL', start: '2024-03-01', end: '2024-03-15', feature: null } }] }
  ann.saveError = [{ code: 'box_crosses_sample_date', message: 'e2e: the box crosses a sample date' }]
})
const clearNotices = (page: Page) => page.evaluate(() => {
  const ann = (window as any).__e2e.ann()
  ann.sameName = null
  ann.server = { ...ann.server, conflicts: [] }
  ann.lastDeletion = null
  ann.saveError = null
})
/** 来了四种通知、K 线区不动;被拒自己展开的下拉用 Esc 收起;清掉通知,K 线区仍不动 */
async function noticesKeep(page: Page, want: Layout) {
  await putNotices(page)
  await expect(page.getByTestId('notice-save-list').or(page.getByTestId('notice-merged-list')).first()).toBeVisible()
  await expectLayout(page, want)
  await page.keyboard.press('Escape')
  await expectLayout(page, want)
  await clearNotices(page)
  await expect(page.getByTestId('notice-undo')).toHaveCount(0)
  await expectLayout(page, want)
}
/** Shift+K 开、关 peaks,K 线区不动 */
async function peaksKeep(page: Page, want: Layout) {
  await page.keyboard.press('Shift+K')
  await expect(page.getByTestId('display-summary-head')).toBeVisible()
  await expectLayout(page, want)
  await page.keyboard.press('Shift+K')
  await expect(page.getByTestId('display-summary-head')).toHaveCount(0)
  await expectLayout(page, want)
}
/** 从显示设置打开拓扑浮窗、用窗上的 × 关上,K 线区不动 */
async function topologyKeep(page: Page, want: Layout) {
  await page.getByTestId('display-button').click()
  await page.getByTestId('panel-toggle-topology').check()
  await page.getByTestId('display-button').click()
  await expect(page.getByTestId('topology-window')).toBeVisible()
  await expectLayout(page, want)
  await page.getByTestId('topology-close').click()
  await expect(page.getByTestId('topology-window')).toHaveCount(0)
  await expectLayout(page, want)
}

async function waitChart(page: Page, symbol = SYMBOL) {
  await expect(page.locator(`.symbol-title-bar [data-symbol="${symbol}"]`)).toBeVisible()
  await expect.poll(() => page.evaluate(() =>
    ((window as any).__e2e.chartMain().getOption()?.xAxis?.[0]?.data ?? []).length)).toBeGreaterThan(100)
}
/** 打开 AAPL(annotate),选 pattern W底 */
async function openAnnotate(page: Page, b: Backend) {
  await routeTo(page, b)
  await page.goto('/#sample=s-pc-11')
  await waitChart(page)
  await page.getByTestId('top-pattern-button').click()
  await page.locator('[data-testid="top-pattern-option"][data-name="W底"]').click()
  await expect.poll(() => page.evaluate(() => (window as any).__e2e.ann().currentPattern)).toBe('W底')
  await page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur())
}
/** 切到 compare 或 app,等当前 pattern 的 app 在这只股票上现算完 */
async function enterLinked(page: Page, m: 'compare' | 'app') {
  await page.getByTestId(`mode-${m}`).click()
  await expect.poll(() => viewOf(page, 'mode')).toBe(m)
  await expect.poll(() => page.evaluate(() => {
    const v = (window as any).__e2e.view
    return v.linkedRun?.symbol === v.symbol
  }), { timeout: 60_000 }).toBe(true)
  await page.waitForTimeout(300)
}
async function enterView(page: Page, m: 'annotate' | 'compare' | 'app') {
  if (m === 'annotate') {
    await page.getByTestId('mode-annotate').click()
    await expect.poll(() => viewOf(page, 'mode')).toBe('annotate')
    await page.waitForTimeout(300)
  } else await enterLinked(page, m)
}

test.use({ viewport: { width: 1640, height: 850 } })

test.describe('两条头的高度只看宽度(标注块)', () => {
  test.setTimeout(300_000)
  let backend: Backend | null = null
  test.beforeAll(async () => {
    test.setTimeout(300_000)
    backend = await startBackend(undefined, { bo_only: MAPPING })
    await putFixture(backend)
  })
  test.afterAll(() => stopBackend(backend))

  test('用户的宽度:换看法、来通知、开关 peaks、开关拓扑浮窗,K 线区的上沿与高度不变', async ({ page }, testInfo) => {
    // 左栏定在 220 宽(露出宽度 = min(记下的宽度, 内容全宽),内容全宽不小于 220):清单什么时候到都不改图那一列
    await page.addInitScript(([k]) => { localStorage.setItem(k, JSON.stringify({ leftWidth: 220 })) }, [PANELS_KEY])
    await openAnnotate(page, backend!)
    const ann = await layout(page)
    expect([ann.rows, ann.headRows]).toEqual(['1', '1'])
    expect(ann.klineTop).toBeLessThanOrEqual(71)                 // 页头 + 图头 + annotate 留白,纵向的底线
    await noticesKeep(page, ann)
    await peaksKeep(page, ann)

    await enterLinked(page, 'compare')
    const cmp = await layout(page)
    expect(frame(cmp)).toEqual(frame(ann))
    expect(cmp.fold).toBe(ann.fold)
    await noticesKeep(page, cmp)
    await peaksKeep(page, cmp)
    await topologyKeep(page, cmp)
    await shot(page, testInfo, 'heights-compare-1640.png')

    await enterLinked(page, 'app')
    const app = await layout(page)
    expect(frame(app)).toEqual(frame(ann))
    expect(app.fold).toBe(ann.fold)
    await noticesKeep(page, app)
    await topologyKeep(page, app)

    // 通知开着时换看法:仍是各看法自己的那一份
    await putNotices(page)
    await page.keyboard.press('Escape')
    for (const [m, want] of [['annotate', ann], ['compare', cmp], ['app', app]] as const) {
      await enterView(page, m)
      await expectLayout(page, want)
    }
    await enterView(page, 'annotate')
    await expectLayout(page, ann)
    await shot(page, testInfo, 'heights-annotate-notices-1640.png')
    await clearNotices(page)

    // compare 那一列只剩 965 宽(标注侧栏拖宽):三种看法都还是一行、一样高,annotate 下 K 线区上沿 ≤ 71;app 那一列没有
    // 标注侧栏、还宽,自己放得下全露,也照 compare 那一列收起 app 名
    await enterView(page, 'compare')
    const cmpWidth = await headWidth(page)
    const edge = (await page.getByTestId('ann-edge').boundingBox())!
    const x = edge.x + edge.width / 2, y = edge.y + edge.height / 4
    await drag(page, x, y, x - (cmpWidth - 965), y)
    await expect.poll(() => headWidth(page)).toBe(965)
    const seen: Layout[] = []
    const widths: number[] = []
    for (const m of ['compare', 'app', 'annotate'] as const) {
      await enterView(page, m)
      seen.push(await layout(page))
      widths.push(await headWidth(page))
    }
    expect(widths[1]).toBeGreaterThanOrEqual(CHART_ONE_ROW_MIN.none)
    expect(seen.map(l => [l.rows, l.headRows])).toEqual([['1', '1'], ['1', '1'], ['1', '1']])
    expect(seen.map(l => l.fold)).toEqual(['app', 'app', 'app'])
    expect(seen.map(frame)).toEqual([frame(seen[0]), frame(seen[0]), frame(seen[0])])
    expect(seen[2].klineTop).toBeLessThanOrEqual(71)
  })

  test('收窄:页头整条两行;图那一列跨过各条界线依次收起 app 名、键名、改两行,三种看法收起的一样多', async ({ page }, testInfo) => {
    // 左右栏都收起:图那一列 = 视口宽度减两条栏边,三种看法一样宽
    await page.addInitScript(([k]) => {
      localStorage.setItem(k, JSON.stringify({ leftCollapsed: true, annCollapsed: true, sidebar: false }))
    }, [PANELS_KEY])
    await openAnnotate(page, backend!)
    await enterLinked(page, 'compare')
    await enterLinked(page, 'app')                               // 先各跑一次,之后换看法不再等现算
    await enterView(page, 'annotate')

    // 页头:PAGE_ONE_ROW_MIN 一行,窄 1px 两行,第二行是通知区和 tip;两条头一起变,K 线那一块的上沿随之下移
    await page.setViewportSize({ width: PAGE_ONE_ROW_MIN, height: 850 })
    const one = await layout(page)
    expect(one.rows).toBe('1')
    await page.setViewportSize({ width: PAGE_ONE_ROW_MIN - 1, height: 850 })
    await expect.poll(async () => (await layout(page)).rows).toBe('2')
    const two = await layout(page)
    expect(two.bar - one.bar).toBe(29)                           // 32 → 61
    expect(two.wrapTop - one.wrapTop).toBe(29)
    const flow = (await page.getByTestId('flow-nav').boundingBox())!
    const notice = (await page.getByTestId('notice-area').boundingBox())!
    const tip = (await page.getByTestId('tip-group').boundingBox())!
    expect(notice.y).toBeGreaterThan(flow.y + flow.height)       // 通知区在第二行
    expect(tip.y).toBeGreaterThan(flow.y + flow.height)
    await putNotices(page)
    await page.keyboard.press('Escape')
    await expectLayout(page, two)                                 // 两行时来通知照样不动
    await clearNotices(page)

    // 图头:收起栏后图那一列比视口窄多少
    const offset = PAGE_ONE_ROW_MIN - 1 - (await page.getByTestId('chart-header').boundingBox())!.width
    const atColumn = async (w: number) => {
      await page.setViewportSize({ width: w + offset, height: 850 })
      await expect.poll(async () => (await page.getByTestId('chart-header').boundingBox())!.width).toBe(w)
    }
    const { none, app, keys } = CHART_ONE_ROW_MIN
    const cases: [number, ChartFold, string][] = [
      [none, 'none', '1'], [none - 1, 'app', '1'], [app, 'app', '1'], [app - 1, 'keys', '1'], [keys, 'keys', '1'], [keys - 1, 'keys', '2'],
    ]
    let prevHead = 0
    for (const [w, fold, rows] of cases) {
      await atColumn(w)
      const seen: Layout[] = []
      for (const m of ['compare', 'app', 'annotate'] as const) {
        await enterView(page, m)
        await expect.poll(async () => { const l = await layout(page); return [l.fold, l.headRows] }, `图那一列 ${w}、${m}`)
          .toEqual([fold, rows])
        const l = await layout(page)
        seen.push(l)
        const linked = m !== 'annotate'
        const keyLine = fold === 'keys'
        await expect(page.getByTestId('linked-app')).toBeVisible({ visible: linked && fold === 'none' })
        await expect(page.locator('[data-testid="mode-group"] .key')).toBeVisible({ visible: !keyLine })
        await expect(page.locator('[data-testid="tool-group"] .key')).toBeVisible({ visible: !keyLine })
        // 键名收起时,按钮的悬停先写键名那一句
        expect(await page.getByTestId('mode-annotate').getAttribute('title')).toMatch(keyLine ? /^mode: / : /^(?!mode: )/)
        expect(await page.locator('[data-testid="tool-group"] button').first().getAttribute('title'))
          .toMatch(keyLine ? /^tool: / : /^(?!tool: )/)
        // 都排在图头里,不出界
        const head = (await page.getByTestId('chart-header').boundingBox())!
        const disp = (await page.getByTestId('display-group').boundingBox())!
        expect(disp.x + disp.width).toBeLessThanOrEqual(head.x + head.width)
      }
      expect(seen.map(l => l.fold)).toEqual([fold, fold, fold])                           // 三种看法收起的一样多
      expect(seen.map(frame)).toEqual([frame(seen[0]), frame(seen[0]), frame(seen[0])])   // 一样高
      if (rows === '2') {
        expect(seen[0].head - prevHead).toBe(24)                  // 27 → 51
        const tool = (await page.getByTestId('tool-group').boundingBox())!
        const disp = (await page.getByTestId('display-group').boundingBox())!
        expect(disp.y).toBeGreaterThan(tool.y + tool.height)      // display 在第二行
        await shot(page, testInfo, 'heights-chart-two-rows.png')
      } else expect(seen[0].head).toBe(27)
      prevHead = seen[0].head
    }
  })

  test('三种看法的图那一列不一样宽:compare 那一列跨过界线时三种看法收起一样多、一样高,按最窄的一列算', async ({ page }) => {
    // 左栏收起,标注侧栏照默认开着(320)、诊断侧栏收着:compare、annotate 那一列比 app 那一列窄 320
    await page.addInitScript(([k]) => {
      localStorage.setItem(k, JSON.stringify({ leftCollapsed: true, sidebar: false }))
    }, [PANELS_KEY])
    await openAnnotate(page, backend!)
    await enterLinked(page, 'app')
    await enterLinked(page, 'compare')                           // 先各跑一次,之后换看法不再等现算
    const offset = 1640 - await headWidth(page)                  // 视口比 compare 那一列宽多少
    const { none, keys } = CHART_ONE_ROW_MIN
    // compare 那一列窄于全露的界线 1px(app 那一列比它宽 320,自己放得下全露);窄于 keys 的界线 1px(app 那一列自己
    // 一行放得下)
    for (const [w, fold, rows] of [[none - 1, 'app', '1'], [keys - 1, 'keys', '2']] as const) {
      await enterView(page, 'compare')
      await page.setViewportSize({ width: w + offset, height: 850 })
      await expect.poll(() => headWidth(page)).toBe(w)
      const seen: Layout[] = []
      const widths: number[] = []
      for (const m of ['compare', 'app', 'annotate'] as const) {
        await enterView(page, m)
        await expect.poll(async () => { const l = await layout(page); return [l.fold, l.headRows] }, `compare 那一列 ${w}、${m}`)
          .toEqual([fold, rows])
        seen.push(await layout(page))
        widths.push(await headWidth(page))
      }
      expect(widths[1] - widths[0]).toBe(320)                    // app 那一列确实宽 320,却和 compare 收起一样多
      expect(Math.min(...widths)).toBe(w)
      expect(chartHeaderFit(Math.min(...widths))).toEqual({ fold, rows: Number(rows) })
      expect(seen.map(frame)).toEqual([frame(seen[0]), frame(seen[0]), frame(seen[0])])   // 一样高,K 线不跳
    }
  })

  test('诊断侧栏比标注侧栏宽:app 那一列最窄,三种看法都按它收起,app 下图头不溢出;换到没有 app 的 pattern 不算它', async ({ page }, testInfo) => {
    // 左栏收起,标注侧栏照默认 320,诊断侧栏开着、拖到 640:app 那一列比 compare 那一列窄 320
    await page.addInitScript(([k]) => {
      localStorage.setItem(k, JSON.stringify({ leftCollapsed: true, sidebar: true, detailWidth: 640 }))
    }, [PANELS_KEY])
    await openAnnotate(page, backend!)
    await enterLinked(page, 'app')
    await enterLinked(page, 'compare')
    // compare 那一列 1100(只看它会判成全露一行),app 那一列 780(只收得下键名、要两行);视口约 1440,半屏 720 不截诊断侧栏
    const offset = 1640 - await headWidth(page)
    await page.setViewportSize({ width: 1100 + offset, height: 850 })
    await expect.poll(() => headWidth(page)).toBe(1100)
    const want = chartHeaderFit(1100 - 320)
    expect(want).toEqual({ fold: 'keys', rows: 2 })
    const seen: Layout[] = []
    const widths: number[] = []
    for (const m of ['compare', 'app', 'annotate'] as const) {
      await enterView(page, m)
      await expect.poll(async () => { const l = await layout(page); return [l.fold, l.headRows] }, m)
        .toEqual([want.fold, String(want.rows)])
      seen.push(await layout(page))
      widths.push(await headWidth(page))
      const fit = await headPartsFit(page)
      expect(fit.parts, m).toBeGreaterThanOrEqual(4)
      expect([fit.inside, fit.apart], `${m}:图头各组在图头里、不叠`).toEqual([true, true])
      if (m === 'app') await shot(page, testInfo, 'heights-app-narrowest.png')
    }
    expect(widths).toEqual([1100, 780, 1100])
    expect(seen.map(frame)).toEqual([frame(seen[0]), frame(seen[0]), frame(seen[0])])

    // 换到没有 app 的 pattern(旗形,本文件的 mapping 里没有它):compare、app 都点不了,诊断侧栏不算,annotate 按
    // compare 那一列 1100 收起(全露、一行);换回 W底 又按最窄的 app 那一列
    const pick = async (name: string) => {
      await page.getByTestId('top-pattern-button').click()
      await page.locator(`[data-testid="top-pattern-option"][data-name="${name}"]`).click()
      await expect.poll(() => page.evaluate(() => (window as any).__e2e.ann().currentPattern)).toBe(name)
    }
    const noApp = chartHeaderFit(1100)
    expect(noApp).toEqual({ fold: 'none', rows: 1 })
    await pick('旗形')
    await expect(page.getByTestId('mode-compare')).toBeDisabled()
    await expect(page.getByTestId('mode-app')).toBeDisabled()
    await expect.poll(async () => { const l = await layout(page); return [l.fold, l.headRows] }, '没有 app')
      .toEqual([noApp.fold, String(noApp.rows)])
    await pick('W底')
    await expect(page.getByTestId('mode-app')).toBeEnabled()
    await expect.poll(async () => { const l = await layout(page); return [l.fold, l.headRows] }, '有 app')
      .toEqual([want.fold, String(want.rows)])
  })

  test('最长的内容在界线上排成一行:不叠、不出界,undo、ok 露着', async ({ page }, testInfo) => {
    const LONG = 'a_rather_long_pattern_name_for_width'
    const APP = 'abcdefghijkl'                                     // 12 个字符(现有最长的 bottom_burst 也是 12 个)
    const WIDE = 'NAMMW'                                           // 行情里最宽的五个字母
    const real = await (await fetch(`${backend!.base}/mappings`)).json()
    await routeTo(page, backend!)
    await page.addInitScript(([k]) => {
      localStorage.setItem(k, JSON.stringify({ leftCollapsed: true, annCollapsed: true, sidebar: false }))
    }, [PANELS_KEY])
    // 两轮之间(look):一轮那一段写 next round 12,比在走时长
    const row = (no: number) => ({ step: no, round: no > 1 ? '2026-12-14-1' : null, last: no > 1 ? 'asked' : null, waiting: null, ordinal: 12,
      numbers_round: '2026-12-14-1', numbers_ordinal: 12, changed: null, problems: [], problems_bi: [] })
    await page.route(u => u.href === `${apiBase}/progress`,
                     r => r.fulfill({ json: { patterns: { [LONG]: row(1), 'W底': row(3) }, fixes: { fixing: 12, waiting: 12 } } }))
    const questions = Array.from({ length: 120 }, (_, i) => ({
      schema: 1, id: `q-e2e-${i}`, pattern: LONG, created: '20261214T010203.000Z', machine: 'pc', rank: 1,
      round: '2026-12-14-1', type: 'cap', topic: `第 ${i} 题`, text: '算不算？', options: ['算', '不算'], recommendation: 'a' }))
    await page.route(u => u.href === `${apiBase}/questions`,
                     r => r.fulfill({ json: { questions, chat_answers: [], problems: [], problems_bi: [] } }))
    await page.route(u => u.href === `${apiBase}/mappings`,
                     r => r.fulfill({ json: real.map((m: any) => (m.pattern === 'W底' ? { ...m, app: APP } : m)) }))
    await page.route(u => u.href.startsWith(`${apiBase}/preview?`), r => r.fulfill({ status: 500, body: 'e2e' }))
    await page.route(u => u.href.startsWith(`${apiBase}/peaks?`), r => r.fulfill({ status: 500, body: 'e2e' }))

    // 页头:很长的 pattern 名、next round 12、questions 120、tool_noted 12、tool_needs_you 12、四种通知,宽度正好是界线
    await page.setViewportSize({ width: PAGE_ONE_ROW_MIN, height: 850 })
    await page.goto('/')
    await page.waitForFunction(() => !!(window as any).__e2e)
    await page.evaluate(s => (window as any).__e2e.view.openSymbol(s), WIDE)
    await waitChart(page, WIDE)
    await page.evaluate(n => (window as any).__e2e.ann().setCurrentPattern(n), LONG)
    await expect(page.getByTestId('next-open')).toHaveText('questions 120')
    await expect(page.getByTestId('flow-noted')).toBeVisible()
    await expect(page.getByTestId('flow-waiting')).toBeVisible()
    await putNotices(page)
    await page.keyboard.press('Escape')
    await expect(page.getByTestId('notice-merged-chip')).toBeVisible()
    await expect.poll(() => page.evaluate(() =>
      (document.querySelector('[data-testid="notice-area"]') as HTMLElement).dataset.undoKind)).toBe('false')
    expect((await layout(page)).rows).toBe('1')
    const boxOf = async (sel: string) => (await page.locator(sel).first().boundingBox())!
    const nav = await boxOf('[data-testid="flow-nav"]')
    const inner = await boxOf('[data-testid="notice-area"] .inner')
    const tip = await boxOf('[data-testid="tip-group"]')
    expect(nav.x + nav.width).toBeLessThanOrEqual(inner.x)
    expect(inner.x + inner.width).toBeLessThanOrEqual(tip.x)
    expect(tip.x + tip.width).toBeLessThanOrEqual(PAGE_ONE_ROW_MIN)
    await expect(page.getByTestId('notice-undo-btn')).toBeVisible()
    await expect(page.getByTestId('notice-undo-ok')).toBeVisible()
    await shot(page, testInfo, 'heights-longest-header.png')
    await clearNotices(page)

    // 图头(compare):最宽的代码、12 个字符的 app 名、运行状态 load_failed、peaks load_failed,图那一列在每条界线上
    await page.getByTestId('top-pattern-button').click()
    await page.locator('[data-testid="top-pattern-option"][data-name="W底"]').click()
    await page.getByTestId('mode-compare').click()
    await expect(page.getByTestId('app-status')).toHaveText('load_failed')
    await expect(page.getByTestId('linked-app')).toHaveText(APP)
    await page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur())
    await page.keyboard.press('Shift+K')
    await expect(page.getByTestId('display-summary-head')).toHaveText('peaks load_failed')
    const offset = PAGE_ONE_ROW_MIN - (await page.getByTestId('chart-header').boundingBox())!.width
    for (const [fold, w] of Object.entries(CHART_ONE_ROW_MIN) as [ChartFold, number][]) {
      await page.setViewportSize({ width: w + offset, height: 850 })
      await expect.poll(async () => (await page.getByTestId('chart-header').boundingBox())!.width).toBe(w)
      await expect.poll(async () => { const l = await layout(page); return [l.fold, l.headRows] }).toEqual([fold, '1'])
      const head = await boxOf('[data-testid="chart-header"]')
      const parts = ['.symbol-title-bar', '[data-testid="mode-group"]', '[data-testid="tool-group"]',
                     ...(fold === 'none' ? ['[data-testid="linked-app"]'] : []), '[data-testid="app-status"]', '[data-testid="display-group"]']
      let right = head.x
      for (const sel of parts) {
        const b = await boxOf(`[data-testid="chart-header"] ${sel}`)
        expect(b.x, `${sel} 不和左边的叠(图那一列 ${w})`).toBeGreaterThanOrEqual(right)
        right = b.x + b.width
      }
      expect(right).toBeLessThanOrEqual(head.x + head.width)
      await expect(page.getByTestId('display-summary-head')).toHaveText('peaks load_failed')
      if (fold === 'none') await shot(page, testInfo, 'heights-longest-chart-header.png')
    }
  })
})

test.describe('两条头的高度只看宽度(扫描块)', () => {
  test.setTimeout(300_000)
  const scan = useSeedScan(NEW_STEP_SEED, smallScanName('header-heights'), 1)

  test('扫描块:开关拓扑浮窗、来了休眠草稿、点亮 brush、开显示设置,K 线区不动;两条头与标注块一样高', async ({ page }, testInfo) => {
    await routeTo(page, scan.backend())
    await openSeedChart(page, scan)
    const s = await layout(page)
    expect([s.rows, s.headRows]).toEqual(['1', '1'])
    await topologyKeep(page, s)
    await page.evaluate(() => { (window as any).__e2e.view.dormantDrafts = [{ pid: 'new_step', savedAt: 1 }] })
    await expect(page.getByTestId('dormant-banner')).toBeVisible()
    await expectLayout(page, s)
    await page.getByTestId('tool-brush').click()
    await expectLayout(page, s)
    await page.getByTestId('tool-brush').click()
    await page.getByTestId('display-button').click()
    await expect(page.getByTestId('display-popover')).toBeVisible()
    await expectLayout(page, s)
    await page.keyboard.press('Escape')
    await shot(page, testInfo, 'heights-scan-1640.png')
    await page.evaluate(() => { (window as any).__e2e.view.dormantDrafts = [] })

    // 回标注块(annotate,同一只股票):两条头与 K 线那一块的上沿、高度和扫描块一样
    await page.getByTestId('block-annotation').click()
    await expect.poll(() => viewOf(page, 'mode')).toBe('annotate')
    await expect.poll(async () => frame(await layout(page))).toEqual(frame(s))
  })
})
