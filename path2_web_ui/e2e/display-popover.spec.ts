import { test, expect, type Page } from '@playwright/test'
import { readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { REPO, annState, boxesOf, routeTo, startBackend, stopBackend, xOf, type Backend } from './annotateHelpers'
import { closeDisplay, openDisplay } from './displayPopover'
import { CHART_ONE_ROW_MIN } from '../src/components/headerFit'

/**
 * 图头最右的 display(显示设置):
 * 1. 图上方没有整宽的控件条;app 下弹层里显示档位、副图缩放、拓扑面板、滑块都能用,peaks 变灰;node 勾选与拓扑面板里点 node 是
 *    同一个开关,按钮上藏了 node 时写 nodes k/n;
 * 2. annotate 下弹层里只有 peaks 能点,其余变灰、悬停写原因;
 * 3. Shift+K 在 annotate、compare 下开关 peaks(按钮上写 peaks),焦点在输入框里打字不触发,app 下无效;
 * 4. 诊断侧栏用右栏栏边的小箭头和 Shift+R 开关(app、扫描块各一例);
 * 5. 开着作答面板时点 display、在弹层里切各开关(含副图缩放),面板不关、草稿原样;弹层开着时按一下 Esc 只关弹层,
 *    作答面板、亮着的工具、选中都还在;
 * 6. 图那一列窄到摘要放不下时,peaks 一段完整,档位、nodes 一段截成省略号,完整的在悬停;再窄到那一段截光,
 *    按钮停在 display ▾ 加 peaks 的宽度,peaks 仍完整。图头收起 app 名、键名、折两行只看宽度(components/headerFit.ts),
 *    先窄到图头已折两行,之后再窄就只剩摘要在截。
 *
 * 后端是 e2e/annotationBackend.py 起的测试后端(标注在临时目录,用 tests/path2_web/fixtures/annotation_grouping_v1
 * 的例子批次,mapping 手写:pattern W底 → bo_only,基准 node bo)。截图挂在测试结果里(display-*.png)。
 */

const GROUPING = join(REPO, 'tests/path2_web/fixtures/annotation_grouping_v1/batches')
const MAPPING = 'pattern: W底\nreference: bo\nfeatures:\n  w-pc-3: bo\n  w-pc-1: pk\n'
const SYMBOL = 'AAPL'
const DRAFT = '写了半句'
const APP_ONLY = 'only in compare / app / scan: annotate draws no app output'

async function putFixture(b: Backend) {
  const local = (await (await fetch(`${b.base}/annotations`)).json()).fingerprint.local
  for (const f of readdirSync(GROUPING)) {
    const doc = JSON.parse(readFileSync(join(GROUPING, f), 'utf8'))
    writeFileSync(join(b.root, 'annotations', f), JSON.stringify({ ...doc, data_fingerprint: local }))
  }
}

const viewOf = (page: Page, k: string) => page.evaluate(key => JSON.parse(JSON.stringify((window as any).__e2e.view[key] ?? null)), k)
const fbNote = (page: Page) => page.evaluate(() => {
  const p = (window as any).__e2e.fb().panel
  return p ? (p.lines as any[]).map(l => l.text).join('\n') : null
})
const blur = (page: Page) => page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur())
const head = (page: Page) => page.getByTestId('display-summary-head')

/** 打开 AAPL(annotate),选 pattern W底 */
async function openAnnotate(page: Page, b: Backend) {
  await routeTo(page, b)
  await page.goto('/#sample=s-pc-11')
  await expect(page.locator(`.symbol-title-bar [data-symbol="${SYMBOL}"]`)).toBeVisible()
  await expect.poll(() => page.evaluate(() =>
    ((window as any).__e2e.chartMain().getOption()?.xAxis?.[0]?.data ?? []).length)).toBeGreaterThan(100)
  await page.getByTestId('top-pattern-button').click()
  await page.locator('[data-testid="top-pattern-option"][data-name="W底"]').click()
  await expect.poll(() => page.evaluate(() => (window as any).__e2e.ann().currentPattern)).toBe('W底')
}

/** 切到 compare 或 app(当前 pattern 的 app bo_only 现算完),图窗缩到最后 200 根 */
async function enterLinked(page: Page, m: 'compare' | 'app') {
  await page.getByTestId(`mode-${m}`).click()
  await expect.poll(() => viewOf(page, 'mode')).toBe(m)
  await expect.poll(() => page.evaluate(() => (window as any).__e2e.view.linkedRun?.symbol ?? null),
                    { timeout: 60_000 }).toBe(SYMBOL)
  await page.evaluate(() => {
    const main = (window as any).__e2e.chartMain()
    const n = main.getOption().xAxis[0].data.length
    main.dispatchAction({ type: 'dataZoom', start: ((n - 200) / n) * 100, end: 100 })
  })
  await page.waitForTimeout(300)
}

test.use({ viewport: { width: 1640, height: 900 } })

test.describe('图头 display 弹层(显示设置)', () => {
  test.setTimeout(300_000)
  let backend: Backend | null = null
  test.beforeAll(async () => {
    test.setTimeout(300_000)
    backend = await startBackend(undefined, { bo_only: MAPPING })
    await putFixture(backend)
  })
  test.afterAll(() => stopBackend(backend))

  test('app:图上方没有整宽的控件条;档位、副图缩放、拓扑面板、滑块在弹层里能用,peaks 变灰;node 勾选与拓扑面板同步', async ({ page }, testInfo) => {
    await openAnnotate(page, backend!)
    await enterLinked(page, 'app')
    await expect(page.locator('.header-row, .level-bar')).toHaveCount(0)
    await expect(page.getByTestId('display-popover')).toHaveCount(0)

    await openDisplay(page)
    await expect(page.getByTestId('display-popover').locator('.sec')).toHaveText(['layers', 'size', 'panels'])
    // peaks:app 下变灰、悬停写原因
    await expect(page.getByTestId('ref-peaks')).toBeDisabled()
    await expect(page.getByTestId('ref-group').locator('label')).toHaveAttribute('title', 'only in annotate / compare, with a symbol open')
    // 显示档位
    await page.getByTestId('level-control').getByRole('button', { name: 'detected', exact: true }).click()
    await expect.poll(() => viewOf(page, 'level')).toBe('detected')
    await expect(page.getByTestId('level-control').getByRole('button', { name: 'detected', exact: true })).toHaveClass(/\bon\b/)
    await expect(page.getByTestId('display-summary-tail')).toHaveText('detected')
    // 副图缩放:+(放不大就 −)读数跟着变
    const readout = page.locator('.band-zoom-readout')
    const before = await readout.textContent()
    const plus = page.getByTestId('band-zoom-plus')
    await ((await plus.isEnabled()) ? plus : page.getByTestId('band-zoom-minus')).click()
    await expect(readout).not.toHaveText(before!)
    // 滑块、拓扑面板
    const slider = page.getByTestId('panel-toggle-slider')
    const sliderWas = await slider.isChecked()
    await slider.click()
    await expect(slider).toBeChecked({ checked: !sliderWas })
    await expect.poll(() => page.evaluate(() =>
      JSON.parse(localStorage.getItem('path2_web_ui.panels.v1') ?? '{}').slider)).toBe(!sliderWas)
    await slider.click()
    const topo = page.getByTestId('panel-toggle-topology')
    if (await topo.isChecked()) await topo.click()
    await expect(page.locator('.topo')).toHaveCount(0)
    await topo.click()
    await expect(page.locator('.topo')).toBeVisible()

    // node:弹层里勾掉第一个,拓扑面板里那个节点同步藏起,按钮上写 nodes k/n
    const nodes: string[] = await page.evaluate(() =>
      (window as any).__e2e.view.effectivePattern.topology.nodes.map((n: any) => n.node_id))
    expect(nodes.length).toBeGreaterThan(1)
    const n0 = nodes[0]
    await page.locator(`[data-testid="display-node"][data-node="${n0}"]`).uncheck()
    await expect(page.locator(`.topo [data-node-id="${n0}"]`)).toHaveClass(/\boff\b/)
    await expect(page.getByTestId('display-summary-tail')).toHaveText(`detected · nodes ${nodes.length - 1}/${nodes.length}`)
    await page.screenshot({ path: testInfo.outputPath('display-app-open.png'), scale: 'device' })
    // 拓扑面板里点 node(弹层开着时按在别处只会关弹层,先关上),弹层勾选同步
    await closeDisplay(page)
    await page.locator(`.topo [data-node-id="${n0}"]`).click()
    await expect(page.locator(`.topo [data-node-id="${n0}"]`)).not.toHaveClass(/\boff\b/)
    await openDisplay(page)
    await expect(page.locator(`[data-testid="display-node"][data-node="${n0}"]`)).toBeChecked()
    await expect(page.getByTestId('display-summary-tail')).toHaveText('detected')
    await topo.click()                                       // 收尾:拓扑面板关上(开没开记在浏览器里)
    await expect(page.locator('.topo')).toHaveCount(0)
  })

  test('annotate:弹层里只有 peaks 能点,其余变灰、悬停写原因;Shift+K 开关 peaks,输入框里打字不触发', async ({ page }, testInfo) => {
    await openAnnotate(page, backend!)
    await openDisplay(page)
    await expect(page.getByTestId('ref-peaks')).toBeEnabled()
    for (const name of ['in_hit', 'qualified', 'detected']) {
      await expect(page.getByTestId('level-control').getByRole('button', { name, exact: true })).toBeDisabled()
    }
    await expect(page.getByTestId('display-row-band-zoom').getByRole('button')).toHaveCount(3)
    for (const b of await page.getByTestId('display-row-band-zoom').getByRole('button').all()) await expect(b).toBeDisabled()
    await expect(page.getByTestId('panel-toggle-topology')).toBeDisabled()
    await expect(page.getByTestId('panel-toggle-slider')).toBeDisabled()
    await expect(page.getByTestId('panel-toggle-slider')).toBeChecked()             // annotate 下滑块常显
    for (const row of ['level', 'nodes', 'band-zoom', 'topology']) {
      await expect(page.getByTestId(`display-row-${row}`).locator('.key')).toHaveAttribute('title', APP_ONLY)
    }
    // nodes 一行没有可勾的:空态的 none(灰),悬停写原因
    const none = page.getByTestId('display-row-nodes').locator('.none')
    await expect(none).toHaveText('none')
    await expect(none).toHaveAttribute('title', APP_ONLY)
    expect(await none.evaluate(el => getComputedStyle(el).color)).toBe('rgb(156, 163, 175)')   // --ink-empty
    await page.screenshot({ path: testInfo.outputPath('display-annotate-open.png'), scale: 'device' })
    // 点过弹层里的勾选,焦点不落在勾选框上:接着按 Shift+K 照样开关 peaks(不先挪开焦点)
    await page.getByTestId('ref-peaks').check()
    await expect(head(page)).toHaveText(/^peaks/)
    await page.keyboard.press('Shift+K')
    await expect(head(page)).toHaveCount(0)
    await expect(page.getByTestId('ref-peaks')).not.toBeChecked()
    await closeDisplay(page)

    // Shift+K:焦点不在输入框里时开关 peaks,按钮上写 peaks
    await blur(page)
    await expect(head(page)).toHaveCount(0)
    await page.keyboard.press('Shift+K')
    await expect(head(page)).toHaveText(/^peaks/)
    await expect.poll(() => page.evaluate(() => (window as any).__e2e.chartMain().getOption().series
      .some((s: any) => s.name === 'ref-peaks' && (s.data ?? []).length > 0))).toBe(true)
    await page.keyboard.press('Shift+K')
    await expect(head(page)).toHaveCount(0)
    // 焦点在 symbol 输入框里:打出大写 K,不开 peaks
    const input = page.getByTestId('symbol-input')
    await input.fill('')
    await input.focus()
    await page.keyboard.press('Shift+K')
    await expect(input).toHaveValue('K')
    await expect(head(page)).toHaveCount(0)
    await input.fill('')
    await blur(page)

    // compare 下照样起作用;app 下无效
    await enterLinked(page, 'compare')
    await blur(page)
    await page.keyboard.press('Shift+K')
    await expect(head(page)).toHaveText(/^peaks/)
    await page.keyboard.press('Shift+K')
    await expect(head(page)).toHaveCount(0)
    await enterLinked(page, 'app')
    await blur(page)
    await page.keyboard.press('Shift+K')
    await page.waitForTimeout(300)
    await expect(head(page)).toHaveCount(0)
  })

  test('诊断侧栏:栏边小箭头和 Shift+R 开关(app、扫描块各一例)', async ({ page }) => {
    await openAnnotate(page, backend!)
    await enterLinked(page, 'app')
    const side = page.locator('.chart-area > .sidebar')
    const arrow = page.getByTestId('detail-edge-toggle')
    if ((await arrow.getAttribute('data-collapsed')) === 'false') await arrow.click()
    await expect(side).toHaveCount(0)
    await arrow.click()
    await expect(side).toBeVisible()
    await expect(arrow).toHaveAttribute('data-collapsed', 'false')
    await blur(page)
    await page.keyboard.press('Shift+R')
    await expect(side).toHaveCount(0)
    await expect(arrow).toHaveAttribute('data-collapsed', 'true')
    await page.keyboard.press('Shift+R')
    await expect(side).toBeVisible()

    // 扫描块(没加载扫描,no_scan):同一个开关
    await page.getByTestId('mode-scan').click()
    await expect.poll(() => viewOf(page, 'scanView')).toBe(true)
    await expect(side).toBeVisible()
    await blur(page)
    await page.keyboard.press('Shift+R')
    await expect(side).toHaveCount(0)
    await arrow.click()
    await expect(side).toBeVisible()
    await arrow.click()
    await expect(side).toHaveCount(0)
  })

  test('开着作答面板时点 display、在弹层里切开关,面板不关;Esc 只关弹层,亮着的工具、选中都还在', async ({ page }, testInfo) => {
    await openAnnotate(page, backend!)
    await enterLinked(page, 'compare')
    // 对最后一个买点日前后几根打开新反馈的面板,写下半句
    const ds: string[] = await page.evaluate(() => (window as any).__e2e.chartMain().getOption().xAxis[0].data)
    const ok = await page.evaluate(([a, z]) => (window as any).__e2e.fb().open({ symbol: 'AAPL', start: a, end: z, target: 'range' }),
                                   [ds[ds.length - 30], ds[ds.length - 20]])
    expect(ok).toBe(true)
    await expect(page.getByTestId('feedback-panel')).toBeVisible()
    await page.waitForTimeout(100)                          // 「点面板外就关」的监听隔一轮才挂上
    await page.getByTestId('feedback-note').first().click()
    await page.keyboard.type(DRAFT)
    await expect.poll(() => fbNote(page)).toBe(DRAFT)

    await openDisplay(page)
    await page.getByTestId('level-control').getByRole('button', { name: 'qualified', exact: true }).click()
    await expect.poll(() => viewOf(page, 'level')).toBe('qualified')
    const n0: string = await page.evaluate(() => (window as any).__e2e.view.effectivePattern.topology.nodes[0].node_id)
    const node = page.locator(`[data-testid="display-node"][data-node="${n0}"]`)
    await node.uncheck()
    await node.check()
    const readout = page.locator('.band-zoom-readout')
    const before = await readout.textContent()
    const plus = page.getByTestId('band-zoom-plus')
    await ((await plus.isEnabled()) ? plus : page.getByTestId('band-zoom-minus')).click()
    await expect(readout).not.toHaveText(before!)
    await page.getByTestId('panel-toggle-topology').click()
    await page.getByTestId('panel-toggle-topology').click()
    await page.getByTestId('ref-peaks').check()
    await page.getByTestId('ref-peaks').uncheck()
    await page.waitForTimeout(200)
    await expect(page.getByTestId('feedback-panel')).toBeVisible()
    expect(await fbNote(page)).toBe(DRAFT)
    await page.screenshot({ path: testInfo.outputPath('display-with-feedback-panel.png'), scale: 'device' })

    // 弹层开着时按 Esc:只关弹层,作答面板还开着、草稿原样;再按一下才归面板(关面板、不存)
    await page.keyboard.press('Escape')
    await expect(page.getByTestId('display-popover')).toHaveCount(0)
    await expect(page.getByTestId('feedback-panel')).toBeVisible()
    expect(await fbNote(page)).toBe(DRAFT)
    await page.keyboard.press('Escape')
    await expect.poll(() => fbNote(page)).toBeNull()

    // 亮着的工具、选中:弹层开着时按 Esc 只关弹层,工具还亮着、选中还在
    await page.getByTestId('mode-annotate').click()
    await expect.poll(() => viewOf(page, 'mode')).toBe('annotate')
    const box = boxesOf(await annState(page), SYMBOL)[0]
    expect(box, 'AAPL 上要有一个框').toBeTruthy()
    await page.evaluate((id) => (window as any).__e2e.ann().selectBox(id), box.id)
    await page.getByTestId('tool-box').click()
    await expect.poll(() => page.evaluate(() => (window as any).__e2e.ann().tool)).toBe('box')
    await openDisplay(page)
    await page.keyboard.press('Escape')
    await expect(page.getByTestId('display-popover')).toHaveCount(0)
    expect(await page.evaluate(() => (window as any).__e2e.ann().tool)).toBe('box')
    expect(await page.evaluate(() => (window as any).__e2e.ann().selectedBoxId)).toBe(box.id)
    // 点外面收回弹层:这一下不落到图上(不熄工具、不改选中)
    await openDisplay(page)
    const x = await xOf(page, Math.floor(ds.length - 100))
    const g = await page.locator('.main-chart').boundingBox()
    await page.mouse.click(x, g!.y + g!.height * 0.5)
    await expect(page.getByTestId('display-popover')).toHaveCount(0)
    expect(await page.evaluate(() => (window as any).__e2e.ann().tool)).toBe('box')
    expect(await page.evaluate(() => (window as any).__e2e.ann().selectedBoxId)).toBe(box.id)
    await page.keyboard.press('Escape')                     // 收尾:熄掉工具
  })

  test('图那一列窄到摘要放不下:peaks 一段完整,档位、nodes 一段截成省略号,完整的在悬停', async ({ page }, testInfo) => {
    await openAnnotate(page, backend!)
    await enterLinked(page, 'compare')
    await blur(page)
    await page.keyboard.press('Shift+K')
    await expect(head(page)).toHaveText(/^peaks/)
    await openDisplay(page)
    const n0: string = await page.evaluate(() => (window as any).__e2e.view.effectivePattern.topology.nodes[0].node_id)
    await page.locator(`[data-testid="display-node"][data-node="${n0}"]`).uncheck()
    await closeDisplay(page)
    const tail = page.getByTestId('display-summary-tail')
    await expect(tail).toHaveText(/^· \w+ · nodes \d+\/\d+$/)
    const full = (await head(page).textContent())! + ' ' + (await tail.textContent())!
    // 先窄到图头折两行(再窄不会再收起别的,display 在第二行靠右)
    const hw = (await page.getByTestId('chart-header').boundingBox())!.width
    await page.setViewportSize({ width: Math.round(page.viewportSize()!.width - (hw - (CHART_ONE_ROW_MIN.keys - 61))), height: 900 })
    await expect(page.getByTestId('chart-header')).toHaveAttribute('data-rows', '2')
    await page.waitForTimeout(300)
    // 量出图头里空着的那段(spacer)和 tail 的整宽;把视口收窄到空着的那段用完、tail 只放得下一半
    const m = await page.evaluate(() => {
      const t = document.querySelector('[data-testid="display-summary-tail"]') as HTMLElement
      const sp = document.querySelector('[data-testid="chart-header"] > .spacer') as HTMLElement
      return { tailW: t.scrollWidth, spacerW: sp.getBoundingClientRect().width, vw: window.innerWidth }
    })
    await page.setViewportSize({ width: Math.round(m.vw - m.spacerW - m.tailW / 2), height: 900 })
    await page.waitForTimeout(300)
    const after = await page.evaluate(() => {
      const btn = document.querySelector('[data-testid="display-button"]') as HTMLElement
      const pk = document.querySelector('[data-testid="display-summary-head"]') as HTMLElement
      const t = document.querySelector('[data-testid="display-summary-tail"]') as HTMLElement
      const b = btn.getBoundingClientRect(), p = pk.getBoundingClientRect()
      return { pkInside: p.right <= b.right + 0.5, pkWhole: pk.scrollWidth <= pk.clientWidth,
               tailCut: t.scrollWidth > t.clientWidth + 1, ellipsis: getComputedStyle(t).textOverflow,
               title: btn.title }
    })
    expect(after).toMatchObject({ pkInside: true, pkWhole: true, tailCut: true, ellipsis: 'ellipsis' })
    expect(after.title).toContain(`display: ${full}.`)
    await page.getByTestId('chart-header').screenshot({ path: testInfo.outputPath('display-narrow-header.png'), scale: 'device' })
    // 再窄到 tail 截光之后还窄一截:按钮停在 display ▾ 加 peaks 的宽度,peaks 一段仍完整(图头溢出交给图头的压法、折行)
    await page.setViewportSize({ width: Math.round(m.vw - m.spacerW - m.tailW - 40), height: 900 })
    await page.waitForTimeout(300)
    const narrower = await page.evaluate(() => {
      const btn = document.querySelector('[data-testid="display-button"]') as HTMLElement
      const lbl = btn.querySelector('.lbl') as HTMLElement
      const pk = document.querySelector('[data-testid="display-summary-head"]') as HTMLElement
      const t = document.querySelector('[data-testid="display-summary-tail"]') as HTMLElement
      const b = btn.getBoundingClientRect()
      return { lblInside: lbl.getBoundingClientRect().right <= b.right + 0.5,
               pkInside: pk.getBoundingClientRect().right <= b.right + 0.5,
               pkWhole: pk.scrollWidth <= pk.clientWidth, tailW: t.getBoundingClientRect().width }
    })
    expect(narrower).toMatchObject({ lblInside: true, pkInside: true, pkWhole: true })
    expect(narrower.tailW).toBeLessThan(2)
    // 收尾:node、peaks 还原
    await page.setViewportSize({ width: 1640, height: 900 })
    await openDisplay(page)
    await page.locator(`[data-testid="display-node"][data-node="${n0}"]`).check()
    await closeDisplay(page)
  })
})
