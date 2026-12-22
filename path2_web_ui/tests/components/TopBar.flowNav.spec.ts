// 页头流程导航(components/FlowNav.vue,推导是 annotate/progress.ts 的 flowNav、otherRounds):
// - pattern 下拉在最前、不写键名,悬停头一行是完整的名字,接着写它管的三样;
// - 两段:look 在外面;一轮那一段从 round N 开始(还没开的写 next round N),现在在哪一段 data-on;N 是后端的 ordinal,后端没列的
//   pattern、没选 pattern 按 1;列了却不带 ordinal(旧后端)不写数字;
// - 各步横排,每步括号里写该谁;当前一步 data-current、aria-current;第 2 步在等他对工具修改回话时 ask 写 you;每步的悬停只一句
//   (完整说明在流程面板,见 FlowPanel.spec.ts);
// - questions N 在 answer 那步里,只数当前 pattern 还没答的题;点它展开左栏、切到 questions 页、要求滚一次;走到 answer
//   那步不自动切页签;
// - tool_noted N 取 /progress 顶层 fixes.fixing,tool_needs_you N(等他看图、等他定的)取 fixes.waiting:为 0 不显示,旧后端没带也不显示;
// - page_changed 和载入后第一次取到的不一样时,通知区出 page outdated;
// - 别的 pattern 有轮在走(不在第 1 步)时通知区出 other 一块:名字浅灰底、写步名,点开列出来并写那句话,不切 pattern;
//   别的 pattern 在第 1 步时不出;
// - 还没取到进度:只有 pattern 下拉和 questions N;取失败:各步的位置写 load_failed,questions N 照常;窗口重新拿到焦点时重取,
//   页面看得见时每分钟也重取;
// - 流程面板开着时重取失败:面板随导航那一段一起没了,弹层开关跟着关上,下一次点击照常落下去、不被当成点外面吞掉;
// - 悬停中英两版各断言一次。
import { describe, it, expect, beforeEach, vi } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import { setActivePinia, createPinia } from 'pinia'
import TopBar from '../../src/components/TopBar.vue'
import NoticeDetail from '../../src/components/NoticeDetail.vue'
import { useAnnotationStore } from '../../src/stores/annotation'
import { useQuestionsStore } from '../../src/stores/questions'
import { useFinderStore } from '../../src/stores/finder'
import { usePanelsStore } from '../../src/stores/panels'
import { setTipLang } from '../../src/i18n/tipText'
import { flowNav, otherRounds, roundLabel, roundLabelTip, STEPS, STEP_TEXT, WAITING_TEXT } from '../../src/annotate/progress'
import { POLL_MS, useProgressStore } from '../../src/stores/progress'
import { installPopoverGuards, usePopoverStore } from '../../src/stores/popovers'
import type { BuyQuestion } from '../../src/annotate/questions'
import * as api from '../../src/api'

installPopoverGuards()   // 应用启动时最先挂的「点外面就关、这一下吞掉」(没有弹层开着时什么都不做)

vi.mock('../../src/api', () => ({
  getSymbols: vi.fn(() => Promise.resolve([])),
  getProgress: vi.fn(() => Promise.resolve({ patterns: {} })),
}))

const progress = (step: 1 | 2 | 3 | 4, extra: object = {}) =>
  ({ step, round: step === 1 ? null : '2026-12-14-1', last: null, ordinal: 5, problems: [], problems_bi: [], ...extra })
const q = (id: string, pattern: string): BuyQuestion => ({
  schema: 1, id, pattern, type: 'buy', created: '2026-12-14T10:00:00Z', machine: 'pc', rank: 1,
  symbol: 'AAA', date: '2025-01-08', unannotated: false,
})

async function mountIt(patterns: Record<string, object>, current: string | null = 'p', top: object = {}) {
  vi.mocked(api.getProgress).mockResolvedValue({ patterns, ...top } as any)
  const ann = useAnnotationStore()
  ann.currentPattern = current
  useQuestionsStore().all = [q('q-pc-1', 'p'), q('q-pc-2', 'p'), q('q-pc-3', 'other')]
  const w = mount(TopBar, { attachTo: document.body })
  await flushPromises()
  return w
}
/** 导航的两段:哪一段、现在在不在这一段、写的字 */
const parts = (w: any) => w.findAll('[data-testid="flow-part"]')
  .map((p: any): string[] => [p.attributes('data-kind'), p.attributes('data-on'), p.text()])
/** 各步写的字(步名、该谁,answer 那步连着 questions N) */
const steps = (w: any) => w.findAll('[data-testid="flow-step"]').map((s: any) => s.text())
const current = (w: any) => w.findAll('[data-testid="flow-step"]')
  .filter((s: any) => s.attributes('data-current') === 'true').map((s: any) => s.attributes('data-name'))
const step = (w: any, name: string) => w.get(`[data-testid="flow-step"][data-name="${name}"]`)

describe('页头 · 流程导航', () => {
  beforeEach(() => { setActivePinia(createPinia()); setTipLang('en'); vi.clearAllMocks(); document.body.innerHTML = '' })

  it('一行写全:pattern 下拉(不写键名)、round N、四步(当前一步加框)、questions N;题数只数当前 pattern 的', async () => {
    const w = await mountIt({ p: progress(1) })
    const nav = w.get('[data-testid="flow-nav"]')
    expect(nav.find('[data-testid="pattern-group"] .key').exists()).toBe(false)
    expect(w.get('[data-testid="top-pattern-name"]').text()).toBe('p')
    expect(steps(w)).toEqual(['look(you)', 'ask(skill)', 'answer(you)questions 2', 'revise(skill)'])
    expect(current(w)).toEqual(['look'])
    expect(step(w, 'look').attributes('aria-current')).toBe('step')
    expect(step(w, 'ask').attributes('aria-current')).toBeUndefined()
    // look 在一轮外面;一轮那一段从第几轮开始,还没开的写 next
    expect(parts(w)).toEqual([['look', 'true', 'look(you)'],
                              ['round', 'false', 'next round 5ask(skill)→answer(you)questions 2→revise(skill)']])
  })

  it('round N:后端没列的 pattern、没选 pattern 按 1;列了却不带 ordinal 不写数字', async () => {
    const w = await mountIt({ other: progress(1) })
    expect(w.get('[data-testid="flow-round"]').text()).toBe('next round 1')
    setActivePinia(createPinia())
    const w2 = await mountIt({}, null)
    expect(w2.get('[data-testid="flow-round"]').text()).toBe('next round 1')
    expect(steps(w2)[2]).toBe('answer(you)questions 0')
    setActivePinia(createPinia())
    const w3 = await mountIt({ p: progress(3, { ordinal: undefined }) })
    expect(w3.get('[data-testid="flow-round"]').text()).toBe('round')
    expect(current(w3)).toEqual(['answer'])
  })

  it('各步写进去后当前一步跟着走,该谁不变', async () => {
    for (const [n, name] of [[2, 'ask'], [3, 'answer'], [4, 'revise']] as const) {
      setActivePinia(createPinia())
      const w = await mountIt({ p: progress(n) })
      expect(current(w)).toEqual([name])
      expect(steps(w)).toEqual(['look(you)', 'ask(skill)', 'answer(you)questions 2', 'revise(skill)'])
      expect(parts(w).map((p: string[]) => p.slice(0, 2))).toEqual([['look', 'false'], ['round', 'true']])
      expect(w.get('[data-testid="flow-round"]').text()).toBe('round 5')
      expect(w.get('[data-testid="next-group"]').attributes('data-step')).toBe(String(n))
    }
  })

  it('第 2 步在等他对工具修改回话:ask 写 you,悬停一句两版写在等他回话;回了话回到 skill', async () => {
    const w = await mountIt({ p: progress(2, { round: null, waiting: 'pc-20261214T102100.000Z' }) })
    expect(current(w)).toEqual(['ask'])
    expect(steps(w)[1]).toBe('ask(you)')
    const ask = step(w, 'ask')
    expect(ask.attributes('title')).toBe('ask(you): annotation-round is waiting for your reply in the session '
                                         + 'about the tool fixes; click to see the whole description')
    setTipLang('zh')
    await flushPromises()
    expect(ask.attributes('title')).toBe('ask(you)：annotation-round 在会话里等你对工具修改回话；点一下看完整说明')
    vi.mocked(api.getProgress).mockResolvedValue({ patterns: { p: progress(2, { round: null, waiting: null }) } } as any)
    window.dispatchEvent(new Event('focus'))
    await flushPromises()
    expect(steps(w)[1]).toBe('ask(skill)')
    expect(ask.attributes('title')).toBe('ask(skill)：annotation-round 在出题；点一下看完整说明')
  })

  it('每步的悬停只一句(步名、该谁、做什么),中英两版;后端报的问题只接在当前一步末尾', async () => {
    const note = { en: 'the step record x cannot be read', zh: '步记录 x 读不出' }
    const w = await mountIt({ p: progress(3, { problems: ['步记录 x 读不出'], problems_bi: [note] }) })
    const answer = step(w, 'answer')
    expect(answer.attributes('title')).toBe('answer(you): answer the questions on the questions page; click to see '
                                            + 'the whole description\nNote: the step record x cannot be read')
    expect(step(w, 'look').attributes('title')).toBe('look(you): between rounds; look at the new version of the app on the charts; '
                                                     + 'click to see the whole description')
    expect(step(w, 'revise').attributes('title')).toBe('revise(skill): annotation-round is revising; click to '
                                                       + 'see the whole description')
    expect(w.get('[data-testid="next-open"]').attributes('title')).toMatch(/^questions of this pattern waiting for your answer; click/)
    expect(w.get('[data-testid="flow-round"]').attributes('title')).toMatch(/^round 5: in progress; a round runs from ask to revise/)
    expect(w.get('[data-testid="flow-caret"]').attributes('title')).toMatch(/^click anywhere from look to here to open a panel/)
    expect(w.get('[data-testid="top-pattern-button"]').attributes('title'))
      .toBe('p\nthe current pattern; it decides three things: new samples go to it, the round and steps next to it are '
            + 'about it, compare / app use its app')
    setTipLang('zh')
    await flushPromises()
    expect(answer.attributes('title')).toBe('answer(you)：在 questions 页答题；点一下看完整说明\n注意：步记录 x 读不出')
    expect(step(w, 'look').attributes('title')).toBe('look(you)：两轮之间；在图上看 app 的新一版；点一下看完整说明')
    expect(w.get('[data-testid="next-open"]').attributes('title')).toBe('这个 pattern 还没答的题；点它打开左栏 questions 页')
    expect(w.get('[data-testid="flow-round"]').attributes('title')).toMatch(/^round 5：正在走；一轮从 ask 到 revise/)
    expect(w.get('[data-testid="flow-caret"]').attributes('title')).toMatch(/^点 look 到这里这一段的任何地方，往下打开一个面板/)
    expect(w.get('[data-testid="top-pattern-button"]').attributes('title'))
      .toBe('p\n当前 pattern，管三样：新放的 sample 归它，旁边的 round 和各步说的是它，compare / app 用它的 app')
  })

  it('tool_noted N 取顶层 fixes.fixing,tool_needs_you N 取 fixes.waiting,悬停分开说几处等他看图、几处等他定;为 0、旧后端没带的不显示', async () => {
    const it = (waits: string) => ({ source: 'said', text: 't', quote: null, cost: null, waits })
    const w = await mountIt({ p: progress(1) }, 'p', { fixes: { fixing: 1, waiting: 3 },
                                                       fix_items: { fixing: [], waiting: [it('look'), it('answer'), it('look')] } })
    const noted = w.get('[data-testid="flow-noted"]')
    const waiting = w.get('[data-testid="flow-waiting"]')
    expect([noted.text(), waiting.text()]).toEqual(['tool_noted1', 'tool_needs_you3'])
    expect(noted.attributes('title')).toMatch(/^tool_noted: problems of the annotation tool written down/)
    expect(waiting.attributes('title')).toBe('tool_needs_you: problems of the annotation tool waiting for you in the 「修标注工具」 window: 3'
      + '\n2 fixed, waiting for you to look at the screenshots\n1 waiting for you to say which way to change it')
    setTipLang('zh')
    await flushPromises()
    expect(noted.attributes('title')).toBe('tool_noted：记下、还没修好的标注工具毛病，在修或排着，改好了会挪到 tool_needs_you，等你看。又碰到哪里不对，在标注对话里直接说就行')
    expect(waiting.attributes('title')).toBe('tool_needs_you：标注工具有 3 处在「修标注工具」窗口里等你\n2 处改好了，等你看截图\n1 处有不止一种改法，等你定')
    setTipLang('en')
    setActivePinia(createPinia())
    const w2 = await mountIt({ p: progress(1) }, 'p', { fixes: { fixing: 0, waiting: 0 },
                                                        fixes_problems: ['x.bug：读不出'], fixes_problems_bi: [] })
    expect(w2.find('[data-testid="flow-noted"]').exists()).toBe(false)
    expect(w2.find('[data-testid="flow-waiting"]').exists()).toBe(false)
    setActivePinia(createPinia())
    const w3 = await mountIt({ p: progress(1) })
    expect(w3.find('[data-testid="flow-noted"]').exists()).toBe(false)
    expect(w3.find('[data-testid="flow-waiting"]').exists()).toBe(false)
  })

  it('page outdated:载入后第一次取到的 page_changed 之后变了才出现;一样、读不出、旧后端没带都不出;刷新(重新载入)后没了', async () => {
    const chip = (x: any) => x.find('[data-testid="notice-page"]')
    const again = async (top: object) => {
      vi.mocked(api.getProgress).mockResolvedValue({ patterns: {}, ...top } as any)
      window.dispatchEvent(new Event('focus'))
      await flushPromises()
    }
    const w = await mountIt({}, 'p')                               // 旧后端:没带
    await again({ page_changed: null })
    await again({ page_changed: 100.5 })                           // 第一次取到的:记下
    await again({ page_changed: 100.5 })
    await again({ page_changed: null })
    expect(chip(w).exists()).toBe(false)
    await again({ page_changed: 200.25 })
    expect(chip(w).text()).toBe('page outdated')
    expect(chip(w).attributes('title')).toBe('page outdated: the tool was changed after this page was opened; refresh the page to get the new version. '
      + 'If the browser asks first, something here is not saved yet: press Cancel and look for the box you left half-written')
    setTipLang('zh')
    await flushPromises()
    expect(chip(w).attributes('title')).toBe('page outdated：这个页面打开以后，工具又换过新的；刷新页面就是新的。要是浏览器先问一句，就是还有东西没存：'
      + '点取消，回去找写到一半的那格')
    setTipLang('en')
    await again({ page_changed: null })                            // 读不出当没变:不熄
    expect(chip(w).exists()).toBe(true)
    w.unmount()
    setActivePinia(createPinia())                                  // 重新载入
    const w2 = await mountIt({}, 'p', { page_changed: 200.25 })
    await again({ page_changed: 200.25 })
    expect(chip(w2).exists()).toBe(false)
  })

  it('页面看得见时每分钟重取一次,不等窗口重新拿到焦点;看不见时不取', async () => {
    vi.useFakeTimers()
    const seen = vi.spyOn(document, 'visibilityState', 'get').mockReturnValue('visible')
    try {
      const w = await mountIt({ p: progress(1) })
      expect(w.find('[data-testid="flow-waiting"]').exists()).toBe(false)
      vi.mocked(api.getProgress).mockResolvedValue({ patterns: { p: progress(1) }, fixes: { fixing: 0, waiting: 1 } } as any)
      await vi.advanceTimersByTimeAsync(POLL_MS)
      await flushPromises()
      expect(w.get('[data-testid="flow-waiting"]').text()).toBe('tool_needs_you1')
      expect(api.getProgress).toHaveBeenCalledTimes(2)
      seen.mockReturnValue('hidden')
      await vi.advanceTimersByTimeAsync(3 * POLL_MS)
      expect(api.getProgress).toHaveBeenCalledTimes(2)
    } finally {
      useProgressStore().$dispose()
      seen.mockRestore()
      vi.useRealTimers()
    }
  })

  it('点 questions N:左栏收着先展开,切到 questions 页,要求滚一次;再点再滚一次', async () => {
    const w = await mountIt({ p: progress(1) })
    const panels = usePanelsStore()
    const finder = useFinderStore()
    panels.leftCollapsed = true
    const before = finder.questionsJump
    await w.get('[data-testid="next-open"]').trigger('click')
    expect(panels.leftCollapsed).toBe(false)
    expect(finder.tab).toBe('questions')
    expect(finder.questionsJump).toBe(before + 1)
    await w.get('[data-testid="next-open"]').trigger('click')
    expect(finder.questionsJump).toBe(before + 2)
  })

  it('走到 answer 那步不自动切页签:左栏停在原来那页(正在 rally 里翻图的人不被打断),只在点 questions N 时切', async () => {
    const w = await mountIt({ p: progress(1) })
    const finder = useFinderStore()
    finder.setTab('rally')
    vi.mocked(api.getProgress).mockResolvedValue({ patterns: { p: progress(3) } } as any)
    window.dispatchEvent(new Event('focus'))
    await flushPromises()
    expect(current(w)).toEqual(['answer'])
    expect(finder.tab).toBe('rally')
  })

  it('还没取到进度:只有 pattern 下拉和 questions N(题数不靠进度)', async () => {
    vi.mocked(api.getProgress).mockReturnValue(new Promise(() => {}))
    useAnnotationStore().currentPattern = 'p'
    useQuestionsStore().all = [q('q-pc-1', 'p'), q('q-pc-2', 'other')]
    const w = mount(TopBar)
    await flushPromises()
    expect(w.get('[data-testid="next-open"]').text()).toBe('questions 1')
    expect(w.find('[data-testid="flow-step"]').exists()).toBe(false)
    expect(w.find('[data-testid="next-status"]').exists()).toBe(false)
    expect(w.find('[data-testid="flow-round"]').exists()).toBe(false)
  })

  it('取失败:各步的位置写 load_failed,questions N 照常能点;窗口重新拿到焦点时重取', async () => {
    vi.mocked(api.getProgress).mockRejectedValue(new Error('boom'))
    useAnnotationStore().currentPattern = 'p'
    useQuestionsStore().all = [q('q-pc-1', 'p')]
    const w = mount(TopBar)
    await flushPromises()
    expect(w.get('[data-testid="next-status"]').text()).toBe('load_failed')
    expect(w.get('[data-testid="next-status"]').attributes('title')).toMatch(/^could not fetch which step/)
    expect(w.find('[data-testid="flow-step"]').exists()).toBe(false)
    expect(w.find('[data-testid="flow-round"]').exists()).toBe(false)
    expect(w.get('[data-testid="next-open"]').text()).toBe('questions 1')
    await w.get('[data-testid="next-open"]').trigger('click')
    expect(useFinderStore().tab).toBe('questions')
    setTipLang('zh')
    await flushPromises()
    expect(w.get('[data-testid="next-status"]').attributes('title')).toBe('没取到这一轮走到哪一步；窗口重新拿到焦点时再取')
    vi.mocked(api.getProgress).mockResolvedValue({ patterns: { p: progress(3) } } as any)
    window.dispatchEvent(new Event('focus'))
    await flushPromises()
    expect(current(w)).toEqual(['answer'])
    expect(w.find('[data-testid="next-status"]').exists()).toBe(false)
  })

  it('流程面板开着时重取失败:面板随导航那一段一起没了,弹层开关跟着关;下一次点击照常落下去,不被吞', async () => {
    const w = await mountIt({ p: progress(3) })
    await w.get('[data-testid="flow-caret"]').trigger('click')
    expect(w.find('[data-testid="flow-pop"]').exists()).toBe(true)
    expect(usePopoverStore().current).toBe('flow')
    vi.mocked(api.getProgress).mockRejectedValue(new Error('boom'))
    window.dispatchEvent(new Event('focus'))                     // 窗口重新拿到焦点时重取,取失败
    await flushPromises()
    expect(w.find('[data-testid="flow-opener"]').exists()).toBe(false)
    expect(w.find('[data-testid="flow-pop"]').exists()).toBe(false)
    expect(w.get('[data-testid="next-status"]').text()).toBe('load_failed')
    expect(usePopoverStore().current).toBeNull()
    // 下一次点 questions N(一次完整的点击:按下、松开、点击):照常跳到 questions 页。弹层开关若还记着面板开着,
    // 这一下按在「面板和开关之外」(两者都已不在),会被当成点外面吞掉,什么都不发生
    const btn = w.get('[data-testid="next-open"]').element
    for (const type of ['pointerdown', 'mousedown', 'pointerup', 'mouseup', 'click']) {
      btn.dispatchEvent(new Event(type, { bubbles: true, cancelable: true }))
    }
    expect(useFinderStore().tab).toBe('questions')
    w.unmount()
  })
})

describe('页头 · 通知区 other', () => {
  beforeEach(() => { setActivePinia(createPinia()); setTipLang('en'); vi.clearAllMocks(); document.body.innerHTML = '' })

  it('别的 pattern 在第 1 步时不出;不在第 1 步时出 other <名字> <步名> ▾,名字浅灰底;导航仍只说当前 pattern', async () => {
    const w = await mountIt({ p: progress(1), other: progress(1) })
    expect(w.find('[data-testid="notice-other"]').exists()).toBe(false)
    setActivePinia(createPinia())
    const w2 = await mountIt({ p: progress(1), other: progress(3) })
    const chip = w2.get('[data-testid="notice-other-chip"]')
    expect(chip.text()).toBe('other other answer ▾')
    expect(chip.get('.nm-user').text()).toBe('other')
    expect(current(w2)).toEqual(['look'])
    expect(steps(w2)[2]).toBe('answer(you)questions 2')
    expect(chip.attributes('title')).toMatch(/^other: another pattern has a round going/)
    setTipLang('zh')
    await flushPromises()
    expect(chip.attributes('title')).toMatch(/^other：别的 pattern 有轮在走/)
  })

  it('当前 pattern 也有轮在走时照样出;点开只列出来、写那句话(随 tip 的语言),不切 pattern', async () => {
    const w = await mountIt({ p: progress(2), b: progress(4), a: progress(2, { waiting: 'x' }), c: progress(1) })
    const chip = w.get('[data-testid="notice-other-chip"]')
    expect(chip.text()).toBe('other a ask ▾')
    await chip.trigger('click')
    const rows = w.findAll('[data-testid="notice-other-row"]')
    expect(rows.map(r => r.text())).toEqual(['aask(you)', 'brevise(skill)'])
    expect(w.get('[data-testid="notice-other-say"]').text()).toBe('switch to it to see the whole of it')
    setTipLang('zh')
    await flushPromises()
    expect(w.get('[data-testid="notice-other-say"]').text()).toBe('切到它才看得到它的全貌')
    expect(useAnnotationStore().currentPattern).toBe('p')
    expect(current(w)).toEqual(['ask'])
  })

  it('合成的 notices N 下拉里那一节:头一行同小块上的字,名字照样浅灰底', async () => {
    await mountIt({ p: progress(1), other: progress(4) })
    expect(useProgressStore().others.map(o => o.pattern)).toEqual(['other'])
    const d = mount(NoticeDetail, { props: { kind: 'other', tid: 'notice-other',
                                             head: { kind: 'other', count: null, name: 'other', value: 'revise' } } })
    expect(d.get('.dline .key').text()).toBe('other other revise')
    expect(d.get('.dline .key .nm-user').text()).toBe('other')
    expect(d.findAll('[data-testid="notice-other-row"]').map(r => r.text())).toEqual(['otherrevise(skill)'])
  })

  it('扫描块不出', async () => {
    const w = await mountIt({ other: progress(3) })
    expect(w.find('[data-testid="notice-other"]').exists()).toBe(true)
    await w.get('[data-testid="mode-scan"]').trigger('click')
    await flushPromises()
    expect(w.find('[data-testid="notice-other"]').exists()).toBe(false)
    expect(w.find('[data-testid="flow-nav"]').exists()).toBe(false)
  })
})

describe('flowNav、otherRounds', () => {
  it('各步的名字与该谁;每一步的悬停只一句,完整说明(STEP_TEXT)给面板', () => {
    expect(Object.values(STEPS)).toEqual([
      { name: 'look', who: 'you' }, { name: 'ask', who: 'skill' }, { name: 'answer', who: 'you' },
      { name: 'revise', who: 'skill' }])
    for (const n of [1, 2, 3, 4] as const) {
      const nav = flowNav(progress(n) as any, 5)
      expect(nav.open).toBe(5)
      expect(nav.step).toBe(n)
      expect(nav.steps.filter(s => s.current).map(s => s.no)).toEqual([n])
      for (const s of nav.steps) {
        expect(s.tip.zh).toMatch(new RegExp(`^${s.name}\\(${s.who}\\)：[^\n。]+；点一下看完整说明$`))
        expect(s.tip.en).toMatch(new RegExp(`^${s.name}\\(${s.who}\\): [^\n]+; click to see the whole description$`))
        expect(s.text).toBe(STEP_TEXT[s.no])
      }
    }
    expect(flowNav(undefined, 0)).toMatchObject({ step: 1, ordinal: 1, inRound: false, noted: 0 })
  })

  it('一轮那一段开头的字与悬停:两轮之间写 next、说怎么开;在走的写从哪到哪', () => {
    const between = flowNav(progress(1) as any, 0), going = flowNav(progress(2) as any, 0)
    expect([roundLabel(between), roundLabel(going)]).toEqual(['next round 5', 'round 5'])
    expect(roundLabelTip(between).en).toMatch(/^next round 5: not started; say "new round" in the session to start it\./)
    expect(roundLabelTip(between).zh).toMatch(/^next round 5：还没开始；在会话里说一句「新一轮」就开始。/)
    expect(roundLabelTip(going).zh).toMatch(/^round 5：正在走；/)
  })

  it('waiting 只在第 2 步改 ask 的该谁;旧后端没有这个字段按不在等算', () => {
    const wait = { waiting: 'pc-20261214T102100.000Z' }
    expect(flowNav(progress(2, wait) as any, 0).steps[1]).toMatchObject({ name: 'ask', who: 'you', current: true })
    for (const n of [1, 3, 4] as const) {
      const nav = flowNav(progress(n, wait) as any, 0)
      expect(nav.steps.map(s => s.who)).toEqual(['you', 'skill', 'you', 'skill'])
      expect(nav.steps.map(s => s.tip)).toEqual(flowNav(progress(n) as any, 0).steps.map(s => s.tip))
      expect(nav.steps.map(s => s.text)).toEqual(flowNav(progress(n) as any, 0).steps.map(s => s.text))
    }
    expect(flowNav(progress(2, wait) as any, 0).steps[1].text).toBe(WAITING_TEXT)
    const old = { step: 2, round: null, last: null, problems: [], problems_bi: [] }
    expect(flowNav(old as any, 0).steps[1].who).toBe('skill')
    expect(flowNav(old as any, 0).ordinal).toBeNull()
  })

  it('noted、toolWaiting:照搬后端的 fixing、waiting,没有当 0', () => {
    expect(flowNav(progress(1) as any, 0, { fixing: 2, waiting: 3 })).toMatchObject({ noted: 2, toolWaiting: 3 })
    expect(flowNav(progress(1) as any, 0, { fixing: 2 })).toMatchObject({ noted: 2, toolWaiting: 0 })
    expect(flowNav(progress(1) as any, 0, null)).toMatchObject({ noted: 0, toolWaiting: 0 })
  })

  it('otherRounds:当前以外、不在第 1 步的,按名字排;等回话的 ask 该 you', () => {
    const all = { b: progress(2), a: progress(4), c: progress(1), d: progress(2, { waiting: 'x' }) } as any
    expect(otherRounds('b', all)).toEqual([
      { pattern: 'a', step: 4, name: 'revise', who: 'skill' }, { pattern: 'd', step: 2, name: 'ask', who: 'you' }])
    expect(otherRounds(null, all).map(o => o.pattern)).toEqual(['a', 'b', 'd'])
    expect(otherRounds('c', { c: progress(1) } as any)).toEqual([])
  })
})
