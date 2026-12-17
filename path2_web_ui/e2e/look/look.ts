import { test } from '@playwright/test'
import { mkdirSync } from 'node:fs'
import { dirname, isAbsolute, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { openSymbol, routeTo, startBackend, stopBackend, type Backend } from '../annotateHelpers'
import { BOTTOM_BURST_SEED, NEW_STEP_SEED, openSeedChart, pickSeedSymbol, runSeedScan, smallScanName, type Seed } from '../smallScan'

/**
 * 截图工具的本体(由 look.sh 调起,用法见 look.sh 开头)。复用页面测试的隔离启动:前端在自选端口上起本 worktree 的
 * 开发服务(playwright.config.ts),页面请求经 routeTo 转给这里现起的临时后端(annotateHelpers.ts),碰不到用户开着
 * 的标注工具和真标注。步骤从环境变量 LOOK_STEPS(JSON 字符串数组)读,相对路径按 LOOK_CWD 算。
 */

/** 每一步点击、等待的时限(毫秒);seed 的现扫另有自己的时限。 */
const STEP_TIMEOUT = 30_000
const SEEDS: Record<string, Seed> = { new_step: NEW_STEP_SEED, bottom_burst: BOTTOM_BURST_SEED }
const SHOTS = resolve(dirname(fileURLToPath(import.meta.url)), '../../test-results/look')
const steps: string[] = JSON.parse(process.env.LOOK_STEPS ?? '[]')
const cwd = process.env.LOOK_CWD ?? process.cwd()

function stamp(): string {
  return new Date().toISOString().replace(/[-:]/g, '').replace(/\..*$/, '').replace('T', '-')
}

function shotPath(p?: string): string {
  if (!p) return join(SHOTS, `${stamp()}-${process.pid}.png`)
  return isAbsolute(p) ? p : resolve(cwd, p)
}

test('look', async ({ page }) => {
  let b: Backend | null = null
  let shots = 0
  const shoot = async (p?: string) => {
    const out = shotPath(p)
    mkdirSync(dirname(out), { recursive: true })
    await page.screenshot({ path: out, fullPage: true })
    console.log(`shot: ${out}`)
    shots += 1
  }
  try {
    b = await startBackend()
    await page.setViewportSize({ width: 1920, height: 1080 })
    page.setDefaultTimeout(STEP_TIMEOUT)  // 点不到、等不到时不卡到整个运行的时限
    await routeTo(page, b, { itemsCollapsed: true })
    let opened = false  // 第一个既不是 goto 也不是 size 的步骤之前先打开首页
    for (const step of steps) {
      const i = step.indexOf(':')
      const [kind, arg] = i < 0 ? [step, ''] : [step.slice(0, i), step.slice(i + 1)]
      if (kind === 'goto') opened = true
      else if (kind !== 'size' && !opened) { await page.goto('/'); opened = true }
      if (kind === 'goto') await page.goto(arg || '/')
      else if (kind === 'seed') {
        const seed = SEEDS[arg]
        if (!seed) throw new Error(`seed 只认 ${Object.keys(SEEDS).join('、')}:${arg}`)
        const name = smallScanName(`look_${arg}`)
        await runSeedScan(b, seed, name)
        const symbol = await pickSeedSymbol(b, seed, name, 1)
        await openSeedChart(page, { seed, name, symbol: () => symbol, backend: () => b! })
      } else if (kind === 'symbol') await openSymbol(page, arg)
      else if (kind === 'click') await page.locator(arg).first().click()
      else if (kind === 'press') await page.keyboard.press(arg)
      else if (kind === 'wait') await page.waitForTimeout(Number(arg))
      else if (kind === 'eval') await page.evaluate(arg)
      else if (kind === 'size') {
        const [w, h] = arg.split('x').map(Number)
        await page.setViewportSize({ width: w, height: h })
      } else if (kind === 'shot') await shoot(arg)
      else throw new Error(`不认识的步骤:${step}(见 look.sh 开头)`)
    }
    if (!opened) await page.goto('/')
    if (shots === 0) await shoot()
  } catch (e) {
    const out = shotPath().replace(/\.png$/, '-error.png')
    try { await shoot(out) } catch { /* 页面已经关了 */ }
    throw e
  } finally {
    stopBackend(b)
  }
})
