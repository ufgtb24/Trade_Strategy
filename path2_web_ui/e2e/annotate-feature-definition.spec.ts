import { test, expect, type Page } from '@playwright/test'
import {
  annState, barCount, drawOnKline, name, openSymbol, routeTo, settled, startBackend, stopBackend, type Backend,
} from './annotateHelpers'

/**
 * 特征定义能改(spec 6.14 G3 换成新锁:只提示、不拦):
 * 1. 新特征的定义格写之前就有新锁的提示(灰字占位、悬停),旧的「写下就不能改」在页面上哪儿都没有;
 * 2. features 页点 ✎ 改一个已有特征的定义:格里是现在的全文,Enter 换行不存,改成多行(四段写法,带出处行)
 *    离开就存;照原样多行显示(换行、行首缩进都在);刷新后照样。
 *
 * 标注会写批次文件,绝不能写进用户的标注目录:后端与转发见 ./annotateHelpers.ts。
 */

test.use({ viewport: { width: 2560, height: 1440 } })

const NEW_HINT = 'gloss keeps its meaning · items: add / delete, never reword'
const DEF = ['窄幅震荡', '都要有：', '1. 振幅越走越窄', '  出处：s-pc-1「越走越窄」', '  会话加：越走',
             '例图（不算）：', 'AAA 2025-01-02～2025-01-10'].join('\n')

/** 页面上全部悬停与占位文字,连成一段。 */
const hints = (page: Page) => page.evaluate(() => [...document.querySelectorAll('[title], [placeholder]')]
  .map(e => `${e.getAttribute('title') ?? ''}\n${e.getAttribute('placeholder') ?? ''}`).join('\n'))

test.describe('特征定义能改', () => {
  test.setTimeout(300_000)
  let backend: Backend | null = null
  test.beforeAll(async () => { backend = await startBackend() })
  test.afterAll(() => stopBackend(backend))

  test('写之前就有新锁的提示;已有定义改成多行,原样显示,刷新后还在', async ({ page }, testInfo) => {
    await routeTo(page, backend!)
    const symbols: string[] = await (await fetch(`${backend!.base}/symbols`)).json()
    const A = symbols[Math.floor(symbols.length / 2)]
    await page.goto('/')
    await openSymbol(page, A)
    const n = await barCount(page)

    // ── 1. 新特征:写之前的提示是新锁 ──
    await drawOnKline(page, n - 80, n - 40)
    await name(page, '横盘')
    const input = page.getByTestId('definition-input')
    await expect(input).toHaveAttribute('placeholder', NEW_HINT)
    await expect(input).toHaveAttribute('title', /First line is the gloss: keep its meaning, or start a new feature/)
    expect(await hints(page)).not.toContain('fixed once written')
    await input.fill('窄幅震荡')
    await input.blur()
    await expect(page.getByTestId('definition-text')).toHaveText('窄幅震荡')
    await settled(page)

    // ── 2. features 页:✎ 改成多行 ──
    await page.getByTestId('annotation-tab-features').click()
    const block = page.getByTestId('feature-横盘')
    await block.getByTestId('definition-edit').click()
    const area = block.getByTestId('definition-input')
    await expect(area).toBeFocused()
    await expect(area).toHaveValue('窄幅震荡')
    await area.press('End')
    await area.press('Enter')                                                // Enter 换行,不存、不离开
    await expect(area).toBeFocused()
    await expect(area).toHaveValue('窄幅震荡\n')
    await area.fill(DEF)
    await area.blur()
    const text = block.getByTestId('definition-text')
    await expect(text).toBeVisible()
    expect(await text.evaluate(el => (el as HTMLElement).innerText)).toBe(DEF)        // 换行与行首缩进照原样
    await settled(page)
    expect((await annState(page)).features.find((f: any) => f.name === '横盘').definition).toBe(DEF)
    expect(await hints(page)).not.toContain('fixed once written')
    await block.screenshot({ path: testInfo.outputPath('feature-definition-multiline.png'), scale: 'device' })

    // ── 刷新:features 页、selection 页都是这一份多行定义 ──
    await page.reload()
    await openSymbol(page, A)
    await page.getByTestId('annotation-tab-features').click()
    expect(await page.getByTestId('feature-横盘').getByTestId('definition-text')
      .evaluate(el => (el as HTMLElement).innerText)).toBe(DEF)
    const lineHeight = await text.evaluate(el => parseFloat(getComputedStyle(el).lineHeight) || 18)
    expect((await text.boundingBox())!.height).toBeGreaterThan(lineHeight * 6)         // 七行字,显示成多行
  })
})
