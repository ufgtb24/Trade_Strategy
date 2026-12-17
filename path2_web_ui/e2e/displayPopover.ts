import { expect, type Page } from '@playwright/test'

/**
 * 图头最右的 display 弹层(显示设置):peaks、显示档位(level-control)、node 勾选、副图缩放(band-zoom-*)、拓扑面板与
 * 滑块的开关(panel-toggle-topology / -slider)都在里面,弹层关着时它们不在页面上。点外面、Esc、再点 display 都会关上;
 * 点外面的那一下被吞掉、不落到下面。
 *
 * - openDisplay:打开(已开着就不动);
 * - closeDisplay:关上(已关着就不动),用再点一下 display 关,不碰 Esc 和别处。
 */
export async function openDisplay(page: Page): Promise<void> {
  const pop = page.getByTestId('display-popover')
  if (await pop.count()) return
  await page.getByTestId('display-button').click()
  await expect(pop).toBeVisible()
}

export async function closeDisplay(page: Page): Promise<void> {
  const pop = page.getByTestId('display-popover')
  if (!(await pop.count())) return
  await page.getByTestId('display-button').click()
  await expect(pop).toHaveCount(0)
}
