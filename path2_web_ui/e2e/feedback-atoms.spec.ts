import { test, expect, type CDPSession, type Page, type TestInfo } from '@playwright/test'
import { copyFileSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { REPO, annState, routeTo, startBackend, stopBackend, type Backend } from './annotateHelpers'

/**
 * 原话里嵌原子(原子反馈 spec 第 1 节「原话编辑器的做法」「标原子」「按键」,第 5 节原话的存法;D11):反馈面板的
 * 原话编辑器是原生文本区叠在字底下的灰底高亮层上。临时后端加临时标注目录,用现成的 app new_step 加一份手写的
 * mapping(同 e2e/feedback-lines.spec.ts),股票 CRNC,日子开始前在 compare 里读一遍图上的买点日现挑。
 *
 * 覆盖:
 * 1. 标原子、存、刷新:写一句,用键盘选中自己打的两个字、点 `to feature`,高亮层里出现这个原子(悬停在它上面写着主动引用的
 *    提示);不挂任何行首,Enter 存成新形状(lines 里只有原话,没有 nodes);刷新后重开,字与原子原样。
 *    再把一条只写一句存下的旧形状反馈打开、按 Alt+M 标一个原子:存成新形状,note 一字不差。截图 feedback-atoms-panel.png;
 * 2. 只能整个删:光标在原子后 Backspace 整个删,Ctrl+Z 整个回来;整删之后浏览器自己的撤销记录还在(右键菜单的
 *    「撤销」不变灰靠它),用 document.execCommand('undo') 让浏览器自己撤销,也换回原子(这条路不发能截下的
 *    beforeinput,走的是 input 里的兜底;真右键菜单自动测试点不到,没测);点进原子中间光标吸到边上;从原子中间
 *    往外拖选,松手后选区包住整个原子;一行长得要在框里滚动时,高亮层与文本区的折行宽、内容高、滚动位置一样
 *    (灰底对得上字);
 * 3. 模拟组字(CDP 的 Input.imeSetComposition / insertText,按键 keyCode 229):原子紧前、紧后、两个原子之间组字,
 *    字落在原子外、原子完整;组字中按 Enter 不存、按 Esc 不关面板;组字结束后 Esc 才关面板、不存。
 *    真人在真实输入法下试打见验证契约 ED-1,这里只证明编辑器对组字中的改动处理得对。
 *
 * 环境变量 PATH2_E2E_SHOTS 给了目录时,截图另复制一份到那里(给人过目)。
 */

const SYMBOL = 'CRNC'
const PATTERN = 'W底'
const APP = 'new_step'
const GROUPING = join(REPO, 'tests/path2_web/fixtures/annotation_grouping_v1/batches')
const MAPPING = [
  `pattern: ${PATTERN}`,
  'reference: step',
  'features:',
  '  w-pc-3: plateau',
  'notes:',
  '  plateau: 站上新平台(旧平台 → 阶跃 → 新平台)',
  '  old_plat: 旧平台',
  '  step: 阶跃',
  '  new_plat: 新平台',
  '  today: 当天(买点)',
  '',
].join('\n')

interface Plan { dates: string[]; days: number[] }
let backend: Backend | null = null
let plan: Plan

const view = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.view[key], k)
const annOf = (page: Page, k: string) => page.evaluate(key => (window as any).__e2e.ann()[key], k)
const fbOf = (page: Page, k: string) => page.evaluate(key => JSON.parse(JSON.stringify((window as any).__e2e.fb()[key] ?? null)), k)
const panel = (page: Page) => page.getByTestId('feedback-panel')
const feedbackOf = (st: any): any[] => st.charts.find((c: any) => c.symbol === SYMBOL)?.feedback ?? []
const onDay = async (page: Page, d: string) => feedbackOf(await annState(page)).filter((f: any) => f.start === d && f.end === d)
const note = (page: Page, k = 0) => panel(page).getByTestId('feedback-note').nth(k)
/** 面板里第 k 行原话现在的样子:字、光标或选区、高亮层里的原子 */
const lineState = (page: Page, k = 0) => page.evaluate((k) => {
  const ta = document.querySelectorAll<HTMLTextAreaElement>('[data-testid="feedback-note"]')[k]
  const hl = document.querySelectorAll('[data-testid="feedback-atoms"]')[k]
  return { text: ta.value, s: ta.selectionStart, e: ta.selectionEnd,
           atoms: [...hl.querySelectorAll('[data-testid="feedback-atom"]')].map(a => a.getAttribute('data-atom')) }
}, k)
/** 把光标(或选区)放到第 k 行的 [s, e) */
const select = (page: Page, s: number, e = s, k = 0) => page.evaluate(([s, e, k]) => {
  const ta = document.querySelectorAll<HTMLTextAreaElement>('[data-testid="feedback-note"]')[k]
  ta.focus()
  ta.setSelectionRange(s, e)
}, [s, e, k] as const)
/** 第 k 行高亮层里第 j 个原子的框 */
const atomBox = async (page: Page, j = 0) => (await panel(page).getByTestId('feedback-atom').nth(j).boundingBox())!

async function waitChart(page: Page) {
  await expect(page.locator(`.symbol-title-bar [data-symbol="${SYMBOL}"]`)).toBeVisible()
  await expect.poll(() => page.evaluate(() =>
    ((window as any).__e2e.chartMain().getOption()?.xAxis?.[0]?.data ?? []).length)).toBeGreaterThan(100)
  await expect.poll(() => annOf(page, 'status')).toBe('ready')
}

/** 当前 pattern 是 W底、在 compare 里、这只股票的 app 跑完了。 */
async function readyCompare(page: Page) {
  await waitChart(page)
  if ((await annOf(page, 'currentPattern')) !== PATTERN) {
    await page.getByTestId('top-pattern-button').click()
    await page.locator(`[data-testid="top-pattern-option"][data-name="${PATTERN}"]`).click()
    await expect.poll(() => annOf(page, 'currentPattern')).toBe(PATTERN)
  }
  if ((await view(page, 'mode')) !== 'compare') {
    await page.getByTestId('mode-compare').click()
    await expect.poll(() => view(page, 'mode')).toBe('compare')
  }
  await expect.poll(() => page.evaluate(() => (window as any).__e2e.view.linkedRun?.symbol ?? null), { timeout: 60_000 })
    .toBe(SYMBOL)
  await expect.poll(() => fbOf(page, 'loading'), { timeout: 120_000 }).toBe(false)
}

async function openCompare(page: Page, day: string) {
  await routeTo(page, backend!)
  await page.goto(`/#symbol=${SYMBOL}&date=${day}`)
  await readyCompare(page)
}

/** 对一个买点日打开作答面板(选中那一天再按 Enter;那天已有同范围的反馈时打开的是那一条)。 */
async function openOnDay(page: Page, day: number) {
  await page.evaluate(d => {
    const v = (window as any).__e2e.view
    const fam = (window as any).__e2e.chartSub().getOption().series.find((s: any) => s.name === 'bracket-lines')
      ?.data.find((x: any) => (x.buy_days ?? []).includes(d))
    v.clickBuyDay(`hits@${fam.family_start}`, d)
  }, day)
  await expect(panel(page)).toHaveCount(0)
  await page.keyboard.press('Enter')
  await expect(panel(page)).toBeVisible()
}

async function saved(page: Page) {
  await expect(panel(page)).toHaveCount(0)
  await expect.poll(() => page.evaluate(() => (window as any).__e2e.ann().flushed().then(() => true))).toBe(true)
}

async function shot(page: Page, testInfo: TestInfo, name: string) {
  const path = testInfo.outputPath(name)
  await panel(page).screenshot({ path, scale: 'device' })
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

/** 模拟输入法(Chromium 的 CDP):组字、上屏、组字中被输入法吃掉的那一下按键(keyCode 229)。 */
function ime(cdp: CDPSession, page: Page) {
  return {
    compose: async (t: string) => {
      await cdp.send('Input.imeSetComposition', { text: t, selectionStart: t.length, selectionEnd: t.length })
      await page.waitForTimeout(30)
    },
    commit: async (t: string) => {
      await cdp.send('Input.insertText', { text: t })
      await page.waitForTimeout(60)
    },
    key: async (key: 'Enter' | 'Escape') => {
      await cdp.send('Input.dispatchKeyEvent', { type: 'rawKeyDown', key: 'Process', code: key,
                                                 windowsVirtualKeyCode: 229, nativeVirtualKeyCode: 229 })
      await cdp.send('Input.dispatchKeyEvent', { type: 'keyUp', key, code: key,
                                                 windowsVirtualKeyCode: key === 'Enter' ? 13 : 27 })
      await page.waitForTimeout(30)
    },
  }
}

test.use({ viewport: { width: 2560, height: 1440 } })

test.describe('原话里嵌原子(new_step + 手写 mapping,CRNC)', () => {
  test.setTimeout(300_000)
  test.beforeAll(async ({ browser }) => {
    test.setTimeout(300_000)
    backend = await startBackend(undefined, { [APP]: MAPPING })
    await putFixture(backend)
    const page = await browser.newPage({ viewport: { width: 2560, height: 1440 } })
    await openCompare(page, '2025-01-02')
    const got = await page.evaluate(() => {
      const e2e = (window as any).__e2e
      const days = (e2e.chartSub().getOption().series.find((s: any) => s.name === 'bracket-lines')?.data ?? [])
        .flatMap((d: any) => d.buy_days ?? []) as number[]
      return { days: [...new Set(days)].sort((a, b) => a - b), dates: e2e.chartMain().getOption().xAxis[0].data as string[] }
    })
    await page.close()
    expect(got.days.length, `${SYMBOL} 上 ${APP} 至少要有 4 个买点日`).toBeGreaterThanOrEqual(4)
    const step = Math.max(1, Math.floor(got.days.length / 4))
    plan = { dates: got.dates, days: [0, 1, 2, 3].map(k => got.days[k * step]) }
  })
  test.afterAll(() => stopBackend(backend))

  test('标原子:选中自己打的两个字点 to feature,不挂行首也存成新形状;刷新后原样;旧形状的反馈标了原子也换成新形状', async ({ page }, testInfo) => {
    const d = plan.dates[plan.days[0]]
    await openCompare(page, d)
    await openOnDay(page, plan.days[0])
    const mark = panel(page).getByTestId('feedback-mark')
    await expect(mark).toHaveText('to feature')
    await note(page).click()
    await page.keyboard.type('突破后持续阴跌')
    await expect(mark).toBeDisabled()                               // 没选中字时点不了
    await page.keyboard.press('Shift+ArrowLeft')
    await page.keyboard.press('Shift+ArrowLeft')
    await expect(mark).toBeEnabled()
    await mark.click()
    expect(await lineState(page)).toEqual({ text: '突破后持续阴跌', s: 7, e: 7, atoms: ['阴跌'] })
    await page.keyboard.type('了')
    expect(await lineState(page)).toEqual({ text: '突破后持续阴跌了', s: 8, e: 8, atoms: ['阴跌'] })
    // 悬停在原子上:写着这是主动引用、该往里放什么
    const b = await atomBox(page)
    await page.mouse.move(b.x + b.width / 2, b.y + b.height / 2)
    await expect(note(page)).toHaveAttribute('title', /^主动引用: .*\nMark as a 特征 what can be seen on the chart/s)
    // 挪到原子前面紧挨着的普通字「续」上(再往前的「突破」是特征名,悬停写它的定义):不写原子的提示
    await page.mouse.move(b.x - 6, b.y + b.height / 2)
    await expect(note(page)).toHaveAttribute('title', '')
    await shot(page, testInfo, 'feedback-atoms-panel.png')
    await page.keyboard.press('Enter')
    await saved(page)
    const [rec] = await onDay(page, d)
    expect(rec.note).toBe('突破后持续阴跌了')
    expect(rec.lines).toEqual([{ body: ['突破后持续', { atom: '阴跌' }, '了'] }])
    expect(['nodes' in rec, 'issue' in rec]).toEqual([false, false])
    // 刷新后重开:字与原子原样
    await page.reload()
    await readyCompare(page)
    await openOnDay(page, plan.days[0])
    expect(await page.evaluate(() => (window as any).__e2e.fb().panel?.editingId)).toBe(rec.id)
    expect((await lineState(page)).atoms).toEqual(['阴跌'])
    expect(await note(page).inputValue()).toBe('突破后持续阴跌了')
    await page.keyboard.press('Escape')
    await expect(panel(page)).toHaveCount(0)

    // 旧形状(只写一句、不挂 node 存下的):再打开标一个原子(Alt+M),存成新形状,note 一字不差
    const d1 = plan.dates[plan.days[1]]
    await openOnDay(page, plan.days[1])
    await note(page).click()
    await page.keyboard.type('放量突破之后没有回踩')
    await page.keyboard.press('Enter')
    await saved(page)
    const [old] = await onDay(page, d1)
    expect([old.note, 'lines' in old]).toEqual(['放量突破之后没有回踩', false])
    await openOnDay(page, plan.days[1])
    expect(await page.evaluate(() => (window as any).__e2e.fb().panel?.editingId)).toBe(old.id)
    await select(page, 0, 4)
    await page.keyboard.press('Alt+m')
    expect((await lineState(page)).atoms).toEqual(['放量突破'])
    await page.keyboard.press('Enter')
    await saved(page)
    const [conv] = await onDay(page, d1)
    expect(conv.note).toBe('放量突破之后没有回踩')
    expect(conv.lines).toEqual([{ body: [{ atom: '放量突破' }, '之后没有回踩'] }])
  })

  test('只能整个删:Backspace 整删、Ctrl+Z 整个回来;点进原子吸到边上;从原子中间拖选包住整个原子;长句滚动时两层对得上', async ({ page }) => {
    await openCompare(page, plan.dates[plan.days[2]])
    await openOnDay(page, plan.days[2])
    await note(page).click()
    await page.keyboard.type('ab持续阴跌cd')
    await select(page, 2, 6)
    await page.keyboard.press('Alt+m')
    await select(page, 6)
    await page.keyboard.press('Backspace')
    expect(await lineState(page)).toEqual({ text: 'abcd', s: 2, e: 2, atoms: [] })
    await page.keyboard.press('Control+z')
    expect((await lineState(page))).toMatchObject({ text: 'ab持续阴跌cd', atoms: ['持续阴跌'] })
    await page.keyboard.press('Control+y')
    expect((await lineState(page))).toMatchObject({ text: 'abcd', atoms: [] })
    await page.keyboard.press('Control+Shift+z')                    // 已经到头,不变
    await page.keyboard.press('Control+z')
    expect((await lineState(page))).toMatchObject({ text: 'ab持续阴跌cd', atoms: ['持续阴跌'] })
    // 整删之后浏览器自己的撤销记录还在;让浏览器自己撤销,也换成自己的快照栈,原子整个回来
    await select(page, 6)
    await page.keyboard.press('Backspace')
    expect((await lineState(page))).toMatchObject({ text: 'abcd', atoms: [] })
    expect(await page.evaluate(() => document.execCommand('undo'))).toBe(true)
    await expect.poll(() => lineState(page)).toMatchObject({ text: 'ab持续阴跌cd', atoms: ['持续阴跌'] })

    // 点进原子中间:光标吸到近的一边
    const b = await atomBox(page)
    await page.mouse.click(Math.round(b.x + b.width * 0.2), Math.round(b.y + b.height / 2))
    await expect.poll(async () => (await lineState(page)).s).toBe(2)
    await page.mouse.click(Math.round(b.x + b.width * 0.8), Math.round(b.y + b.height / 2))
    await expect.poll(async () => (await lineState(page)).s).toBe(6)
    // 从原子中间往右拖到行末:松手后选区包住整个原子
    const t = (await note(page).boundingBox())!
    await page.mouse.move(Math.round(b.x + b.width / 2), Math.round(b.y + b.height / 2))
    await page.mouse.down()
    await page.mouse.move(Math.round(b.x + b.width + 30), Math.round(b.y + b.height / 2), { steps: 5 })
    await page.mouse.move(Math.round(t.x + t.width - 10), Math.round(b.y + b.height / 2), { steps: 5 })
    await page.mouse.up()
    await expect.poll(async () => { const s = await lineState(page); return [s.s, s.e] }).toEqual([2, 8])

    // 长句:超过文本区上限在框里滚动,高亮层的折行宽(去掉内边距)、内容高、滚动位置和文本区一样
    await select(page, 8)
    await page.keyboard.type('后面又写了很长的一段话,'.repeat(40))
    await select(page, 2, 6)                                           // 原子还在,吸附照常
    await page.evaluate(() => {
      const ta = document.querySelector<HTMLTextAreaElement>('[data-testid="feedback-note"]')!
      ta.scrollTop = ta.scrollHeight
      ta.dispatchEvent(new Event('scroll'))
    })
    const geo = await page.evaluate(() => {
      const ta = document.querySelector<HTMLTextAreaElement>('[data-testid="feedback-note"]')!
      const hl = document.querySelector<HTMLElement>('[data-testid="feedback-atoms"]')!
      const inner = (el: HTMLElement) => { const cs = getComputedStyle(el)
        return el.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight) }
      return { scrolls: ta.scrollHeight > ta.clientHeight, w: [inner(ta), inner(hl)], h: [ta.scrollHeight, hl.scrollHeight],
               top: [ta.scrollTop, hl.scrollTop] }
    })
    expect(geo.scrolls, '这一行要长到在框里滚动').toBe(true)
    expect(geo.w[1]).toBe(geo.w[0])
    expect(geo.h[1]).toBe(geo.h[0])
    expect(geo.top[1]).toBe(geo.top[0])
    expect((await lineState(page)).atoms).toEqual(['持续阴跌'])
    await page.keyboard.press('Escape')
    await expect(panel(page)).toHaveCount(0)
  })

  test('模拟组字:原子紧前、紧后、两个原子之间组字,字落在原子外;组字中 Enter 不存、Esc 不关面板', async ({ page }) => {
    const d = plan.dates[plan.days[3]]
    await openCompare(page, d)
    await openOnDay(page, plan.days[3])
    const cdp = await page.context().newCDPSession(page)
    const k = ime(cdp, page)
    await note(page).click()
    await page.keyboard.type('阴跌横盘')
    await select(page, 0, 2)
    await page.keyboard.press('Alt+m')
    await select(page, 2, 4)
    await page.keyboard.press('Alt+m')
    expect((await lineState(page)).atoms).toEqual(['阴跌', '横盘'])
    // 两个原子之间
    await select(page, 2)
    await k.compose('y'); await k.compose('you'); await k.commit('又')
    await expect.poll(() => lineState(page)).toEqual({ text: '阴跌又横盘', s: 3, e: 3, atoms: ['阴跌', '横盘'] })
    // 紧前
    await select(page, 0)
    await k.compose('xian'); await k.commit('先')
    await expect.poll(() => lineState(page)).toEqual({ text: '先阴跌又横盘', s: 1, e: 1, atoms: ['阴跌', '横盘'] })
    // 紧后
    await select(page, 6)
    await k.compose('le'); await k.commit('了')
    await expect.poll(() => lineState(page)).toEqual({ text: '先阴跌又横盘了', s: 7, e: 7, atoms: ['阴跌', '横盘'] })
    // 组字中按 Enter:不存;按 Esc:不关面板
    await k.compose('jia'); await k.key('Enter'); await k.commit('jia')
    await expect(panel(page)).toBeVisible()
    await k.compose('ge'); await k.key('Escape'); await k.compose('')
    await expect(panel(page)).toBeVisible()
    await expect.poll(() => lineState(page)).toMatchObject({ text: '先阴跌又横盘了jia', atoms: ['阴跌', '横盘'] })
    expect(await page.evaluate(() => (window as any).__e2e.ann().flushed().then(() => true))).toBe(true)
    expect(await onDay(page, d)).toEqual([])
    // 组字结束后:Ctrl+Z 撤回上一步组字(上屏的 jia),Esc 关面板、不存
    await page.keyboard.press('Control+z')
    await expect.poll(() => lineState(page)).toMatchObject({ text: '先阴跌又横盘了', atoms: ['阴跌', '横盘'] })
    await page.keyboard.press('Escape')
    await expect(panel(page)).toHaveCount(0)
    expect(await onDay(page, d)).toEqual([])
  })
})
