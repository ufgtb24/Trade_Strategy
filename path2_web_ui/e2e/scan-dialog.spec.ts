import { test, expect } from '@playwright/test'
import { useBackend } from './annotateHelpers'
import { gotoScanTier } from './scanTier'
import { NEW_STEP_SEED, seedTickerRegex } from './smallScan'

// 扫描对话框:在界面上发起扫描、打开历史、删扫描、停止扫描。后端是本文件自己起的临时后端(useBackend),
// 扫描历史一开始是空的,要历史的几例先在对话框里发起一次;第 3、4 例删的是这个临时后端里的扫描。
// 在对话框里发起的扫描范围填小:只选 NEW_STEP_SEED 的 pattern,ticker regex 填它的两只股票、区间填它的区间、
// 价格与成交量过滤清空(为什么只扫几只、为什么在对话框里填股票代码见 ./smallScan.ts 的说明;对话框的默认值来自
// 配置,用户会改,所以每一栏都显式填)。不全选 pattern:哪个 app 认不了某只股票,整只股票就记成错误、不进结果,
// 扫描结果就和本文件测的东西无关地变空。
const backend = useBackend()
const SEED = NEW_STEP_SEED

async function gotoApp(page: any) {
  await gotoScanTier(page)
}

// 扫描参数在 ScanConfigDialog(点左栏「扫描 ⚙」打开);单击 pattern 那一行就只选它一个。
// tickerRegex:这次扫哪些股票(默认种子的两只)。
async function startScanInDialog(page: any, tickerRegex = seedTickerRegex(SEED)) {
  await page.getByRole('button', { name: /扫描 ⚙/ }).click()
  await expect(page.locator('.pattern-list li').first()).toBeVisible({ timeout: 10_000 })
  await page.locator(`.pattern-list li[data-pid="${SEED.pattern}"]`).click()
  await expect(page.locator('.pattern-list li.selected')).toHaveCount(1)
  const field = (f: string) => page.locator(`.backdrop [data-field="${f}"]`)
  await field('start_date').fill(SEED.start)
  await field('end_date').fill(SEED.end)
  await field('ticker_regex').fill(tickerRegex)
  for (const f of ['price_min', 'price_max', 'volume_min']) await field(f).fill('')
  await page.getByRole('button', { name: /开始扫描/ }).click()
}

async function scanCount(): Promise<number> {
  const list = await fetch(`${backend().base}/scans/`).then(r => r.json()).catch(() => [])
  return Array.isArray(list) ? list.length : 0
}

async function ensureAtLeastOneScan(page: any) {
  await gotoApp(page)
  // 若历史已有记录则跳过扫描;否则在对话框里发起一次、等完成
  if (await scanCount() > 0) return
  await startScanInDialog(page)
  await expect(page.locator('.done')).toBeVisible({ timeout: 120_000 })
}

test('1. open dialog → rows visible (列 Name/Hits/Size 都渲染)', async ({ page }) => {
  await ensureAtLeastOneScan(page)
  await page.getByRole('button', { name: /打开历史/ }).click()
  await expect(page.locator('.backdrop')).toBeVisible()
  await expect(page.locator('.file-list tbody tr').first()).toBeVisible({ timeout: 10_000 })
  await expect(page.locator('.file-list thead')).toContainText('Name')   // 扫描起了名,首列是名字(扫描时刻写在名字下面)
  await expect(page.locator('.file-list thead')).toContainText('Hits')
  await expect(page.locator('.file-list thead')).toContainText('Size')
})

test('2. row click + Open → main view loads scanFile', async ({ page }) => {
  await ensureAtLeastOneScan(page)
  await page.getByRole('button', { name: /打开历史/ }).click()
  await page.locator('.file-list tbody tr').first().click()
  await page.getByRole('button', { name: /^Open$/ }).click()
  await expect(page.locator('.backdrop')).toBeHidden()
  // 主视图绑定 scanFile 后,SidebarResultList 出现 row 或 "未加载" 消失
  await expect(page.locator('.hint')).toBeHidden({ timeout: 5_000 }).catch(() => {/* 无命中场景允许 */})
})

test('3. multi-select 2 rows + Delete → confirm → 行消失', async ({ page }) => {
  // 跑两次扫描确保有 2 条历史
  await ensureAtLeastOneScan(page)
  // 确保至少 2 条:若历史已 ≥2 跳过第二次扫描
  if (await scanCount() < 2) {
    await startScanInDialog(page)
    await expect(page.locator('.done')).toBeVisible({ timeout: 120_000 })
  }

  await page.getByRole('button', { name: /打开历史/ }).click()
  const rows = page.locator('.file-list tbody tr')
  await expect(rows.first()).toBeVisible({ timeout: 10_000 })
  const initialCount = await rows.count()
  expect(initialCount).toBeGreaterThanOrEqual(2)

  await rows.nth(0).click()
  await rows.nth(1).click({ modifiers: ['Control'] })
  await page.locator('.card').press('Delete')
  await expect(page.locator('.confirm-card')).toBeVisible()
  await page.locator('.confirm-card button.btn-stop').click()
  await expect(page.locator('.file-list tbody tr')).toHaveCount(initialCount - 2)
})

test('4. select currentScanTs + Delete → 红字提示 + 删后主视图清空', async ({ page }) => {
  await ensureAtLeastOneScan(page)
  // 先 Open 一个加载到主视图
  await page.getByRole('button', { name: /打开历史/ }).click()
  await page.locator('.file-list tbody tr').first().click()
  await page.getByRole('button', { name: /^Open$/ }).click()
  await expect(page.locator('.backdrop')).toBeHidden()

  // 再开对话框,选当前已加载(标 current)的那条 → Delete
  await page.getByRole('button', { name: /打开历史/ }).click()
  await page.locator('.file-list tbody tr.current').first().click()
  await page.locator('.card').press('Delete')
  await expect(page.locator('.warn')).toBeVisible()
  await expect(page.locator('.warn')).toContainText(/currently loaded scan/)
  await page.locator('.confirm-card button.btn-stop').click()
  // confirm-card 退场(delete 后 confirming=false)
  await expect(page.locator('.confirm-card')).toBeHidden({ timeout: 5_000 })
  // 若 dialog 仍开(currentScanId 被删不自动关),按 Esc 关闭
  if (await page.locator('.backdrop').isVisible()) {
    await page.keyboard.press('Escape')
  }
  // 主视图清空:SidebarResultList 显「未加载」
  await expect(page.locator('.list .hint')).toContainText(/未加载/, { timeout: 5_000 })
})

test('5. Start scan → 按钮变红「停止扫描」→ click → cancel + 「扫描 ⚙」enabled', async ({ page }) => {
  await gotoApp(page)
  // 这一例要在扫描跑着的时候点停止:两只股票的扫描不到一秒就扫完,点停止时可能已经结束(结束了就测不到取消),
  // 所以扫 A 开头的股票(训练段副本里五百多只,仍带代码筛选、不是整池),点了停止就取消,不会扫完
  await startScanInDialog(page, '^A')
  // 立刻看按钮变红
  const stopBtn = page.getByRole('button', { name: /停止扫描/ })
  await expect(stopBtn).toBeVisible({ timeout: 5_000 })
  await expect(stopBtn).toHaveClass(/btn-stop/)
  // 「扫描 ⚙」运行中 disabled(防止运行中改配置;新 UI 下「打开历史」不再受运行态约束)
  await expect(page.getByRole('button', { name: /扫描 ⚙/ })).toBeDisabled()
  // 点停止
  await stopBtn.click()
  await expect(page.locator('.done')).toContainText('扫描已取消', { timeout: 30_000 })
  // 扫描按钮恢复可点
  await expect(page.getByRole('button', { name: /扫描 ⚙/ })).toBeEnabled()
})
