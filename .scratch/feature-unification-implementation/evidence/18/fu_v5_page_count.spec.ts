import { test, expect } from '@playwright/test'
import { copyFileSync, mkdirSync, readdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { routeTo, startBackend, stopBackend, type Backend } from '../../../../path2_web_ui/e2e/annotateHelpers'

/**
 * 票 18 对 FU-V5 特征定义那一项的页面复核(`.scratch/feature-unification/spec.md`「验证契约」FU-V5;票 10 完成记录里那一项
 * 是用两边认引用的函数在存下的拷贝上数的,不是从页面画线读的):在临时后端加「现有标注的一份拷贝」上,先走一次页面真实的
 * 保存(新建一个 pattern,同票 10 的 FU-V3:第一次保存补建只有名字的特征),再打开 features 页,从每个特征定义的只读显示里
 * 读出画线的各处(主人、第几行、行里第几个字起、字、指的特征名)。只读拷贝(拷贝由调用方先做好),不碰真标注目录。
 *
 * 环境变量:
 * - PATH2_REAL_COPY:真标注的一份拷贝(批次文件所在目录),拷进临时后端的标注目录;
 * - PATH2_FU_OUT:页面上读出的各处写到这里(JSON,只有特征编号与名字、行号、位置和画线的那几个字,不抄定义原文);
 * - PATH2_FU_KEEP:保存之后临时标注目录里的全部批次文件另存到这里(给 fu_v5_backend_places.py 读,含原话,只放会话暂存区)。
 *
 * 跑法:本文件拷进 path2_web_ui/e2e/(import 的路径改成 ./annotateHelpers;playwright 只在那个包里解析得到),在
 * path2_web_ui 里用不复用开着前端的临时配置跑,跑完删掉那份拷贝:
 *   PATH2_REAL_COPY=… PATH2_FU_OUT=… PATH2_FU_KEEP=… npx playwright test -c <临时配置> <拷贝的文件名>
 */

let backend: Backend | null = null

test.use({ viewport: { width: 2560, height: 1440 } })

test('FU-V5(页面):特征定义里画线的各处', async ({ page }) => {
  test.setTimeout(600_000)
  const src = process.env.PATH2_REAL_COPY!
  backend = await startBackend((dir) => { for (const f of readdirSync(src)) copyFileSync(join(src, f), join(dir, f)) })
  try {
    const before = (await (await fetch(`${backend.base}/annotations`)).json())
    const symbol = before.state.charts.find((c: any) => (c.feedback ?? []).length)?.symbol ?? 'CRNC'
    await routeTo(page, backend)
    await page.goto(`/#symbol=${symbol}&date=2025-06-02`)
    await expect.poll(() => page.evaluate(() => (window as any).__e2e.ann().status), { timeout: 120_000 }).toBe('ready')
    await page.evaluate(p => (window as any).__e2e.ann().setCurrentPattern(p), 'fu-v5 票18')
    await expect.poll(() => page.evaluate(() => (window as any).__e2e.ann().flushed().then(() => true))).toBe(true)
    expect(await page.evaluate(() => (window as any).__e2e.ann().saveError)).toBeNull()
    await page.getByTestId('annotation-tab-features').click()
    await expect(page.getByTestId('features-panel')).toBeVisible()
    const after = (await (await fetch(`${backend.base}/annotations`)).json())
    const byName = new Map<string, any>(after.state.features.map((f: any) => [f.name, f]))
    // 每个特征块:主人名字取块的 data-testid(feature-<名字>);定义的只读显示里逐个子节点累加字,算出每处画线的行与位置
    const places = await page.locator('[data-testid^="feature-"][class~="ann-blk"]').evaluateAll(blocks => blocks.flatMap((b) => {
      const owner = (b.getAttribute('data-testid') ?? '').replace(/^feature-/, '')
      const view = b.querySelector('[data-testid="definition-text"]')
      if (!view) return []
      const out: { owner: string; line: number; at: number; text: string; feature: string; state: string }[] = []
      let acc = ''
      for (const n of Array.from(view.childNodes)) {
        const t = n.textContent ?? ''
        if (n instanceof HTMLElement && n.dataset.testid === 'definition-feature') {
          const lines = acc.split('\n')
          out.push({ owner, line: lines.length, at: Array.from(lines[lines.length - 1]).length, text: t,
                     feature: n.dataset.feature ?? '', state: n.dataset.state ?? '' })
        }
        acc += t
      }
      return out
    }))
    const rows = places.map(p => ({ ...p, owner_id: byName.get(p.owner)?.id ?? null }))
    const added = after.state.features.filter((f: any) => !before.state.features.some((g: any) => g.id === f.id))
    const out = {
      features_before: before.state.features.length,
      added: added.map((f: any) => f.name),
      with_definition: after.state.features.filter((f: any) => f.definition).map((f: any) => f.id),
      page_places: rows,
      page_count_by_feature: rows.reduce((m: Record<string, number>, p) => ({ ...m, [p.feature]: (m[p.feature] ?? 0) + 1 }), {}),
    }
    writeFileSync(process.env.PATH2_FU_OUT!, JSON.stringify(out, null, 1))
    const keep = process.env.PATH2_FU_KEEP!
    mkdirSync(keep, { recursive: true })
    const dir = join(backend.root, 'annotations')
    for (const f of readdirSync(dir)) copyFileSync(join(dir, f), join(keep, f))
  } finally {
    stopBackend(backend)
    backend = null
  }
})
