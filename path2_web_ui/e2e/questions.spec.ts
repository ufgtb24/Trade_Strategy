import { test, expect, type Browser, type Dialog, type Locator, type Page, type TestInfo } from '@playwright/test'
import { execFileSync } from 'node:child_process'
import { copyFileSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { MACHINE, REPO, routeTo, settled, startBackend, stopBackend, type Backend } from './annotateHelpers'

/**
 * 答题那一块(左栏 questions 页):会话侧命令摆题 → 页面按要紧排、点开落到图上标出那一天 → 点答 → 会话侧命令读回。
 *
 * 临时后端 + 临时标注目录 + 临时轮次目录(e2e/annotationBackend.py:轮次目录是标注目录旁的 rounds/),用现成的 app
 * new_step 加一份手写的 mapping(pattern W底 → new_step),标注用 tests/path2_web/fixtures/annotation_grouping_v1 的例子
 * 批次(有特征 派发)。题经 .claude/skills/annotation-round/scripts/questions.py 摆进临时轮次目录、回答经同一个脚本读回
 * (--rounds-dir、--annotation-dir 指临时目录;不碰主目录的轮次目录与真标注)。股票 CRNC,日期不写死:开始前在 compare
 * 里读一遍图上 hits 行的族,挑买点最多的一族 F 的第二个买点日、次多的一族 G 的第一个买点日、F 的第一个买点日。
 *
 * 覆盖(票 05 的验收):
 * 1. 摆三道题(F 那天问「阶跃放量够不够」、推荐 no,rank 1;G 那天是没标过的买点,rank 2;F 第一天 rank 3)→ 页签上数 3、
 *    按 rank 排;点第一道:落到 compare、当前 pattern 换成 W底、当前日竖线停在题问的那天;答法 no 排第一、标 rec,有 other;
 *    点 no 之后不点这一天 / 这一族存不了(save 灰、标 need scope、在附话里按 Enter 也不存);点 family、附一句带特征名
 *    「派发」的话(字底下画线认出 派发)→ save;第二道(没标过的买点)不显示推荐,点 later → save;页签上数 1。截图(答题那一格)。
 * 2. 会话侧命令读回两条:不是 · 这一族 · 附话(带 派发),先放着;时刻到秒、机器名 e2e。
 * 3. 答「不是」的那条在侧栏 feedback 页里是一条反馈(行上标 asked):edit 改附话、保存 → 读回仍是题带出的作答
 *    (source asked、带题号),附话是改过的。
 * 4. 关掉页面再开、轮次目录里多出一个新的 round 文件之后,没答的第三道照旧摆着;undo 撤回刚答的那一道,它又摆回来。
 * 5. 轮次目录里一个写坏的题文件(没标过的买点带了推荐)不当题摆,只在页尾记 unreadable 1。
 * 6. 会话在对话里替他记下一道题的作答(写进 mapping 会话段 answer <题号>):切回页面它就不再摆、页签上不再有数;会话侧读回
 *    带上这一道,标成对话里说的(kind chat)。
 * 7. 答过的题展开能改:「不是」换范围原地改那条反馈、他在侧栏里写的几行留着;改成 yes 要点 save 才存,undo 全回来;对话里
 *    答的显示原话,在页面上改了就是页面上的作答。截图。
 *
 * 环境变量 PATH2_E2E_SHOTS 给了目录时,截图另复制一份到那里(给人过目、做证据)。
 */

const SYMBOL = 'CRNC'
const PATTERN = 'W底'
const APP = 'new_step'
const GROUPING = join(REPO, 'tests/path2_web/fixtures/annotation_grouping_v1/batches')
const SCRIPT = join(REPO, '.claude/skills/annotation-round/scripts/questions.py')
const MAPPING = [
  `pattern: ${PATTERN}`,
  'reference: step',
  'features:',
  '  w-pc-3: plateau',
  '',
].join('\n')
const NOTE = '这一族都在派发'

let backend: Backend | null = null
let plan: { a: string; b: string; c: string }
let ids: string[] = []

const view = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.view[key], k)
const annOf = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.ann()[key], k)
const rows = (page: Page) => page.getByTestId('question-row')
const card = (page: Page) => page.getByTestId('question-card')

function cli(...args: string[]): string {
  return execFileSync('uv', ['run', 'python', SCRIPT, ...args, '--rounds-dir', join(backend!.root, 'rounds')],
                      { cwd: REPO, encoding: 'utf8' })
}
// 摆要过事实核对的题:带 --hold 写稿、替核对员写一份核过的结果、再 --from 摆(e2e/factchecked.py)
function checked(...args: string[]): string {
  return execFileSync('uv', ['run', 'python', join(REPO, 'path2_web_ui/e2e/factchecked.py'), 'questions.py', ...args,
                             '--rounds-dir', join(backend!.root, 'rounds')], { cwd: REPO, encoding: 'utf8' })
}
function readBack(): any[] {
  return JSON.parse(cli('answers', PATTERN, '--json', '--annotation-dir', join(backend!.root, 'annotations')))
}
async function onServer(id: string): Promise<any> {
  const st = (await (await fetch(`${backend!.base}/annotations`)).json()).state
  return st.charts.flatMap((c: any) => c.feedback ?? []).find((f: any) => f.id === id) ?? null
}
/** 后端标注里题带出的作答(反馈这种记录、source 为 asked)的编号。 */
async function askedOnServer(): Promise<string[]> {
  const st = (await (await fetch(`${backend!.base}/annotations`)).json()).state
  return st.charts.flatMap((c: any) => c.feedback ?? []).filter((f: any) => f.source === 'asked').map((f: any) => f.id)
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

async function putFixture(b: Backend) {
  const local = (await (await fetch(`${b.base}/annotations`)).json()).fingerprint.local
  for (const f of readdirSync(GROUPING)) {
    const doc = JSON.parse(readFileSync(join(GROUPING, f), 'utf8'))
    writeFileSync(join(b.root, 'annotations', f), JSON.stringify({ ...doc, data_fingerprint: local }))
  }
}

async function waitChart(page: Page, symbol: string) {
  await expect(page.locator(`.symbol-title-bar [data-symbol="${symbol}"]`)).toBeVisible()
  await expect.poll(() => page.evaluate(() =>
    ((window as any).__e2e?.chartMain()?.getOption()?.xAxis?.[0]?.data ?? []).length)).toBeGreaterThan(100)
  await expect.poll(() => annOf(page, 'status')).toBe('ready')
}

/** 在 compare 里读一遍 CRNC 上 new_step 的族,挑题问的日子(见文件头)。 */
async function makePlan(browser: Browser) {
  const page = await browser.newPage({ viewport: { width: 2560, height: 1440 } })
  await routeTo(page, backend!)
  await page.goto(`/#symbol=${SYMBOL}&date=2025-01-02&pattern=${encodeURIComponent(PATTERN)}&mode=compare`)
  await waitChart(page, SYMBOL)
  await expect.poll(() => view(page, 'mode')).toBe('compare')
  await expect.poll(() => page.evaluate(() => (window as any).__e2e.view.linkedRun?.symbol ?? null), { timeout: 60_000 })
    .toBe(SYMBOL)
  await expect.poll(() => page.evaluate(() =>
    ((window as any).__e2e.chartSub().getOption()?.series ?? []).some((s: any) => s.name === 'bracket-lines'))).toBe(true)
  const got = await page.evaluate(() => {
    const e2e = (window as any).__e2e
    const fams = (e2e.chartSub().getOption().series.find((s: any) => s.name === 'bracket-lines')?.data ?? [])
      .map((d: any) => [...(d.buy_days ?? [])].sort((a: number, b: number) => a - b))
    return { fams, dates: e2e.chartMain().getOption().xAxis[0].data as string[] }
  })
  await page.close()
  const fams = (got.fams as number[][]).filter(f => f.length).sort((x, y) => y.length - x.length)
  expect(fams.length, `${SYMBOL} 上 ${APP} 至少要有两族买点`).toBeGreaterThanOrEqual(2)
  expect(fams[0].length, '买点最多的一族至少 2 天').toBeGreaterThanOrEqual(2)
  return { a: got.dates[fams[0][1]], b: got.dates[fams[1][0]], c: got.dates[fams[0][0]] }
}

test.use({ viewport: { width: 2560, height: 1440 } })

test.describe('答题那一块(new_step + 手写 mapping,CRNC)', () => {
  test.setTimeout(600_000)
  test.beforeAll(async ({ browser }) => {
    test.setTimeout(300_000)
    backend = await startBackend(undefined, { [APP]: MAPPING })
    await putFixture(backend)
    plan = await makePlan(browser)
    const placed = (out: string) => /摆好了：(q-\S+)/.exec(out)![1]
    ids = [
      placed(checked('place', PATTERN, '--symbol', SYMBOL, '--date', plan.a, '--about', '阶跃放量够不够', '--recommendation', 'no',
                 '--text', '新一版在这天新买了')),
      placed(checked('place', PATTERN, '--symbol', SYMBOL, '--date', plan.b, '--unannotated', '--rank', '2')),
      placed(checked('place', PATTERN, '--symbol', SYMBOL, '--date', plan.c, '--rank', '3')),
    ]
  })
  test.afterAll(() => stopBackend(backend))

  test('摆题 → 按要紧排、落到图上 → 不是 · 这一族 · 附话,先放着 → 会话读回;侧栏能改;刷新、换一轮仍在;undo', async ({ page }, testInfo) => {
    const [q1, q2, q3] = ids
    await routeTo(page, backend!)
    await page.goto('/')
    await page.getByTestId('finder-tab-questions').click()
    await expect(page.getByTestId('questions-count')).toHaveText('3')
    await expect(rows(page)).toHaveCount(3)
    await expect.poll(async () => rows(page).evaluateAll(els => els.map(e => e.getAttribute('data-question'))))
      .toEqual([q1, q2, q3])

    // ── 第一道:落到 compare、W底、当前日竖线停在题问的那天;推荐的 no 排第一、标 rec,另有 other ──
    await rows(page).nth(0).locator('.head').click()
    await waitChart(page, SYMBOL)
    await expect.poll(() => view(page, 'mode')).toBe('compare')
    await expect.poll(() => annOf(page, 'currentPattern')).toBe(PATTERN)
    await expect.poll(() => page.evaluate(() => {
      const v = (window as any).__e2e.view
      return v.currentDay === null ? null : v.barDates[v.currentDay]
    }), { timeout: 60_000 }).toBe(plan.a)
    await expect(card(page)).toBeVisible()
    await expect(card(page).getByTestId('question-text')).toHaveText('新一版在这天新买了')
    await expect(card(page).getByTestId('question-about')).toHaveText('阶跃放量够不够')
    const choices = card(page).locator('[data-testid^="question-choice-"]')
    await expect(choices).toHaveText(['norec', 'yes', 'other', 'drop', 'later'])
    await expect(card(page).getByTestId('question-rec')).toHaveCount(1)
    await expect(card(page).getByTestId('question-choice-no')).toBeEnabled({ timeout: 60_000 })

    // ── 点 no:不点这一天 / 这一族存不了(save 灰、标 need scope、Enter 不存)──
    await card(page).getByTestId('question-choice-no').click()
    await expect(card(page).getByTestId('question-scope')).toBeVisible()
    await expect(card(page).getByTestId('question-save')).toBeDisabled()
    await expect(card(page).getByTestId('question-need-scope')).toBeVisible()
    await card(page).getByTestId('question-note').fill(NOTE)
    await card(page).getByTestId('question-note').press('Enter')
    await settled(page)
    expect(await askedOnServer()).toEqual([])
    await expect(card(page)).toBeVisible()
    await expect(card(page).getByTestId('question-feature')).toHaveText('派发')

    // ── 写了没存,点另一道、收起这一道:先问一声,不要就还开着、字还在 ──
    const asked: string[] = []
    const refuse = (d: Dialog) => { asked.push(d.message()); void d.dismiss() }
    page.on('dialog', refuse)
    for (const k of [1, 0]) {
      await rows(page).nth(k).locator('.head').click({ position: { x: 2, y: 2 } })       // 边上:中间是题号、回图的按钮
      await page.waitForTimeout(200)
      await expect(card(page).getByTestId('question-note')).toHaveValue(NOTE)
      await expect(card(page).getByTestId('question-about')).toHaveText('阶跃放量够不够')
    }
    expect(asked).toEqual(Array(2).fill('the open question: something is not saved, going on drops it. Go on?'))
    page.off('dialog', refuse)
    if (process.env.PATH2_E2E_SHOTS) {
      mkdirSync(process.env.PATH2_E2E_SHOTS, { recursive: true })
      await page.screenshot({ path: join(process.env.PATH2_E2E_SHOTS, 'questions-unsaved.png'), scale: 'device' })
    }

    // ── 点这一族 → save:题不再摆,页签上数 2 ──
    await card(page).getByTestId('question-scope-family').click()
    await expect(card(page).getByTestId('question-save')).toBeEnabled()
    await shot(testInfo, page.getByTestId('finder-page-questions'), 'questions-card.png')
    await card(page).getByTestId('question-save').click()
    await settled(page)
    expect(await annOf(page, 'saveError')).toBeNull()
    await expect(page.getByTestId('questions-count')).toHaveText('2')
    await expect(page.getByTestId('question-last')).toContainText(plan.a)

    // ── 第二道(没标过的买点):不显示推荐;点 later → save ──
    await rows(page).nth(0).locator('.head').click()
    await expect.poll(() => page.evaluate(() => {
      const v = (window as any).__e2e.view
      return v.currentDay === null ? null : v.barDates[v.currentDay]
    }), { timeout: 60_000 }).toBe(plan.b)
    await expect(card(page).locator('[data-testid^="question-choice-"]')).toHaveText(['yes', 'no', 'drop', 'later'])
    await expect(card(page).getByTestId('question-rec')).toHaveCount(0)
    await card(page).getByTestId('question-choice-later').click()
    await card(page).getByTestId('question-save').click()
    await settled(page)
    await expect(page.getByTestId('questions-count')).toHaveText('1')

    // ── 会话侧读回两条:时刻到秒、机器名 ──
    const back = readBack()
    expect(back.map(x => [x.question.id, x.answer.value, x.answer.scope, x.answer.note])).toEqual([
      [q1, 'no', 'family', NOTE], [q2, 'later', null, null]])
    for (const x of back) {
      expect(x.answer.at).toMatch(/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$/)
      expect(x.answer.machine).toBe(MACHINE)
    }
    const fid = back[0].answer.record

    // ── 答「不是」的那条在侧栏 feedback 页里是一条反馈,能改;改完仍是题带出的作答 ──
    await page.getByTestId('annotation-tab-feedback').click()
    const row = page.locator(`[data-testid="feedback-row"][data-id="${fid}"]`)
    await expect(row).toBeVisible()
    await expect(row.getByTestId('feedback-row-asked')).toHaveText('asked')
    await row.getByTestId('feedback-row-edit').click()
    await expect(page.getByTestId('feedback-panel')).toHaveAttribute('data-editing', fid)
    await page.getByTestId('feedback-note').fill(`${NOTE}，量也不够`)
    await page.keyboard.press('Enter')
    await expect(page.getByTestId('feedback-panel')).toHaveCount(0)
    await settled(page)
    expect(await annOf(page, 'saveError')).toBeNull()
    const edited = await onServer(fid)
    expect([edited.source, edited.question, edited.answer, edited.note, edited.target])
      .toEqual(['asked', q1, 'neg', `${NOTE}，量也不够`, 'family'])
    expect(readBack()[0].answer.note).toBe(`${NOTE}，量也不够`)

    // ── 写坏的题文件(没标过的买点带推荐)不当题摆;轮次目录多一个新 round 文件;关掉页面再开:没答的第三道照旧在 ──
    const qdir = join(backend!.root, 'rounds', PATTERN, 'questions')
    const good = JSON.parse(readFileSync(join(qdir, readdirSync(qdir).find(f => f.endsWith(`${q3}.json`))!), 'utf8'))
    writeFileSync(join(qdir, `2026-12-14-q-zz-1.json`),
                  JSON.stringify({ ...good, id: 'q-zz-1', machine: 'zz', unannotated: true, recommendation: 'yes' }))
    writeFileSync(join(backend!.root, 'rounds', PATTERN, '2026-12-14-1.json'), '{}')
    await page.close()
    const again = await page.context().newPage()
    await routeTo(again, backend!)
    await again.goto('/')
    await again.getByTestId('finder-tab-questions').click()
    await expect(again.getByTestId('questions-count')).toHaveText('1')
    await expect.poll(async () => rows(again).evaluateAll(els => els.map(e => e.getAttribute('data-question'))))
      .toEqual([q3])
    await expect(again.getByTestId('questions-unreadable')).toHaveText('unreadable 1')

    // ── undo 撤回刚答的那一道:第三道 drop 掉,undo 后又摆回来 ──
    await rows(again).nth(0).locator('.head').click()
    await expect(card(again)).toBeVisible()
    await card(again).getByTestId('question-choice-drop').click()
    await card(again).getByTestId('question-save').click()
    await settled(again)
    await expect(again.getByTestId('questions-status')).toHaveText('empty')
    await again.getByTestId('question-undo').click()
    await settled(again)
    await expect(rows(again)).toHaveCount(1)
    expect(readBack().map(x => x.question.id)).toEqual([q1, q2])

    // ── 会话在对话里替他记下第三道的作答(账本 answer <题号>):切回页面(focus 重取)它不再摆;会话读回标对话里说的 ──
    const mfile = join(backend!.root, 'mappings', `${APP}.yaml`)
    writeFileSync(mfile, MAPPING + ['session:', '  format: 2', '  user:', '    places:',
      `      answer ${q3}: {value: drop, quote: 这道不问了, at: '2026-12-14T10:00:00Z'}`, ''].join('\n'))
    await again.evaluate(() => window.dispatchEvent(new Event('focus')))
    await expect(again.getByTestId('questions-status')).toHaveText('empty')
    await expect(again.getByTestId('questions-count')).toHaveCount(0)
    const withChat = JSON.parse(cli('answers', PATTERN, '--json', '--annotation-dir', join(backend!.root, 'annotations'),
                                    '--mapping', `${PATTERN}=${mfile}`))
    expect(withChat.map((x: any) => [x.question.id, x.answer.value, x.answer.kind, x.answer.note]))
      .toEqual([[q1, 'no', 'feedback', `${NOTE}，量也不够`], [q2, 'later', 'reply', null], [q3, 'drop', 'chat', '这道不问了']])

    // ── 改答过的题:第一道的「不是」从这一族改成这一天(同一条反馈,侧栏里写的几行留着)→ 改成 yes 要点 save
    //    (那几行就没了)→ undo 退回「不是 · 这一天」连同那几行;对话里答的第三道显示原话,改成 yes 就写成页面上的作答 ──
    const openDone = async (id: string) => {
      await again.locator(`[data-testid="answered-row"][data-question="${id}"] .head`).click({ position: { x: 300, y: 8 } })
      await expect(card(again)).toBeVisible()
      await expect(card(again).getByTestId('question-choice-yes')).toBeEnabled({ timeout: 60_000 })
    }
    const saved = async () => {
      await settled(again)
      expect(await annOf(again, 'saveError')).toBeNull()
    }
    // 先替他在那条反馈里分成两行写(侧栏里写过的样子):改范围时这几行要留着,改成 yes 要先点 save
    const lines = [{ body: ['这一族都在派发'] }, { body: ['量也不够'] }]
    const now = await (await fetch(`${backend!.base}/annotations`)).json()
    const { note: _note, ...bare } = await onServer(fid)
    const put = await fetch(`${backend!.base}/annotations/batch`, {
      method: 'POST', headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ ops: [{ kind: 'feedback', id: fid, base: now.revs.feedback[fid],
                                     value: { ...bare, symbol: SYMBOL, lines, note: '这一族都在派发\n量也不够' } }] }) })
    expect(put.status, await put.text()).toBe(200)
    await again.reload()
    await again.getByTestId('finder-tab-questions').click()
    await again.getByTestId('answered-toggle').click()
    await openDone(q1)
    await expect(card(again).getByTestId('question-choice-no')).toHaveClass(/\bon\b/)
    await expect(card(again).getByTestId('question-scope-family')).toHaveClass(/\bon\b/)
    await expect(card(again).getByTestId('question-note-locked')).toContainText('这一族都在派发')
    await expect(card(again).getByTestId('question-note')).toHaveCount(0)
    await card(again).getByTestId('question-scope-point').click()
    await saved()
    const day = await onServer(fid)
    expect([day.target, day.start, day.end, day.answer, day.lines]).toEqual(['point', plan.a, plan.a, 'neg', lines])
    await expect(card(again).getByTestId('question-was')).toContainText('no family')
    await card(again).getByTestId('question-choice-yes').click()
    await saved()
    expect(await onServer(fid)).toEqual(day)
    await expect(card(again).getByTestId('question-need-save')).toBeVisible()
    await card(again).getByTestId('question-save').click()
    await saved()
    const yes = await onServer(fid)
    expect([yes.answer, yes.target, yes.reference, yes.lines]).toEqual(['pos', 'point', day.reference, undefined])
    await card(again).getByTestId('question-undo').click()
    await saved()
    expect(await onServer(fid)).toEqual(day)
    await openDone(q3)
    await expect(card(again).getByTestId('question-said')).toHaveText('这道不问了')
    await expect(card(again).getByTestId('question-choice-drop')).toHaveClass(/\bon\b/)
    await shot(testInfo, again.getByTestId('finder-page-questions'), 'questions-answered-buy.png')
    await card(again).getByTestId('question-choice-yes').click()
    await saved()
    expect(readBack().map(x => [x.question.id, x.answer.value, x.answer.scope])).toEqual(
      [[q1, 'no', 'point'], [q2, 'later', null], [q3, 'yes', null]])
  })
})
