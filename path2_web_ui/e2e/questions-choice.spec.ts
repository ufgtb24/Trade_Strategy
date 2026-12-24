import { test, expect, type Locator, type Page, type TestInfo } from '@playwright/test'
import { execFileSync } from 'node:child_process'
import { copyFileSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { MACHINE, REPO, routeTo, settled, startBackend, stopBackend, type Backend } from './annotateHelpers'

/**
 * 答题那一块里的选择题(票 06):会话侧命令摆每种来源的选择题 → 页面上推荐的选项排第一、标 rec → 点选项 / drop / later
 * 存下 → 会话侧命令读回(选项键与原文、附话、时刻到秒、机器名)。
 *
 * 临时后端 + 临时标注目录 + 临时轮次目录(e2e/annotationBackend.py:轮次目录是标注目录旁的 rounds/),用现成的 app
 * new_step 加一份手写的 mapping(pattern W底 → new_step),标注用 tests/path2_web/fixtures/annotation_grouping_v1 的例子
 * 批次(有特征 派发,附话里写它就算引用)。题经 .claude/skills/annotation-round/scripts/questions.py 摆进临时轮次目录、
 * 回答经同一个脚本读回(--rounds-dir、--annotation-dir 指临时目录;不碰主目录的轮次目录与真标注)。
 *
 * 覆盖(票 06 的验收):
 * 1. 每种来源各摆一道(rank 依次 1～10;第一道 reading 贴着 CRNC 一天、三个选项、推荐第二个,其余不带图、两个选项、
 *    推荐的轮流是第一个和第二个)→ 页签上数 10、前 5 道摆开、more 展开其余;行上的题型依次是各来源、题号是摆题命令给的,点它只复制、不开题;每道点开:推荐的
 *    选项排第一、标 rec,另有 drop / later,没有 yes / no / other,没点选项存不了(need choice)。
 * 2. 第一道(带图):落到 compare、当前日竖线停在那天;点不是推荐的那个选项、附一句带特征名「派发」的话(字底下画线认出 派发)
 *    → save;截图(答题那一格)。第二道(不带图):图不动、没有落图的毛病,点推荐的选项 → save。第三道 drop 附两行、第二行里标一个新特征(存的时候一起建),
 *    第四道 later → save;页签上数 6;刚答那一行显示选项原文。
 *    存之前点拿来比的那条「AAPL 2024-05-10」:图换成那张,题照开着、附的话还在;点题头、点行头的股票日期都回到第一道的图。
 * 3. 会话侧命令读回四条:choice(选项键、选项原文、附话)、choice、drop(附话)、later;时刻到秒、机器名 e2e。
 * 4. 第五道点一个选项存下,undo 撤回,它又摆回来;读回仍是四条。
 * 5. 答过的题:第五道再答一次,点顶上那一行 → 下面 answered 5 展开、开着这一道,点的选项深底白字;点另一个选项 → 当场存,
 *    深底换到它上面,题照开着;读回仍是一条(编号不变),另带先前答的;undo 退回去。刷新后 answered 收着,展开点第一道:
 *    存着的选项与附的话都在;截图。
 * 6. 正写着一道题、还没存,会话把它换成了新题:切回页面,这道题还开着、写着 replaced_by 哪道,点的、写的都在,新题也在清单里;存得进去,存了它就撤,
 *    会话读回这一条、带着由哪道接替。收起的那道被换掉的当场就没了。截图。
 *
 * 环境变量 PATH2_E2E_SHOTS 给了目录时,截图另复制一份到那里(给人过目、做证据)。
 */

const SYMBOL = 'CRNC'
const DAY = '2025-01-02'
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
const TYPES = ['reading', 'supersession', 'granularity', 'placement', 'cap', 'collision', 'orphan', 'escalation',
               'deferral', 'chat']
const FIRST = { topic: '你 11-17 说的「上方有前高」', text: '{asked} 的前高和 {compare} 那次比，按哪段看？',
                options: ['按阶跃冲高时看：这几天不再买', '按之前的下跌横盘里看：照旧买', '两段都看'], rec: 'b' }
const NOTE = '横盘里那段在派发'

let backend: Backend | null = null
let ids: string[] = []

const view = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.view[key], k)
const rows = (page: Page) => page.getByTestId('question-row')
const card = (page: Page) => page.getByTestId('question-card')
/** 第 i 道题(按摆题时给的先后,rank i + 1)的选项与推荐。 */
const optionsOf = (i: number) => (i === 0 ? FIRST.options : [`${TYPES[i]} 选项甲`, `${TYPES[i]} 选项乙`])
const recOf = (i: number) => (i === 0 ? FIRST.rec : i % 2 ? 'a' : 'b')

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

/** 点开第 n 行(摆着的题里的第 n 道)。 */
async function open(page: Page, n: number) {
  await rows(page).nth(n).locator('.head').click()
  await expect(card(page)).toBeVisible()
}

test.use({ viewport: { width: 2560, height: 1440 }, permissions: ['clipboard-read', 'clipboard-write'] })

test.describe('选择题(new_step + 手写 mapping)', () => {
  test.setTimeout(600_000)
  test.beforeAll(async () => {
    test.setTimeout(300_000)
    backend = await startBackend(undefined, { [APP]: MAPPING })
    await putFixture(backend)
    const placed = (out: string) => /摆好了：(q-\S+)/.exec(out)![1]
    ids = TYPES.map((type, i) => {
      const opts = optionsOf(i).flatMap(o => ['--option', o])
      const chart = i === 0 ? ['--items', `[{chart: ${SYMBOL} ${DAY}}, {chart: AAPL 2024-05-10, role: compare}]`, '--app', '{asked}、{compare} 都买'] : []
      const topic = i === 0 ? FIRST.topic : `关于 ${type} 的那件事`
      const text = i === 0 ? FIRST.text : `${type} 该怎样？`
      return placed(checked('place', PATTERN, '--type', type, '--topic', topic, '--text', text, ...opts,
                        '--recommendation', recOf(i), '--rank', String(i + 1), ...chart))
    })
  })
  test.afterAll(() => stopBackend(backend))

  test('每种来源各一道:推荐在前 → 点选项(带图、不带图)、drop、later → 会话读回;undo', async ({ page }, testInfo) => {
    await routeTo(page, backend!)
    await page.goto('/')
    await page.getByTestId('finder-tab-questions').click()
    await expect(page.getByTestId('questions-count')).toHaveText('10')
    await expect(rows(page)).toHaveCount(5)
    await page.getByTestId('questions-more').click()
    await expect(rows(page)).toHaveCount(10)
    await expect.poll(async () => rows(page).evaluateAll(els => els.map(e => e.getAttribute('data-question'))))
      .toEqual(ids)
    await expect(page.getByTestId('question-type')).toHaveText(TYPES)
    await expect(page.getByTestId('question-id')).toHaveText(ids)
    // 点题号:复制题号、提示条写出来,不打开那道题
    await page.getByTestId('question-id').nth(1).click()
    await expect.poll(() => page.evaluate(() => navigator.clipboard.readText())).toBe(ids[1])
    await expect(page.locator('.toast')).toContainText(`copied  ${ids[1]}`)
    await expect(card(page)).toHaveCount(0)
    await expect(rows(page).nth(0).locator('.head')).toContainText(DAY)
    await expect(rows(page).nth(0).getByTestId('question-head-topic')).toHaveText(FIRST.topic)

    // ── 每道点开:推荐的排第一、标 rec;另有 drop / later,没有 yes / no / other;没点选项存不了 ──
    for (let i = TYPES.length - 1; i >= 0; i--) {
      await open(page, i)
      const opts = optionsOf(i)
      const rec = opts['abc'.indexOf(recOf(i))]
      const want = [`${rec}rec`, ...opts.filter(o => o !== rec)]
      await expect(card(page).locator('[data-testid^="question-option-"]')).toHaveText(want)
      await expect(card(page).getByTestId('question-rec')).toHaveCount(1)
      await expect(card(page).locator('[data-testid^="question-choice-"]')).toHaveText(['drop', 'later'])
      await expect(card(page).getByTestId('question-save')).toBeDisabled()
      await expect(card(page).getByTestId('question-need-choice')).toBeVisible()
      if (i > 0) await rows(page).nth(i).locator('.head').click()          // 收起;第一道留着开
    }

    // ── 第一道(贴着图):落到 compare、当前日竖线停在那天;点不是推荐的 a、附一句带特征名的话 → save ──
    await expect(card(page).getByTestId('question-topic')).toHaveText(FIRST.topic)
    await expect(card(page).getByTestId('question-text')).toHaveText(`${SYMBOL} 的前高和 AAPL 那次比，按哪段看？`)
    await expect.poll(() => view(page, 'mode'), { timeout: 60_000 }).toBe('compare')
    await expect.poll(() => view(page, 'symbol')).toBe(SYMBOL)
    await expect.poll(() => page.evaluate(() => {
      const v = (window as any).__e2e.view
      return v.currentDay === null ? null : v.barDates[v.currentDay]
    }), { timeout: 60_000 }).toBe(DAY)
    await card(page).getByTestId('question-option-a').click()
    await card(page).getByTestId('question-note').fill(NOTE)
    await expect(card(page).getByTestId('question-feature').filter({ hasText: '派发' }).first()).toBeVisible()
    await expect(card(page).getByTestId('question-save')).toBeEnabled()

    // ── 点拿来比的那条的股票日期:换到那张图,题照开着、已填的不变;点题头回到这道题自己的图(不收起),再点行头的股票日期也回 ──
    const at = () => page.evaluate(() => {
      const v = (window as any).__e2e.view
      return [v.mode, v.symbol, v.currentDay === null ? null : v.barDates[v.currentDay]]
    })
    for (const back of [rows(page).nth(0).locator('.head'), rows(page).nth(0).getByTestId('question-chart')]) {
      await card(page).locator('[data-role="compare"]').getByTestId('chart-ref').click()
      await expect.poll(at, { timeout: 60_000 }).toEqual(['compare', 'AAPL', '2024-05-10'])
      await expect(card(page).getByTestId('question-note')).toHaveValue(NOTE)
      await back.click()
      await expect.poll(at, { timeout: 60_000 }).toEqual(['compare', SYMBOL, DAY])
      await expect(card(page).getByTestId('question-note')).toHaveValue(NOTE)
      await expect(card(page).getByTestId('question-save')).toBeEnabled()
    }
    await shot(testInfo, page.getByTestId('finder-page-questions'), 'questions-choice-card.png')
    await card(page).getByTestId('question-save').click()
    await settled(page)
    expect(await page.evaluate(() => (window as any).__e2e.ann().saveError)).toBeNull()
    await expect(page.getByTestId('questions-count')).toHaveText('9')
    await expect(page.getByTestId('question-last')).toContainText(FIRST.options[0])
    await expect(page.getByTestId('question-last-id')).toHaveText(ids[0])

    // ── 第二道(不带图):图不动、没有落图的毛病;点推荐的那个 → save ──
    const where = () => page.evaluate(() => {
      const v = (window as any).__e2e.view
      return [v.mode, v.symbol, v.currentDay === null ? null : v.barDates[v.currentDay]]
    })
    await open(page, 0)
    await expect(card(page).getByTestId('question-land-problem')).toHaveCount(0)
    expect(await where()).toEqual(['compare', SYMBOL, DAY])
    await card(page).getByTestId(`question-option-${recOf(1)}`).click()
    await card(page).getByTestId('question-save').click()
    await settled(page)
    await expect(page.getByTestId('question-last')).toContainText(optionsOf(1)['abc'.indexOf(recOf(1))])
    await expect(page.getByTestId('question-last')).toContainText(TYPES[1])

    // ── 第三道 drop 附一句、第四道 later → save ──
    await open(page, 0)
    await card(page).getByTestId('question-choice-drop').click()
    // 附的话同写反馈的原话框:Shift+Enter 另起一行,选中几个字点 to feature,Enter 存,没有的特征同一批建好
    await card(page).getByTestId('question-note').fill('这件事不用再问')
    await card(page).getByTestId('question-note').press('Shift+Enter')
    const second = card(page).getByTestId('question-note').nth(1)
    await second.fill('高点出货另说')
    await second.evaluate((e: HTMLTextAreaElement) => { e.focus(); e.setSelectionRange(0, 4) })
    await card(page).getByTestId('question-mark').click()
    await expect(card(page).getByTestId('question-atom')).toHaveText('高点出货')
    await shot(testInfo, page.getByTestId('finder-page-questions'), 'questions-note.png')
    await second.press('Enter')
    await settled(page)
    await open(page, 0)
    await card(page).getByTestId('question-choice-later').click()
    await card(page).getByTestId('question-save').click()
    await settled(page)
    await expect(page.getByTestId('questions-count')).toHaveText('6')

    expect(await page.evaluate(() => (window as any).__e2e.ann().state.features.map((f: any) => f.name))).toContain('高点出货')

    // ── 会话侧读回四条:选项键与原文、附话;时刻到秒、机器名 ──
    const back = readBack()
    expect(back.map(x => [x.question.id, x.answer.value, x.answer.option ?? null, x.answer.option_text ?? null,
                          x.answer.note])).toEqual([
      [ids[0], 'choice', 'a', FIRST.options[0], NOTE],
      [ids[1], 'choice', recOf(1), optionsOf(1)['abc'.indexOf(recOf(1))], null],
      [ids[2], 'drop', null, null, '这件事不用再问\n高点出货另说'],
      [ids[3], 'later', null, null, null],
    ])
    for (const x of back) {
      expect(x.answer.at).toMatch(/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$/)
      expect(x.answer.machine).toBe(MACHINE)
      expect(x.answer.kind).toBe('reply')
    }

    // ── 第五道点一个选项存下,undo 撤回:它又摆回来,读回仍是四条 ──
    await open(page, 0)
    await card(page).getByTestId('question-option-a').click()
    await card(page).getByTestId('question-save').click()
    await settled(page)
    await expect(page.getByTestId('questions-count')).toHaveText('5')
    await page.getByTestId('question-undo').click()
    await settled(page)
    await expect(page.getByTestId('questions-count')).toHaveText('6')
    await expect(rows(page).nth(0)).toHaveAttribute('data-question', ids[4])
    expect(readBack().map(x => x.question.id)).toEqual(ids.slice(0, 4))

    // ── 答过的题:点顶上那一行开着看,点另一个选项当场改,undo 退回 ──
    const dark = (l: Locator) => l.evaluate((e) => { const c = getComputedStyle(e); return [c.backgroundColor, c.color] })
    const DARK = ['rgb(51, 51, 51)', 'rgb(255, 255, 255)'], PLAIN = ['rgb(255, 255, 255)', 'rgb(17, 17, 17)']
    const answered = page.getByTestId('answered-row')
    await expect(page.getByTestId('answered-toggle')).toHaveText('▸ answered 4')
    await expect(answered).toHaveCount(0)
    await open(page, 0)
    await card(page).getByTestId('question-option-a').click()
    await card(page).getByTestId('question-save').click()
    await settled(page)
    const record = readBack()[4].answer.record
    await page.getByTestId('question-last').click()
    await expect(page.getByTestId('answered-toggle')).toHaveText('▾ answered 5')
    await expect(answered).toHaveCount(5)
    await expect(answered.nth(0)).toHaveAttribute('data-question', ids[4])
    await expect(answered.nth(0).getByTestId('question-card')).toBeVisible()
    await expect(page.getByTestId('question-last')).toHaveCount(0)
    const [a, b] = ['a', 'b'].map(k => card(page).getByTestId(`question-option-${k}`))
    expect([await dark(a), await dark(b)]).toEqual([DARK, PLAIN])                     // 没选的白底,和灰底的题面分得开
    await b.click()
    await settled(page)
    expect(await page.evaluate(() => (window as any).__e2e.ann().saveError)).toBeNull()
    expect([await dark(b), await dark(a)]).toEqual([DARK, PLAIN])
    await expect(card(page)).toBeVisible()
    const changed = readBack()[4]
    expect([changed.answer.record, changed.answer.option, changed.answer.also, changed.earlier.map((x: any) => x.option)])
      .toEqual([record, 'b', [], ['a']])
    await expect(card(page).getByTestId('question-saved')).toBeVisible()
    await expect(card(page).getByTestId('question-was')).toContainText(optionsOf(4)[0])
    await card(page).getByTestId('question-undo').click()
    await settled(page)
    expect(await dark(a)).toEqual(DARK)
    await expect(card(page).getByTestId('question-was')).toHaveCount(0)
    expect(readBack()[4].answer.option).toBe('a')

    // ── 刷新:答过的题收着;展开,点第一道:存着的选项与附的话都在 ──
    await page.reload()
    await page.getByTestId('finder-tab-questions').click()
    await page.getByTestId('answered-toggle').click()
    const first = page.locator(`[data-testid="answered-row"][data-question="${ids[0]}"]`)
    await expect(first.getByTestId('question-head-answer')).toHaveText(FIRST.options[0])
    await first.locator('.head').click({ position: { x: 300, y: 8 } })
    await expect(card(page).getByTestId('question-note')).toHaveValue(NOTE)
    expect(await dark(card(page).getByTestId('question-option-a'))).toEqual(DARK)
    await shot(testInfo, page.getByTestId('finder-page-questions'), 'questions-answered.png')
  })

  test('正写着的题被换掉:切回页面还开着、写着换成了哪道,字都在;存了才撤,会话读得到', async ({ page }, testInfo) => {
    const put = (topic: string, day: string) => /摆好了：(q-\S+)/.exec(checked('place', PATTERN, '--type', 'escalation', '--topic', topic,
      '--text', '{asked} 差在哪，才不该买？', '--option', '差在跌的时候放量', '--option', '差在别处（写在附话里）', '--recommendation', 'a',
      '--items', `[{chart: ${SYMBOL} ${day}}]`, '--app', '{asked} 还在买', '--rank', '1'))![1]
    const end = (old: string, by: string) => execFileSync('uv', ['run', 'python', join(REPO, '.claude/skills/annotation-round/scripts/question_end.py'),
      'replaced', PATTERN, old, '--by', by, '--rounds-dir', join(backend!.root, 'rounds')], { cwd: REPO, encoding: 'utf8' })
    const topics = ['你标的「才经历大阴线」', '你标的「放量不够」']
    const [writing, shut] = topics.map(t => put(t, DAY))
    const row = (id: string) => page.locator(`[data-testid="question-row"][data-question="${id}"]`)
    await routeTo(page, backend!)
    await page.goto('/')
    await page.getByTestId('finder-tab-questions').click()
    await row(writing).locator('.head').click()
    await card(page).getByTestId('question-option-b').click()
    await card(page).getByTestId('question-note').fill('前两天那根大阴线没有收回来')
    await expect(row(writing).getByTestId('question-ended')).toHaveCount(0)

    const [by, other] = topics.map(t => put(t, DAY))
    end(writing, by)
    end(shut, other)
    await page.evaluate(() => window.dispatchEvent(new Event('focus')))
    await expect(row(by)).toBeVisible()
    await expect(row(shut)).toHaveCount(0)
    await expect(row(writing).getByTestId('question-ended')).toHaveText(`replaced_by ${by}`)
    await expect(card(page).getByTestId('question-note')).toHaveValue('前两天那根大阴线没有收回来')
    await shot(testInfo, page.getByTestId('finder-page-questions'), 'questions-ended.png')
    await card(page).getByTestId('question-save').click()
    await settled(page)
    await expect(row(writing)).toHaveCount(0)
    const got = readBack().filter(x => x.question.id === writing)
    expect(got.map(x => [x.answer.option, x.answer.note, x.ended.by])).toEqual([['b', '前两天那根大阴线没有收回来', by]])
  })
})
