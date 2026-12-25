import { test, type Page } from '@playwright/test'
import { cpSync, mkdirSync } from 'node:fs'
import { dirname, isAbsolute, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { openSymbol, REPO, routeTo, startBackend, stopBackend, type Backend } from '../annotateHelpers'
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

/** 停在一处。浏览器自带的悬停框(title)截图拍不到:把原文打印出来,并照原文在旁边画一个框,到下一个操作再去掉。 */
async function hover(page: Page, arg: string): Promise<void> {
  const at = /^(\d+),(\d+)$/.exec(arg)
  if (at) return page.mouse.move(Number(at[1]), Number(at[2]))   // 图画在 canvas 上,没有选择器可用
  const el = page.locator(arg).first()
  await el.hover()
  const title = await el.evaluate((node) => {
    const owner = node.closest('[title]'), text = owner?.getAttribute('title')
    if (!owner || !text) return ''
    const at = owner.getBoundingClientRect(), box = document.createElement('div')
    box.id = 'look-title'
    box.textContent = text
    box.style.cssText = 'position:fixed;z-index:99999;max-width:560px;white-space:pre-wrap;padding:6px 9px;font:13px/1.5 sans-serif;'
      + 'color:#000;background:#fff;border:1px solid #333'
    document.body.append(box)
    const { width, height } = box.getBoundingClientRect()
    box.style.left = `${Math.max(4, Math.min(at.left, innerWidth - width - 4))}px`
    box.style.top = `${at.bottom + 4 + height < innerHeight ? at.bottom + 4 : Math.max(4, at.top - height - 4)}px`
    return text
  })
  if (title) console.log(`title: ${title}`)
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
    // 真标注只抄一份给临时后端,页面上怎么改都写在那一份里
    b = await startBackend(steps.includes('mine') ? dir => cpSync(join(REPO, 'annotations'), dir, { recursive: true, dereference: true }) : undefined)
    await page.setViewportSize({ width: 1920, height: 1080 })
    page.setDefaultTimeout(STEP_TIMEOUT)  // 点不到、等不到时不卡到整个运行的时限
    await routeTo(page, b, { itemsCollapsed: true })
    let opened = false  // 第一个既不是 goto 也不是 size 的步骤之前先打开首页
    for (const step of steps) {
      const i = step.indexOf(':')
      const [kind, arg] = i < 0 ? [step, ''] : [step.slice(0, i), step.slice(i + 1)]
      if (kind === 'mine') continue
      if (kind !== 'shot' && kind !== 'wait') await page.evaluate(() => document.getElementById('look-title')?.remove())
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
      else if (kind === 'hover') await hover(page, arg)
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
