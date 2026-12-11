import { expect, type Page } from '@playwright/test'
import { useBackend, type Backend } from './annotateHelpers'
import { baseURL } from './ports'
import { gotoScanTier } from './scanTier'

/**
 * e2e 的种子扫描:要扫描结果才开得了图的 spec,在自己的临时后端(annotateHelpers.ts 的 startBackend / useBackend)上
 * 经接口现扫几只股票当种子,扫完在界面上打开。临时后端的扫描历史一开始是空的,扫描文件随它的临时目录一起删掉,
 * 不用另删。页面要先 routeTo 到同一个后端。整个文件共用一份种子的,调 useSeedScan。
 *
 * 为什么这样做(改这里、或新写要扫描结果的 spec 之前先看):
 * - 种子只扫几只股票、一个 pattern(下面的 Seed 常量):整池扫描(训练段副本全部 5768 只股票、全部 pattern)每次要
 *   几分钟,每个要扫描结果的文件都整池扫一遍,页面测试就慢到没法按改动自动跑。不在界面上发起不带股票代码筛选的扫描。
 * - 要某个 pattern 的命中才测得了的(副图上的 hit、事件),挑股票以「种子里有满足本文件需要的命中」为准
 *   (pickSeedSymbol),一只都没有就报清楚「种子扫描没有命中,要换股票」:app 以后被改、种子股票上的命中没了时,
 *   一眼分得清是种子坏了还是界面坏了,不会以别的莫名其妙的方式失败。行情是训练段副本、不会变,变的只有 app 的认法;
 *   换股票就改下面的常量,候选可以用 GET /preview 逐只试。
 * - scan-dialog.spec.ts 测的就是在界面上发起扫描、取消、删扫描,所以它在扫描对话框里发起,只在 ticker regex 一栏填
 *   股票代码把范围填小(种子的两只用 seedTickerRegex;停止扫描那一例要扫描还在跑,填一个十几只股票的代码前缀),
 *   不经接口。
 */

/** 一份种子:哪个 pattern、哪几只股票、扫描区间。 */
export interface Seed { pattern: string; symbols: string[]; start: string; end: string }

/** new_step 小扫描(RGTI、CRNC 两只):看 hit 行、事件、侧栏与图的联动,搜股票,扫描对话框。 */
export const NEW_STEP_SEED: Seed = { pattern: 'new_step', symbols: ['RGTI', 'CRNC'], start: '2024-01-01', end: '2025-06-30' }

/** bottom_burst 小扫描,图上交互(副图缩放、拖动、悬停、Shift 配对、K 线滚轮)、拓扑与诊断侧栏的 spec 用。三只在这个
 *  区间里各有 3 个 hit(按 path2_apps/bottom_burst/params.yaml),而且前低后高(全窗最高价是窗口头四分之一里最高价的
 *  7 倍以上,subchart-blankclick-yaxis 要这个)。dev-ui-replication 的截图基线是 KULR 的图:换掉 KULR 要重拍基线。 */
export const BOTTOM_BURST_SEED: Seed = { pattern: 'bottom_burst', symbols: ['KULR', 'TGEN', 'TIL'], start: '2024-01-01', end: '2025-06-30' }

/** 只匹配种子这几只股票的 ticker regex(扫描请求和扫描对话框的 ticker regex 一栏同一个写法)。 */
export function seedTickerRegex(seed: Seed): string {
  return `^(${seed.symbols.join('|')})$`
}

/** 扫描名(扫描文件名):e2e_<tag>_<此刻的毫秒数>。 */
export function smallScanName(tag: string): string {
  return `e2e_${tag}_${Date.now()}`
}

/** 在后端 b 上经接口发起种子扫描,名字(扫描文件名)用 name,等它落盘(最多 4 分钟)。 */
export async function runSeedScan(b: Backend, seed: Seed, name: string): Promise<void> {
  const r = await fetch(`${b.base}/scan`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ pattern_ids: [seed.pattern], start_date: seed.start, end_date: seed.end, workers: 2,
                           ticker_regex: seedTickerRegex(seed), label_horizon: 20, note: name }),
  })
  expect(r.ok, `种子扫描没有发起:${r.status} ${await r.clone().text()}`).toBe(true)
  for (let i = 0; i < 240; i++) {
    const scans: Array<{ name: string; partial: boolean }> = await (await fetch(`${b.base}/scans/`)).json()
    if (scans.some((x) => x.name === name && !x.partial)) return
    await new Promise((res) => setTimeout(res, 1000))
  }
  throw new Error(`${seed.pattern} 种子扫描 4 分钟内没有完成`)
}

/** new_step 小扫描(NEW_STEP_SEED),不挑股票。 */
export async function runSmallScan(b: Backend, name: string): Promise<void> {
  await runSeedScan(b, NEW_STEP_SEED, name)
}

/** 种子扫描里每只种子股票在它的 pattern 下的 hit 数(结果文件只收有 hit 的股票,没收的记 0)。 */
export async function seedHits(b: Backend, seed: Seed, name: string): Promise<Record<string, number>> {
  const file = await (await fetch(`${b.base}/scans/${encodeURIComponent(name)}`)).json()
  const out: Record<string, number> = Object.fromEntries(seed.symbols.map((s) => [s, 0]))
  for (const r of file.results ?? []) {
    if (r.symbol in out) out[r.symbol] = r.per_pattern?.[seed.pattern]?.analysis?.hits?.length ?? 0
  }
  return out
}

/** 种子里第一只 hit 数不少于 minHits 的股票;一只都没有就报清楚是种子没命中、要换股票(见本文件说明)。 */
export async function pickSeedSymbol(b: Backend, seed: Seed, name: string, minHits: number): Promise<string> {
  const hits = await seedHits(b, seed, name)
  const sym = seed.symbols.find((s) => hits[s] >= minHits)
  if (sym) return sym
  const got = seed.symbols.map((s) => `${s} ${hits[s]} 个`).join('、')
  throw new Error(`种子扫描没有命中,要换股票:本文件要一只 ${seed.pattern} 至少 ${minHits} 个 hit 的股票,`
    + `种子(${seed.start}～${seed.end})里 ${got}。多半是 ${seed.pattern} 的认法改了,`
    + `在 e2e/smallScan.ts 的种子常量里换几只有命中的股票`)
}

/** 一份扫好的种子:seed、扫描名 name、挑中的股票 symbol()(beforeAll 之后才有值)、它所在的临时后端 backend()。 */
export interface SeededScan { seed: Seed; name: string; symbol: () => string; backend: () => Backend }

/** 本文件(或所在的 describe)共用一个临时后端(useBackend)和一份种子:beforeAll 里经接口现扫 seed、挑一只至少
 *  minHits 个 hit 的股票(pickSeedSymbol,没有就报清楚要换股票)。name:扫描名,一般用 smallScanName(...)。 */
export function useSeedScan(seed: Seed, name: string, minHits: number): SeededScan {
  let symbol = ''
  const backend = useBackend(async (b) => {
    await runSeedScan(b, seed, name)
    symbol = await pickSeedSymbol(b, seed, name, minHits)
  })
  return { seed, name, symbol: () => symbol, backend }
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

/** 打开种子扫描、切到它的 pattern、选挑中的那只股票,等主图与副图都画好(主图上有 K 线),再等 200 ms 让画面稳定。
 *  选股直接调 view.selectSymbol(与左栏扫描列表点股票同一个函数),不靠左栏的虚拟滚动列表。 */
export async function openSeedChart(page: Page, s: SeededScan): Promise<void> {
  await openSmallScan(page, s.name)
  await page.evaluate((pid) => (window as any).__e2e.view.setActivePattern(pid), s.seed.pattern)
  await page.evaluate((sym) => (window as any).__e2e.view.selectSymbol(sym), s.symbol())
  await page.waitForFunction(([pid, sym]) => {
    const e = (window as any).__e2e
    const v = e?.view
    if (v?.activePatternId !== pid || v?.symbol !== sym || !v?.effectiveAnalysis) return false
    const main = e.chartMain?.(), sub = e.chartSub?.()
    return !!main && !!sub && (main.getOption()?.xAxis?.[0]?.data?.length ?? 0) > 0
  }, [s.seed.pattern, s.symbol()] as const, { timeout: 30_000 })
  await page.waitForTimeout(200)
}
