// 流程面板(components/FlowPanel.vue,开关在 components/FlowNav.vue;面板的数是 annotate/progress.ts 的 flowNumbers):
// - 面板的数:照 2026-12-16 真数据造的夹具(new_step 共 58 道题,45 道逐天题带 round 2026-12-11-1,13 道不带;停在 look,
//   numbers_round 是第 4 轮)——面板写第 4 轮的 45 道与两轮之间那一行的 13 道;答没答同 openQuestions 的判法(标注里的
//   作答、对话里答过的、逐天题在页面上对那一天说过的),别的 pattern 同名的轮不算;三行的 open 加起来是 questions N;
// - 更早几轮摆的、还没答的题另起一行 earlier;numbers_round 为 null(一轮都没走过、后端没列、旧后端)只有两轮之间那一行;
// - changed 为 null 时的悬停:开着的这一轮写还没交还,已经交还的上一轮(含第 2 步还没定格时)写交还时没存、列出几种;
//   有数时说它是什么;
// - 点导航(pattern 下拉、questions N 之外)开关面板;steps 节四步的完整说明来自 STEP_TEXT / WAITING_TEXT,末尾是
//   OTHER_WAYS;answer 那行的 questions 和导航上的一样跳到左栏 questions 页,并收起面板;fixes 节两个数与各是哪几条,悬停写
//   收什么进来、哪种改动先问他;
// - 中英两版各断言一次。
import { describe, it, expect, beforeEach, vi } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import { setActivePinia, createPinia } from 'pinia'
import TopBar from '../../src/components/TopBar.vue'
import { useAnnotationStore } from '../../src/stores/annotation'
import { useQuestionsStore } from '../../src/stores/questions'
import { useFinderStore } from '../../src/stores/finder'
import { usePopoverStore } from '../../src/stores/popovers'
import { setTipLang, tipText } from '../../src/i18n/tipText'
import {
  DONE_LABEL, OTHER_WAYS, STEP_TEXT, WAITING_TEXT, changedTip, flowNumbers, type StepText,
} from '../../src/annotate/progress'
import { openQuestions, type Question } from '../../src/annotate/questions'
import type { AnnState } from '../../src/annotate/model'
import * as api from '../../src/api'

vi.mock('../../src/api', () => ({
  getSymbols: vi.fn(() => Promise.resolve([])),
  getProgress: vi.fn(() => Promise.resolve({ patterns: {} })),
  getQuestions: vi.fn(() => Promise.resolve({ questions: [], chat_answers: [], problems: [], problems_bi: [] })),
}))

const P = 'new_step'
const R4 = '2026-12-11-1'
const base = (id: string, pattern = P) =>
  ({ schema: 1, id, pattern, created: '2026-12-15T10:00:00Z', machine: 'pc', rank: 1 })
const day = (i: number, round: string | undefined = R4, pattern = P): Question => ({
  ...base(`q-pc-${i}`, pattern), type: 'day', round, symbol: 'AAA', date: `2025-03-${String(i % 28 + 1).padStart(2, '0')}`,
  feedback: `f-pc-${i}`, marked: ['2025-03-01', '2025-03-02'], lines: [{ body: '还带着' }],
} as Question)
const buy = (i: number): Question => ({ ...base(`q-pc-${i}`), type: 'buy', symbol: 'BBB', date: '2025-04-01', unannotated: false } as Question)
const choice = (i: number, type: string): Question => ({
  ...base(`q-pc-${i}`), type, topic: '读法', text: '算不算？', options: ['算', '不算'], recommendation: 'a',
} as Question)
const draft = (i: number): Question => ({ ...base(`q-pc-${i}`), type: 'draft', topic: '定义', parts: [] } as Question)

/** 2026-12-16 的 new_step:45 道逐天题带第 4 轮的 round(q-pc-1 … 45),13 道两轮之间摆的不带 round(4 道该不该买、
 *  9 道选择题与起草题,q-pc-46 … 58);另有别的 pattern 同名轮的 3 道,不该数进来。 */
function realQuestions(): Question[] {
  const between = [buy(46), buy(47), buy(48), buy(49), choice(50, 'escalation'), choice(51, 'escalation'),
                   choice(52, 'escalation'), choice(53, 'reading'), choice(54, 'reading'), choice(55, 'cap'), draft(56),
                   choice(57, 'collision'), choice(58, 'supersession')]
  return [...Array.from({ length: 45 }, (_, i) => day(i + 1)), ...between, day(1, R4, 'other'), day(2, R4, 'other'),
          day(3, R4, 'other')]
}
/** 第 4 轮答了 41 道:30 道在页面上答(回答记录带题号),10 道在对话里答,1 道没带题号、在页面上对那一天说过还算;
 *  q-pc-42 那条回答记录是「不对」(撤回),不算答了。两轮之间答了 8 道:3 道该不该买(题带出的作答)、4 道选择题
 *  (回答记录)、1 道在对话里答。 */
function realAnswers(): { state: AnnState; chat: Set<string> } {
  const key = (id: string) => `${P}\u0000${id}`
  const replies = [
    ...Array.from({ length: 30 }, (_, i) => ({ id: `r-pc-${i}`, pattern: P, question: `q-pc-${i + 1}`, value: 'upheld' as const })),
    { id: 'r-pc-30', pattern: P, question: null, value: 'cleared' as const, feedback: 'f-pc-41', date: '2025-03-14' },
    { id: 'r-pc-31', pattern: P, question: 'q-pc-42', value: 'wrong' as const },
    ...[50, 51, 53, 55].map(n => ({ id: `r-pc-${n}`, pattern: P, question: `q-pc-${n}`, value: 'choice' as const, option: 'a' as const })),
  ]
  const feedback = [46, 47, 48].map(n => ({ id: `f-pc-a${n}`, pattern: P, source: 'asked', question: `q-pc-${n}`, answer: 'pos' }))
  const state = { machine: 'pc', data_fingerprint: null, features: [], patterns: [], replies,
                  charts: [{ symbol: 'BBB', boxes: [], samples: [], feedback }] } as unknown as AnnState
  const chat = new Set([...[31, 32, 33, 34, 35, 36, 37, 38, 39, 40].map(n => key(`q-pc-${n}`)), key('q-pc-56')])
  return { state, chat }
}
/** 停在 look(没有开着的轮),第 5 轮即将开,面板说第 4 轮(旧流程走完的,没存改了几处) */
const atLook = { step: 1, round: null, last: null, ordinal: 5, numbers_round: R4, numbers_ordinal: 4, changed: null,
                 problems: [], problems_bi: [] }

describe('面板的数(flowNumbers)', () => {
  it('2026-12-16 真数据:第 4 轮 45 道、答 41、剩 4;两轮之间 13 道、剩 5;别的 pattern 同名的轮不算;剩的加起来是 questions N', () => {
    const all = realQuestions()
    const { state, chat } = realAnswers()
    const shown = openQuestions(all, state, chat)
    expect(all.filter(q => q.pattern === P)).toHaveLength(58)
    const n = flowNumbers(atLook as any, P, all, shown)
    expect(n.round).toEqual({ round: R4, ordinal: 4, asked: 45, answered: 41, open: 4, changed: null, handedBack: true })
    expect(n.between).toEqual({ asked: 13, open: 5 })
    expect(n.earlier).toBe(0)
    expect(n.round!.open + n.between.open + n.earlier).toBe(shown.filter(q => q.pattern === P).length)
  })

  it('更早几轮摆的、还没答的题另数 earlier,剩的加起来仍是 questions N', () => {
    const all = [...realQuestions(), day(60, '2026-11-19-1'), day(61, '2026-11-19-1')]
    const { state, chat } = realAnswers()
    const shown = openQuestions(all, state, chat)
    const n = flowNumbers({ ...atLook, step: 3, round: '2026-12-17-1', ordinal: 5, numbers_round: '2026-12-17-1',
                            numbers_ordinal: 5 } as any, P, all, shown)
    expect(n.round).toMatchObject({ round: '2026-12-17-1', ordinal: 5, asked: 0, open: 0, handedBack: false })
    expect(n.earlier).toBe(4 + 2)
    expect(n.round!.open + n.between.open + n.earlier).toBe(shown.filter(q => q.pattern === P).length)
  })

  it('numbers_round 为 null(一轮都没走过)、后端没列、旧后端没带、没选 pattern:只有两轮之间那一行', () => {
    const all = realQuestions().filter(q => !q.round)
    for (const prog of [{ ...atLook, numbers_round: null, numbers_ordinal: null, ordinal: 1 }, undefined,
                        { step: 1, round: null, last: null, problems: [], problems_bi: [] }]) {
      const n = flowNumbers(prog as any, P, all, all)
      expect(n.round).toBeNull()
      expect(n.between).toEqual({ asked: 13, open: 13 })
    }
    expect(flowNumbers(undefined, null, all, all)).toEqual({ round: null, between: { asked: 0, open: 0 }, earlier: 0 })
  })

  it('changed 为 null:开着的这一轮写还没交还;已经交还的上一轮(停在 look、第 2 步还没定格)写交还时没存并列出几种', () => {
    const open = flowNumbers({ ...atLook, step: 3, round: R4, ordinal: 4 } as any, P, [], []).round!
    const look = flowNumbers(atLook as any, P, [], []).round!
    const asking = flowNumbers({ ...atLook, step: 2, waiting: null } as any, P, [], []).round!
    expect(open.handedBack).toBe(false)
    expect([look.handedBack, asking.handedBack]).toEqual([true, true])
    setTipLang('en')
    expect(tipText(changedTip(open))).toBe('changed: null — this round has not been handed back yet')
    for (const r of [look, asking]) {
      expect(tipText(changedTip(r))).toBe(
        'changed: null — no such count was saved when this round was handed back. That happens to: rounds of the old '
        + 'flow; the first round of a new pattern (there was no app yet when it was frozen, so no earlier version to '
        + 'compare with); rounds ended early; rounds handed back with code that does not save this count yet (e.g. on '
        + 'the machine whose code has not been updated)')
    }
    setTipLang('zh')
    expect(tipText(changedTip(open))).toBe('changed：null——这一轮还没交还')
    expect(tipText(changedTip(look))).toBe(
      'changed：null——这一轮交还时没存这个数。会这样的有：旧流程的轮；新 pattern 的第一轮（定格时还没有 app，没有上一版'
      + '可比）；提前结束的轮；用还不存这个数的代码交还的轮（比如在还没更新代码的那台机器上）')
    const saved = flowNumbers({ ...atLook, changed: 3 } as any, P, [], []).round!
    expect(saved.changed).toBe(3)
    expect(tipText(changedTip(saved))).toBe('changed：这一版里你的 feedback 状态变了几条，就是交还时会话说的那个数')
    setTipLang('en')
    expect(tipText(changedTip(saved))).toMatch(/^changed: how many of your feedback changed state in this version/)
  })
})

/** 面板 steps 节一行说明的全文(从 STEP_TEXT / WAITING_TEXT 拼:分段之间是 questions 按钮) */
const fullText = (t: StepText) => t.does.map(d => tipText(d)).join('questions') + tipText(DONE_LABEL) + tipText(t.done)

describe('页头 · 流程面板', () => {
  beforeEach(() => { setActivePinia(createPinia()); setTipLang('en'); vi.clearAllMocks(); document.body.innerHTML = '' })

  async function mountIt(progress: object = atLook, top: object = { fixes: { fixing: 1, to_merge: 0 } }) {
    vi.mocked(api.getProgress).mockResolvedValue({ patterns: { [P]: progress }, ...top } as any)
    vi.mocked(api.getQuestions).mockResolvedValue({
      questions: realQuestions(), problems: [], problems_bi: [],
      chat_answers: Array.from({ length: 41 }, (_, i) => ({ pattern: P, question: `q-pc-${i + 1}` })),
    } as any)
    useAnnotationStore().currentPattern = P
    await useQuestionsStore().refresh()
    const w = mount(TopBar, { attachTo: document.body })
    await flushPromises()
    return w
  }
  const panel = (w: any) => w.find('[data-testid="flow-panel"]')
  const rowText = (w: any, name: string) => w.get(`[data-testid="flow-panel-step"][data-name="${name}"]`).text()

  it('点导航(round、某一步、▾)开关面板;点 pattern 下拉、questions N 不开', async () => {
    const w = await mountIt()
    expect(panel(w).exists()).toBe(false)
    await w.get('[data-testid="flow-round"]').trigger('click')
    expect(panel(w).exists()).toBe(true)
    expect(w.get('[data-testid="flow-opener"]').attributes('aria-expanded')).toBe('true')
    await w.get('[data-testid="flow-step"][data-name="ask"]').trigger('click')
    expect(panel(w).exists()).toBe(false)
    await w.get('[data-testid="flow-caret"]').trigger('click')
    expect(panel(w).exists()).toBe(true)
    await w.get('[data-testid="flow-caret"]').trigger('click')
    expect(panel(w).exists()).toBe(false)

    await w.get('[data-testid="top-pattern-button"]').trigger('click')
    expect(panel(w).exists()).toBe(false)
    await w.get('[data-testid="next-open"]').trigger('click')
    expect(panel(w).exists()).toBe(false)
    expect(useFinderStore().tab).toBe('questions')
  })

  it('steps:四步各一行(步名、该谁、完整说明来自 STEP_TEXT),当前一步加框,末尾是 OTHER_WAYS;中英两版', async () => {
    const w = await mountIt()
    await w.get('[data-testid="flow-caret"]').trigger('click')
    const rows = w.findAll('[data-testid="flow-panel-step"]')
    expect(rows.map((r: any) => r.attributes('data-name'))).toEqual(['look', 'ask', 'answer', 'revise'])
    expect(rows.map((r: any) => r.attributes('data-current'))).toEqual(['true', 'false', 'false', 'false'])
    for (const lang of ['en', 'zh'] as const) {
      setTipLang(lang)
      await flushPromises()
      expect(rowText(w, 'look')).toBe(`lookyou${fullText(STEP_TEXT[1])}`)
      expect(rowText(w, 'ask')).toBe(`askskill${fullText(STEP_TEXT[2])}`)
      expect(rowText(w, 'answer')).toBe(`answeryou${fullText(STEP_TEXT[3])}`)
      expect(rowText(w, 'revise')).toBe(`reviseskill${fullText(STEP_TEXT[4])}`)
      expect(w.get('[data-testid="flow-panel-ways"]').text()).toBe(tipText(OTHER_WAYS))
    }
    expect(rowText(w, 'answer')).toBe('answeryou在 questions 页答题，答多少你定。做完：在会话里说一句「答完了」；只答了一部分也可以说「先改吧」')
    expect(w.get('[data-testid="flow-panel-ways"]').text()).toMatch(/^还能做：skill 没问到的毛病你看见了 → 自己在图上写 feedback/)
    setTipLang('en')
    await flushPromises()
    expect(rowText(w, 'look')).toBe('lookyoulook at the new version of the app on the charts; questions still waiting can be '
                                    + 'answered any time on the questions page; marking the charts is optional.'
                                    + ' When done: to start the next round, say so in the session (e.g. "new round")')
  })

  it('第 2 步等他回话:ask 那行写 you,说明换成 WAITING_TEXT', async () => {
    const w = await mountIt({ ...atLook, step: 2, waiting: 'pc-20261214T102100.000Z' })
    await w.get('[data-testid="flow-caret"]').trigger('click')
    expect(rowText(w, 'ask')).toBe(`askyou${fullText(WAITING_TEXT)}`)
    expect(w.get('[data-testid="flow-panel-step"][data-name="ask"]').attributes('data-current')).toBe('true')
  })

  it('answer 那行的 questions 和导航上的一样跳到左栏 questions 页,并收起面板', async () => {
    const w = await mountIt()
    await w.get('[data-testid="flow-caret"]').trigger('click')
    const finder = useFinderStore()
    const before = finder.questionsJump
    await w.get('[data-testid="flow-panel-questions"]').trigger('click')
    expect(finder.tab).toBe('questions')
    expect(finder.questionsJump).toBe(before + 1)
    expect(panel(w).exists()).toBe(false)
    expect(usePopoverStore().current).toBeNull()
  })

  it('numbers:写第 4 轮的 45 道(答 41、剩 4、changed null)与两轮之间的 13 道(对话里只答了第 4 轮的);fixes 两个数为 0 也写', async () => {
    const w = await mountIt()
    await w.get('[data-testid="flow-caret"]').trigger('click')
    expect(w.get('[data-testid="flow-numbers-round"]').text()).toBe('round 4asked45answered41open4changednull')
    expect(w.get('[data-testid="flow-numbers-between"]').text()).toBe('betweenasked13open13')
    expect(w.find('[data-testid="flow-numbers-earlier"]').exists()).toBe(false)
    expect(w.get('[data-testid="flow-fixes"]').text()).toBe('fixing1to_merge0')
    // 剩的加起来是导航上 questions N 的 N
    expect(w.get('[data-testid="next-open"]').text()).toBe('questions 17')
    const changed = w.get('[data-testid="flow-changed"]')
    expect(changed.attributes('title')).toMatch(/^changed: null — no such count was saved when this round was handed back/)
    setTipLang('zh')
    await flushPromises()
    expect(changed.attributes('title')).toMatch(/^changed：null——这一轮交还时没存这个数/)
  })

  const item = (source: string, text: string, quote: string | null = null, cost: string | null = null) =>
    ({ source, text, quote, cost })
  const fixRows = (w: any) => w.findAll('[data-testid="flow-fix-item"]').map((r: any) => r.findAll('td').map((c: any) => c.text()))

  it('fixes:还在修的一条一行(来源、那句话),悬停写代价,没写代价的说没记;中英两版', async () => {
    const w = await mountIt(atLook, { fixes: { fixing: 2, to_merge: 0 }, fix_items: {
      fixing: [item('said', '现在我该干啥'), item('spotted', '为啥不一致？', null, '多问一句才知道')], to_merge: [] } })
    await w.get('[data-testid="flow-caret"]').trigger('click')
    expect(fixRows(w)).toEqual([['said', '现在我该干啥'], ['spotted', '为啥不一致？']])
    const tips = () => w.findAll('[data-testid="flow-fix-item"] .word').map((x: any) => x.attributes('title'))
    expect(tips()).toEqual(['cost: not recorded', 'cost: 多问一句才知道'])
    const source = w.get('[data-testid="flow-fix-item"][data-source="spotted"] .key')
    expect(source.attributes('title')).toMatch(/^spotted: you did not call it a problem/)
    // 看到没抱怨过的也列着会问「为什么收进来、修法谁定」:来源写为什么列、不一定改,节名写哪种先问他、都等他回「好」
    const section = w.findAll('.sec').find((x: any) => x.text() === 'fixes')!
    expect(source.attributes('title')).toMatch(/seemed to cost you extra effort, and left as it is if it turns out not to be a problem$/)
    expect(section.attributes('title')).toMatch(/asked first only about a change that would change what the tool does for you.*only after you reply "ok"$/)
    setTipLang('zh')
    await flushPromises()
    expect(tips()).toEqual(['代价：没记', '代价：多问一句才知道'])
    expect(source.attributes('title')).toMatch(/^spotted：你没说它是毛病.*让你多花了力气才列进来，查下来不是毛病就不改$/)
    expect(section.attributes('title')).toMatch(/会改变工具替你做的事、或改错了平时看不出的，先问你做不做；修好的都等你回「好」才合进来$/)
  })

  it('fixes:有待合的时行首多写是哪个数里的,待合的悬停先写它说的事;旧后端没带清单时只有两个数', async () => {
    const w = await mountIt(atLook, { fixes: { fixing: 1, to_merge: 1 }, fix_items: {
      fixing: [item('counted', '没答的题连着两轮涨')], to_merge: [item('said', '以后会说该谁', '我该干啥', '多问一句')] } })
    await w.get('[data-testid="flow-caret"]').trigger('click')
    expect(fixRows(w)).toEqual([['fixing', 'counted', '没答的题连着两轮涨'], ['to_merge', 'said', '以后会说该谁']])
    expect(w.get('[data-state="to_merge"] .word').attributes('title')).toBe('problem: 我该干啥\ncost: 多问一句')
    w.unmount()
    setActivePinia(createPinia())
    const old = await mountIt()
    await old.get('[data-testid="flow-caret"]').trigger('click')
    expect(old.get('[data-testid="flow-fixes"]').text()).toBe('fixing1to_merge0')
    expect(old.find('[data-testid="flow-fix-items"]').exists()).toBe(false)
  })

  it('numbers_round 为 null:只有两轮之间那一行', async () => {
    const w = await mountIt({ ...atLook, ordinal: 1, numbers_round: null, numbers_ordinal: null })
    await w.get('[data-testid="flow-caret"]').trigger('click')
    expect(w.find('[data-testid="flow-numbers-round"]').exists()).toBe(false)
    expect(w.get('[data-testid="flow-numbers-between"]').text()).toBe('betweenasked13open13')
  })
})
