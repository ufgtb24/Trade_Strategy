import { test, expect } from '@playwright/test'
import { routeTo, useBackend } from './annotateHelpers'

/** 页面开着放几分钟不动,回来还能用:股票框照样打得进字、not_found 照样报。 */
const backend = useBackend()

test('页面开着放三分半不动,回来还能用', async ({ page }) => {
  test.setTimeout(280_000)
  await routeTo(page, backend())
  await page.goto('/')
  await expect(page.getByTestId('symbol-input')).toBeVisible()
  await page.waitForTimeout(210_000)
  await page.getByTestId('symbol-input').fill('ZZZQ26')
  await page.getByTestId('symbol-input').press('Enter')
  await expect(page.getByTestId('symbol-status')).toHaveText('not_found')
})
