import { expect, type Locator, type Page } from '@playwright/test'

/**
 * 页头的通知区(NoticeArea.vue):提示分成小块,有下拉的小块点开才看得到明细和 ok;页头放不下时小块合成一个
 * notices N(notice-merged-chip),明细在它的下拉里。testid 的约定:小块外层 <tid>(状态小块就是它自己),按钮
 * <tid>-chip,下拉里它那一节 <tid>-list(不论在自己的下拉里还是合成的下拉里)。撤销那一行一直摊开,不用这里。
 *
 * - openNotice:打开 tid 那种通知的下拉(已开着就不动),返回它那一节;小块各自一块时点它,合成着时点合成的那块。
 */
export async function openNotice(page: Page, tid: string): Promise<Locator> {
  const list = page.getByTestId(`${tid}-list`)
  if (await list.isVisible()) return list
  await expect(page.getByTestId(tid)).toHaveCount(1)
  const chip = page.getByTestId(`${tid}-chip`)
  if (await chip.isVisible()) await chip.click()
  else await page.getByTestId('notice-merged-chip').click()
  await expect(list).toBeVisible()
  return list
}
