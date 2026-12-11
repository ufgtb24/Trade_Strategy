// 票 02：单独量几样固定开销，不跑任何 spec。在 path2_web_ui/ 目录下运行：
//   PT_TICKET=02 node <本文件> <输出 JSON> <临时目录>
// 量的是：
//   backend  起一个 e2e 临时后端（e2e/annotationBackend.py）到 GET /annotations 答 200 的秒数；
//            两种起法交替各 3 次：uv run python（e2e 默认）、.venv/bin/python（PATH2_E2E_PYTHON 可换成它）
//   vite     起前端开发服务（npm run dev，同 playwright.config.ts 的 webServer）到首页答 200 的秒数，
//            再用系统 Chrome 打开首页到股票输入框出现（首次加载：开发服务按需转译模块）的秒数，
//            同一个开发服务上再开一个新页面的秒数（模块已转译过）。
//            依赖预构建缓存 node_modules/.vite 在时（热）量 3 次；挪开它（冷，新 worktree 第一次跑的情形）量 1 次，量完放回。
// 进程都按自己记下的进程号（进程组）关；临时目录量完删掉。
import { spawn } from 'node:child_process'
import { createRequire } from 'node:module'
import { existsSync, mkdirSync, mkdtempSync, renameSync, rmSync, writeFileSync } from 'node:fs'
import { createServer } from 'node:net'
import { join, resolve } from 'node:path'

const [out, tmpRoot] = process.argv.slice(2)
const ui = process.cwd()
const repo = resolve(ui, '..')
const require = createRequire(join(ui, 'package.json'))
const { chromium } = require('@playwright/test')

const freePort = () => new Promise((ok, fail) => {
  const s = createServer(); s.listen(0, '127.0.0.1', () => { const p = s.address().port; s.close(() => ok(p)) }); s.on('error', fail)
})
const sleep = ms => new Promise(r => setTimeout(r, ms))
async function waitHttp(url, limitMs) {
  const t0 = Date.now()
  while (Date.now() - t0 < limitMs) {
    try { const r = await fetch(url); if (r.status === 200) return (Date.now() - t0) / 1000 } catch { /* 还没起来 */ }
    await sleep(50)
  }
  throw new Error(`等不到 ${url}`)
}
function killGroup(p) { try { process.kill(-p.pid, 'SIGKILL') } catch { /* 已退出 */ } }

const res = { backend: [], vite: [] }
mkdirSync(tmpRoot, { recursive: true })

for (let i = 0; i < 3; i++) {
  for (const how of ['uv', 'venv']) {
    const root = mkdtempSync(join(tmpRoot, 'backend-'))
    const adir = join(root, 'annotations'); mkdirSync(adir)
    const port = await freePort()
    const cmd = how === 'uv' ? ['uv', 'run', 'python'] : [join(repo, '.venv/bin/python')]
    const t0 = Date.now()
    const p = spawn(cmd[0], [...cmd.slice(1), join(ui, 'e2e/annotationBackend.py'), String(port), adir, 'e2e'],
                    { cwd: repo, stdio: 'ignore', detached: true })
    try {
      const sec = await waitHttp(`http://127.0.0.1:${port}/annotations`, 120_000)
      res.backend.push({ how, i, sec, t0 })
    } finally {
      killGroup(p); await sleep(300); rmSync(root, { recursive: true, force: true })
    }
  }
}

async function viteOnce(label) {
  const port = await freePort()
  const base = `http://localhost:${port}`
  const t0 = Date.now()
  const p = spawn('npm', ['run', 'dev', '--', '--port', String(port), '--strictPort'],
                  { cwd: ui, stdio: 'ignore', detached: true, env: { ...process.env, VITE_API_BASE: 'http://127.0.0.1:9' } })
  // Chrome 的 TMPDIR 要短：它在里面建 unix socket，路径超过 108 字节就起不来；同 e2e 放系统临时目录，量完删
  const btmp = mkdtempSync('/tmp/pt02-chrome-')
  try {
    const ready = await waitHttp(base + '/', 60_000)
    const browser = await chromium.launch({ channel: 'chrome', headless: true, env: { ...process.env, TMPDIR: btmp } })
    const loads = []
    for (let k = 0; k < 2; k++) {
      const ctx = await browser.newContext()
      const page = await ctx.newPage()
      const s = Date.now()
      await page.goto(base + '/')
      await page.getByTestId('symbol-input').waitFor({ state: 'visible', timeout: 120_000 })
      loads.push((Date.now() - s) / 1000)
      await ctx.close()
    }
    await browser.close()
    res.vite.push({ label, ready, firstLoad: loads[0], secondLoad: loads[1], t0 })
  } finally {
    killGroup(p); await sleep(300); rmSync(btmp, { recursive: true, force: true })
  }
}

for (let i = 0; i < 3; i++) await viteOnce('warm')
const cache = join(ui, 'node_modules/.vite')
const aside = join(ui, 'node_modules/.vite-aside-pt02')  // 同一文件系统里挪，rename 才不跨盘
if (existsSync(cache)) {
  renameSync(cache, aside)
  try { await viteOnce('cold') } finally {
    rmSync(cache, { recursive: true, force: true })
    renameSync(aside, cache)
  }
}
writeFileSync(out, JSON.stringify(res, null, 1))
rmSync(tmpRoot, { recursive: true, force: true })
console.log(JSON.stringify(res))
