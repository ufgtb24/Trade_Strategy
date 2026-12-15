import { test, expect, type Locator, type Page, type TestInfo } from '@playwright/test'
import { execFileSync } from 'node:child_process'
import { copyFileSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { MACHINE, REPO, routeTo, startBackend, stopBackend, type Backend } from './annotateHelpers'

/**
 * 挪出去的旁注(票 16):会话用挪出去的命令把一条反馈、一道还摆着的题、一张图挪出这一轮 → 页面上那一处旁边贴着
 * 一格 deferred / next_round(工具在这一处出了毛病,这一轮先不做、下一轮补),没有 wrong 可点;下一轮定格之后不再贴着。
 *
 * 临时后端 + 临时标注目录 + 临时轮次目录(e2e/annotationBackend.py:轮次目录是标注目录旁的 rounds/),现成的 app
 * new_step 加一份手写的 mapping(pattern W底 → new_step),标注用 tests/path2_web/fixtures/annotation_grouping_v1 的例子
 * 批次,另经接口写一条他的反馈(CRNC 那天)。round 文件手写一份最小的(挪出去只认它在、是定格写的格式、还没交还);
 * 题经 scripts/questions.py、挪出去经 scripts/move_out.py 写进临时轮次目录(round 文件在临时轮次目录里,毛病记录与旁注
 * 都写在它旁边;--annotation-dir 指临时标注目录;不碰主目录的轮次目录、毛病记录与真标注)。
 *
 * 覆盖(票 16 验收第 2 条):
 * 1. questions 页:还摆着的那道题下面贴着 deferred 那一格(不带头、没有 wrong);remarks 一览里挪出去的那张图带 CRNC、
 *    那天与 chart,同样一格 deferred、没有 wrong;截图(答题那一块);点它的头落到 CRNC 的 compare。
 * 2. 侧栏 feedback 页:那条反馈下面贴着 deferred 那一格;截图(那条反馈连同旁注)。
 * 3. 下一轮定格(手写下一轮的 round 文件)→ 窗口重新拿到焦点后三格都不再贴着。
 *
 * 环境变量 PATH2_E2E_SHOTS 给了目录时,截图另复制一份到那里(给人过目、做证据)。
 */

const SYMBOL = 'CRNC'
const DAY = '2025-01-02'
const CHART_DAY = '2025-01-03'
const PATTERN = 'W底'
const APP = 'new_step'
const ROUND = '2026-12-14-1'
const NEXT = '2026-12-15-1'
const GROUPING = join(REPO, 'tests/path2_web/fixtures/annotation_grouping_v1/batches')
const SCRIPTS = join(REPO, '.claude/skills/annotation-round/scripts')
const MAPPING = [`pattern: ${PATTERN}`, 'reference: step', 'features:', '  w-pc-3: plateau', ''].join('\n')
const ROUND_DOC = (name: string) => JSON.stringify({ format: 'path2_web.revision_round/2', pattern: PATTERN, name })

let backend: Backend | null = null
let fid = ''
let open = ''
const notes: Record<string, string> = {}

const rounds = () => join(backend!.root, 'rounds')
const roundFile = (name: string) => join(rounds(), PATTERN, `${name}.json`)
function run(script: string, ...args: string[]): string {
  return execFileSync('uv', ['run', 'python', join(SCRIPTS, script), ...args], { cwd: REPO, encoding: 'utf8' })
}
// 摆题、贴说明要先过事实核对:带 --hold 写稿、替核对员写一份核过的结果、再摆 / 贴(e2e/factchecked.py)
function checked(script: string, ...args: string[]): string {
  return execFileSync('uv', ['run', 'python', join(REPO, 'path2_web_ui/e2e/factchecked.py'), script, ...args],
                      { cwd: REPO, encoding: 'utf8' })
}
function moveOut(...where: string[]): string {
  const out = run('move_out.py', roundFile(ROUND), '--step', '第 4 步', ...where, '--reason', '检查把这一处判错了',
                  '--error', '判成 still_buying', '--annotation-dir', join(backend!.root, 'annotations'))
  expect(out).toContain('挪出去：')
  return /旁注 (x-[A-Za-z0-9]+-\d+)/.exec(out)![1]
}

async function postOps(b: Backend, ops: any[]) {
  const r = await fetch(`${b.base}/annotations/batch`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ ops }),
  })
  expect(r.status, await r.clone().text()).toBe(200)
}
const nextSeq = async (b: Backend) => (await (await fetch(`${b.base}/annotations`)).json()).next_seq as number

async function putFixture(b: Backend) {
  const local = (await (await fetch(`${b.base}/annotations`)).json()).fingerprint.local
  for (const f of readdirSync(GROUPING)) {
    const doc = JSON.parse(readFileSync(join(GROUPING, f), 'utf8'))
    writeFileSync(join(b.root, 'annotations', f), JSON.stringify({ ...doc, data_fingerprint: local }))
  }
}

async function shot(testInfo: TestInfo, target: Locator, name: string) {
  const path = testInfo.outputPath(name)
  await target.screenshot({ path, scale: 'device' })
  const dir = process.env.PATH2_E2E_SHOTS
  if (dir) {
    mkdirSync(dir, { recursive: true })
    copyFileSync(path, join(dir, name))
  }
}

const view = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.view[key], k)

test.use({ viewport: { width: 2560, height: 1440 } })

test.describe('挪出去的旁注(new_step + 手写 mapping)', () => {
  test.setTimeout(600_000)
  test.beforeAll(async () => {
    test.setTimeout(300_000)
    backend = await startBackend(undefined, { [APP]: MAPPING })
    await putFixture(backend)
    fid = `f-${MACHINE}-${await nextSeq(backend)}`
    await postOps(backend, [{ kind: 'feedback', id: fid, base: null, value: {
      id: fid, symbol: SYMBOL, pattern: PATTERN, app_id: APP, app_ver: 'v0', source: 'picked', start: DAY, end: DAY,
      target: 'point', reference: { node: 'step', spans: [[DAY, DAY]] }, note: '放量不够' } }])
    open = /摆好了：(q-\S+)/.exec(checked('questions.py', 'place', PATTERN, '--type', 'cap', '--topic', '阶跃之后看多少天',
                                        '--text', '过了 40 天还算不算？', '--option', '算', '--option', '不算',
                                        '--recommendation', 'a', '--rounds-dir', rounds()))![1]
    mkdirSync(join(rounds(), PATTERN), { recursive: true })
    writeFileSync(roundFile(ROUND), ROUND_DOC(ROUND))
    notes.feedback = moveOut('--feedback', fid)
    notes.question = moveOut('--question', open)
    notes.chart = moveOut('--chart', SYMBOL, CHART_DAY)
  })
  test.afterAll(() => stopBackend(backend))

  test('旁注贴在那一处旁、没有 wrong;下一轮定格后不再贴着', async ({ page }, testInfo) => {
    await routeTo(page, backend!)
    await page.goto('/')
    await page.getByTestId('finder-tab-questions').click()

    // ── 1. 还摆着的那道题下面:deferred 一格、不带头、没有 wrong;remarks 一览:那张图带股票、日子与 chart ──
    const row = page.locator(`[data-testid="question-row"][data-question="${open}"]`)
    const onRow = row.getByTestId('remark-item')
    await expect(onRow).toHaveCount(1)
    await expect(onRow).toHaveAttribute('data-remark', notes.question)
    await expect(onRow).toHaveAttribute('data-kind', 'deferred')
    await expect(onRow.getByTestId('remark-deferred')).toHaveText(/deferred\s*next_round/)
    await expect(onRow.getByTestId('remark-head')).toHaveCount(0)
    await expect(onRow.getByTestId('remark-wrong')).toHaveCount(0)
    const listed = page.getByTestId('remarks').locator(`[data-testid="remark-item"][data-remark="${notes.chart}"]`)
    await expect(listed.getByTestId('remark-head')).toContainText(SYMBOL)
    await expect(listed.getByTestId('remark-head')).toContainText(CHART_DAY)
    await expect(listed.getByTestId('remark-pin')).toHaveText('chart')
    await expect(listed.getByTestId('remark-deferred')).toBeVisible()
    await expect(listed.getByTestId('remark-wrong')).toHaveCount(0)
    await shot(testInfo, page.getByTestId('question-list'), 'moved-out-questions.png')
    await listed.getByTestId('remark-head').click()
    await expect.poll(() => view(page, 'mode'), { timeout: 60_000 }).toBe('compare')
    await expect.poll(() => view(page, 'symbol')).toBe(SYMBOL)

    // ── 2. 侧栏 feedback 页:那条反馈下面贴着 deferred 一格 ──
    await page.getByTestId('annotation-tab-feedback').click()
    await expect(page.locator(`[data-testid="feedback-row"][data-id="${fid}"]`)).toBeVisible()
    const beside = page.getByTestId('feedback-page').locator(`[data-testid="remark-item"][data-feedback="${fid}"]`)
    await expect(beside).toHaveCount(1)
    await expect(beside).toHaveAttribute('data-kind', 'deferred')
    await expect(beside.getByTestId('remark-deferred')).toBeVisible()
    await expect(beside.getByTestId('remark-wrong')).toHaveCount(0)
    await shot(testInfo, page.getByTestId('feedback-group')
      .filter({ has: page.locator(`[data-testid="remark-item"][data-feedback="${fid}"]`) }), 'moved-out-beside-feedback.png')

    // ── 3. 下一轮定格:三格都不再贴着 ──
    writeFileSync(roundFile(NEXT), ROUND_DOC(NEXT))
    await page.evaluate(() => window.dispatchEvent(new Event('focus')))
    await expect(page.getByTestId('feedback-page').locator('[data-testid="remark-item"]')).toHaveCount(0)
    await page.getByTestId('finder-tab-questions').click()
    await expect(row.getByTestId('remark-item')).toHaveCount(0)
    await expect(page.getByTestId('remarks')).toHaveCount(0)
  })
})
