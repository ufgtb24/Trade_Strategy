import { test, expect, type Page } from '@playwright/test'
import { copyFileSync, readdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { routeTo, startBackend, stopBackend, type Backend } from '../../../../path2_web_ui/e2e/annotateHelpers'

/**
 * 票 12 的验收「只有自动匹配的特征成组(在现有标注的拷贝上,先重数)」:临时后端加「现有标注的一份拷贝」,页面上当前
 * pattern 取 new_step,读侧栏 feedback 页的各组;再做一次保存(新建一个 pattern,补建在这一批里做),回到 new_step
 * 重读一遍,核对补建前后组名不变、补建后各组都接上了特征。只读拷贝(拷贝由调用方先做好),不碰真标注目录。
 *
 * 环境变量:
 * - PATH2_REAL_COPY:真标注的一份拷贝(批次文件所在目录),拷进临时后端的标注目录;
 * - PATH2_SIDEBAR_OUT:结果 JSON 写到这里(只有组的种类、特征名、处数与只靠自动匹配的处数;按行成的组只记个数,不抄原话)。
 *
 * 跑法:本文件拷进 path2_web_ui/e2e/(import 的路径改成 ./annotateHelpers),在 path2_web_ui 里用不复用开着前端的临时配置
 * 跑,跑完删掉那份拷贝:
 *   PATH2_REAL_COPY=… PATH2_SIDEBAR_OUT=… npx playwright test -c <临时配置> <拷贝的文件名>
 */

let backend: Backend | null = null
const PATTERN = 'new_step'

/** 侧栏各组:特征组记名字、处数、只靠自动匹配的处数、有没有接上特征;按行成的组、旧 issue 组只数个数。 */
async function groups(page: Page) {
  return page.evaluate(() => {
    const ann = (window as any).__e2e.ann()
    const els = [...document.querySelectorAll('[data-testid="feedback-group"]')]
    const feature = els.filter(g => g.getAttribute('data-kind') === 'feature').map(g => {
      const name = g.querySelector('[data-testid="feedback-group-text"]')!.textContent!.trim()
      const rows = [...g.querySelectorAll('[data-testid="feedback-row"]')]
      return {
        name, places: Number(g.getAttribute('data-places')),
        auto: rows.filter(r => r.getAttribute('data-mention') === 'auto_matched').length,
        linked: ann.state.features.some((f: any) => f.name.trim() === name),
      }
    })
    return {
      feature,
      line: els.filter(g => g.getAttribute('data-kind') === 'line').length,
      issue: els.filter(g => g.getAttribute('data-kind') === 'issue').length,
      collapsed: els.filter(g => g.getAttribute('data-collapsed') === 'true').length,
      features: ann.state.features.length,
    }
  })
}

test('现有标注拷贝上的侧栏分组:补建前后', async ({ page }) => {
  test.setTimeout(600_000)
  const src = process.env.PATH2_REAL_COPY!
  backend = await startBackend((dir) => {
    for (const f of readdirSync(src).filter(x => x.endsWith('.json'))) copyFileSync(join(src, f), join(dir, f))   // 批次文件;同步工具的记号目录不拷
  })
  try {
    const st = (await (await fetch(`${backend.base}/annotations`)).json()).state
    const symbol = st.charts.find((c: any) => (c.feedback ?? []).length)?.symbol
    await routeTo(page, backend)
    await page.goto(`/#symbol=${symbol}`)
    await expect.poll(() => page.evaluate(() => (window as any).__e2e.ann().status), { timeout: 120_000 }).toBe('ready')
    await page.evaluate(p => (window as any).__e2e.ann().setCurrentPattern(p), PATTERN)
    await page.getByTestId('annotation-tab-feedback').click()
    await expect(page.getByTestId('feedback-group').first()).toBeVisible()
    const before = await groups(page)
    await page.evaluate(() => (window as any).__e2e.ann().setCurrentPattern('t12 存一次'))
    await expect.poll(() => page.evaluate(() => (window as any).__e2e.ann().flushed().then(() => true)), { timeout: 120_000 }).toBe(true)
    expect(await page.evaluate(() => (window as any).__e2e.ann().saveError)).toBeNull()
    await page.evaluate(p => (window as any).__e2e.ann().setCurrentPattern(p), PATTERN)
    await expect(page.getByTestId('feedback-group').first()).toBeVisible()
    const after = await groups(page)
    const key = (x: { feature: { name: string; places: number; auto: number }[] }) =>
      JSON.stringify(x.feature.map(f => [f.name, f.places, f.auto]).sort())
    const out = { before, after, same_groups: key(before) === key(after) && before.line === after.line }
    writeFileSync(process.env.PATH2_SIDEBAR_OUT!, JSON.stringify(out, null, 1))
    expect(out.same_groups).toBe(true)
    expect(after.feature.every(f => f.linked)).toBe(true)
  } finally {
    stopBackend(backend)
    backend = null
  }
})
