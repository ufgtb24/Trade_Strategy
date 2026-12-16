import { test, expect, type Page } from '@playwright/test'
import { execFileSync } from 'node:child_process'
import { copyFileSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { REPO, openSymbol, routeTo, startBackend, stopBackend, type Backend } from './annotateHelpers'

/**
 * 票 04 的证据截图(一次性,不进页面测试清单):名字的浅灰底 --chip-bg 加深到 #e4e4e7 之后,页头、图头、左栏、副图
 * 轨标题上的名字长什么样,供票 10 列给用户看一眼(spec D7)。
 * 跑法:复制到 path2_web_ui/e2e/ 下,`cd path2_web_ui && PATH2_E2E_KEEP=1 npx playwright test e2e/chip-bg-shots.spec.ts`,
 * 截图在 test-results/<运行编号>/ 里,另复制一份到环境变量 SHOTS 给的目录;跑完删掉 e2e/ 里的副本。
 * 临时后端 + tests/path2_web/fixtures/annotation_grouping_v1 的例子批次(pattern W底),mapping 手写(W底 → bo_only);
 * 给 W底 开一轮(round_step.py opened,写进临时轮次目录),当前 pattern 留 unsorted,页头 next 就写别的 pattern 的名字。
 */

const GROUPING = join(REPO, 'tests/path2_web/fixtures/annotation_grouping_v1/batches')
const MAPPING = 'pattern: W底\nreference: bo\nfeatures:\n  w-pc-3: bo\n  w-pc-1: pk\n'
const SCRIPTS = join(REPO, '.claude/skills/annotation-round/scripts')
let backend: Backend | null = null

async function shot(page: Page, name: string, clip: { x: number; y: number; width: number; height: number }) {
  const path = test.info().outputPath(name)
  await page.screenshot({ path, clip })
  if (process.env.SHOTS) { mkdirSync(process.env.SHOTS, { recursive: true }); copyFileSync(path, join(process.env.SHOTS, name)) }
}

test.use({ viewport: { width: 1920, height: 1000 } })

test.beforeAll(async () => {
  backend = await startBackend(undefined, { bo_only: MAPPING })
  const local = (await (await fetch(`${backend.base}/annotations`)).json()).fingerprint.local
  for (const f of readdirSync(GROUPING)) {
    const doc = JSON.parse(readFileSync(join(GROUPING, f), 'utf8'))
    writeFileSync(join(backend.root, 'annotations', f), JSON.stringify({ ...doc, data_fingerprint: local }))
  }
  execFileSync('uv', ['run', 'python', join(SCRIPTS, 'round_step.py'), 'opened', 'W底', '--rounds-dir', join(backend.root, 'rounds')],
               { cwd: REPO, encoding: 'utf8' })
})
test.afterAll(() => stopBackend(backend))

test('名字的浅灰底:页头 next 的 pattern 名、图头股票代码、左栏清单行(含悬停行)、compare 下副图轨标题的特征名', async ({ page }) => {
  test.setTimeout(300_000)
  await routeTo(page, backend!)
  await page.goto('/')
  await expect(page.getByTestId('next-pattern')).toHaveText('W底')
  await openSymbol(page, 'AAPL')
  await page.getByTestId('finder-tab-charts').click()
  await expect(page.getByTestId('charts-row').first()).toBeVisible()
  await page.getByTestId('charts-row').nth(1).hover()
  const header = (await page.getByTestId('top-bar').boundingBox())!
  const chartHead = (await page.getByTestId('chart-header').boundingBox())!
  await shot(page, 'header-and-chart-header.png', { x: 0, y: 0, width: 1920, height: Math.ceil(chartHead.y + chartHead.height + 4) })
  await shot(page, 'left-column-hover-row.png', { x: 0, y: Math.floor(header.y + header.height), width: 420, height: 260 })

  // compare(W底 → bo_only):副图上区用户轨标题里的特征名(画布里画的,用 CHIP_BG)。下区 band 表头里映射上的特征名
  // 这份例子数据在这个图窗里没截到
  await page.getByTestId('top-pattern-button').click()
  await page.locator('[data-testid="top-pattern-option"][data-name="W底"]').click()
  await page.getByTestId('mode-compare').click()
  await expect.poll(() => page.evaluate(() => (window as any).__e2e.view.linkedRun?.symbol ?? null), { timeout: 120_000 }).toBe('AAPL')
  await page.waitForTimeout(1500)
  const sub = (await page.locator('.sub-outer').first().boundingBox())!
  await shot(page, 'compare-user-lanes.png', { x: Math.floor(sub.x), y: Math.floor(sub.y), width: 560, height: Math.ceil(sub.height) })
  await page.screenshot({ path: test.info().outputPath('full-compare.png') })
})
