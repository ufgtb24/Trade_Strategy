import { expect, type Page } from '@playwright/test'
import type { Backend } from './annotateHelpers'
import { baseURL } from './ports'
import { gotoScanTier } from './scanTier'

/**
 * e2e 夹具:在自己的临时后端(annotateHelpers.ts 的 startBackend / useBackend)上发起一次 new_step 小扫描
 * (RGTI、CRNC 两只股票,2024-01 ~ 2025-06),扫完在界面上打开。临时后端的扫描历史一开始是空的,扫描文件随它的
 * 临时目录一起删掉,不用另删。页面要先 routeTo 到同一个后端。
 */
export function smallScanName(tag: string): string {
  return `e2e_${tag}_${Date.now()}`
}

/** 在后端 b 上发起这个小扫描,名字(扫描文件名)用 name,等它落盘(最多 4 分钟)。 */
export async function runSmallScan(b: Backend, name: string): Promise<void> {
  const r = await fetch(`${b.base}/scan`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ pattern_ids: ['new_step'], start_date: '2024-01-01', end_date: '2025-06-30', workers: 2,
                           ticker_regex: '^(RGTI|CRNC)$', label_horizon: 20, note: name }),
  })
  expect(r.ok).toBe(true)
  for (let i = 0; i < 240; i++) {
    const scans: Array<{ name: string; partial: boolean }> = await (await fetch(`${b.base}/scans/`)).json()
    if (scans.some((x) => x.name === name && !x.partial)) return
    await new Promise((res) => setTimeout(res, 1000))
  }
  throw new Error('new_step 小扫描 4 分钟内没有完成')
}

/** 首页 → scan 档 → 打开历史 → 选这个扫描 → Open,等扫描文件进 store。 */
export async function openSmallScan(page: Page, name: string): Promise<void> {
  await gotoScanTier(page, baseURL + '/')
  await page.getByRole('button', { name: /打开历史/ }).click()
  await page.locator(`.file-list tbody tr:has-text("${name}")`).click()
  await page.getByRole('button', { name: /^Open$/ }).click()
  await expect(page.locator('.backdrop')).not.toBeVisible({ timeout: 30_000 })
  await page.waitForFunction(() => !!(window as any).__e2e?.view?.scanFile)
}
