import { test, expect, type Page, type TestInfo } from '@playwright/test'
import { execFileSync } from 'node:child_process'
import { copyFileSync, existsSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { REPO, annState, klineY, openSymbol, routeTo, settled, startBackend, stopBackend, xOf, type Backend } from './annotateHelpers'
import { openDisplay } from './displayPopover'

/**
 * 页头流程导航(components/FlowNav.vue)的跳转与切换,和通知区的 other 一块:
 * 1. questions N:左栏收着时先展开、切到左栏 questions 页、页签亮起,左栏滚到当前 pattern 第一道没答的题(前后各排着
 *    40 道别的 pattern 的题,当前 pattern 的题在折起的部分里:先展开再滚,滚过之后那一行顶在这一页最上面);停在 look
 *    这一步也能点;已在 questions 页、滚开之后再点照样滚回那一行。
 * 2. 作答面板开着时:点 questions N 面板关(同点左栏页签:跳过去是要答题);点 pattern 下拉面板关、切到没有 app 的
 *    pattern 回到 annotate;app 看法下页头同样有 pattern 下拉,切到没有 app 的 pattern 回到 annotate;扫描块页头没有导航。
 * 3. 别的 pattern 有轮在走(旗形 在 answer):通知区出 other 旗形 answer ▾,点它只开下拉、写那句话,不切 pattern;之后
 *    新放的 sample 仍归原来的 pattern(W底)。
 * 4. 流程面板(FlowPanel.vue):作答面板开着时点导航打开、点面板里面,作答面板都不关;Esc 只关流程面板;显示设置、通知区 other 的下拉
 *    开着时打开流程面板会关掉它们(反过来也一样),作答面板始终不关。
 * 5. 流程面板 answer 那行的 questions:同导航上的 questions N 展开左栏、切到 questions 页、滚到第一道没答的题,收起面板;
 *    作答面板开着时点它,作答面板关(去答题)。
 * 6. 流程面板 tool_noted 节:毛病记录里记下、还没处理的一条一行,长的换行、不撑出面板;其中在维修窗口里等他看图、等他定的
 *    换到 tool_needs_you 节、页头跟着写几处(他点过头的仍在 tool_noted);条数多时工具毛病那一块在自己里面滚,面板不出窗口。
 *
 * 临时后端 + 临时标注目录 + 临时轮次目录(e2e/annotationBackend.py:轮次目录是标注目录旁的 rounds/)。标注用
 * tests/path2_web/fixtures/annotation_grouping_v1 的例子批次(pattern W底、旗形),mapping 手写:W底 → bo_only,
 * 旗形 没有 app。题经 e2e/factchecked.py 摆进临时轮次目录(一个进程里连着摆),轮的记号经 scripts/round_step.py 写。
 * 1640×850(用户的窗口大小)。不碰主目录的轮次目录与真标注。
 * 截图挂在测试结果里(flow-nav-*.png、flow-panel-*.png);PATH2_E2E_SHOTS 给了目录时另复制一份。
 */

const GROUPING = join(REPO, 'tests/path2_web/fixtures/annotation_grouping_v1/batches')
const MAPPING = 'pattern: W底\nreference: bo\nfeatures:\n  w-pc-3: bo\n  w-pc-1: pk\n'
const PATTERN_KEY = 'path2_web_ui.annotation.current_pattern.v1'
const SCRIPTS = join(REPO, '.claude/skills/annotation-round/scripts')
const ROUND = '2026-12-14-1'
const SYMBOL = 'AAPL'

let backend: Backend | null = null
const rounds = () => join(backend!.root, 'rounds')

async function putFixture(b: Backend) {
  const local = (await (await fetch(`${b.base}/annotations`)).json()).fingerprint.local
  for (const f of readdirSync(GROUPING)) {
    const doc = JSON.parse(readFileSync(join(GROUPING, f), 'utf8'))
    writeFileSync(join(b.root, 'annotations', f), JSON.stringify({ ...doc, data_fingerprint: local }))
  }
}

/** 给 pattern 摆 n 道选择题(要紧程度 rank;先替核对员写核过的结果再摆,同 e2e/factchecked.py),一个进程里连着摆。 */
function placeQuestions(pattern: string, n: number, rank: number) {
  const code = [
    'import sys',
    'rounds, pattern, n, rank, here = sys.argv[1:]',
    'sys.path.insert(0, here)',
    'import factchecked as F',
    'for i in range(int(n)):',
    "    sys.argv = ['factchecked.py', 'questions.py', 'place', pattern, '--type', 'cap', '--topic', f'{pattern} 第 {i} 题',",
    "                '--text', '算不算？', '--option', '算', '--option', '不算', '--recommendation', 'a', '--rank', rank,",
    "                '--rounds-dir', rounds]",
    '    if F.main() != 0: raise SystemExit(1)',
  ].join('\n')
  execFileSync('uv', ['run', 'python', '-c', code, rounds(), pattern, String(n), String(rank), join(REPO, 'path2_web_ui/e2e')],
               { cwd: REPO, encoding: 'utf8' })
}
function roundStep(...args: string[]): string {
  return execFileSync('uv', ['run', 'python', join(SCRIPTS, 'round_step.py'), ...args], { cwd: REPO, encoding: 'utf8' })
}
/** 旗形 开轮、定格、出题完 → 在 answer(已经在走就不动:同一个文件里的测试共用一个临时后端) */
function startOtherRound() {
  const file = join(rounds(), '旗形', `${ROUND}.json`)
  if (existsSync(file)) return
  roundStep('opened', '旗形', '--rounds-dir', rounds())
  writeFileSync(file, JSON.stringify({ format: 'path2_web.revision_round/2', pattern: '旗形' }))
  roundStep('asked', file)
}

/** 记 n 条毛病(前两条照真记录的长短:他说的、代理找的各一条,其余是他说的长话) */
function recordBugs(n: number) {
  const code = [
    'import json, sys',
    'from pathlib import Path',
    'from path2_web.annotation import tool_bugs as tb',
    'rounds, n = Path(sys.argv[1]), int(sys.argv[2])',
    "said = ['我希望你能主动告诉我该干啥，而不是等我问你才说', '第二条原话中的时间和其行首 step 的时间为啥不一致？']",
    'for i in range(n):',
    "    e = tb.record_said(rounds, rnd='W底/2026-12-14-1', step='第 3 步', quotes=[said[i] if i < 2 else '这一句话很长，' * 20],",
    "                       machine='pc')",
    '    if i == 1:',
    "        f = tb.bug_dir(rounds) / f\"{e['id']}.bug\"",
    "        f.write_text(json.dumps({**json.loads(f.read_text()), 'source': 'spotted', 'cost': '先打字多问一句，才知道不是他写的',",
    "                                 'quotes': [{**e['quotes'][0], 'locations': [{'line': 1}]}]}))",
  ].join('\n')
  execFileSync('uv', ['run', 'python', '-c', code, rounds(), String(n)], { cwd: REPO, encoding: 'utf8' })
}

/** 第 i 条毛病在维修窗口里等他什么(window.py 标的同一格) */
function markWaits(waits: Record<number, 'look' | 'answer' | 'ok'>) {
  const code = [
    'import json, sys',
    'from pathlib import Path',
    'from path2_web.annotation import tool_bugs as tb',
    'rounds = Path(sys.argv[1])',
    "ids = [e['id'] for e in sorted(tb.read(rounds).entries, key=lambda e: e['id'])]",
    'for i, w in json.loads(sys.argv[2]).items():',
    "    tb.put(rounds, [ids[int(i)]], window={'session': 'e2e', 'machine': 'pc', 'at': '2026-12-22T00:00:00.000Z', 'waits': w})",
  ].join('\n')
  execFileSync('uv', ['run', 'python', '-c', code, rounds(), JSON.stringify(waits)], { cwd: REPO, encoding: 'utf8' })
}

/** 截图:testid 给了只截那一块,否则截整页;挂在测试结果里,PATH2_E2E_SHOTS 给了目录时另复制一份。 */
async function shot(page: Page, testInfo: TestInfo, name: string, testid: string | null = null) {
  const path = testInfo.outputPath(name)
  if (testid) await page.getByTestId(testid).screenshot({ path, scale: 'device' })
  else await page.screenshot({ path, scale: 'device' })
  await testInfo.attach(name, { path, contentType: 'image/png' })
  const dir = process.env.PATH2_E2E_SHOTS
  if (dir) { mkdirSync(dir, { recursive: true }); copyFileSync(path, join(dir, name)) }
}

const viewOf = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.view[key], k)
const fbPanel = (page: Page) => page.evaluate(() => !!(window as any).__e2e.fb().panel)
const currentPattern = (page: Page) => page.evaluate(() => (window as any).__e2e.ann().currentPattern)
/** 窗口重新拿到焦点(会话写完一步,他切回浏览器) */
const refocus = (page: Page) => page.evaluate(() => window.dispatchEvent(new Event('focus')))

/** questions 页里第一道 W底 的题离这一页上沿多远(像素),和这一页滚了多少 */
const firstRowOffset = (page: Page) => page.evaluate(() => {
  const pg = document.querySelector('[data-testid="finder-page-questions"]') as HTMLElement
  const row = [...pg.querySelectorAll('[data-testid="question-row"]')]
    .find(r => r.querySelector('[data-testid="question-head-topic"]')?.textContent?.startsWith('W底')) as HTMLElement | undefined
  return row ? { top: row.getBoundingClientRect().top - pg.getBoundingClientRect().top, scroll: pg.scrollTop } : null
})

/** 打开 AAPL、选 pattern(默认 W底)、进 compare,等现算的 app 跑完 */
async function enterCompare(page: Page) {
  await openSymbol(page, SYMBOL)
  await pickPattern(page, 'W底')
  await page.getByTestId('mode-compare').click()
  await expect.poll(() => viewOf(page, 'mode')).toBe('compare')
  await expect.poll(() => page.evaluate(() => (window as any).__e2e.view.linkedRun?.symbol ?? null),
                    { timeout: 60_000 }).toBe(SYMBOL)
}
async function pickPattern(page: Page, name: string) {
  await page.getByTestId('top-pattern-button').click()
  await page.locator(`[data-testid="top-pattern-option"][data-name="${name}"]`).click()
  await expect.poll(() => currentPattern(page)).toBe(name)
}
/** 在图窗最后几根上打开一条新反馈的面板(作答面板) */
async function openPanel(page: Page) {
  const ok = await page.evaluate(() => {
    const e2e = (window as any).__e2e
    const ds: string[] = e2e.chartMain().getOption().xAxis[0].data
    return e2e.fb().open({ symbol: 'AAPL', start: ds[ds.length - 8], end: ds[ds.length - 3], target: 'range' })
  })
  expect(ok).toBe(true)
  await expect(page.getByTestId('feedback-panel')).toBeVisible()
  await page.waitForTimeout(100)            // 「点面板外就关」的监听隔一轮才挂上
}

test.use({ viewport: { width: 1640, height: 850 } })

test.describe('页头流程导航', () => {
  test.setTimeout(300_000)
  test.beforeAll(async () => {
    test.setTimeout(300_000)
    backend = await startBackend(undefined, { bo_only: MAPPING })
    await putFixture(backend)
    placeQuestions('旗形', 40, 1)
    placeQuestions('W底', 2, 2)
    placeQuestions('旗形', 40, 3)
  })
  test.afterAll(() => stopBackend(backend))

  test.beforeEach(async ({ page }) => {
    await routeTo(page, backend!)
    await page.addInitScript(([key, p]) => { localStorage.setItem(key, JSON.stringify(p)) }, [PATTERN_KEY, 'W底'])
  })

  test('questions N:展开左栏、切到 questions 页、页签亮起,滚到当前 pattern 第一道没答的题;look 这一步也能点', async ({ page }, testInfo) => {
    await page.goto('/')
    await expect(page.locator('[data-testid="flow-step"][data-current="true"]')).toHaveAttribute('data-name', 'look')
    await expect(page.getByTestId('next-open')).toHaveText('questions 2')
    await expect(page.getByTestId('finder-tab-rally')).toHaveAttribute('aria-selected', 'true')
    await shot(page, testInfo, 'flow-nav-look.png', 'top-bar')
    await page.keyboard.press('Shift+L')
    await expect(page.getByTestId('left-clip')).toBeHidden()

    await page.getByTestId('next-open').click()
    await expect(page.getByTestId('left-clip')).toBeVisible()
    await expect(page.getByTestId('finder-tab-questions')).toHaveAttribute('aria-selected', 'true')
    await expect(page.getByTestId('finder-tab-questions')).toHaveClass(/\bon\b/)
    await expect(page.getByTestId('finder-page-questions')).toBeVisible()
    // W底 的两道排在 40 道 旗形 之后、本来折着(后面还有 40 道):展开了,第一道顶在这一页最上面
    await expect.poll(async () => (await firstRowOffset(page))?.top ?? null).not.toBeNull()
    const at = (await firstRowOffset(page))!
    expect(at.scroll).toBeGreaterThan(200)
    expect(Math.abs(at.top)).toBeLessThanOrEqual(1)
    await shot(page, testInfo, 'flow-nav-questions-jump.png')

    // 已在 questions 页、滚回顶上之后再点:照样滚回那一行
    await page.getByTestId('finder-page-questions').evaluate(el => { el.scrollTop = 0 })
    await page.getByTestId('next-open').click()
    await expect.poll(async () => Math.abs((await firstRowOffset(page))!.top)).toBeLessThanOrEqual(1)
  })

  test('作答面板开着:点 questions N、点 pattern 下拉面板都关;compare、app 下切到没有 app 的 pattern 回到 annotate;扫描块没有导航', async ({ page }) => {
    await page.goto('/')
    await enterCompare(page)

    await openPanel(page)
    await page.getByTestId('next-open').click()
    await expect.poll(() => fbPanel(page)).toBe(false)
    await expect(page.getByTestId('finder-tab-questions')).toHaveAttribute('aria-selected', 'true')
    expect(await viewOf(page, 'mode')).toBe('compare')

    await openPanel(page)
    await page.getByTestId('top-pattern-button').click()
    await expect.poll(() => fbPanel(page)).toBe(false)
    await page.locator('[data-testid="top-pattern-option"][data-name="旗形"]').click()
    await expect.poll(() => currentPattern(page)).toBe('旗形')
    await expect.poll(() => viewOf(page, 'mode')).toBe('annotate')

    // app 看法下页头同样有 pattern 下拉;切到没有 app 的 pattern 回到 annotate
    await pickPattern(page, 'W底')
    await page.getByTestId('mode-app').click()
    await expect.poll(() => viewOf(page, 'mode')).toBe('app')
    await expect(page.getByTestId('top-pattern-button')).toBeVisible()
    await expect(page.getByTestId('flow-nav')).toBeVisible()
    await pickPattern(page, '旗形')
    await expect.poll(() => viewOf(page, 'mode')).toBe('annotate')

    // 扫描块:页头没有流程导航
    await page.getByTestId('mode-scan').click()
    await expect.poll(() => viewOf(page, 'scanView')).toBe(true)
    await expect(page.getByTestId('flow-nav')).toHaveCount(0)
    await expect(page.getByTestId('top-pattern-button')).toHaveCount(0)
  })

  test('别的 pattern 有轮在走:通知区出 other,点它只开下拉、不切 pattern;之后新放的 sample 仍归原来的 pattern', async ({ page }, testInfo) => {
    await page.goto('/')
    await openSymbol(page, SYMBOL)
    await expect(page.getByTestId('notice-other')).toHaveCount(0)
    // 旗形 开轮、定格、出题完 → 在 answer
    startOtherRound()
    await refocus(page)
    const chip = page.getByTestId('notice-other-chip')
    await expect(chip).toHaveText('other 旗形 answer ▾')
    await expect(chip.locator('.nm-user')).toHaveText('旗形')
    // 导航仍只说 W底:停在 look,round 1
    await expect(page.locator('[data-testid="flow-step"][data-current="true"]')).toHaveAttribute('data-name', 'look')
    await expect(page.getByTestId('flow-round')).toHaveText(/round\s*1/)

    await chip.click()
    await expect(page.getByTestId('notice-other-list')).toBeVisible()
    await expect(page.getByTestId('notice-other-row')).toHaveText(/旗形\s*answer\(you\)/)
    await expect(page.getByTestId('notice-other-say')).toHaveText('switch to it to see the whole of it')
    await shot(page, testInfo, 'flow-nav-other.png')
    expect(await currentPattern(page)).toBe('W底')
    await page.keyboard.press('Escape')
    await expect(page.getByTestId('notice-other-list')).toHaveCount(0)

    // 放一个 sample:仍归 W底
    const before = new Set(((await annState(page)).charts.find((c: any) => c.symbol === SYMBOL)?.samples ?? []).map((s: any) => s.id))
    const n = await page.evaluate(() => (window as any).__e2e.chartMain().getOption().xAxis[0].data.length)
    await page.getByTestId('tool-point').click()
    await page.mouse.click(await xOf(page, n - 20), await klineY(page))
    await expect(page.getByTestId('sample-panel')).toBeVisible()
    await settled(page)
    const added = ((await annState(page)).charts.find((c: any) => c.symbol === SYMBOL)?.samples ?? [])
      .filter((s: any) => !before.has(s.id))
    expect(added.map((s: any) => s.pattern)).toEqual(['W底'])
  })

  test('流程面板:作答面板开着时点导航打开、作答面板不关;Esc 只关流程面板;打开它会关掉显示设置、通知下拉', async ({ page }, testInfo) => {
    startOtherRound()
    await page.goto('/')
    await enterCompare(page)
    await openPanel(page)

    // 点导航上 round 那一格:面板往下展开,作答面板不关;steps 四行、当前一步那行加框,numbers 只有两轮之间那一行
    await page.getByTestId('flow-round').click()
    await expect(page.getByTestId('flow-panel')).toBeVisible()
    expect(await fbPanel(page)).toBe(true)
    await expect(page.getByTestId('flow-panel-step')).toHaveCount(4)
    await expect(page.locator('[data-testid="flow-panel-step"][data-current="true"]')).toHaveAttribute('data-name', 'look')
    await expect(page.getByTestId('flow-numbers-between')).toHaveText('betweenasked2open2')
    await expect(page.getByTestId('flow-numbers-round')).toHaveCount(0)
    await shot(page, testInfo, 'flow-panel-open.png')
    // 点面板里面(numbers 那一行、steps 的一行):面板照开着,作答面板也不关
    await page.getByTestId('flow-numbers-between').click()
    await page.locator('[data-testid="flow-panel-step"][data-name="ask"]').click()
    await expect(page.getByTestId('flow-panel')).toBeVisible()
    expect(await fbPanel(page)).toBe(true)

    // Esc 只关流程面板,作答面板还开着
    await page.keyboard.press('Escape')
    await expect(page.getByTestId('flow-panel')).toHaveCount(0)
    expect(await fbPanel(page)).toBe(true)

    // 显示设置开着时点 ▾:显示设置关上、流程面板打开,一下就切过去
    await openDisplay(page)
    await page.getByTestId('flow-caret').click()
    await expect(page.getByTestId('display-popover')).toHaveCount(0)
    await expect(page.getByTestId('flow-panel')).toBeVisible()
    // 流程面板开着时点通知区 other:面板关上、下拉打开;再点导航的一步:下拉关上、面板打开
    await page.getByTestId('notice-other-chip').click()
    await expect(page.getByTestId('notice-other-list')).toBeVisible()
    await expect(page.getByTestId('flow-panel')).toHaveCount(0)
    await page.locator('[data-testid="flow-step"][data-name="revise"]').click()
    await expect(page.getByTestId('notice-other-list')).toHaveCount(0)
    await expect(page.getByTestId('flow-panel')).toBeVisible()
    expect(await fbPanel(page)).toBe(true)
    // 再点一下导航收起
    await page.getByTestId('flow-caret').click()
    await expect(page.getByTestId('flow-panel')).toHaveCount(0)
    expect(await fbPanel(page)).toBe(true)
  })

  test('流程面板 answer 那行的 questions:和导航上的一样展开左栏、切到 questions 页、滚到第一道没答的题,并收起面板;作答面板开着时关它', async ({ page }) => {
    await page.goto('/')
    await page.keyboard.press('Shift+L')
    await expect(page.getByTestId('left-clip')).toBeHidden()
    await page.getByTestId('flow-caret').click()
    await page.getByTestId('flow-panel-questions').click()
    await expect(page.getByTestId('flow-panel')).toHaveCount(0)
    await expect(page.getByTestId('left-clip')).toBeVisible()
    await expect(page.getByTestId('finder-tab-questions')).toHaveAttribute('aria-selected', 'true')
    await expect.poll(async () => (await firstRowOffset(page))?.top ?? null).not.toBeNull()
    await expect.poll(async () => Math.abs((await firstRowOffset(page))!.top)).toBeLessThanOrEqual(1)

    // 作答面板开着:打开流程面板不关它,点面板里的 questions 关它(去答题,同导航上的 questions N)
    await page.getByTestId('finder-tab-rally').click()
    await enterCompare(page)
    await openPanel(page)
    await page.getByTestId('flow-caret').click()
    await expect(page.getByTestId('flow-panel')).toBeVisible()
    expect(await fbPanel(page)).toBe(true)
    await page.getByTestId('flow-panel-questions').click()
    await expect.poll(() => fbPanel(page)).toBe(false)
    await expect(page.getByTestId('finder-tab-questions')).toHaveAttribute('aria-selected', 'true')
    await expect(page.getByTestId('flow-panel')).toHaveCount(0)
  })

  test('流程面板 tool_noted、tool_needs_you 两节:一条一行、悬停写代价,长的换行;等他的换到 tool_needs_you、页头写几处;条数多时清单自己滚,面板不出窗口', async ({ page }, testInfo) => {
    const rows = page.getByTestId('flow-noted-item')
    const inside = async () => {
      const panel = (await page.getByTestId('flow-pop').boundingBox())!
      const list = (await page.getByTestId('flow-noted-items').boundingBox())!
      expect(list.x + list.width).toBeLessThanOrEqual(panel.x + panel.width)
      expect(panel.y + panel.height).toBeLessThanOrEqual(850)
    }
    recordBugs(3)
    await page.goto('/')
    await page.getByTestId('flow-caret').click()
    await expect(page.getByTestId('flow-noted-head')).toHaveText('tool_noted 3')
    await expect(rows).toHaveCount(3)
    // 他说的排在前面,代理找的在后;长的那条换行
    expect(await rows.evaluateAll(rs => rs.map(r => r.getAttribute('data-source')))).toEqual(['said', 'said', 'spotted'])
    await expect(rows.nth(2).locator('.word')).toHaveAttribute('title', /先打字多问一句，才知道不是他写的$/)
    expect((await rows.nth(1).boundingBox())!.height).toBeGreaterThan((await rows.nth(0).boundingBox())!.height * 1.5)
    await inside()
    await shot(page, testInfo, 'flow-panel-noted.png')
    await expect(page.getByTestId('flow-waiting')).toHaveCount(0)

    markWaits({ 0: 'look', 1: 'answer', 2: 'ok' })
    await refocus(page)
    await expect(page.getByTestId('flow-waiting')).toHaveText('tool_needs_you2')
    await expect(page.getByTestId('flow-noted')).toHaveText('tool_noted1')
    const waiting = page.getByTestId('flow-waiting-item')
    expect((await waiting.evaluateAll(rs => rs.map(r => r.getAttribute('data-waits')))).sort()).toEqual(['answer', 'look'])
    await expect(page.getByTestId('flow-waiting-todo')).toHaveCount(2)
    await expect(rows).toHaveCount(1)
    await shot(page, testInfo, 'flow-panel-waiting.png')

    recordBugs(20)
    await refocus(page)
    await expect(rows).toHaveCount(21)
    await inside()
    expect(await page.getByTestId('flow-tools').evaluate(e => e.scrollHeight > e.clientHeight)).toBe(true)
    await shot(page, testInfo, 'flow-panel-noted-many.png')
  })
})
