import { test, expect, type Page } from '@playwright/test'
import { execFileSync } from 'node:child_process'
import { readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { MACHINE, REPO, routeTo, settled, startBackend, stopBackend, type Backend } from './annotateHelpers'

/**
 * 题引的几条分条摆,他改过哪条就标过时,全改过就收走,答案只用在还有效的几条上(他 2026-12-22 定)。
 *
 * 临时后端 + 临时标注目录 + 临时轮次目录,app 用现成的 new_step 加一份手写 mapping(pattern W底),标注用
 * tests/path2_web/fixtures/annotation_grouping_v1 的例子批次,另写两条反馈;题经 questions.py 摆、答案经它读回。
 *
 * 覆盖:一道引两条反馈加一张拿来比的样本,一道只引第一条反馈 → 分格摆、两边中间一行 VS、一条一只股票、点哪条落到哪张图;第一条
 * 反馈的话改了、切回页面 → 前一道那一条划掉、排到它那边的最后、行头 outdated 1/2、换到第二条的图,后一道收进 outdated 1、不算还摆着;话改回来 → 两道都复原;
 * 再改掉,答前一道 → 会话读回写着哪条不用。
 */
const PATTERN = 'W底'
const APP = 'new_step'
const GROUPING = join(REPO, 'tests/path2_web/fixtures/annotation_grouping_v1/batches')
const MAPPING = [`pattern: ${PATTERN}`, 'reference: step', 'features:', '  w-pc-3: plateau', ''].join('\n')
const WORDS = ['放量不够', '下跌还没稳定']
const CHARTS = [['CRNC', '2025-01-02'], ['AAPL', '2024-05-10']]

let backend: Backend
let fids: string[] = []
let ids: string[] = []

const dirs = () => ['--rounds-dir', join(backend.root, 'rounds'), '--annotation-dir', join(backend.root, 'annotations')]
const python = (...args: string[]) => execFileSync('uv', ['run', 'python', ...args, ...dirs()], { cwd: REPO, encoding: 'utf8' })
const annotations = async () => (await fetch(`${backend.base}/annotations`)).json() as Promise<any>

/** 写(或改)第 i 条反馈的话。 */
async function say(i: number, note: string) {
  const id = fids[i]
  const [symbol, day] = CHARTS[i]
  const r = await fetch(`${backend.base}/annotations/batch`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ ops: [{ kind: 'feedback', id, base: (await annotations()).revs.feedback?.[id] ?? null, value: {
      id, symbol, pattern: PATTERN, app_id: APP, app_ver: 'v0', source: 'picked', start: day, end: day, target: 'point',
      reference: { node: 'step', spans: [[day, day]] }, note } }] }) })
  expect(r.status, await r.clone().text()).toBe(200)
}
function place(topic: string, items: string): string {
  const out = python(join(REPO, 'path2_web_ui/e2e/factchecked.py'), 'questions.py', 'place', PATTERN, '--type', 'escalation',
                     '--topic', topic, '--text', items.includes('compare') ? '{asked} 比 {compare} 差在哪？' : '{asked} 差在哪？', '--app', '{asked} 都在买', '--option', '差在幅度', '--option', '差在天数',
                     '--recommendation', 'a', '--items', items)
  return /摆好了：(q-\S+)/.exec(out)![1]
}
/** 切回页面:重取一次题。 */
const focus = (page: Page) => page.evaluate(() => { window.dispatchEvent(new Event('focus')) })
const at = (page: Page) => page.evaluate(() => {
  const v = (window as any).__e2e.view
  return [v.mode, v.symbol, v.currentDay === null ? null : v.barDates[v.currentDay]]
})

test.use({ viewport: { width: 2560, height: 1440 } })

test.describe('题引的几条(new_step + 手写 mapping)', () => {
  test.setTimeout(600_000)
  test.beforeAll(async () => {
    test.setTimeout(300_000)
    backend = await startBackend(undefined, { [APP]: MAPPING })
    const local = (await annotations()).fingerprint.local
    for (const f of readdirSync(GROUPING)) {
      writeFileSync(join(backend.root, 'annotations', f),
                    JSON.stringify({ ...JSON.parse(readFileSync(join(GROUPING, f), 'utf8')), data_fingerprint: local }))
    }
    const seq = (await annotations()).next_seq as number
    fids = [`f-${MACHINE}-${seq}`, `f-${MACHINE}-${seq + 1}`]
    await say(0, WORDS[0])
    await say(1, WORDS[1])
    ids = [place('还在买的两处', `[{ref: ${fids[0]}, text: 改过之后还买这一天}, {ref: ${fids[1]}}, {ref: s-pc-21, role: compare}, {text: ${'这一句很长，'.repeat(12)}, role: compare}]`),
           place('还在买的一处', `[{ref: ${fids[0]}}]`)]
  })
  test.afterAll(() => stopBackend(backend))

  test('分条 → 改掉一条的话:划掉、换到有效的图,只引它的那道收走 → 改回来复原 → 答案只用在有效的上', async ({ page }) => {
    await routeTo(page, backend)
    await page.goto('/')
    await page.getByTestId('finder-tab-questions').click()
    const rows = page.getByTestId('question-row')
    await expect(rows).toHaveCount(2)
    await rows.nth(0).locator('.head').click()
    const items = page.getByTestId('question-item')
    await expect(items).toHaveCount(3)
    await expect(items.nth(0)).toContainText(WORDS[0])
    await expect(items.nth(0).getByTestId('item-text')).toHaveText('改过之后还买这一天')
    // 分格:哪类题照两边写,两边中间一行 VS,app 现状与问话在后面;股票名由页面填
    await expect(page.getByTestId('question-kind')).toHaveText('该买的和不该买的，app 分不开')
    await expect(page.getByTestId('fact-group').locator('.label')).toHaveText(['neg', 'pos', 'fact'])
    const top = async (id: string) => (await page.getByTestId(id).first().boundingBox())!.y
    const tops = [await top('question-topic'), await top('question-facts'), (await items.nth(1).boundingBox())!.y, await top('question-vs'),
                  (await items.nth(2).boundingBox())!.y, await top('question-app'), await top('question-text'), await top('question-option-a')]
    expect(tops).toEqual([...tops].sort((a, b) => a - b))
    await expect(page.getByTestId('question-app')).toHaveText('CRNC、AAPL 都在买')
    // 长句子折行,不把左栏撑宽
    const wide = await page.getByTestId('fact-words').evaluate(e => e.getBoundingClientRect().width / parseFloat(getComputedStyle(e).fontSize))
    expect(wide).toBeLessThanOrEqual(30.1)
    await expect.poll(() => at(page), { timeout: 60_000 }).toEqual(['compare', ...CHARTS[0]])
    await items.nth(1).getByTestId('chart-ref').click()
    await expect.poll(() => at(page), { timeout: 60_000 }).toEqual(['compare', ...CHARTS[1]])

    await say(0, '平台超涨')
    await focus(page)
    await expect(rows).toHaveCount(1)
    await expect(page.getByTestId('questions-count')).toHaveText('1')
    await expect(page.getByTestId('question-outdated')).toHaveText('outdated 1/2')
    await expect(rows.nth(0).getByTestId('question-chart')).toHaveText(CHARTS[1].join(' '))
    const gone = items.nth(1)                       // 排在它那边的最后,VS 前面
    await expect(gone.locator('.ref.stale')).toHaveText(CHARTS[0].join(' '))
    await gone.getByTestId('item-outdated').click()
    await expect(gone.getByTestId('item-now')).toContainText('平台超涨')
    await expect(page.getByTestId('withdrawn-toggle')).toHaveText('▸ outdated 1')
    await page.getByTestId('withdrawn-toggle').click()
    await expect(page.getByTestId('withdrawn-list').getByTestId('question-id')).toHaveText(ids[1])

    await say(0, WORDS[0])
    await focus(page)
    await expect(rows).toHaveCount(2)
    await expect(page.getByTestId('question-outdated')).toHaveCount(0)
    await expect(page.getByTestId('withdrawn-toggle')).toHaveCount(0)

    await say(0, '平台超涨')
    await focus(page)
    await expect(rows.nth(0).getByTestId('question-outdated')).toBeVisible()
    await page.getByTestId('question-option-a').click()
    await page.getByTestId('question-save').click()
    await settled(page)
    const [row] = JSON.parse(python(join(REPO, '.claude/skills/annotation-round/scripts/questions.py'), 'answers', PATTERN, '--json'))
    expect([row.question.id, row.answer.option, row.items.map((x: any) => [x.ref, x.outdated])])
      .toEqual([ids[0], 'a', [[fids[0], true], [fids[1], false], ['s-pc-21', false]]])
  })
})
