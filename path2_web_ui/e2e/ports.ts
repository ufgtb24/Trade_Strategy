import { execFileSync } from 'node:child_process'
import { mkdirSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

/**
 * e2e 的地址、端口与每次运行自己的目录。不读 configs/path2_web.yaml:那里的端口是用户平时开着的标注工具。
 *
 * - 前端:每次 `playwright test` 在主进程里选一个空闲端口(frontendPort),由 playwright.config.ts 的 webServer
 *   在这个端口上起本 worktree 的开发服务,不复用任何已经开着的前端(别的 worktree、用户的工具)。
 * - 后端:前端开发服务的 VITE_API_BASE 是 apiBase,一个没有服务的地址;页面发往它的请求要由测试转给自己起的临时
 *   后端(annotateHelpers.ts 的 startBackend + routeTo),没转走的直接失败,落不到谁的后端上。测试代码里直接发给
 *   后端的请求一律发给临时后端的 base,不发给 apiBase。
 * - 每次运行自己的目录:outputDir(测试结果,在 path2_web_ui/test-results/ 下,git 忽略)、reportDir(HTML 报告,
 *   在 path2_web_ui/playwright-report/ 下,git 忽略)与 runTmp(系统临时目录下,临时后端的标注目录、扫描输出,
 *   以及浏览器的临时目录 browserTmp 都在它里面,运行结束由 globalTeardown.ts 删掉)。同时开着的几条运行互不清掉。
 * - 页面请求只能经临时后端,所以写死历史扫描的(@history-scan)、整池扫描的(@full-scan)两类默认不跑,
 *   为什么、怎么显式打开见 playwright.config.ts。
 *
 * 主进程定好的值经环境变量传给各 worker(配置文件和本模块会在每个 worker 里重新求值,各自选会选出不同的端口);
 * worker 里读不到就报错,不另选。
 */

const here = dirname(fileURLToPath(import.meta.url))
const inWorker = process.env.TEST_WORKER_INDEX !== undefined

/** 主进程里没有就造一个并写进环境变量(之后起的 worker 继承),worker 里只读。 */
function fromMain(key: string, make: () => string): string {
  const v = process.env[key]
  if (v) return v
  if (inWorker) throw new Error(`环境变量 ${key} 应由 playwright 主进程设好再传给 worker,这里却没有`)
  const made = make()
  process.env[key] = made
  return made
}

/** 同步选一个空闲端口(配置文件同步求值,不能 await)。 */
function pickFreePort(): string {
  const js = "const s=require('node:net').createServer();s.listen(0,'127.0.0.1',()=>{process.stdout.write(String(s.address().port));s.close()})"
  return execFileSync(process.execPath, ['-e', js], { encoding: 'utf8' }).trim()
}

/** 运行编号:主进程开始的时刻(UTC,到秒)加主进程号,同一秒里开的几条运行也不重。 */
function newRunId(): string {
  return `${new Date().toISOString().replace(/[-:]/g, '').replace(/\..*$/, '')}-${process.pid}`
}

export const runId = fromMain('PATH2_E2E_RUN_ID', newRunId)
export const frontendPort = Number(fromMain('PATH2_E2E_FRONTEND_PORT', pickFreePort))
export const baseURL = `http://localhost:${frontendPort}`
/** 前端发请求的地址:没有服务(同前端单测),页面请求经 routeTo 转给临时后端。 */
export const apiBase = 'http://127.0.0.1:9'
export const outputDir = resolve(here, '../test-results', runId)
/** HTML 报告(--reporter=html 时)的目录;不能放在 outputDir 里面(Playwright 会报两者冲突)。 */
export const reportDir = resolve(here, '../playwright-report', runId)
export const runTmp = fromMain('PATH2_E2E_TMP', () => join(tmpdir(), `path2-e2e-${runId}`))
/** 浏览器的临时目录(给它的 TMPDIR):系统 Chrome 会在临时目录里建下载用的目录、用完不删,放进 runTmp 随它一起删。
 *  worker 起浏览器之前要有这个目录,在 worker 里建(主进程不建:只列测试时没有收尾,建了就留在系统临时目录里)。 */
export const browserTmp = join(runTmp, 'chrome')
if (inWorker) mkdirSync(browserTmp, { recursive: true })
