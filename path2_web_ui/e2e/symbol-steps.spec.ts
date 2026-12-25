import { test, expect, type Page } from '@playwright/test'
import { useBackend } from './annotateHelpers'

/**
 * 图头的后退、前进(src/stores/symbolSteps.ts):依次输代码打开三只股票,在第一只上缩放过;后退两次回到第一只,图停在离开时
 * 的样子;前进、快捷键 Alt+, / Alt+.(光标还留在 symbol 框里时照走)都走得通;没有可去的那只时按钮点不了;扫描块里没有箭头。
 * 哪些算一步、最多几步、有没存的先问,由 tests/stores.symbol-steps.spec.ts 查。
 * 后端是本文件自己起的临时后端(useBackend),读真实的训练段副本(只读)。
 */
useBackend()
const [A, B, C] = ['AAPL', 'NVDA', 'MSFT']

const title = (page: Page, s: string) => page.locator(`.symbol-title-bar [data-symbol="${s}"]`)
const zoom = (page: Page) => page.evaluate(() => {
  const z = (window as any).__e2e.chartMain().getOption()?.dataZoom?.[0]
  return z ? [z.start, z.end] : null
})
const lastClose = (page: Page) => page.evaluate(() =>
  JSON.stringify((window as any).__e2e.chartMain().getOption()?.series?.find((s: any) => s.name === 'kline')?.data?.at(-1) ?? null))

/** 输代码回车打开,等它的 K 线画上(和上一只的最后一根不同) */
async function open(page: Page, s: string) {
  const before = await lastClose(page)
  await page.getByTestId('symbol-input').fill(s)
  await page.getByTestId('symbol-input').press('Enter')
  await expect(title(page, s)).toBeVisible()
  await expect.poll(async () => { const now = await lastClose(page); return now !== 'null' && now !== before }).toBe(true)
}

test('后退两次回到第一只,图停在离开时的样子;前进、快捷键走得通', async ({ page }) => {
  await page.goto('/')
  await open(page, A)
  const back = page.getByTestId('symbol-back'), forward = page.getByTestId('symbol-forward')
  await expect(back).toBeDisabled()
  await expect(forward).toBeDisabled()

  await page.evaluate(() => (window as any).__e2e.chartMain().dispatchAction({ type: 'dataZoom', start: 31.5, end: 47.25 }))
  await expect.poll(() => zoom(page)).toEqual([31.5, 47.25])
  await open(page, B)
  expect(await zoom(page)).not.toEqual([31.5, 47.25])
  await open(page, C)
  await expect(back).toHaveAttribute('title', new RegExp(`${B}.*Alt\\+,`))

  await back.click()
  await expect(title(page, B)).toBeVisible()
  await back.click()
  await expect(title(page, A)).toBeVisible()
  await expect.poll(() => zoom(page)).toEqual([31.5, 47.25])
  await expect(back).toBeDisabled()

  await forward.click()
  await expect(title(page, B)).toBeVisible()
  await page.keyboard.press('Alt+Period')
  await expect(title(page, C)).toBeVisible()
  await expect(forward).toBeDisabled()

  // 光标在 symbol 框里、写的就是现在这只:照走;框里不留下字
  await page.getByTestId('symbol-input').focus()
  await page.keyboard.press('Alt+Comma')
  await expect(title(page, B)).toBeVisible()
  await expect(page.getByTestId('symbol-input')).toHaveValue(B)

  // compare、app 之外的扫描块:没有箭头
  await page.getByTestId('mode-scan').click()
  await expect(back).toHaveCount(0)
})
