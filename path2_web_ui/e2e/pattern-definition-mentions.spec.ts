import { test, expect, type Page, type TestInfo } from '@playwright/test'
import { execFileSync } from 'node:child_process'
import { copyFileSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { HERE, MACHINE, REPO, routeTo, startBackend, stopBackend, type Backend } from './annotateHelpers'

/**
 * pattern 定义里主动引用特征(票 17;`.scratch/feature-unification/spec.md` 第 2 节「pattern 定义能主动引用、不挂行首」、第 3 节
 * 「新存的三样」第 3 样、第 4 节 `all to text`、第 6 节改名与合并,第 13 节「pattern 定义：右侧在企稳后站上新平台」「pattern
 * 定义：大涨幅，放量」两行)。临时后端加临时标注目录,股票 CRNC,在 annotate 下做;写只写在临时标注目录里。
 *
 * 预置(经后端保存接口写,和页面同一个校验):特征 站上新平台、放量、企稳、连续阴线、阴跌;pattern
 * - 台阶:定义「右侧在企稳后站上新平台\n大涨幅，放量」(纯文字,和今天的标注一样);
 * - Q:带引用的定义「不要{连续阴线}\n缩量不是{放量}」(会话代写那样存下的);
 * - R:纯文字定义「站上新平台先不标」;
 * 台阶 里一条反馈「又{放量}」(侧栏 feedback 页有「放量」那一组,all to text 从那里点)。
 *
 * 覆盖(串行,后一条用前一条存下的):
 * 1. 台阶 的定义是原话编辑器:两行、没有行首和现象时段;站上新平台、企稳、放量画线(自动匹配);会话那一头(e2e/patternDefinitionOf.py
 *    的 used,会话摘要「用到」的口径)台阶 用到放量、站上新平台,来源是 pattern 定义。选中「站上新平台」to feature、Enter:纯文字
 *    逐字不变,另存带引用的各行;刷新后那一处是主动引用。
 * 2. 「放量」to text、Enter:这一处退出、纯文字照旧;改它旁边的字再存仍退着;会话那一头 台阶 不再因这一处用到放量。截图
 *    pattern-definition-marks.png(主动引用、画线、退出三种样子)、pattern-definition-page.png(整个侧栏)。
 * 3. R 只改字(没标没退):批次文件里那条 op 只有 name、definition,没有新键。
 * 4. 特征页给「站上新平台」改名「站上平台」:确认里 pattern_definition 1、unmarked 1(R 里没标的);confirm 后 台阶 定义里那几个字
 *    换了、纯文字跟着变、后端没拒;R 没标的字不动。截图 pattern-definition-rename.png。
 * 5. 侧栏「放量」组 all to text:确认行 pattern_definition 1;confirm 后 Q 里的 {放量} 退回普通的字、纯文字不变。
 * 6. 特征页把「连续阴线」并进「阴跌」:预览 pattern_definition×1、merge 点得了(截图 pattern-definition-merge.png);并后 Q 的
 *    {连续阴线} 换成 {阴跌}、纯文字跟着变;刷新后(后端从批次里认出的合并)unmerge:Q 逐字恢复。
 * 7. 会话代写定义的脚本(e2e/patternDefinitionOf.py 的 rewrite,即 write_definition.py --write)把 台阶 的第二句改掉:第一句的
 *    主动引用原样在,存储不拒收,页面刷新后照样显示。
 *
 * 环境变量 PATH2_E2E_SHOTS 给了目录时,截图另复制一份到那里(给人过目)。
 */

const SYMBOL = 'CRNC'
const PLAT = 'w-e2e-71', VOL = 'w-e2e-72', EASE = 'w-e2e-73', DIP = 'w-e2e-74', DROP = 'w-e2e-75'
const FB = 'f-e2e-76'
const STEP_DEF = '右侧在企稳后站上新平台\n大涨幅，放量'

let backend: Backend | null = null

const annOf = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.ann()[key], k)
const featureBlock = (page: Page, name: string) => page.locator(`[data-testid="feature-${name}"]`)
const group = (page: Page, key: string) => page.locator(`[data-testid="feedback-group"][data-key="${key}"]`)
const editor = (page: Page) => page.getByTestId('pattern-definition')

async function stored(): Promise<any> {
  return (await (await fetch(`${backend!.base}/annotations`)).json())
}
const patternOf = (st: any, name: string) => st.patterns.find((p: any) => p.name === name)

async function saved(page: Page) {
  await expect.poll(() => page.evaluate(() => (window as any).__e2e.ann().flushed().then(() => true))).toBe(true)
  expect(await annOf(page, 'saveError')).toBeNull()
}

async function shot(page: Page, testInfo: TestInfo, testid: string, name: string) {
  const path = testInfo.outputPath(name)
  await page.getByTestId(testid).screenshot({ path, scale: 'device' })
  const dir = process.env.PATH2_E2E_SHOTS
  if (dir) {
    mkdirSync(dir, { recursive: true })
    copyFileSync(path, join(dir, name))
  }
}

async function postOps(b: Backend, ops: any[]) {
  const r = await fetch(`${b.base}/annotations/batch`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ ops }),
  })
  expect(r.status, await r.clone().text()).toBe(200)
}

/** 会话那一头(e2e/patternDefinitionOf.py):used 打印这个 pattern 用到的特征;rewrite 用代写定义的脚本写新定义。 */
function session(cmd: 'used' | 'rewrite', pattern: string, ...rest: string[]): string {
  const py = process.env.PATH2_E2E_PYTHON ? [process.env.PATH2_E2E_PYTHON] : ['uv', 'run', 'python']
  return execFileSync(py[0], [...py.slice(1), join(HERE, 'patternDefinitionOf.py'), join(backend!.root, 'annotations'), MACHINE,
                              cmd, pattern, ...rest], { cwd: REPO, encoding: 'utf8' })
}
const usedOf = (pattern: string) => JSON.parse(session('used', pattern)).used as Record<string, Record<string, number>>

/** 临时标注目录里最新写出的那个批次文件的内容 */
function newestBatch(): any {
  const dir = join(backend!.root, 'annotations')
  const files = readdirSync(dir).filter(f => f.endsWith('.json')).sort((a, b) => {
    const seq = (f: string) => Number(f.replace(/\.json$/, '').split('-').at(-1))
    return seq(a) - seq(b)
  })
  return JSON.parse(readFileSync(join(dir, files.at(-1)!), 'utf8'))
}

/** 打开 CRNC(annotate),当前 pattern 是 name,侧栏在 pattern 页。 */
async function open(page: Page, name: string) {
  await routeTo(page, backend!)
  await page.goto('about:blank')
  await page.goto(`/#symbol=${SYMBOL}&date=2025-06-02`)
  await expect(page.locator(`.symbol-title-bar [data-symbol="${SYMBOL}"]`)).toBeVisible()
  await expect.poll(() => annOf(page, 'status')).toBe('ready')
  await page.evaluate(p => (window as any).__e2e.ann().setCurrentPattern(p), name)
  await page.getByTestId('annotation-tab-pattern').click()
  await expect(editor(page)).toBeVisible()
}
/** definition 第 k 行现在的样子:字、主动引用、退出、画线的特征名(连同状态) */
const lineState = (page: Page, k: number) => page.evaluate((k) => {
  const ta = document.querySelectorAll<HTMLTextAreaElement>('[data-testid="pattern-definition-note"]')[k]
  const hl = document.querySelectorAll('[data-testid="pattern-definition-atoms"]')[k]
  const all = (id: string, attr: string) => [...hl.querySelectorAll(`[data-testid="pattern-definition-${id}"]`)].map(a => a.getAttribute(attr))
  return { text: ta.value, atoms: all('atom', 'data-atom'), exits: all('exit', 'data-exit'),
           feats: [...hl.querySelectorAll('[data-testid="pattern-definition-feature"]')].map(a => `${a.textContent}:${a.getAttribute('data-state')}`) }
}, k)
/** 把光标(或选区)放到 definition 第 k 行的 [s, e) */
const select = (page: Page, k: number, s: number, e = s) => page.evaluate(([k, s, e]) => {
  const ta = document.querySelectorAll<HTMLTextAreaElement>('[data-testid="pattern-definition-note"]')[k]
  ta.focus()
  ta.setSelectionRange(s, e)
  document.dispatchEvent(new Event('selectionchange'))
}, [k, s, e] as const)

test.use({ viewport: { width: 2560, height: 1440 } })

test.describe('pattern 定义里主动引用特征(CRNC,annotate)', () => {
  test.describe.configure({ mode: 'serial' })
  test.setTimeout(300_000)

  test.beforeAll(async () => {
    backend = await startBackend()
    const feature = (id: string, name: string) => ({ kind: 'feature', id, base: null, value: { id, name } })
    await postOps(backend, [
      feature(PLAT, '站上新平台'), feature(VOL, '放量'), feature(EASE, '企稳'), feature(DIP, '连续阴线'), feature(DROP, '阴跌'),
      { kind: 'pattern', id: '台阶', base: null, value: { name: '台阶', definition: STEP_DEF } },
      { kind: 'pattern', id: 'Q', base: null, value: { name: 'Q', definition: '不要连续阴线\n缩量不是放量',
        definition_lines: [{ body: ['不要', { atom: '连续阴线' }] }, { body: ['缩量不是', { atom: '放量' }] }] } },
      { kind: 'pattern', id: 'R', base: null, value: { name: 'R', definition: '站上新平台先不标' } },
      { kind: 'feedback', id: FB, base: null, value: {
        id: FB, symbol: SYMBOL, pattern: '台阶', app_id: 'new_step', app_ver: 'v0', source: 'picked', start: '2025-03-03',
        end: '2025-03-03', target: 'point', reference: { node: 'step', spans: [['2025-03-03', '2025-03-03']] }, note: '又放量',
        lines: [{ body: ['又', { atom: '放量' }] }] } },
    ])
  })
  test.afterAll(() => { stopBackend(backend); backend = null })

  test('1. 原话编辑器,没有行首与现象时段;标「站上新平台」存后纯文字不变、另存带引用的各行,刷新后是主动引用', async ({ page }) => {
    await open(page, '台阶')
    await expect(page.getByTestId('pattern-definition-note')).toHaveCount(2)
    await expect(editor(page).getByTestId('pattern-definition-head')).toHaveCount(0)
    await expect(editor(page).getByTestId('pattern-definition-head-stretch')).toHaveCount(0)
    await expect(editor(page).locator('[data-node]')).toHaveCount(0)
    expect(await lineState(page, 0)).toEqual({ text: '右侧在企稳后站上新平台', atoms: [], exits: [],
                                               feats: ['企稳:auto_matched', '站上新平台:auto_matched'] })
    expect(await lineState(page, 1)).toEqual({ text: '大涨幅，放量', atoms: [], exits: [], feats: ['放量:auto_matched'] })
    const used = usedOf('台阶')
    expect(used[PLAT]).toEqual({ pattern_definition: 1 })
    expect(used[VOL]).toEqual({ pattern_definition: 1, picked: 1 })
    await select(page, 0, 6, 11)
    await editor(page).getByTestId('pattern-definition-mark').click()
    await page.getByTestId('pattern-definition-note').first().press('Enter')
    await saved(page)
    const p = patternOf((await stored()).state, '台阶')
    expect(p.definition).toBe(STEP_DEF)
    expect(p.definition_lines).toEqual([{ body: ['右侧在企稳后', { atom: '站上新平台' }] }, { body: ['大涨幅，放量'] }])
    await open(page, '台阶')
    expect(await lineState(page, 0)).toEqual({ text: '右侧在企稳后站上新平台', atoms: ['站上新平台'], exits: [],
                                               feats: ['企稳:auto_matched', '站上新平台:marked'] })
  })

  test('2. 「放量」to text:这一处不算、纯文字照旧;改旁边的字仍退着;会话那一头不再因这一处用到放量', async ({ page }, testInfo) => {
    await open(page, '台阶')
    await select(page, 1, 6)
    await editor(page).getByTestId('pattern-definition-unmark').click()
    await page.getByTestId('pattern-definition-note').nth(1).press('Enter')
    await saved(page)
    let p = patternOf((await stored()).state, '台阶')
    expect(p.definition).toBe(STEP_DEF)
    expect(p.definition_lines[1]).toEqual({ body: ['大涨幅，', { exit: '放量' }] })
    await select(page, 1, 3)
    await page.keyboard.type('很')
    await page.getByTestId('pattern-definition-note').nth(1).press('Enter')
    await saved(page)
    p = patternOf((await stored()).state, '台阶')
    expect(p.definition).toBe('右侧在企稳后站上新平台\n大涨幅很，放量')
    expect(p.definition_lines[1]).toEqual({ body: ['大涨幅很，', { exit: '放量' }] })
    await open(page, '台阶')
    expect(await lineState(page, 1)).toEqual({ text: '大涨幅很，放量', atoms: [], exits: ['放量'], feats: [] })
    expect(usedOf('台阶')[VOL]).toEqual({ picked: 1 })
    await select(page, 0, 3)
    await shot(page, testInfo, 'pattern-definition', 'pattern-definition-marks.png')
    await shot(page, testInfo, 'annotation-sidebar', 'pattern-definition-page.png')
  })

  test('3. 只改字、没标没退:批次里那条 op 只有 name、definition,没有新键', async ({ page }) => {
    await open(page, 'R')
    await select(page, 0, 8)
    await page.keyboard.type('。')
    await page.getByTestId('pattern-definition-note').first().press('Enter')
    await saved(page)
    const ops = newestBatch().ops
    expect(ops.map((o: any) => `${o.kind}:${o.id}`)).toEqual(['pattern:R'])
    expect(Object.keys(ops[0].value)).toEqual(['name', 'definition'])
    expect(ops[0].value.definition).toBe('站上新平台先不标。')
  })

  test('4. 改名:确认里 pattern_definition 一项;定义里主动引用的字换了、纯文字跟着变;没标的同样的字不动', async ({ page }, testInfo) => {
    await open(page, '台阶')
    await page.getByTestId('annotation-tab-features').click()
    await featureBlock(page, '站上新平台').getByTestId('rename').click()
    const row = featureBlock(page, '站上新平台').getByTestId('rename-row')
    await expect(row.getByTestId('rename-pattern-definition')).toHaveText('pattern_definition 1')
    await expect(row.getByTestId('rename-unmarked')).toHaveText('unmarked 1')
    await expect(row.getByTestId('rename-fixed')).toHaveText('fixed 0')
    await row.getByTestId('rename-input').fill('站上平台')
    await shot(page, testInfo, 'features-panel', 'pattern-definition-rename.png')
    await row.getByTestId('rename-confirm').click()
    await saved(page)
    const st = (await stored()).state
    const p = patternOf(st, '台阶')
    expect(p.definition).toBe('右侧在企稳后站上平台\n大涨幅很，放量')
    expect(p.definition_lines[0]).toEqual({ body: ['右侧在企稳后', { atom: '站上平台' }] })
    expect(patternOf(st, 'R')).toEqual({ name: 'R', definition: '站上新平台先不标。' })
    await expect(page.getByTestId('notice-to-text-places')).toHaveText('places 1')
    await page.getByTestId('annotation-tab-pattern').click()
    expect((await lineState(page, 0)).atoms).toEqual(['站上平台'])
  })

  test('5. all to text:确认行有 pattern_definition 一项;定义里的主动引用退回普通的字、纯文字不变', async ({ page }) => {
    await open(page, '台阶')
    await page.getByTestId('annotation-tab-feedback').click()
    const g = group(page, 'feature:放量')
    await g.getByTestId('feedback-group-to-text').click()
    await expect(g.getByTestId('feedback-to-text-pattern')).toHaveText('pattern_definition 1')
    await g.getByTestId('feedback-to-text-confirm-btn').click()
    await saved(page)
    const q = patternOf((await stored()).state, 'Q')
    expect(q).toEqual({ name: 'Q', definition: '不要连续阴线\n缩量不是放量',
                        definition_lines: [{ body: ['不要', { atom: '连续阴线' }] }, { body: ['缩量不是放量'] }] })
  })

  test('6. 合并:预览有 pattern_definition 一项、点得了;定义里的字换成留下那个的名字;刷新后 unmerge 逐字恢复', async ({ page }, testInfo) => {
    const before = patternOf((await stored()).state, 'Q')
    await open(page, 'Q')
    await page.getByTestId('annotation-tab-features').click()
    await featureBlock(page, '连续阴线').getByTestId('merge-select').selectOption({ label: '阴跌' })
    const pv = featureBlock(page, '连续阴线').getByTestId('merge-preview')
    await expect(pv.getByTestId('merge-from-pattern')).toHaveText('pattern_definition×1')
    await expect(pv.getByTestId('merge-apply')).toBeEnabled()
    await shot(page, testInfo, 'features-panel', 'pattern-definition-merge.png')
    await pv.getByTestId('merge-apply').click()
    await saved(page)
    const q = patternOf((await stored()).state, 'Q')
    expect(q.definition).toBe('不要阴跌\n缩量不是放量')
    expect(q.definition_lines[0]).toEqual({ body: ['不要', { atom: '阴跌' }] })
    await open(page, 'Q')
    expect((await lineState(page, 0)).atoms).toEqual(['阴跌'])
    await page.getByTestId('annotation-tab-features').click()
    await featureBlock(page, '阴跌').getByTestId('merged-连续阴线').getByTestId('unmerge').click()
    await saved(page)
    const back = (await stored()).state
    expect(patternOf(back, 'Q')).toEqual(before)
    expect(back.features.find((f: any) => f.id === DIP)).toEqual({ id: DIP, name: '连续阴线' })
  })

  test('7. 会话代写定义的脚本改掉一句:别处的主动引用原样在,存储不拒收,页面照样显示', async ({ page }, testInfo) => {
    const file = testInfo.outputPath('new-definition.txt')
    writeFileSync(file, '右侧在企稳后站上平台\n大涨幅，缩量\n')
    const out = session('rewrite', '台阶', file)
    expect(out).toContain('已写入批次文件')
    const p = patternOf((await stored()).state, '台阶')
    expect(p.definition).toBe('右侧在企稳后站上平台\n大涨幅，缩量')
    expect(p.definition_lines).toEqual([{ body: ['右侧在企稳后', { atom: '站上平台' }] }, { body: ['大涨幅，缩量'] }])
    await open(page, '台阶')
    expect(await lineState(page, 0)).toEqual({ text: '右侧在企稳后站上平台', atoms: ['站上平台'], exits: [],
                                               feats: ['企稳:auto_matched', '站上平台:marked'] })
  })
})
