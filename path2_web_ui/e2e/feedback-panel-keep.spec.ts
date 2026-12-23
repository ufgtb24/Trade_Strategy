import { test, expect, type Page, type TestInfo } from '@playwright/test'
import { copyFileSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { REPO, annState, boxesOf, drag, routeTo, settled, startBackend, stopBackend, xOf, type Backend } from './annotateHelpers'
import { closeDisplay, openDisplay } from './displayPopover'

/**
 * 反馈面板开着时草稿不丢(spec 6.13「作答面板」里面板不关与焦点按键的条款;实施票 07):
 * 1. 写了半句时平移(主图拖动)、缩放(滚轮、Ctrl+滚轮、副图 Shift+滚轮、副图 band 的缩放按钮)、副图滚动
 *    (拖低主副图分界线后改滚动位置、在滚动条的槽上点一下、按住滚动条拖)、主图按住 Shift 复制一天、复制一段:面板都还开着、草稿原样,
 *    复制的照旧进了剪贴板;平移完焦点还在 note 里,接着打的字接在后面。点图上别处(原地按下松开)也不关;
 *    字都删掉以后再点,照旧关、不存。
 * 2. 焦点在 note 里:Delete 只删字(选着的框、正在改的那条反馈都还在)、PageUp / PageDown 不换股、Shift+F / Shift+B 不点亮工具(打出
 *    大写字母)、空格打一个空格;焦点在面板的 node 按钮上:Delete 不删选着的框、也不删正在改的那条反馈,PageUp /
 *    PageDown 不换股,Shift+F / Shift+B 不点亮工具,空格不「点」按钮。对照:焦点离开面板后 PageDown 照旧换股。
 * 3. Esc 关面板、不存;Shift+L / Shift+R 改左右栏的宽:焦点在 body 时照常收起、面板还开着、整块在视口里、跟着竖带
 *    重新落位(不压竖带)、草稿原样;
 *    焦点在 note 里打出字母,在 node 按钮上什么都不做。
 * 4. 点页头的 tip 切语言不关面板、草稿原样(正是要看面板的悬停);点图头的 mode、页头的块页签 scan、左栏顶行的 symbol、
 *    random 是换上下文:没存的字先问一声(浏览器的确认框),不要就图和面板都不动,要才换、面板关。
 * 截图(元素级)挂在测试结果里:平移后的面板与竖带(panel-after-pan.png);PATH2_E2E_SHOTS 给了目录时另复制一份。
 *
 * 后端是 e2e/annotationBackend.py 起的测试后端(标注在临时目录,用 tests/path2_web/fixtures/annotation_grouping_v1
 * 的例子批次,mapping 手写:pattern W底 → bo_only,基准 node bo)。
 */

const GROUPING = join(REPO, 'tests/path2_web/fixtures/annotation_grouping_v1/batches')
const MAPPING = 'pattern: W底\nreference: bo\nfeatures:\n  w-pc-3: bo\n  w-pc-1: pk\n'
const SYMBOL = 'AAPL'
const DRAFT = '写了半句'

async function putFixture(b: Backend) {
  const local = (await (await fetch(`${b.base}/annotations`)).json()).fingerprint.local
  for (const f of readdirSync(GROUPING)) {
    const doc = JSON.parse(readFileSync(join(GROUPING, f), 'utf8'))
    writeFileSync(join(b.root, 'annotations', f), JSON.stringify({ ...doc, data_fingerprint: local }))
  }
}

/** 面板的草稿;另给 note(各行连起来的字)与 nodes(各行行首挂的 node):这份测试只看草稿在不在、变没变 */
const fbPanel = (page: Page) => page.evaluate(() => {
  const p = (window as any).__e2e.fb().panel
  if (!p) return null
  const o = JSON.parse(JSON.stringify(p))
  return { ...o, note: o.lines.map((l: any) => l.text).join('\n'),
           nodes: o.lines.flatMap((l: any) => l.nodes.map((b: any) => b.node)) }
})
const viewOf = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.view[key], k)
const toolOf = (page: Page) => page.evaluate(() => (window as any).__e2e.ann().tool)
const lastText = (page: Page) => page.evaluate(() => (window as any).__e2e.copyRef().lastText as string | null)
const clipboard = (page: Page) => page.evaluate(() => navigator.clipboard.readText())
const datesOf = (page: Page): Promise<string[]> =>
  page.evaluate(() => (window as any).__e2e.chartMain().getOption().xAxis[0].data)
const zoomOf = (page: Page) => page.evaluate(() => {
  const dz = (window as any).__e2e.chartMain().getOption().dataZoom[0]
  return [dz.start, dz.end] as [number, number]
})
const feedbackOf = async (page: Page) =>
  ((await annState(page)).charts.find((c: any) => c.symbol === SYMBOL)?.feedback ?? []) as any[]
const focusInPanel = (page: Page) => page.evaluate(() => {
  const ae = document.activeElement
  return !!ae && !!document.querySelector('[data-testid="feedback-panel"]')?.contains(ae)
})
const noteFocused = (page: Page) => page.evaluate(() =>
  document.activeElement === document.querySelector('[data-testid="feedback-note"]'))

/** 主图 K 线区里某个高度(0 = 顶,1 = 底)的页面坐标 y */
const klineAt = (page: Page, frac: number) => page.evaluate(f => {
  const g = (window as any).__e2e.chartMain().getOption().grid[0]
  return document.querySelector('.main-chart')!.getBoundingClientRect().top + g.top + g.height * f
}, frac)

/** 面板的外框(视口坐标) */
const panelBox = async (page: Page) => (await page.getByTestId('feedback-panel').boundingBox())!

/** 这一点不在面板上(按在面板上就不是「面板外」了) */
async function expectOutsidePanel(page: Page, x: number, y: number) {
  const b = await panelBox(page)
  expect(x < b.x || x > b.x + b.width || y < b.y || y > b.y + b.height, `(${x}, ${y}) 落在面板上`).toBe(true)
}

/** 截图:挂在测试结果里;PATH2_E2E_SHOTS 给了目录时另复制一份。 */
async function shot(page: Page, testInfo: TestInfo, name: string, selector: string) {
  const path = testInfo.outputPath(name)
  await page.locator(selector).screenshot({ path, scale: 'device' })
  await testInfo.attach(name, { path, contentType: 'image/png' })
  const dir = process.env.PATH2_E2E_SHOTS
  if (dir) { mkdirSync(dir, { recursive: true }); copyFileSync(path, join(dir, name)) }
}

async function waitChart(page: Page) {
  await expect(page.locator(`.symbol-title-bar [data-symbol="${SYMBOL}"]`)).toBeVisible()
  await expect.poll(() => page.evaluate(() =>
    ((window as any).__e2e.chartMain().getOption()?.xAxis?.[0]?.data ?? []).length)).toBeGreaterThan(100)
}

/** 打开 AAPL、选 W底、进 compare(bo_only 现算完),图窗缩到最后 200 根 */
async function enterCompare(page: Page, b: Backend) {
  await routeTo(page, b)
  await page.goto('/#sample=s-pc-11')
  await waitChart(page)
  await page.getByTestId('top-pattern-button').click()
  await page.locator('[data-testid="top-pattern-option"][data-name="W底"]').click()
  await expect.poll(() => page.evaluate(() => (window as any).__e2e.ann().currentPattern)).toBe('W底')
  await page.getByTestId('mode-compare').click()
  await expect.poll(() => viewOf(page, 'mode')).toBe('compare')
  await expect.poll(() => page.evaluate(() => (window as any).__e2e.view.linkedRun?.symbol ?? null),
                    { timeout: 60_000 }).toBe(SYMBOL)
  await page.evaluate(() => {
    const main = (window as any).__e2e.chartMain()
    const n = main.getOption().xAxis[0].data.length
    main.dispatchAction({ type: 'dataZoom', start: ((n - 200) / n) * 100, end: 100 })
  })
  await page.waitForTimeout(300)
}

/** 图窗里的 app 买点日(K 线下标,升序):照 app 声明的买点 node 从各 hit 取(同 render/fold.ts 的 buyDaysOf) */
const buyDaysInView = (page: Page): Promise<number[]> => page.evaluate(() => {
  const e2e = (window as any).__e2e
  const a = e2e.view.effectiveAnalysis, endNode: string = e2e.view.endNode
  const dz = e2e.chartMain().getOption().dataZoom[0]
  const byId = new Map<string, any>(a.events.map((e: any) => [e.instance_id, e]))
  const [nid, slot] = endNode.split('.')
  const days = new Set<number>()
  for (const h of a.hits) {
    const p = byId.get(h.node_index?.[nid])
    if (!p) continue
    const evs = slot ? (p.child_refs?.[slot] ?? []).map((id: string) => byId.get(id)).filter(Boolean) : [p]
    for (const e of evs) for (let i = e.start_idx; i <= e.end_idx; i++) days.add(i)
  }
  return [...days].filter(i => i >= dz.startValue && i <= dz.endValue).sort((x, y) => x - y)
})

/**
 * 对图窗里最晚的一个买点日前后 pad 根打开新反馈的面板(有 node 按钮可点);返回那个买点日的下标。
 * 几个测试共用一个后端:存过反馈的那个测试另给 pad,免得别的测试打开同范围时直接打开那条(同范围防重复)。
 */
async function openNearBuy(page: Page, pad = 3): Promise<number> {
  const ds = await datesOf(page)
  const buys = await buyDaysInView(page)
  expect(buys.length, '图窗里要有 app 的买点').toBeGreaterThan(0)
  const b = buys.at(-1)!
  const ok = await page.evaluate(([a, z]) => (window as any).__e2e.fb().open({ symbol: 'AAPL', start: a, end: z, target: 'range' }),
                                 [ds[Math.max(0, b - pad)], ds[Math.min(ds.length - 1, b + pad)]])
  expect(ok).toBe(true)
  await expect(page.getByTestId('feedback-panel')).toBeVisible()
  await expect(page.getByTestId('feedback-node').first()).toBeVisible()
  await page.waitForTimeout(100)            // 「点面板外就关」的监听隔一轮才挂上
  return b
}

/** 图窗里横向不压着面板(离面板左右各 30 像素以外)的几根 K 线下标,从左往右 */
async function freeIndexes(page: Page): Promise<number[]> {
  const b = await panelBox(page)
  const [lo, hi] = await page.evaluate(() => {
    const dz = (window as any).__e2e.chartMain().getOption().dataZoom[0]
    return [dz.startValue, dz.endValue] as [number, number]
  })
  const out: number[] = []
  for (let i = lo + 3; i <= hi - 3; i++) {
    const x = await xOf(page, i)
    if (x < b.x - 30 || x > b.x + b.width + 30) out.push(i)
  }
  return out
}

/** 在 note 里写下半句(光标在末尾) */
async function writeDraft(page: Page, text = DRAFT) {
  await page.getByTestId('feedback-note').click()
  await page.keyboard.type(text)
  await expect.poll(async () => (await fbPanel(page))?.note).toBe(text)
}

// 无头浏览器默认把滚动条藏成浮在内容上的(没有能按的一条);去掉 --hide-scrollbars,副图外框才有一条真滚动条可按
test.use({ viewport: { width: 2560, height: 1440 }, permissions: ['clipboard-read', 'clipboard-write'],
           launchOptions: { ignoreDefaultArgs: ['--hide-scrollbars'] } })

test.describe('反馈面板开着时草稿不丢', () => {
  test.setTimeout(600_000)
  let backend: Backend | null = null
  test.beforeAll(async () => {
    test.setTimeout(300_000)
    backend = await startBackend(undefined, { bo_only: MAPPING })
    await putFixture(backend)
  })
  test.afterAll(() => stopBackend(backend))

  test('平移、缩放、副图滚动、Shift 复制都不关面板、草稿原样;平移完接着打字;点别处也不关,没有没存的字才关', async ({ page }, testInfo) => {
    await enterCompare(page, backend!)
    await openNearBuy(page)
    await writeDraft(page)
    const saved = (await feedbackOf(page)).length

    // ── 平移:在 K 线区上部按下拖开(按下处不在面板上);面板留着,焦点还在 note,接着打的字接在后面 ──
    const y = await klineAt(page, 0.2)
    const free = await freeIndexes(page)
    expect(free.length).toBeGreaterThan(40)
    const x0 = await xOf(page, free[0]), x1 = await xOf(page, free[30])
    await expectOutsidePanel(page, x0, y)
    await expectOutsidePanel(page, x1, y)
    let zoom = await zoomOf(page)
    await drag(page, x0, y, x1, y)
    await expect.poll(() => zoomOf(page)).not.toEqual(zoom)
    expect(await fbPanel(page)).toMatchObject({ note: DRAFT })
    await expect.poll(() => noteFocused(page)).toBe(true)
    await page.keyboard.type('接着写')
    await expect.poll(async () => (await fbPanel(page))?.note).toBe(`${DRAFT}接着写`)
    await page.mouse.move(10, 10)
    await shot(page, testInfo, 'panel-after-pan.png', '.kline-wrap-v2')

    // ── 缩放:滚轮、Ctrl+滚轮 ──
    zoom = await zoomOf(page)
    await page.mouse.move(x1, y)
    await page.mouse.wheel(0, -300)
    await expect.poll(() => zoomOf(page)).not.toEqual(zoom)
    zoom = await zoomOf(page)
    await page.keyboard.down('Control')
    await page.mouse.wheel(0, 300)
    await page.keyboard.up('Control')
    await expect.poll(() => zoomOf(page)).not.toEqual(zoom)
    expect(await fbPanel(page)).toMatchObject({ note: `${DRAFT}接着写` })

    // ── 副图 band 的缩放:图头 display 弹层里的 + / − 按钮(点 display、点按钮后焦点还回 note)、Shift+滚轮(往按钮那一下的
    //    反方向);弹层开着时按在图上只会关弹层,拖分界线之前再点一下 display 关上(也不关面板) ──
    await openDisplay(page)
    await expect.poll(() => noteFocused(page)).toBe(true)
    const readout = page.locator('.band-zoom-readout')
    const btns = page.locator('.band-zoom-controls .band-zoom-btn')
    const up = await btns.nth(1).isEnabled()                 // 放得大就点 +,否则点 −
    let factor = await readout.textContent()
    await btns.nth(up ? 1 : 0).click()
    await expect(readout).not.toHaveText(factor!)
    await expect.poll(() => noteFocused(page)).toBe(true)
    factor = await readout.textContent()
    const sub = (await page.locator('.sub-outer').boundingBox())!
    await page.mouse.move(sub.x + sub.width / 2, sub.y + Math.min(sub.height / 2, 60))
    await page.keyboard.down('Shift')
    await page.mouse.wheel(0, up ? 100 : -100)
    await page.keyboard.up('Shift')
    await expect(readout).not.toHaveText(factor!)
    expect(await fbPanel(page)).toMatchObject({ note: `${DRAFT}接着写` })
    await closeDisplay(page)
    expect(await fbPanel(page)).toMatchObject({ note: `${DRAFT}接着写` })

    // ── 副图滚动:先把主副图分界线往下拖(副图外框变矮、滚得动了;拖分界线也不关面板),再改滚动位置、
    //    在滚动条的槽上点一下(原地按下松开,翻一页)、按住滚动条拖 ──
    const divider = (await page.locator('.resizable-divider').boundingBox())!
    const pb = await panelBox(page)
    const dx = pb.x > divider.x + 200 ? divider.x + 100 : pb.x + pb.width + 100
    await expectOutsidePanel(page, dx, divider.y + divider.height / 2)
    await page.mouse.move(dx, divider.y + divider.height / 2)
    await page.mouse.down()
    await page.mouse.move(dx, divider.y + divider.height / 2 + 150, { steps: 8 })
    await page.mouse.up()
    await page.waitForTimeout(300)
    expect(await fbPanel(page)).toMatchObject({ note: `${DRAFT}接着写` })
    const outer = page.locator('.sub-outer')
    expect(await outer.evaluate(el => el.scrollHeight - el.clientHeight), '副图外框要滚得动').toBeGreaterThan(0)
    await outer.evaluate(el => { el.scrollTop = 0 })
    await page.waitForTimeout(200)
    await outer.evaluate(el => { el.scrollTop = Math.round((el.scrollHeight - el.clientHeight) / 2) })
    await page.waitForTimeout(200)
    expect(await fbPanel(page)).toMatchObject({ note: `${DRAFT}接着写` })
    const bar = await outer.evaluate((el: HTMLElement) => {
      const r = el.getBoundingClientRect()
      return { w: el.offsetWidth - el.clientWidth, right: r.right, top: r.top, height: r.height,
               thumb: r.top + (el.scrollTop + el.clientHeight / 2) / el.scrollHeight * r.height }
    })
    expect(bar.w, '副图外框要有滚动条').toBeGreaterThan(0)
    const bx = bar.right - bar.w / 2 - 1
    let top0 = await outer.evaluate(el => el.scrollTop)
    await page.mouse.move(bx, bar.top + bar.height - 20)           // 槽的下端(滑块在中间):点一下翻一页
    await page.mouse.down()
    await page.mouse.up()
    await expect.poll(() => outer.evaluate(el => el.scrollTop)).not.toBe(top0)
    await page.waitForTimeout(200)
    expect(await fbPanel(page)).toMatchObject({ note: `${DRAFT}接着写` })
    const thumb = (await outer.evaluate((el: HTMLElement) => {
      const r = el.getBoundingClientRect()
      return r.top + (el.scrollTop + el.clientHeight / 2) / el.scrollHeight * r.height
    }))
    top0 = await outer.evaluate(el => el.scrollTop)
    await page.mouse.move(bx, thumb)                               // 按住滚动条(滑块一带)往上拖
    await page.mouse.down()
    await page.mouse.move(bx, bar.top + 6, { steps: 6 })
    await page.mouse.up()
    await expect.poll(() => outer.evaluate(el => el.scrollTop)).not.toBe(top0)
    await page.waitForTimeout(200)
    expect(await fbPanel(page)).toMatchObject({ note: `${DRAFT}接着写` })
    await expect.poll(() => noteFocused(page)).toBe(true)

    // ── 主图按住 Shift 复制一天、一段:照旧进剪贴板,面板留着 ──
    const ds2 = await datesOf(page)
    const spots = await freeIndexes(page)
    expect(spots.length).toBeGreaterThan(20)
    const i = spots[0], j0 = spots[5], j1 = spots[15]
    const yc = await klineAt(page, 0.2)
    await expectOutsidePanel(page, await xOf(page, i), yc)
    await page.mouse.move(await xOf(page, i), yc)
    await page.keyboard.down('Shift')
    await page.mouse.down()
    await page.mouse.up()
    await page.keyboard.up('Shift')
    await expect.poll(() => lastText(page)).toBe(`AAPL W底 day ${ds2[i]}`)
    await expect.poll(() => clipboard(page)).toBe(`AAPL W底 day ${ds2[i]}`)
    await page.keyboard.down('Shift')
    await expectOutsidePanel(page, await xOf(page, j1), yc)
    await drag(page, await xOf(page, j0), yc, await xOf(page, j1), yc)
    await page.keyboard.up('Shift')
    await expect.poll(() => clipboard(page)).toBe(`AAPL W底 range ${ds2[j0]}→${ds2[j1]}`)
    await page.waitForTimeout(200)
    expect(await fbPanel(page)).toMatchObject({ note: `${DRAFT}接着写` })

    // ── 点图上别处(原地按下松开):有没存的字,不关;字都删掉以后再点,照旧关,不存 ──
    await page.mouse.click(await xOf(page, i), yc)
    await page.waitForTimeout(200)
    expect(await fbPanel(page)).toMatchObject({ note: `${DRAFT}接着写` })
    await expect(page.getByTestId('feedback-unsaved')).toBeVisible()
    await page.getByTestId('feedback-note').click()
    await page.keyboard.press('Control+A')
    await page.keyboard.press('Delete')
    await expect(page.getByTestId('feedback-unsaved')).toHaveCount(0)
    await page.mouse.click(await xOf(page, i), yc)
    await expect.poll(() => fbPanel(page)).toBeNull()
    await settled(page)
    expect((await feedbackOf(page)).length).toBe(saved)
  })

  test('焦点在面板里:Delete、PageUp / PageDown、Shift+F / Shift+B、空格只作用于面板;离开面板后照旧', async ({ page }) => {
    await enterCompare(page, backend!)
    await page.getByTestId('finder-tab-charts').click()
    await expect(page.locator(`[data-testid="charts-row"][data-symbol="${SYMBOL}"]`)).toBeVisible()
    const boxId = boxesOf(await annState(page), SYMBOL)[0].id as string
    const boxes = boxesOf(await annState(page), SYMBOL).length

    // ── 新开的面板,另选着一个框(焦点不在面板里时 Delete 删的就是它) ──
    await openNearBuy(page, 2)
    await page.evaluate(id => (window as any).__e2e.ann().selectBox(id), boxId)
    await expect.poll(() => page.evaluate(() => (window as any).__e2e.ann().selectedBoxId)).toBe(boxId)
    await writeDraft(page)

    // 焦点在 note 里:Delete 只删字,PageUp / PageDown 不换股,Shift+F / Shift+B 打出字母、不点亮工具,空格是空格
    await page.keyboard.press('Home')
    await page.keyboard.press('Delete')
    await expect.poll(async () => (await fbPanel(page))?.note).toBe(DRAFT.slice(1))
    for (const k of ['PageDown', 'PageUp']) {                // 在 note 里是挪光标,所以下面先回到末尾
      await page.keyboard.press(k)
      await page.waitForTimeout(200)
      expect(await viewOf(page, 'symbol'), k).toBe(SYMBOL)
    }
    await page.keyboard.press('End')
    for (const k of ['Shift+F', 'Shift+B']) {
      await page.keyboard.press(k)
      await page.waitForTimeout(100)
      expect(await toolOf(page), k).toBeNull()
    }
    await page.keyboard.press('Space')
    await expect.poll(async () => (await fbPanel(page))?.note).toBe(`${DRAFT.slice(1)}FB `)
    expect(boxesOf(await annState(page), SYMBOL).length).toBe(boxes)

    // 焦点在 node 按钮上:Delete 不删框,PageUp / PageDown 不换股,Shift+F / Shift+B 不点亮工具,空格不「点」按钮
    const nodeBtn = page.getByTestId('feedback-node').first()
    await nodeBtn.focus()
    expect(await focusInPanel(page)).toBe(true)
    const nodesBefore = (await fbPanel(page))!.nodes
    // 每按一下各查一次(一下出事后面就不在原地了,混着按会互相抵消,如 PageDown 再 PageUp 又换回来)
    await page.keyboard.press('Delete')
    await page.waitForTimeout(200)
    await settled(page)
    expect(boxesOf(await annState(page), SYMBOL).length, 'Delete').toBe(boxes)
    expect(await page.evaluate(() => (window as any).__e2e.ann().selectedBoxId)).toBe(boxId)
    for (const k of ['PageDown', 'PageUp']) {
      await page.keyboard.press(k)
      await page.waitForTimeout(200)
      expect(await viewOf(page, 'symbol'), k).toBe(SYMBOL)
    }
    for (const k of ['Shift+F', 'Shift+B']) {
      await page.keyboard.press(k)
      await page.waitForTimeout(100)
      expect(await toolOf(page), k).toBeNull()
    }
    await page.keyboard.press('Space')
    await page.waitForTimeout(200)
    expect((await fbPanel(page))!.nodes, 'Space').toEqual(nodesBefore)
    expect((await fbPanel(page))!.note).toBe(`${DRAFT.slice(1)}FB `)
    expect(await focusInPanel(page)).toBe(true)

    // ── 存下这条,选中它再打开(正在改的那条):焦点在 node 按钮上按 Delete 不删它 ──
    const before = new Set((await feedbackOf(page)).map((f: any) => f.id))
    await page.getByTestId('feedback-note').focus()
    await page.keyboard.press('Enter')
    await expect.poll(() => fbPanel(page)).toBeNull()
    await settled(page)
    const fresh = (await feedbackOf(page)).find((f: any) => !before.has(f.id))
    expect(fresh, '刚存下的那条').toBeTruthy()
    await page.evaluate(id => { const fb = (window as any).__e2e.fb(); fb.select(id); fb.open({ id }) }, fresh.id)
    await expect(page.getByTestId('feedback-panel')).toHaveAttribute('data-editing', fresh.id)
    await page.waitForTimeout(100)
    // 焦点在 note 里:Delete 只删字,这条反馈还在
    await page.getByTestId('feedback-note').focus()
    await page.keyboard.press('End')
    await page.keyboard.press('ArrowLeft')
    await page.keyboard.press('Delete')
    await expect.poll(async () => (await fbPanel(page))?.note).toBe(`${fresh.note.slice(0, -1)}`)
    // 焦点在 node 按钮上:Delete 不删它
    await page.getByTestId('feedback-node').first().focus()
    await page.keyboard.press('Delete')
    await page.waitForTimeout(300)
    await settled(page)
    expect((await feedbackOf(page)).some((f: any) => f.id === fresh.id)).toBe(true)
    expect(await fbPanel(page)).toMatchObject({ editingId: fresh.id, note: `${fresh.note.slice(0, -1)}` })

    // ── 对照:Esc 关掉面板、焦点不在面板里时 PageUp / PageDown 照旧换股 ──
    await page.keyboard.press('Escape')
    await expect.poll(() => fbPanel(page)).toBeNull()
    await page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur())
    const rows = await page.locator('[data-testid="charts-row"]').evaluateAll(els => els.map(e => e.getAttribute('data-symbol')))
    const at = rows.indexOf(SYMBOL)
    await page.keyboard.press(at < rows.length - 1 ? 'PageDown' : 'PageUp')
    await expect.poll(() => viewOf(page, 'symbol')).not.toBe(SYMBOL)
  })

  test('Esc 关面板、不存;Shift+L / Shift+R 改栏宽时面板还开着、在视口里,焦点在面板里时不收栏', async ({ page }) => {
    await enterCompare(page, backend!)
    const saved = (await feedbackOf(page)).length

    // ── Esc:焦点在 note 里也是关面板、不存 ──
    await openNearBuy(page)
    await writeDraft(page)
    await page.keyboard.press('Escape')
    await expect.poll(() => fbPanel(page)).toBeNull()
    await settled(page)
    expect((await feedbackOf(page)).length).toBe(saved)

    // ── Shift+L / Shift+R:焦点在 body(面板不抢焦点,这是常态) ──
    await openNearBuy(page)
    await writeDraft(page)
    await page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur())
    const vp = page.viewportSize()!
    const inViewport = async () => {
      const b = await panelBox(page)
      return b.x >= 0 && b.y >= 0 && b.x + b.width <= vp.width + 0.5 && b.y + b.height <= vp.height + 0.5
    }
    /** 面板跟着竖带重新落位:不压竖带(在它左边或右边) */
    const besideBand = async () => {
      const b = await panelBox(page)
      const band = (await page.getByTestId('feedback-selected-band').boundingBox())!
      return b.x >= band.x + band.width - 1 || b.x + b.width <= band.x + 1
    }
    for (const [k, col] of [['Shift+L', 'left-clip'], ['Shift+R', 'annotation-sidebar']] as const) {
      await expect(page.getByTestId(col)).toBeVisible()
      await page.keyboard.press(k)
      await expect(page.getByTestId(col)).toBeHidden()
      await page.waitForTimeout(300)
      expect(await fbPanel(page)).toMatchObject({ note: DRAFT })
      expect(await inViewport()).toBe(true)
      expect(await besideBand()).toBe(true)
      await page.keyboard.press(k)
      await expect(page.getByTestId(col)).toBeVisible()
      await page.waitForTimeout(300)
      expect(await fbPanel(page)).toMatchObject({ note: DRAFT })
      expect(await inViewport()).toBe(true)
      expect(await besideBand()).toBe(true)
    }

    // ── 焦点在 note 里:打出字母,不收栏;在 node 按钮上:什么都不做 ──
    await page.getByTestId('feedback-note').focus()
    await page.keyboard.press('End')
    await page.keyboard.press('Shift+L')
    await page.keyboard.press('Shift+R')
    await expect.poll(async () => (await fbPanel(page))?.note).toBe(`${DRAFT}LR`)
    await page.getByTestId('feedback-node').first().focus()
    await page.keyboard.press('Shift+L')
    await page.keyboard.press('Shift+R')
    await page.waitForTimeout(300)
    await expect(page.getByTestId('left-clip')).toBeVisible()
    await expect(page.getByTestId('annotation-sidebar')).toBeVisible()
    expect(await fbPanel(page)).toMatchObject({ note: `${DRAFT}LR` })
  })

  test('点页头 tip 不关面板、草稿原样;点图头 mode、页头块页签 scan、左栏清单的一行、random 先问一声,不要就都不动,要才换', async ({ page }) => {
    await enterCompare(page, backend!)
    await openNearBuy(page)
    await writeDraft(page)
    // tip:切语言正是为了看面板的悬停,面板不关
    for (const lang of ['zh', 'en']) {
      await page.getByTestId(`tip-${lang}`).click()
      await expect(page.getByTestId(`tip-${lang}`)).toHaveClass(/\bon\b/)
      await page.waitForTimeout(200)
      expect(await fbPanel(page)).toMatchObject({ note: DRAFT })
    }
    /** 点一下、在确认框里选一样;返回框里的字(没弹为空) */
    const answer = async (go: boolean, click: () => Promise<void>) => {
      let said = ''
      page.once('dialog', async (d) => { said = d.message(); await (go ? d.accept() : d.dismiss()) })
      await click()
      await expect.poll(() => said).toMatch(/not saved/)
      await page.waitForTimeout(200)
    }
    // 图头 mode:换上下文。不要:看法、面板都不动
    await answer(false, () => page.getByTestId('mode-annotate').click())
    expect([await viewOf(page, 'mode'), (await fbPanel(page))?.note]).toEqual(['compare', DRAFT])
    await answer(true, () => page.getByTestId('mode-annotate').click())
    await expect.poll(() => fbPanel(page)).toBeNull()
    await expect.poll(() => viewOf(page, 'mode')).toBe('annotate')
    // 页头块页签 scan:同样
    /** 回到 compare 下的 AAPL:等现算的 app 跑完,图窗缩到最后 200 根 */
    const readyCompare = async () => {
      await expect.poll(() => viewOf(page, 'mode')).toBe('compare')
      await expect.poll(() => page.evaluate(() => (window as any).__e2e.view.linkedRun?.symbol ?? null),
                        { timeout: 60_000 }).toBe(SYMBOL)
      await page.evaluate(() => {
        const main = (window as any).__e2e.chartMain()
        const n = main.getOption().xAxis[0].data.length
        main.dispatchAction({ type: 'dataZoom', start: ((n - 200) / n) * 100, end: 100 })
      })
      await page.waitForTimeout(300)
    }
    await page.getByTestId('mode-compare').click()
    await readyCompare()
    await openNearBuy(page)
    await writeDraft(page)
    await answer(false, () => page.getByTestId('mode-scan').click())
    expect([await viewOf(page, 'scanView'), (await fbPanel(page))?.note]).toEqual([false, DRAFT])
    await answer(true, () => page.getByTestId('mode-scan').click())
    await expect.poll(() => fbPanel(page)).toBeNull()
    await expect.poll(() => viewOf(page, 'scanView')).toBe(true)
    // 左栏(回标注块,落回 compare、还是这只):点进 symbol 输入框不换图,面板留着;在里面回车换图、点清单里的一行、random 才问
    await page.getByTestId('block-annotation').click()
    await readyCompare()
    await openNearBuy(page)
    await writeDraft(page)
    await page.getByTestId('symbol-input').click()
    await page.waitForTimeout(200)
    expect(await fbPanel(page)).toMatchObject({ note: DRAFT })
    await page.getByTestId('finder-tab-charts').click()
    const other = page.locator(`[data-testid="charts-row"]:not([data-symbol="${SYMBOL}"])`).first()
    await answer(false, () => other.click())
    expect([await viewOf(page, 'symbol'), (await fbPanel(page))?.note]).toEqual([SYMBOL, DRAFT])
    await answer(false, () => page.getByTestId('random-button').click())
    expect([await viewOf(page, 'symbol'), (await fbPanel(page))?.note]).toEqual([SYMBOL, DRAFT])
    await answer(true, () => other.click())
    await expect.poll(() => fbPanel(page)).toBeNull()
    await expect.poll(() => viewOf(page, 'symbol')).not.toBe(SYMBOL)
  })
})
