import { existsSync, readFileSync, readdirSync, rmSync, statSync } from 'node:fs'
import { join } from 'node:path'

/**
 * 每次运行的输出目录(test-results/<运行编号>/、playwright-report/<运行编号>/,见 ports.ts)跑完怎么收:不收就越积越多。
 *
 * - 全部通过:删掉本次的 test-results/<运行编号>/。通过时里面只剩截图、日志,没人看。
 * - 有失败、超时或被中断:留着,里面有失败时的截图与操作记录,排查要用。
 * - 留着的超过 KEEP_DAYS 天:下次运行开始时删掉(test-results/ 与 playwright-report/ 下都按目录的修改时间算)。
 *   按天数而不按「不是本次的就删」:同一个目录里可能有别的 playwright 正在跑、正往它自己的目录里写。
 * - 环境变量 PATH2_E2E_KEEP=1:本次通过也不删,要把截图存成验收证据时用。
 *
 * 通过与否读 Playwright 在 outputDir 里写的 .last-run.json(它的 status)。这个文件在全部收尾(含 globalTeardown)
 * 之后、进程退出之前才写,所以删除挂在主进程的 exit 事件上,而不放进 globalTeardown;也不做成 reporter,
 * 因为命令行的 --reporter 会换掉配置里的 reporter,而 .last-run.json 不论用哪个 reporter 都会写。
 * 只列测试(--list)时不写这个文件,也就什么都不删。
 */

export const KEEP_DAYS = 3

/** 删掉 base 下修改时间早于 days 天的子目录(base 不存在时什么都不做)。 */
export function pruneOld(base: string, days: number, now = Date.now()) {
  if (!existsSync(base)) return
  for (const name of readdirSync(base)) {
    const p = join(base, name)
    try {
      const st = statSync(p)
      if (st.isDirectory() && now - st.mtimeMs > days * 86_400_000) rmSync(p, { recursive: true, force: true })
    } catch { /* 别的运行刚删掉 */ }
  }
}

/** 本次运行全部通过(.last-run.json 的 status 是 passed)、又没设 PATH2_E2E_KEEP 时,删掉 outputDir。 */
export function removeIfPassed(outputDir: string) {
  if (process.env.PATH2_E2E_KEEP === '1') return
  let status = ''
  try { status = JSON.parse(readFileSync(join(outputDir, '.last-run.json'), 'utf8')).status } catch { return }
  if (status === 'passed') rmSync(outputDir, { recursive: true, force: true })
}
