import { test, expect } from '@playwright/test'
import { useBackend } from './annotateHelpers'
import { openSmallScan, runSmallScan, smallScanName } from './smallScan'

// 种子:在自己的临时后端上经接口现扫 new_step 的两只股票(./smallScan.ts 的 NEW_STEP_SEED,为什么只扫几只见那里的
// 说明),整个文件共用一次;打开它,左栏扫描列表里就有股票可搜。
const SCAN_NAME = smallScanName('symbol_search')
useBackend(b => runSmallScan(b, SCAN_NAME))

async function ensureScanLoaded(page: any) {
  await openSmallScan(page, SCAN_NAME)
  await expect(page.getByTestId('scan-side').locator('[data-symbol]').first()).toBeVisible({ timeout: 30_000 })
}

test.describe('symbol search e2e', () => {
  test('empty state: search bar not rendered', async ({ page }) => {
    await page.goto('/')
    await expect(page.locator('[data-testid="symbol-search"]')).toHaveCount(0)
  })

  test('after scan load: search bar visible + typing narrows list + Esc clears + Shift+B safe', async ({ page }) => {
    const errors: string[] = []
    page.on('pageerror', e => errors.push(e.message))

    await ensureScanLoaded(page)

    // 搜索框出现
    const search = page.locator('[data-testid="symbol-search"]')
    await expect(search).toBeVisible({ timeout: 10_000 })

    // 记录初始行数
    const initialCount = await page.getByTestId('scan-side').locator('[data-symbol]').count()
    expect(initialCount).toBeGreaterThan(0)

    // 全局字符转发:body 焦点下按字符 'a',应自动 focus 搜索框且值为 'a'
    await page.locator('body').click({ position: { x: 5, y: 5 } })  // 先把焦点撞出可能的 input
    await page.keyboard.press('KeyA')
    await expect(search).toBeFocused()
    await expect(search).toHaveValue('a')

    // 列表数量下降或相等(过滤后 ≤ 初始)
    const afterCount = await page.getByTestId('scan-side').locator('[data-symbol]').count()
    expect(afterCount).toBeLessThanOrEqual(initialCount)

    // 数量提示可见
    await expect(page.locator('[data-testid="symbol-search-count"]')).toBeVisible()

    // Esc 清空 query
    await page.keyboard.press('Escape')
    await expect(search).toHaveValue('')

    // Shift+B 回归入口 A:不抛错(brush toggle 生效或 no-op,不做视觉断言避免脆)
    await page.locator('body').click({ position: { x: 5, y: 5 } })
    await page.keyboard.press('Shift+KeyB')
    expect(errors).toEqual([])
    // 先清 query 保证起点为空(Esc-清空要求此刻搜索框仍持有焦点,故先清后再 blur 到 body,
    // 而不是像原草稿那样先 blur 到 body 再按 Esc —— 那样 Esc 不作用于搜索框会不清空)
    await page.keyboard.press('Escape')
    await expect(search).toHaveValue('')

    // 单字符 B(裸 b)应吸到搜索框而非触发 brush
    await page.locator('body').click({ position: { x: 5, y: 5 } })
    await page.keyboard.press('KeyB')
    await expect(search).toBeFocused()
    await expect(search).toHaveValue('b')
    expect(errors).toEqual([])
  })
})
