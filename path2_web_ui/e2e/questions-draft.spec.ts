import { test, expect, type Locator, type Page, type TestInfo } from '@playwright/test'
import { execFileSync } from 'node:child_process'
import { copyFileSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { REPO, routeTo, settled, startBackend, stopBackend, type Backend } from './annotateHelpers'

/**
 * 写进定义(票 12):会话侧命令摆一道起草题(两处:pattern W底 的定义加一句、特征 放量 的定义改成四段写法)→ 页面上答题
 * 那一块摆出新句、旧句、会话加的字、出处,推荐的 approve 排第一 → 点 approve 存下 → 两个写定义脚本照这道题写,写的批次带
 * 会话代写的标记 → 「上一轮以来的变化」把这两批单列成 drafted、不算他的改动 → 页面上的定义标出会话起草的那几行。
 *
 * 临时后端 + 临时标注目录 + 临时轮次目录(e2e/annotationBackend.py:轮次目录是标注目录旁的 rounds/),用现成的 app
 * new_step 加一份手写的 mapping(pattern W底 → new_step;会话段只有一次定格 seen pc 1,即例子批次那一批),标注用
 * tests/path2_web/fixtures/annotation_grouping_v1 的例子批次(给 W底 补上一段原有的定义 OLD_DEF)。起草题与写定义经 .claude/skills/annotation-round/scripts/
 * 下的 questions.py、write_definition.py、write_feature_definition.py(--rounds-dir、--annotation-dir 指临时目录;
 * 不碰主目录的轮次目录与真标注)。他在对话里说的话放在临时目录里一份手写的对话记录里(--transcript)。
 *
 * 覆盖(票 12 的验收:写进的批次带标记;改了什么把它单列、不算他的改动;页面上那条显示会话起草):
 * 1. 摆题:页签上数 1,行上题型 draft、关于哪件事;点开:两处(pattern W底、feature 放量),W底 那一处先摆原有的定义(kept)、
 *    再摆加的新句,新句里「几天之内」加了底线、出处原话照摆;放量 那一处(旧写法第一次改成四段写法)旧全文一处、新版每一条一处,各带出处;答法 approve(rec,排第一)/ reject、drop / later;截图(答题那一格)。
 * 2. 点 approve → save:题不再摆;会话侧命令读回「好（照这稿写）」。
 * 3. 两个写定义脚本带 --question 写:各新写一批,顶层带 drafted 与这道题的题号。
 * 4. GET /annotations/changes:只有两项 drafted(题号、改了哪个定义),没有 pattern、feature 的改动。
 * 5. 刷新页面:pattern 页 definition 下的 drafted 列出会话起草的那一行;features 页 放量 的定义每一行都带 drafted
 *    (整段是会话照他的话改写的),别的特征的定义不带;截图(放量 那一块)。
 *
 * 环境变量 PATH2_E2E_SHOTS 给了目录时,截图另复制一份到那里(给人过目、做证据)。
 */

const PATTERN = 'W底'
const APP = 'new_step'
const GROUPING = join(REPO, 'tests/path2_web/fixtures/annotation_grouping_v1/batches')
const SCRIPTS = join(REPO, '.claude/skills/annotation-round/scripts')
const MAPPING = [
  `pattern: ${PATTERN}`,
  'reference: step',
  'features:',
  '  w-pc-3: plateau',
  'session:',
  '  snapshot:',
  '    seen: {pc: 1}',
  '    samples: []',
  '',
].join('\n')
const DAY = '2026-12-14'
const SAID = '双底右边那个底要放量突破颈线才算，回吐过一半的不算'
/** W底 原有的定义:起草题在它后面加一句,原有的这段要一起摆出来。 */
const OLD_DEF = '两个差不多深的底，中间一次反弹，右边突破颈线后站稳'
const NEW_LINE = '右边那个底几天之内放量突破颈线才算'
const FEATURE_DEF = [
  '成交量明显放大',
  '  出处：旧定义「成交量明显放大」',
  '都要有：',
  '1. 放量突破颈线',
  `  出处：对话 ${DAY}「${SAID}」`,
].join('\n')

let backend: Backend | null = null
let qid = ''

const rows = (page: Page) => page.getByTestId('question-row')
const card = (page: Page) => page.getByTestId('question-card')
const ann = (page: Page, f: string) => page.evaluate(k => (window as any).__e2e.ann()[k], f)

function run(script: string, ...args: string[]): string {
  return execFileSync('uv', ['run', 'python', join(SCRIPTS, script), ...args],
                      { cwd: REPO, encoding: 'utf8', env: { ...process.env, CLAUDE_CODE_SESSION_ID: '' } })
}
const dirs = () => ['--rounds-dir', join(backend!.root, 'rounds'), '--annotation-dir', join(backend!.root, 'annotations')]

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
    const ops = doc.ops.map((op: any) => (op.kind === 'pattern' && op.id === PATTERN
      ? { ...op, value: { ...op.value, definition: OLD_DEF } } : op))
    writeFileSync(join(b.root, 'annotations', f), JSON.stringify({ ...doc, ops, data_fingerprint: local }))
  }
}

/** 他在对话里说的话(DAY 那天本机中午),写成一份对话记录。 */
function putTranscript(b: Backend): string {
  const at = new Date(2026, 11, 14, 12).toISOString()
  const row = { type: 'user', origin: { kind: 'human' }, sessionId: 's-e2e', uuid: 'u-1', timestamp: at,
                message: { role: 'user', content: SAID } }
  const path = join(b.root, 'talk.jsonl')
  writeFileSync(path, JSON.stringify(row) + '\n')
  return path
}

async function pickPattern(page: Page, text: string) {
  await page.getByTestId('top-pattern-button').click()
  await page.locator(`[data-testid="top-pattern-option"][data-name="${text}"]`).click()
  await expect.poll(() => ann(page, 'currentPattern')).toBe(text)
}

test.use({ viewport: { width: 2560, height: 1440 } })

test.describe('起草题(new_step + 手写 mapping)', () => {
  test.setTimeout(600_000)
  test.beforeAll(async () => {
    test.setTimeout(300_000)
    backend = await startBackend(undefined, { [APP]: MAPPING })
    await putFixture(backend)
    const talk = putTranscript(backend)
    writeFileSync(join(backend.root, 'pattern.txt'), `${OLD_DEF}\n${NEW_LINE}`)
    writeFileSync(join(backend.root, 'feature.txt'), FEATURE_DEF)
    const spec = {
      topic: `你 12-14 说的「${SAID}」写进定义`,
      parts: [
        { pattern: PATTERN, file: join(backend.root, 'pattern.txt'), sources: [`对话 ${DAY}「${SAID}」`],
          added: ['几天之内'] },
        { feature: '放量', file: join(backend.root, 'feature.txt') },
      ],
    }
    writeFileSync(join(backend.root, 'draft.yaml'), JSON.stringify(spec))
    const out = run('questions.py', 'place', PATTERN, '--type', 'draft', '--draft', join(backend.root, 'draft.yaml'),
                    '--transcript', talk, ...dirs())
    qid = /摆好了：(q-\S+)/.exec(out)![1]
  })
  test.afterAll(() => stopBackend(backend))

  test('摆起草题 → approve → 带标记写 → 改了什么单列 → 定义上标出会话起草的行', async ({ page }, testInfo) => {
    await routeTo(page, backend!)
    await page.goto('/')
    await page.getByTestId('finder-tab-questions').click()
    await expect(page.getByTestId('questions-count')).toHaveText('1')
    await expect(page.getByTestId('question-type')).toHaveText(['draft'])
    await expect(rows(page).nth(0).getByTestId('question-head-topic')).toHaveText(`你 12-14 说的「${SAID}」写进定义`)

    // ── 1. 点开:两处,原有的定义和新句一起摆,新句里会话加的字加底线、出处照摆、旧句;approve 推荐、排第一 ──
    await rows(page).nth(0).locator('.head').click()
    await expect(card(page)).toBeVisible()
    const parts = card(page).getByTestId('draft-part')
    await expect(parts).toHaveCount(2)
    await expect(parts.nth(0)).toHaveAttribute('data-target', 'pattern')
    await expect(parts.nth(0).getByTestId('draft-kept')).toHaveText([OLD_DEF])
    await expect(parts.nth(0).getByTestId('draft-new-text')).toHaveText(NEW_LINE)
    await expect(parts.nth(0).getByTestId('draft-added')).toHaveText(['几天之内'])
    await expect(parts.nth(0).getByTestId('draft-source')).toHaveText([`对话 ${DAY}「${SAID}」`])
    await expect(parts.nth(0).getByTestId('draft-old')).toHaveCount(0)
    await expect(parts.nth(1)).toHaveAttribute('data-name', '放量')
    await expect(parts.nth(1).getByTestId('draft-old')).toHaveText(['成交量明显放大'])      // 旧写法:旧全文一处,新版逐条
    await expect(parts.nth(1).getByTestId('draft-kept')).toHaveCount(0)                        // 改动已经是全文
    await expect(parts.nth(1).getByTestId('draft-at')).toHaveText(['释义', '都要有 1'])
    await expect(parts.nth(1).getByTestId('draft-new-text')).toHaveText(['成交量明显放大', '放量突破颈线'])
    await expect(parts.nth(1).getByTestId('draft-source')).toHaveText(['旧定义「成交量明显放大」', `对话 ${DAY}「${SAID}」`])
    await expect(card(page).locator('[data-testid^="question-choice-"]')).toHaveText(['approverec', 'reject', 'drop', 'later'])
    await expect(card(page).getByTestId('question-save')).toBeDisabled()
    await shot(testInfo, page.getByTestId('finder-page-questions'), 'questions-draft-card.png')

    // ── 2. approve → save:题不再摆;会话侧读回「好」 ──
    await card(page).getByTestId('question-choice-approve').click()
    await card(page).getByTestId('question-save').click()
    await settled(page)
    expect(await ann(page, 'saveError')).toBeNull()
    await expect(page.getByTestId('questions-count')).toHaveCount(0)
    await expect(page.getByTestId('question-last')).toContainText('approve')
    expect(run('questions.py', 'answers', PATTERN, ...dirs())).toContain(`${qid}  起草  不带图  → 好（照这稿写）`)

    // ── 3. 两个写定义脚本照这道题写:各新写一批,顶层带 drafted 与题号 ──
    const adir = join(backend!.root, 'annotations')
    const before = new Set(readdirSync(adir))
    const w1 = run('write_definition.py', PATTERN, '--question', qid, '--write', ...dirs())
    expect(w1).toContain('会话代写、起草题')
    const w2 = run('write_feature_definition.py', '放量', '--question', qid, '--write', ...dirs())
    expect(w2).toContain('会话代写、起草题')
    const added = readdirSync(adir).filter(f => !before.has(f)).sort()
    expect(added).toHaveLength(2)
    for (const f of added) expect(JSON.parse(readFileSync(join(adir, f), 'utf8')).drafted).toEqual({ question: qid })

    // ── 4. 改了什么:只有两项 drafted,不算他的改动 ──
    const ch = await (await fetch(`${backend!.base}/annotations/changes?pattern=${encodeURIComponent(PATTERN)}`)).json()
    expect(ch.reason).toBeNull()
    expect(ch.changes.map((c: any) => [c.kind, c.id, c.target, c.of])).toEqual([
      ['drafted', qid, 'pattern', PATTERN], ['drafted', qid, 'feature', 'w-pc-4']])

    // ── 5. 刷新:pattern 页列出会话起草的那一行的行号;features 页 放量 每一行带 drafted,别的特征不带 ──
    await page.reload()
    await expect.poll(() => ann(page, 'status')).toBe('ready')
    await pickPattern(page, PATTERN)
    await page.getByTestId('annotation-tab-pattern').click()
    const drafted = page.getByTestId('pattern-page').getByTestId('pattern-drafted-line')
    await expect(drafted).toHaveCount(1)
    await expect(drafted).toHaveAttribute('data-line', '2')
    await expect(drafted).toHaveText('2')
    await page.getByTestId('annotation-tab-features').click()
    const blk = page.getByTestId('feature-放量')
    await expect(blk.getByTestId('definition-line')).toHaveCount(5)
    await expect(blk.getByTestId('definition-drafted')).toHaveCount(4)          // 第一行就是他原来写的那句,算他写的
    await expect(blk.getByTestId('definition-line').nth(0)).toHaveAttribute('data-drafted', 'false')
    await expect(blk.getByTestId('definition-line').nth(1)).toHaveAttribute('title', new RegExp(qid))
    await expect(page.getByTestId('feature-缩量').getByTestId('definition-drafted')).toHaveCount(0)
    await shot(testInfo, blk, 'feature-definition-drafted.png')
  })
})
