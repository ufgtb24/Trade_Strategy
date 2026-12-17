import { test, expect, type Page } from '@playwright/test'
import { execFileSync } from 'node:child_process'
import { readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { REPO, routeTo, startBackend, stopBackend, type Backend } from './annotateHelpers'

/**
 * 页头流程导航(FlowNav.vue):会话记一步,页头跟着变——第几轮、当前一步(加框的那一步)、该谁、这个 pattern 还有几道
 * 题没答;悬停中英两版齐。
 *
 * 临时后端 + 临时标注目录 + 临时轮次目录(e2e/annotationBackend.py:轮次目录是标注目录旁的 rounds/)。标注用
 * tests/path2_web/fixtures/annotation_grouping_v1 的例子批次(里面有 pattern W底),页面打开前把当前 pattern 记成 W底。
 * round 文件手写一份最小的(步只认它在、是定格写的格式);题经 scripts/questions.py、开轮与一轮的记号经
 * scripts/round_step.py 写进临时轮次目录,交还手写一份交还记录(.handback.md)。每写一次,窗口重新拿到焦点后页头重取。
 * 不碰主目录的轮次目录与真标注。
 *
 * 覆盖:没开轮 → round 1、look you;记开轮 → round 1、ask skill;定格、摆一道题 → 仍 ask、questions 1;记 asked →
 * answer you;记 answered → revise skill;交还 → round 2、回到 look;每步的悬停(只一句)en / zh 两版;流程面板的
 * numbers 节在答题时说开着的这一轮(changed 为 null,悬停写还没交还),交还后说已经交还的上一轮(悬停写交还时没存)。
 * 开轮后等他对待合的工具修改回话:记了等回话记号 → 仍 ask,该 you,悬停两版写在会话里等他回话;他回了话
 * (会话侧命令 replied 去掉记号)→ 回到 ask skill。等回话记号平时由 tool_fixes.py brief 存下说明
 * 记录时记(要临时 git 仓库与修的分支,在 tests/path2_web/test_annotation_tool_fixes.py 里测),这里直接调它用的同一个
 * 函数 round_step.mark_waiting 写进临时轮次目录。
 */

const PATTERN = 'W底'
const ROUND = '2026-12-14-1'
const PATTERN_KEY = 'path2_web_ui.annotation.current_pattern.v1'
const GROUPING = join(REPO, 'tests/path2_web/fixtures/annotation_grouping_v1/batches')
const SCRIPTS = join(REPO, '.claude/skills/annotation-round/scripts')

let backend: Backend | null = null

const rounds = () => join(backend!.root, 'rounds')
const roundFile = () => join(rounds(), PATTERN, `${ROUND}.json`)
function run(script: string, ...args: string[]): string {
  return execFileSync('uv', ['run', 'python', join(SCRIPTS, script), ...args], { cwd: REPO, encoding: 'utf8' })
}
/** 记等回话记号(tool_fixes.py brief 存下说明记录时调的同一个函数)。 */
function markWaiting(brief: string): void {
  const code = 'import sys; from path2_web.annotation import round_step as S; '
    + 'S.mark_waiting(sys.argv[1], sys.argv[2], sys.argv[3], machine="pc")'
  execFileSync('uv', ['run', 'python', '-c', code, rounds(), PATTERN, brief], { cwd: REPO, encoding: 'utf8' })
}
// 摆题、贴说明要先过事实核对:带 --hold 写稿、替核对员写一份核过的结果、再摆 / 贴(e2e/factchecked.py)
function checked(script: string, ...args: string[]): string {
  return execFileSync('uv', ['run', 'python', join(REPO, 'path2_web_ui/e2e/factchecked.py'), script, ...args],
                      { cwd: REPO, encoding: 'utf8' })
}

async function putFixture(b: Backend) {
  const local = (await (await fetch(`${b.base}/annotations`)).json()).fingerprint.local
  for (const f of readdirSync(GROUPING)) {
    const doc = JSON.parse(readFileSync(join(GROUPING, f), 'utf8'))
    writeFileSync(join(b.root, 'annotations', f), JSON.stringify({ ...doc, data_fingerprint: local }))
  }
}

/** 窗口重新拿到焦点(会话写完一步,他切回浏览器)。 */
const refocus = (page: Page) => page.evaluate(() => window.dispatchEvent(new Event('focus')))

/** 当前一步(加框的那一步)的名字与该谁、questions N、第几轮 */
async function expectCell(page: Page, round: string, name: string, who: string, open: string) {
  const cur = page.locator('[data-testid="flow-step"][data-current="true"]')
  await expect(cur).toHaveAttribute('data-name', name)
  await expect(cur.getByTestId('flow-who')).toHaveText(who)
  await expect(page.getByTestId('next-open')).toHaveText(open)
  await expect(page.getByTestId('flow-round')).toHaveText(new RegExp(`^round\\s*${round}$`))
}
/** 打开流程面板,看 numbers 节那一轮的一行与 changed 的悬停,再按 Esc 关上 */
async function expectNumbers(page: Page, row: string, changedTip: string | RegExp) {
  await page.getByTestId('flow-caret').click()
  await expect(page.getByTestId('flow-numbers-round')).toHaveText(row)
  await expect(page.getByTestId('flow-changed')).toHaveAttribute('title', changedTip)
  await page.keyboard.press('Escape')
  await expect(page.getByTestId('flow-panel')).toHaveCount(0)
}
const stepEl = (page: Page, name: string) => page.locator(`[data-testid="flow-step"][data-name="${name}"]`)

test.describe('页头流程导航:会话记一步', () => {
  test.setTimeout(300_000)
  test.beforeAll(async () => {
    test.setTimeout(300_000)
    backend = await startBackend()
    await putFixture(backend)
  })
  test.afterAll(() => stopBackend(backend))

  test('会话记一步,页头跟着变;悬停两版齐', async ({ page }) => {
    await routeTo(page, backend!)
    await page.addInitScript(([key, p]) => { localStorage.setItem(key, JSON.stringify(p)) }, [PATTERN_KEY, PATTERN])
    await page.goto('/')
    await expectCell(page, '1', 'look', 'you', 'questions 0')

    // 开轮(定格之前)→ 第 2 步;定格(round 文件在)→ 仍是第 2 步;摆一道题 → 这个 pattern 还有 1 道没答
    expect(run('round_step.py', 'opened', PATTERN, '--rounds-dir', rounds())).toContain('记下：')
    await refocus(page)
    await expectCell(page, '1', 'ask', 'skill', 'questions 0')

    // 工具修改的说明发给他、等他回话 → 仍是第 2 步,该 you;悬停两版写回「好」或说哪条不要;他回了话 → 回到该 skill
    markWaiting('pc-20261214T102100.000Z')
    await refocus(page)
    await expectCell(page, '1', 'ask', 'you', 'questions 0')
    const ask = stepEl(page, 'ask')
    await expect(ask).toHaveAttribute('title', 'step 2 of 4, yours: annotation-round is waiting for your reply in the '
                                      + 'session about the tool fixes; click to see the whole description')
    await page.getByTestId('tip-zh').click()
    await expect(ask).toHaveAttribute('title', '第 2 步，共 4 步，该你：annotation-round 在会话里等你对工具修改回话；点一下看完整说明')
    await page.getByTestId('tip-en').click()
    expect(run('round_step.py', 'replied', PATTERN, '--rounds-dir', rounds())).toContain('不再等他回话：')
    await refocus(page)
    await expectCell(page, '1', 'ask', 'skill', 'questions 0')
    writeFileSync(roundFile(), JSON.stringify({ format: 'path2_web.revision_round/2', pattern: PATTERN }))
    checked('questions.py', 'place', PATTERN, '--type', 'cap', '--topic', '阶跃之后看多少天', '--text', '过了 40 天还算不算？',
        '--option', '算', '--option', '不算', '--recommendation', 'a', '--round', ROUND, '--rounds-dir', rounds())
    await refocus(page)
    await expectCell(page, '1', 'ask', 'skill', 'questions 1')
    await expect(ask).toHaveAttribute('title', /^step 2 of 4, the skill's: annotation-round is asking/)

    // 出题完 → 第 3 步;悬停两版
    expect(run('round_step.py', 'asked', roundFile())).toContain('记下：')
    await refocus(page)
    await expectCell(page, '1', 'answer', 'you', 'questions 1')
    const answer = stepEl(page, 'answer')
    await expect(answer).toHaveAttribute('title', 'step 3 of 4, yours: answer the questions on the questions page; click to '
                                         + 'see the whole description')
    await page.getByTestId('tip-zh').click()
    await expect(answer).toHaveAttribute('title', '第 3 步，共 4 步，该你：在 questions 页答题；点一下看完整说明')
    await expect(page.getByTestId('next-open')).toHaveAttribute('title', '这个 pattern 还没答的题；点它打开左栏 questions 页')
    await page.getByTestId('tip-en').click()
    // 流程面板说的是开着的这一轮:摆了 1 道、没答;没交还,changed 为 null,悬停写还没交还
    await expectNumbers(page, 'round 1asked1answered0open1changednull', 'changed: null — this round has not been handed back yet')

    // 答题完 → 第 4 步;交还 → 回到第 1 步,第几轮跟着加一(停在 look 写即将开的那一轮)
    expect(run('round_step.py', 'answered', roundFile())).toContain('记下：')
    await refocus(page)
    await expectCell(page, '1', 'revise', 'skill', 'questions 1')
    writeFileSync(join(rounds(), PATTERN, `${ROUND}.handback.md`), '改了 1 处。\n')
    await refocus(page)
    await expectCell(page, '2', 'look', 'you', 'questions 1')
    // 交还了(交还记录手写,没存改了几处):面板说已经交还的上一轮,changed 仍为 null,悬停换成交还时没存
    await expectNumbers(page, 'round 1asked1answered0open1changednull',
                        /^changed: null — no such count was saved when this round was handed back/)
  })
})
