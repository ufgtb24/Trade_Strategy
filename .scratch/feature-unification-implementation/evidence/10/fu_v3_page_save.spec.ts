import { test, expect } from '@playwright/test'
import { copyFileSync, mkdirSync, readdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { routeTo, startBackend, stopBackend, type Backend } from '../../../../path2_web_ui/e2e/annotateHelpers'

/**
 * 票 10 的 FU-V3(`.scratch/feature-unification/spec.md`「验证契约」):在临时后端加「现有标注的一份拷贝」上,走页面真实的
 * 保存路径做两次保存,核对补建的结果。只读拷贝(拷贝由调用方先做好),不碰真标注目录。
 *
 * 环境变量:
 * - PATH2_REAL_COPY:真标注的一份拷贝(批次文件所在目录),拷进临时后端的标注目录;
 * - PATH2_FU_OUT:结果 JSON 写到这里(只有特征名、编号、计数与比对结论,不抄原话);
 * - PATH2_FU_KEEP:两次保存之后临时标注目录里的全部批次文件另存到这里(给 FU-V5 的计数脚本读,含原话,只放会话暂存区)。
 *
 * 两次保存都是「新建一个 pattern」(页面上最不碰原话的一种保存):第一次之后,特征记录恰好多出原话里被主动引用、却没有
 * 特征记录的那几个说法,各一条只有名字的;别的特征、各条反馈、样本、盲看标记、pattern 定义逐字不变;第二次的批次里
 * 没有特征的写操作。
 *
 * 跑法:本文件拷进 path2_web_ui/e2e/(import 的路径改成 ./annotateHelpers;playwright 只在那个包里解析得到),在
 * path2_web_ui 里用不复用开着前端的临时配置跑,跑完删掉那份拷贝:
 *   PATH2_REAL_COPY=… PATH2_FU_OUT=… PATH2_FU_KEEP=… npx playwright test -c <临时配置> <拷贝的文件名>
 */

let backend: Backend | null = null

const stored = async () => (await (await fetch(`${backend!.base}/annotations`)).json())
const records = (st: any) => Object.fromEntries(st.charts.flatMap((c: any) =>
  [...(c.feedback ?? []), ...c.samples, ...(c.boxes ?? []), ...(c.annotated_cuts ?? [])].map((x: any) => [`${c.symbol}:${x.id}`, x])))

test('FU-V3:第一次保存恰好补建被主动引用、没有记录的说法;别的逐字不变;再存不再新增', async ({ page }) => {
  test.setTimeout(600_000)
  const src = process.env.PATH2_REAL_COPY!
  backend = await startBackend((dir) => { for (const f of readdirSync(src)) copyFileSync(join(src, f), join(dir, f)) })
  try {
    const before = await stored()
    const symbol = before.state.charts.find((c: any) => (c.feedback ?? []).length)?.symbol ?? 'CRNC'
    await routeTo(page, backend)
    await page.goto(`/#symbol=${symbol}&date=2025-06-02`)
    await expect.poll(() => page.evaluate(() => (window as any).__e2e.ann().status), { timeout: 120_000 }).toBe('ready')
    const save = async (name: string) => {
      await page.evaluate(p => (window as any).__e2e.ann().setCurrentPattern(p), name)
      await expect.poll(() => page.evaluate(() => (window as any).__e2e.ann().flushed().then(() => true))).toBe(true)
      expect(await page.evaluate(() => (window as any).__e2e.ann().saveError)).toBeNull()
    }
    await save('fu-v3 一')
    const once = await stored()
    const dir = join(backend.root, 'annotations')
    const newest = () => readdirSync(dir).filter(f => f.startsWith('e2e-')).sort((a, b) =>
      Number(/-(\d+)\.json$/.exec(a)![1]) - Number(/-(\d+)\.json$/.exec(b)![1])).pop()!
    const firstBatch = newest()
    await save('fu-v3 二')
    const twice = await stored()
    const secondBatch = newest()
    const opsOf = async (f: string) => JSON.parse((await import('node:fs')).readFileSync(join(dir, f), 'utf8')).ops
    const added = once.state.features.filter((f: any) => !before.state.features.some((g: any) => g.id === f.id))
    const oldKept = before.state.features.every((f: any) =>
      JSON.stringify(once.state.features.find((g: any) => g.id === f.id)) === JSON.stringify(f))
    const recBefore = records(before.state), recOnce = records(once.state), recTwice = records(twice.state)
    const recordsSame = JSON.stringify(recBefore) === JSON.stringify(recOnce) && JSON.stringify(recOnce) === JSON.stringify(recTwice)
    const defsSame = before.state.patterns.every((p: any) =>
      JSON.stringify(once.state.patterns.find((q: any) => q.name === p.name)) === JSON.stringify(p))
    const out = {
      batches_in_copy: readdirSync(src).length,
      features_before: before.state.features.length,
      added: added.map((f: any) => ({ id: f.id, name: f.name, keys: Object.keys(f) })),
      old_features_unchanged: oldKept,
      records_unchanged: recordsSame,
      record_count: Object.keys(recBefore).length,
      pattern_definitions_unchanged: defsSame,
      first_batch_ops: (await opsOf(firstBatch)).map((o: any) => `${o.kind}:${o.id}`),
      second_batch_ops: (await opsOf(secondBatch)).map((o: any) => `${o.kind}:${o.id}`),
      features_after_second: twice.state.features.length,
      violations: twice.violations,
    }
    writeFileSync(process.env.PATH2_FU_OUT!, JSON.stringify(out, null, 1))
    const keep = process.env.PATH2_FU_KEEP!
    mkdirSync(keep, { recursive: true })
    for (const f of readdirSync(dir)) copyFileSync(join(dir, f), join(keep, f))
    expect(oldKept && recordsSame && defsSame).toBe(true)
    expect(out.second_batch_ops.filter((x: string) => x.startsWith('feature:'))).toEqual([])
  } finally {
    stopBackend(backend)
    backend = null
  }
})
