import { test, expect } from '@playwright/test'
import { BOTTOM_BURST_SEED, openSmallScan, smallScanName, useSeedScan } from './smallScan'
import { closeDisplay, openDisplay } from './displayPopover'

// 种子:在自己的临时后端上经接口现扫 bottom_burst 的几只股票(./smallScan.ts 的 BOTTOM_BURST_SEED,为什么只扫几只、
// 没命中为什么要报清楚见那里的说明),整个文件共用一次;种子里要有一只至少 1 个 hit 的(结果文件只收有 hit 的股票,
// 左栏扫描列表才有股票可点)。截图写进本次运行的测试结果目录。
//
// 期望的 node 与漏斗行从种子扫描里这个 app 的拓扑推出(后端照 app 声明序列化的 pattern_spec):每个 node 一个拓扑节点、
// 一行漏斗;有边的 node 是完整漏斗行(带 ▸),孤立的是「原始检测」密度行。例如 bottom_burst 声明了 bo、pk、burst、tb、
// tb_seg 五个 node,只有一条边 burst → tb。拓扑面板和右侧诊断侧栏默认收着(src/stores/panels.ts),先在图头 display
// 弹层里勾上 topology、点右栏栏边的小箭头打开诊断侧栏。显示档位也在 display 弹层里;弹层开着时按在别处只会关弹层,
// 切完档位先关上再点侧栏、拓扑节点。
const seed = useSeedScan(BOTTOM_BURST_SEED, smallScanName('flow'), 1)

/** 种子扫描里这个 app 的拓扑:全部 node、有边的、孤立的(都按声明顺序)。 */
async function topology(): Promise<{ nodes: string[]; edged: string[]; isolated: string[] }> {
  const file = await (await fetch(`${seed.backend().base}/scans/${encodeURIComponent(seed.name)}`)).json()
  const t = file.per_pattern[seed.seed.pattern].pattern_spec.topology
  const nodes: string[] = t.nodes.map((n: any) => n.node_id)
  const inEdge = new Set<string>(t.edges.flatMap((e: any) => [e.src, e.dst]))
  const edged = nodes.filter((n) => inEdge.has(n))
  expect(edged.length, `${seed.seed.pattern} 没有带边的 node,漏斗行展开、候选表几例测不了`).toBeGreaterThan(0)
  return { nodes, edged, isolated: nodes.filter((n) => !inEdge.has(n)) }
}

/**
 * 辅助:打开种子扫描,点左栏扫描列表的第一只股票,打开拓扑面板与诊断侧栏,返回这只股票。
 */
async function openFirstSymbol(page: any) {
  await openSmallScan(page, seed.name)
  // 单 pattern 的扫描:图上方的 pattern 下拉框自动选着它
  await expect(page.locator('select[data-role="active-pattern"]')).toHaveValue(seed.seed.pattern)

  // 等命中列表出现
  await expect(page.getByTestId('scan-side').locator('[data-symbol]').first()).toBeVisible({ timeout: 30_000 })
  // 选第一只股票
  const firstSym = page.getByTestId('scan-side').locator('[data-symbol]').first()
  const symbol = await firstSym.getAttribute('data-symbol')
  await firstSym.click()
  // 拓扑面板与诊断侧栏默认收着:点开(没开才点)
  await openDisplay(page)
  await page.getByTestId('panel-toggle-topology').check()
  await closeDisplay(page)
  const arrow = page.getByTestId('detail-edge-toggle')
  if ((await arrow.getAttribute('data-collapsed')) === 'true') await arrow.click()
  await expect(arrow).toHaveAttribute('data-collapsed', 'false')
  return symbol
}

// ─────────────────────────────────────────────────────────────────────────────
// Test 1: 基础流程 + 拓扑 node 校验
// ─────────────────────────────────────────────────────────────────────────────
test('scan → load → topology nodes → sidebar funnel visible', async ({ page }, testInfo) => {
  await openFirstSymbol(page)
  const { nodes, edged, isolated } = await topology()

  // 拓扑控制器:声明里的每个 node 一个
  await expect(page.locator('[data-node-id]')).toHaveCount(nodes.length)

  // 每个节点都存在
  for (const nodeId of nodes) {
    await expect(page.locator(`[data-node-id="${nodeId}"]`)).toBeVisible()
  }

  // level-control 在 display 弹层里
  await openDisplay(page)
  await expect(page.locator('[data-testid="level-control"]')).toBeVisible()
  await closeDisplay(page)

  // sidebar 漏斗总览:pattern nodes(有边)渲染 ▸ 行;孤立 node 渲染"原始检测"密度行
  // 等 diag 加载完成(sidebar 出现漏斗行)
  await expect(page.locator('.funnel-row').first()).toBeVisible({ timeout: 15_000 })

  // 每个 node 一行
  await expect(page.locator('.funnel-row')).toHaveCount(nodes.length)

  // 有边的 node: 含 ▸
  for (const nodeId of edged) {
    await expect(page.locator('.funnel-row').filter({ hasText: nodeId }).filter({ has: page.locator('.funnel-arrow') }).first()).toBeVisible()
  }

  // 孤立 node → 含 .badge("原始检测 N")
  const badgeEl = page.locator('.badge').filter({ hasText: '原始检测' })
  await expect(badgeEl).toHaveCount(isolated.length)

  // 关第一个 node → 截图核对
  await page.locator(`[data-node-id="${nodes[0]}"]`).click()
  await page.screenshot({ path: testInfo.outputPath('e2e-node-off.png') })

  // 再开它
  await page.locator(`[data-node-id="${nodes[0]}"]`).click()
  await page.screenshot({ path: testInfo.outputPath('e2e-node-on.png') })
})

// ─────────────────────────────────────────────────────────────────────────────
// Test 2: level 切档(in_hit / qualified / detected)
// ─────────────────────────────────────────────────────────────────────────────
test('level control: detected → qualified → in_hit pressed + screenshot', async ({ page }, testInfo) => {
  await openFirstSymbol(page)

  await openDisplay(page)
  const levelBar = page.locator('[data-testid="level-control"]')
  await expect(levelBar).toBeVisible()

  // 获取三个按钮
  const inHitBtn  = levelBar.getByRole('button', { name: 'in_hit' })
  const tracedBtn   = levelBar.getByRole('button', { name: 'qualified' })
  const detectedBtn = levelBar.getByRole('button', { name: 'detected' })

  // 初始状态:in_hit 应为按下(store 默认 level = 'in_hit')
  await expect(inHitBtn).toHaveClass(/\bon\b/)
  await expect(tracedBtn).not.toHaveClass(/\bon\b/)
  await expect(detectedBtn).not.toHaveClass(/\bon\b/)

  // 切到 detected
  await detectedBtn.click()
  await expect(detectedBtn).toHaveClass(/\bon\b/)
  await expect(inHitBtn).not.toHaveClass(/\bon\b/)
  await expect(tracedBtn).not.toHaveClass(/\bon\b/)
  await page.screenshot({ path: testInfo.outputPath('e2e-level-detected.png') })

  // 切到 qualified
  await tracedBtn.click()
  await expect(tracedBtn).toHaveClass(/\bon\b/)
  await expect(inHitBtn).not.toHaveClass(/\bon\b/)
  await expect(detectedBtn).not.toHaveClass(/\bon\b/)
  await page.screenshot({ path: testInfo.outputPath('e2e-level-qualified.png') })

  // 切回 in_hit
  await inHitBtn.click()
  await expect(inHitBtn).toHaveClass(/\bon\b/)
  await expect(tracedBtn).not.toHaveClass(/\bon\b/)
  await expect(detectedBtn).not.toHaveClass(/\bon\b/)
  await page.screenshot({ path: testInfo.outputPath('e2e-level-in_hit.png') })
})

// ─────────────────────────────────────────────────────────────────────────────
// Test 3: 双向高亮——点 sidebar 候选表行 → selectedEventId 更新 → 截图
// ─────────────────────────────────────────────────────────────────────────────
test('bidirectional highlight: sidebar candidate row click → selected class + chart screenshot', async ({ page }, testInfo) => {
  await openFirstSymbol(page)

  // 先切到 detected 档以确保有候选行
  await openDisplay(page)
  await page.locator('[data-testid="level-control"]').getByRole('button', { name: 'detected' }).click()
  await closeDisplay(page)

  // 等 diag 加载好,漏斗行出现
  await expect(page.locator('.funnel-row').first()).toBeVisible({ timeout: 15_000 })

  // 找第一个 pattern node(有漏斗箭头,可展开) — 点击展开
  // funnel-row:not isolated → 有 .funnel-arrow
  const clickableFunnelRow = page.locator('.funnel-row').filter({ has: page.locator('.funnel-arrow') }).first()
  await expect(clickableFunnelRow).toBeVisible()
  await clickableFunnelRow.click()

  // 等候选表展开(出现 .candidate-table-wrap)
  await expect(page.locator('.candidate-table-wrap')).toBeVisible({ timeout: 5_000 })

  // 候选表中应有 .attr-row 行
  const firstAttrRow = page.locator('.attr-row').first()
  await expect(firstAttrRow).toBeVisible()

  // 记录 event_id(通过 data-event-id 属性 OR 文字内容)
  // 点击第一行 → 触发 view.focusEvent(row.event_id)
  await firstAttrRow.click()

  // 被点行应获得 attr-row--selected class
  await expect(firstAttrRow).toHaveClass(/attr-row--selected/)

  // 截图:chart 上 highlight 描边应出现(白色描边 marker)
  await page.screenshot({ path: testInfo.outputPath('e2e-highlight-selected.png') })

  // 点第二行(若存在)以测试选中切换
  const secondAttrRow = page.locator('.attr-row').nth(1)
  const secondVisible = await secondAttrRow.isVisible().catch(() => false)
  if (secondVisible) {
    await secondAttrRow.click()
    await expect(secondAttrRow).toHaveClass(/attr-row--selected/)
    await expect(firstAttrRow).not.toHaveClass(/attr-row--selected/)
    await page.screenshot({ path: testInfo.outputPath('e2e-highlight-selected-2.png') })
  }
})

// ─────────────────────────────────────────────────────────────────────────────
// Test 4: 漏斗 + 候选表展开——有边 node 的漏斗行 + 孤立 node 的密度行 + 展开后有 clause 列
// ─────────────────────────────────────────────────────────────────────────────
test('funnel overview: pattern-node rows + isolated badge rows + expand shows clause table', async ({ page }, testInfo) => {
  await openFirstSymbol(page)
  const { nodes, edged, isolated } = await topology()

  // 等 diag 加载好
  await expect(page.locator('.funnel-row').first()).toBeVisible({ timeout: 15_000 })

  // 每个 node 一个 funnel-row
  await expect(page.locator('.funnel-row')).toHaveCount(nodes.length)

  // 有边 node 的漏斗行(含 funnel-arrow ▸)
  const patternNodeRows = page.locator('.funnel-row').filter({ has: page.locator('.funnel-arrow') })
  await expect(patternNodeRows).toHaveCount(edged.length)

  // 孤立 node 的密度行(含 .badge "原始检测")
  const isolatedRows = page.locator('.funnel-row').filter({ has: page.locator('.badge') })
  await expect(isolatedRows).toHaveCount(isolated.length)
  for (let i = 0; i < isolated.length; i++) await expect(isolatedRows.nth(i).locator('.badge')).toContainText('原始检测')

  // 切到 detected 档确保候选行非空
  await openDisplay(page)
  await page.locator('[data-testid="level-control"]').getByRole('button', { name: 'detected' }).click()
  await closeDisplay(page)

  // 展开第一个 pattern node 行
  const firstPatternRow = patternNodeRows.first()
  await firstPatternRow.click()

  // 候选表容器出现(就地展开在这一行下方)
  await expect(page.locator('.candidate-table-wrap')).toBeVisible({ timeout: 5_000 })

  // 有表头(clause 列)或"无候选数据"提示
  const hasTable = await page.locator('.candidate-table').isVisible().catch(() => false)
  const hasHint  = await page.locator('.candidate-table-wrap .hint').isVisible().catch(() => false)
  expect(hasTable || hasHint).toBe(true)

  if (hasTable) {
    // 表头至少有"事件"列
    await expect(page.locator('.candidate-table thead th').first()).toBeVisible()
    // 至少有一行候选数据
    await expect(page.locator('.attr-row').first()).toBeVisible()
  }

  // 截图:展开状态
  await page.screenshot({ path: testInfo.outputPath('e2e-funnel-expanded.png') })

  // 点同一行收起
  await firstPatternRow.click()
  await expect(page.locator('.candidate-table-wrap')).not.toBeVisible()

  // 截图:收起状态
  await page.screenshot({ path: testInfo.outputPath('e2e-funnel-collapsed.png') })
})
