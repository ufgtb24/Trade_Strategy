import { existsSync, readdirSync, readFileSync, rmSync } from 'node:fs'
import { join } from 'node:path'
import { runTmp } from './ports'

/**
 * 整次运行结束后(主进程里,所有 worker 都已退出)收尾:删掉本次运行的临时目录 runTmp。
 *
 * 临时后端平时由各 spec 的 afterAll 关掉、删掉自己的目录;worker 被强行结束、afterAll 没跑到时,后端可能还活着、
 * 目录还在。这里按 startBackend 记下的进程号(runTmp/<后端目录>/backend.pid)关掉仍活着的、命令行确是
 * annotationBackend.py 的进程,等它退出,再删整个 runTmp,免得它退出前又往里写。
 */
const alive = (pid: number) => { try { process.kill(pid, 0); return true } catch { return false } }

export default async function globalTeardown() {
  if (!existsSync(runTmp)) return
  const pids: number[] = []
  for (const d of readdirSync(runTmp)) {
    const f = join(runTmp, d, 'backend.pid')
    if (!existsSync(f)) continue
    const pid = Number(readFileSync(f, 'utf8'))
    let cmd = ''
    try { cmd = readFileSync(`/proc/${pid}/cmdline`, 'utf8') } catch { continue }
    if (!cmd.includes('annotationBackend.py')) continue
    process.kill(pid, 'SIGTERM')
    pids.push(pid)
  }
  for (let i = 0; i < 100 && pids.some(alive); i++) await new Promise(r => setTimeout(r, 100))
  rmSync(runTmp, { recursive: true, force: true })
}
