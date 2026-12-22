import { test, expect, type Locator, type Page, type TestInfo } from '@playwright/test'
import { execFileSync } from 'node:child_process'
import { copyFileSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { MACHINE, REPO, routeTo, settled, startBackend, stopBackend, type Backend } from './annotateHelpers'

/**
 * 贴在页面上的说明(票 10):会话侧命令写下两条说明 → 答题那一块下面的 remarks 列出它们,贴在题旁的那条带题贴着的图、
 * 贴在反馈旁的那条在侧栏 feedback 页那条反馈下面也贴着 → 点 wrong 存成「不对」,会话侧的撤回清单列出这一处;再点撤回
 * 「不对」,清单里就没了 → 会话照撤回清单写了撤回记录,页面上那条说明不再贴着。
 *
 * 临时后端 + 临时标注目录 + 临时轮次目录(e2e/annotationBackend.py:轮次目录是标注目录旁的 rounds/),用现成的 app
 * new_step 加一份手写的 mapping(pattern W底 → new_step),标注用 tests/path2_web/fixtures/annotation_grouping_v1 的例子
 * 批次,另经接口写一条他的反馈(CRNC 那天)与一道选择题的作答。题经 scripts/questions.py、说明经 scripts/remarks.py
 * 写进临时轮次目录(--rounds-dir、--annotation-dir、--mapping 指临时目录;不碰主目录的轮次目录、真标注与真账本)。
 *
 * 覆盖(票 10 验收第 2 条):
 * 1. 一道贴着 CRNC 那天的选择题,他点了 a;会话写一条「读成 X」(读成的不是选项原文 → 判写)贴在题旁,一条其余说明贴在
 *    那条反馈旁;另摆一道不带图的题、不答,一条其余说明贴在它旁。questions 页:答过的题不再摆,还摆着的那道下面画着贴在它
 *    旁的那条(不带头);remarks 列其余两条,新写的在前;答过的题旁那条带 CRNC、那天、question 与题的 topic、题干、他点的
 *    那个选项、read_as 与 change;点它的头落到 CRNC 的 compare、当前日竖线停在那天;截图(答题那一块)。
 * 2. 侧栏 feedback 页:那条反馈下面贴着那条其余说明;截图(那条反馈连同说明)。
 * 3. 题旁那条点 wrong → 按下;会话侧 revoke-list 列出它(他点的时刻到秒、机器名 e2e、要改回去的几处);题的作答读回仍是
 *    原来点的 a;截图(按下的那条)。再点 wrong 撤回 → 清单里没了。
 * 4. 反馈旁那条在侧栏里点 wrong → 清单列出它 → 会话 revoke --reply 写撤回记录 → 窗口重新拿到焦点后它不再贴着
 *    (remarks 剩一条、侧栏那条反馈下面也没了)。
 *
 * 环境变量 PATH2_E2E_SHOTS 给了目录时,截图另复制一份到那里(给人过目、做证据)。
 */

const SYMBOL = 'CRNC'
const DAY = '2025-01-02'
const PATTERN = 'W底'
const APP = 'new_step'
const ROUND = '2026-12-14-1'
const GROUPING = join(REPO, 'tests/path2_web/fixtures/annotation_grouping_v1/batches')
const SCRIPTS = join(REPO, '.claude/skills/annotation-round/scripts')
const MAPPING = [
  `pattern: ${PATTERN}`,
  'reference: step',
  'features:',
  '  w-pc-3: plateau',
  '',
].join('\n')
const TOPIC = '你 11-17 说的「上方有前高」'
const OPTIONS = ['按阶跃冲高时看：这几天不再买', '按之前的下跌横盘里看：照旧买']
const READ = '前高只看阶跃冲高那几天有没有越过，当天收盘回到前高下面不算被压'
const CHANGE = '别的股票上收盘回到前高下面的那几天也照买'
const TEXT = '你这条反馈说放量不够，图上这几天的量比阶跃前二十天的平均高出一倍'
const OPEN_TEXT = '这一版这里已不买，你这句以后碰到时按哪种'

let backend: Backend | null = null
let qid = ''
let open = ''
let onOpen = ''
let fid = ''
let onQuestion = ''
let onFeedback = ''

const rounds = () => join(backend!.root, 'rounds')
function run(script: string, ...args: string[]): string {
  return execFileSync('uv', ['run', 'python', join(SCRIPTS, script), ...args], { cwd: REPO, encoding: 'utf8' })
}
// 摆题、贴说明要先过事实核对:带 --hold 写稿、替核对员写一份核过的结果、再摆 / 贴(e2e/factchecked.py)
function checked(script: string, ...args: string[]): string {
  return execFileSync('uv', ['run', 'python', join(REPO, 'path2_web_ui/e2e/factchecked.py'), script, ...args],
                      { cwd: REPO, encoding: 'utf8' })
}
const tmpDirs = () => ['--rounds-dir', rounds(), '--annotation-dir', join(backend!.root, 'annotations')]
const remarksCli = (cmd: string, ...args: string[]) =>
  run('remarks.py', cmd, PATTERN, ...args, ...tmpDirs(), '--mapping', join(backend!.root, 'mappings', `${APP}.yaml`))
const remarkChecked = (cmd: string, ...args: string[]) =>
  checked('remarks.py', cmd, PATTERN, ...args, ...tmpDirs(), '--mapping', join(backend!.root, 'mappings', `${APP}.yaml`))
const revokeList = () => JSON.parse(remarksCli('revoke-list', '--json'))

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
const item = (page: Page, id: string) => page.getByTestId('remarks').locator(`[data-testid="remark-item"][data-remark="${id}"]`)

test.use({ viewport: { width: 2560, height: 1440 } })

test.describe('贴在页面上的说明(new_step + 手写 mapping)', () => {
  test.setTimeout(600_000)
  test.beforeAll(async () => {
    test.setTimeout(300_000)
    backend = await startBackend(undefined, { [APP]: MAPPING })
    await putFixture(backend)
    const seq = await nextSeq(backend)
    fid = `f-${MACHINE}-${seq}`
    await postOps(backend, [{ kind: 'feedback', id: fid, base: null, value: {
      id: fid, symbol: SYMBOL, pattern: PATTERN, app_id: APP, app_ver: 'v0', source: 'picked', start: DAY, end: DAY,
      target: 'point', reference: { node: 'step', spans: [[DAY, DAY]] }, note: '放量不够' } }])
    qid = /摆好了：(q-\S+)/.exec(checked('questions.py', 'place', PATTERN, '--type', 'reading', '--topic', TOPIC,
                                       '--text', '{asked} 的前高按哪段看？', '--option', OPTIONS[0], '--option', OPTIONS[1],
                                       '--recommendation', 'a', '--items', `[{chart: ${SYMBOL} ${DAY}}]`, '--app', '在买',
                                       '--rounds-dir', rounds()))![1]
    const rid = `r-${MACHINE}-${await nextSeq(backend)}`
    await postOps(backend, [{ kind: 'reply', id: rid, base: null,
                              value: { id: rid, pattern: PATTERN, question: qid, value: 'choice', option: 'a' } }])
    onQuestion = /写好了：(x-\S+)/.exec(remarkChecked('write', '--round', ROUND, '--question', qid, '--read', READ,
                                                   '--change', CHANGE, '--general'))![1]
    onFeedback = /写好了：(x-\S+)/.exec(remarkChecked('remark', '--round', ROUND, '--feedback', fid, '--text', TEXT))![1]
    open = /摆好了：(q-\S+)/.exec(checked('questions.py', 'place', PATTERN, '--type', 'cap', '--topic', '阶跃之后看多少天',
                                        '--text', '过了 40 天还算不算？', '--option', '算', '--option', '不算',
                                        '--recommendation', 'a', '--rounds-dir', rounds()))![1]
    onOpen = /写好了：(x-\S+)/.exec(remarkChecked('remark', '--round', ROUND, '--question', open, '--text', OPEN_TEXT))![1]
  })
  test.afterAll(() => stopBackend(backend))

  test('remarks 列出说明、贴在题与反馈旁;wrong 进撤回清单、可撤;撤回之后不再贴着', async ({ page }, testInfo) => {
    await routeTo(page, backend!)
    await page.goto('/')
    await page.getByTestId('finder-tab-questions').click()

    // ── 1. 答过的题不再摆;还摆着的那道题下面画着贴在它旁的那条;remarks 列其余两条,新写的在前;答过的题旁那条带图、
    //       题的 topic、题干、他点的选项、read_as 与 change ──
    await expect(page.getByTestId('question-row')).toHaveCount(1)
    const row = page.locator(`[data-testid="question-row"][data-question="${open}"]`)
    await expect(row.getByTestId('remark-item')).toHaveCount(1)
    await expect(row.getByTestId('remark-item')).toHaveAttribute('data-remark', onOpen)
    await expect(row.getByTestId('remark-text')).toHaveText(OPEN_TEXT)
    await expect(row.getByTestId('remark-head')).toHaveCount(0)
    await expect(page.getByTestId('remarks-count')).toHaveText('2')
    await expect(page.getByTestId('remarks').getByTestId('remark-item')).toHaveCount(2)
    expect(await page.getByTestId('remarks').getByTestId('remark-item')
      .evaluateAll(els => els.map(e => e.getAttribute('data-remark')))).toEqual([onFeedback, onQuestion])
    const q = item(page, onQuestion)
    await expect(q.getByTestId('remark-head')).toContainText(SYMBOL)
    await expect(q.getByTestId('remark-head')).toContainText(DAY)
    await expect(q.getByTestId('remark-pin')).toHaveText('question')
    await expect(q.getByTestId('remark-question-id')).toHaveText(qid)
    await expect(q.getByTestId('remark-topic')).toHaveText(TOPIC)
    await expect(q.getByTestId('remark-question-text')).toHaveText(`${SYMBOL} 的前高按哪段看？ ${SYMBOL} ${DAY}`)
    await expect(q.getByTestId('remark-answer')).toHaveText(OPTIONS[0])
    await expect(q.getByTestId('remark-read')).toHaveText(READ)
    await expect(q.getByTestId('remark-change')).toHaveText(CHANGE)
    await expect(item(page, onFeedback).getByTestId('remark-pin')).toHaveText('feedback')
    await expect(item(page, onFeedback).getByTestId('remark-question-id')).toHaveCount(0)
    await expect(item(page, onFeedback).getByTestId('remark-text')).toHaveText(TEXT)
    await shot(testInfo, page.getByTestId('question-list'), 'remarks.png')

    await q.getByTestId('remark-pin').click()          // 点行头(题号以外的地方)
    await expect.poll(() => view(page, 'mode'), { timeout: 60_000 }).toBe('compare')
    await expect.poll(() => view(page, 'symbol')).toBe(SYMBOL)
    await expect.poll(() => page.evaluate(() => {
      const v = (window as any).__e2e.view
      return v.currentDay === null ? null : v.barDates[v.currentDay]
    }), { timeout: 60_000 }).toBe(DAY)

    // ── 2. 侧栏 feedback 页:那条反馈下面贴着那条其余说明 ──
    await page.getByTestId('annotation-tab-feedback').click()
    await expect(page.locator(`[data-testid="feedback-row"][data-id="${fid}"]`)).toBeVisible()
    const beside = page.getByTestId('feedback-page').locator(`[data-testid="remark-item"][data-feedback="${fid}"]`)
    await expect(beside).toHaveCount(1)
    await expect(beside.getByTestId('remark-text')).toHaveText(TEXT)
    await shot(testInfo, page.getByTestId('feedback-group')
      .filter({ has: page.locator(`[data-testid="remark-item"][data-feedback="${fid}"]`) }), 'remark-beside-feedback.png')

    // ── 3. 题旁那条点 wrong:按下、撤回清单列出它;题的作答仍是 a;再点撤回 ──
    await q.getByTestId('remark-wrong').click()
    await settled(page)
    await expect(q.getByTestId('remark-wrong')).toHaveAttribute('data-on', 'true')
    await shot(testInfo, q, 'remark-wrong-on.png')
    let todo = revokeList()
    expect(todo.map((x: any) => x.remark.id)).toEqual([onQuestion])
    expect(todo[0].wrong.machine).toBe(MACHINE)
    expect(todo[0].wrong.at).toMatch(/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$/)
    expect(remarksCli('revoke-list')).toContain('要改回去:这句推出的通用读法')
    const answers = JSON.parse(run('questions.py', 'answers', PATTERN, '--json', ...tmpDirs()))
    expect(answers.map((x: any) => [x.question.id, x.answer.value, x.answer.option])).toEqual([[qid, 'choice', 'a']])
    await q.getByTestId('remark-wrong').click()
    await settled(page)
    await expect(q.getByTestId('remark-wrong')).toHaveAttribute('data-on', 'false')
    expect(revokeList()).toEqual([])

    // ── 4. 反馈旁那条在侧栏里点 wrong → 会话照清单撤回 → 不再贴着 ──
    await beside.getByTestId('remark-wrong').click()
    await settled(page)
    todo = revokeList()
    expect(todo.map((x: any) => x.remark.id)).toEqual([onFeedback])
    expect(remarksCli('revoke', onFeedback, '--reply', todo[0].wrong.record, '--round', '2026-12-15-1'))
      .toContain('撤回记好了')
    await page.evaluate(() => window.dispatchEvent(new Event('focus')))
    await expect(page.getByTestId('feedback-page').locator('[data-testid="remark-item"]')).toHaveCount(0)
    await page.getByTestId('finder-tab-questions').click()
    await expect(page.getByTestId('remarks-count')).toHaveText('1')
    expect(revokeList()).toEqual([])
  })
})
