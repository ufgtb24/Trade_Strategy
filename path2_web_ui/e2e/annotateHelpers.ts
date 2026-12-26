import { test, expect, type Page } from '@playwright/test'
import { spawn, type ChildProcess } from 'node:child_process'
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs'
import { createServer } from 'node:net'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { apiBase, runTmp } from './ports'

/**
 * e2e 共用的小工具:起一个临时后端、把页面的请求转给它、打开股票、在图上拖框起名、读页面里的标注状态与图上的坐标。
 *
 * 要后端的 spec 一律自己起临时后端,不连任何已经开着的后端(用户的标注工具):
 * - startBackend 起 e2e/annotationBackend.py:随机空闲端口,标注目录、扫描输出都在本次运行的临时目录
 *   (ports.ts 的 runTmp)里,机器名 e2e,配置只在内存里覆盖、不落盘;各文件各起一个,互不共享状态
 *   (「拿历史第一条」、往历史里塞夹具、核对仓库状态的几个 spec 共用一个就会互相干扰)。
 * - 前端的请求发往 apiBase(没有服务的地址),routeTo 把它们转给这个后端;没转走的直接失败。
 * - 测试代码里直接发给后端的请求(fetch、request.get/post)用 Backend.base,不用 apiBase。
 * - 整个文件共用一个后端、每个测试的页面都转过去的,调 useBackend()。
 * - 要扫描结果的,在这个后端上现扫几只股票当种子(smallScan.ts)。
 *
 * 要能起 Python:默认 `uv run python`,环境变量 PATH2_E2E_PYTHON 可换成别的解释器。
 */

export const HERE = dirname(fileURLToPath(import.meta.url))
export const REPO = resolve(HERE, '../..')
export const FIXTURE = join(REPO, 'tests/path2_web/fixtures/annotation_store_v1/batches')
export const TRAIN_END = '2025-12-31'
export const MACHINE = 'e2e'
export const OTHER_FINGERPRINT = '0'.repeat(64)

export function freePort(): Promise<number> {
  return new Promise((ok, fail) => {
    const srv = createServer()
    srv.listen(0, '127.0.0.1', () => {
      const port = (srv.address() as any).port
      srv.close(() => ok(port))
    })
    srv.on('error', fail)
  })
}

/** 起后端的脚本;它的进程号记在后端目录里的这个文件里(globalTeardown.ts 据此收拾 afterAll 没跑到的后端)。 */
export const BACKEND_SCRIPT = join(HERE, 'annotationBackend.py')
export const BACKEND_PID_FILE = 'backend.pid'

/** base:后端地址;proc:起它的进程(进程组组长);root:它的临时目录,标注目录是 root/annotations,
 *  扫描输出是 outputs(= root/outputs,annotationBackend.py 用标注目录旁的 outputs/)。 */
export interface Backend { base: string; proc: ChildProcess; root: string; outputs: string }

/** 起一个标注目录在临时目录里的后端;fill 往标注目录里放初始文件。
 *  mappings 给了就让后端从临时目录读 app 的 mapping 文件({app: 文件内容},见 e2e/annotationBackend.py),
 *  不读 path2_apps/ 里的。 */
export async function startBackend(fill?: (dir: string) => void, mappings?: Record<string, string>): Promise<Backend> {
  mkdirSync(runTmp, { recursive: true })
  const root = mkdtempSync(join(runTmp, 'backend-'))
  const dir = join(root, 'annotations')
  mkdirSync(dir)
  fill?.(dir)
  const extra: string[] = []
  if (mappings) {
    const mdir = join(root, 'mappings')
    mkdirSync(mdir)
    for (const [app, text] of Object.entries(mappings)) writeFileSync(join(mdir, `${app}.yaml`), text)
    extra.push(mdir)
  }
  const port = await freePort()
  const py = process.env.PATH2_E2E_PYTHON ? [process.env.PATH2_E2E_PYTHON] : ['uv', 'run', 'python']
  const proc = spawn(py[0], [...py.slice(1), BACKEND_SCRIPT, String(port), dir, MACHINE, ...extra],
                     { cwd: REPO, stdio: ['ignore', 'inherit', 'inherit'], detached: true })
  // 自成一个进程组(组号即这个进程号),关的时候连同 Python 后端、扫描子进程一起关。进程号记下来:
  // afterAll 没跑到时,globalTeardown.ts 按它关掉还活着的后端
  writeFileSync(join(root, BACKEND_PID_FILE), String(proc.pid))
  const base = `http://127.0.0.1:${port}`
  await expect.poll(async () => {
    try { return (await fetch(`${base}/annotations`)).status } catch { return 0 }
  }, { timeout: 120_000 }).toBe(200)
  return { base, proc, root, outputs: join(root, 'outputs') }
}

/** 关掉后端、删掉它的临时目录。整个进程组立即结束(SIGKILL):温和地关,后端会先把手上的请求做完(如新起的后端
 *  首次整池算大涨段清单,约半分钟),在目录删掉之后又把缓存写回去。 */
export function stopBackend(b: Backend | null) {
  if (!b) return
  try { process.kill(-b.proc.pid!, 'SIGKILL') } catch { /* 已经退出 */ }
  rmSync(b.root, { recursive: true, force: true })
}

/** 本文件(或所在的 describe)共用一个临时后端:beforeAll 起、afterAll 关,每个测试的页面先 routeTo 它。
 *  侧栏条目用页面自己的初始值(routeTo 的 itemsCollapsed: true,不写展开的基线)。
 *  setup:后端起来之后、测试之前跑(如放夹具、现扫一个小扫描)。返回取后端的函数(beforeAll 之后才有值)。 */
export function useBackend(setup?: (b: Backend) => Promise<void> | void): () => Backend {
  let b: Backend | null = null
  test.beforeAll(async () => {
    b = await startBackend()
    await setup?.(b)
  })
  test.afterAll(() => { stopBackend(b); b = null })
  test.beforeEach(async ({ page }) => { await routeTo(page, b!, { itemsCollapsed: true }) })
  return () => b!
}

/** 侧栏 features 页、feedback 页条目收起状态的存储键(src/stores/itemCollapse.ts 的 ITEM_COLLAPSE_KEY) */
export const ITEM_COLLAPSE_KEY = 'path2_web_ui.itemCollapse.v1'

/** 页面发往 apiBase 的请求全部转给测试后端;转之前核对它的机器名,确认不是用户的标注目录。
 *  侧栏 features 页的条目初始是收起的(feedback 页初始展开):这里先把两页的基线定成展开(只在还没存过时写,测试里收起、
 *  展开后刷新照样读得回来),各测试照旧直接看条目里面;要测初始收起的传 itemsCollapsed: true,不写。 */
export async function routeTo(page: Page, b: Backend, opts: { itemsCollapsed?: boolean } = {}) {
  const machine = (await (await fetch(`${b.base}/annotations`)).json()).state.machine
  expect(machine).toBe(MACHINE)
  if (!opts.itemsCollapsed) {
    await page.addInitScript((key) => {
      try {
        if (!localStorage.getItem(key)) {
          localStorage.setItem(key, JSON.stringify({ features: { collapsed: false }, feedback: { collapsed: false, by: 'feature' } }))
        }
      } catch { /* 存不了就照页面的初始值 */ }
    }, ITEM_COLLAPSE_KEY)
  }
  await page.route(u => u.href.startsWith(`${apiBase}/`), async route => {
    try {
      const resp = await route.fetch({ url: route.request().url().replace(apiBase, b.base) })
      await route.fulfill({ response: resp })
    } catch (e) {
      // 测试结束、页面已关时还在路上的请求(如左栏 rally 页一打开就要的大涨段清单,新起的后端首次要整池算约半分钟)
      // 不算测试失败(关页面的那一下,转来的回答可能已被丢掉:has been disposed);页面还开着时的错照常抛出
      if (!page.isClosed() && !/has been (closed|disposed)/.test(String(e))) throw e
    }
  })
}

/** GET /repairs 的回答:有 n 件标注工具的毛病在等他(页头写 needs you n) */
export const waitingFor = (n: number) => ({ problems: [], groups: [{ group: 'yours', name: '等你', rows: Array.from({ length: n }, (_, i) => ({
  kind: 'review', word: '看改好的图', text: `第 ${i} 件`, quote: null, why: '等了 1 分钟', shown: '改好了',
  to: { session: 'e2e', name: '维修窗口', how: 'jump', say: null, paste: null } })) }] })

/** 打开一只股票,图窗缩到最后 200 根(K 线够宽,拖框、点框边才准)。 */
export async function openSymbol(page: Page, code: string) {
  const input = page.getByTestId('symbol-input')
  await input.fill(code)
  await input.press('Enter')
  await expect(page.locator(`.symbol-title-bar [data-symbol="${code}"]`)).toBeVisible()
  await expect.poll(() => page.evaluate(() =>
    ((window as any).__e2e.chartMain().getOption()?.xAxis?.[0]?.data ?? []).length)).toBeGreaterThan(100)
  await expect.poll(() => page.evaluate(() => (window as any).__e2e.ann().status)).toBe('ready')
  await page.evaluate(() => {
    const main = (window as any).__e2e.chartMain()
    const n = main.getOption().xAxis[0].data.length
    main.dispatchAction({ type: 'dataZoom', start: ((n - 200) / n) * 100, end: 100 })
  })
}

export const annState = (page: Page) =>
  page.evaluate(() => JSON.parse(JSON.stringify((window as any).__e2e.ann().state)))
export const settled = (page: Page) => page.evaluate(() => (window as any).__e2e.ann().flushed())

/** K 线下标 → 页面坐标 x;which 选主图或副图(两者 x 轴对齐)。 */
export async function xOf(page: Page, i: number, which: 'main' | 'sub' = 'main'): Promise<number> {
  return page.evaluate(([i, which]) => {
    const e2e = (window as any).__e2e
    const chart = which === 'main' ? e2e.chartMain() : e2e.chartSub()
    const el = document.querySelector(which === 'main' ? '.main-chart' : '.sub-inner')!
    return el.getBoundingClientRect().left + chart.convertToPixel({ xAxisIndex: 0 }, i)
  }, [i, which] as const)
}

/** 主图 K 线区中间一行的页面坐标 y。 */
export async function klineY(page: Page): Promise<number> {
  return page.evaluate(() => {
    const g = (window as any).__e2e.chartMain().getOption().grid[0]
    return document.querySelector('.main-chart')!.getBoundingClientRect().top + g.top + g.height / 2
  })
}

/** 副图上各条轨的标题文字与轨中线的页面坐标 y(轨标题在轨顶内侧)。 */
export async function lanes(page: Page): Promise<{ text: string; y: number }[]> {
  return page.evaluate(() => {
    const opt = (window as any).__e2e.chartSub().getOption()
    const top = document.querySelector('.sub-inner')!.getBoundingClientRect().top
    const els = (opt.graphic?.[0]?.elements ?? []).filter((e: any) => e.type === 'text')
    return els.map((e: any) => ({ text: String(e.style?.text ?? '').replace(/\{(biz|sym)\|([^}]*)\}/g, '$2'), y: top + e.top + 8 }))
  })
}

export async function laneY(page: Page, text: string): Promise<number> {
  await expect.poll(async () => (await lanes(page)).map(l => l.text)).toContain(text)
  return (await lanes(page)).find(l => l.text === text)!.y
}

export async function drag(page: Page, x0: number, y0: number, x1: number, y1: number) {
  await page.mouse.move(x0, y0)
  await page.mouse.down()
  await page.mouse.move((x0 + x1) / 2, (y0 + y1) / 2, { steps: 4 })
  await page.mouse.move(x1, y1, { steps: 4 })
  await page.mouse.up()
}

export async function barCount(page: Page): Promise<number> {
  return page.evaluate(() => (window as any).__e2e.chartMain().getOption().xAxis[0].data.length)
}

/** 点亮 box 工具(工具默认都不亮,用一次就熄;已经亮着就不动)。 */
export async function boxOn(page: Page) {
  const btn = page.getByTestId('tool-box')
  if (!/\bon\b/.test((await btn.getAttribute('class')) ?? '')) await btn.click()
  await expect(btn).toHaveClass(/\bon\b/)
}

/** 点亮 box,在 K 线区从下标 i0 拖到 i1,画一个还没起名的框,返回它的编号。 */
export async function drawOnKline(page: Page, i0: number, i1: number): Promise<string> {
  await boxOn(page)
  const before = await page.evaluate(() => (window as any).__e2e.ann().selectedBoxId)
  await drag(page, await xOf(page, i0), await klineY(page), await xOf(page, i1), await klineY(page))
  await expect.poll(() => page.evaluate(() => (window as any).__e2e.ann().selectedBoxId)).not.toBe(before)
  return page.evaluate(() => (window as any).__e2e.ann().selectedBoxId)
}

export async function name(page: Page, text: string) {
  await page.getByTestId('feature-input').fill(text)
  await page.getByTestId('feature-input').press('Enter')
  await expect(page.getByTestId('box-feature')).toHaveText(text)
}

export const boxesOf = (st: any, symbol: string) => st.charts.find((c: any) => c.symbol === symbol)?.boxes ?? []
export const featureId = (st: any, n: string) => st.features.find((f: any) => f.name === n)?.id
