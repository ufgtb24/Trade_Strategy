/**
 * 答题那一块(左栏 questions 页,components/QuestionList.vue)的状态:题从哪来、哪道开着、怎么答、刚答的怎么撤。
 * 题的形状、排法、作答存成什么是 annotate/questions.ts 的纯函数。
 *
 * - 题:GET /questions(会话侧脚本写进轮次目录的全部题,后端只读投影)。页面打开时取一次,窗口重新拿到焦点时再取
 *   (同 stores/appLink.ts 重读 mapping 的时机:会话摆完题,切回浏览器就看得到)。只在页面内存里,不写浏览器存储。
 * - 摆着的题(shown):还没有作答的,按 rank、摆题时刻、题号排;跨轮常驻:题只要没答就一直在,换一轮、刷新都在。
 *   作答取当前显示的标注(含还没存完的),答完立刻不再摆;撤回、另一台机器的作答同步来了,照标注重算。
 * - 开着的题(current):点一行就开它——贴着图的题落到它那张图上(compare、当前 pattern 换成题的 pattern、当前日竖线
 *   停在题问的那天,走直达链接同一条路 stores/directLinks.ts 的 openCompare),行下面摆开答题的那一格;落不了 compare
 *   的原因放在 landProblem,那一格里显示。不带图的选择题只摆开那一格,图不动。再点一次同一行收起。
 * - 答:先点答法——该不该买是 yes / no / other,选择题是它的一个选项(option,点的哪个在 draft.option),起草题是
 *   approve / reject,逐天题是 upheld / cleared(存成带反馈编号与日期的回答记录,不看图);都有 drop / later。no、other 再点这一天 / 这一族(缺省都不点,D4),可附一句;save 存。yes / no / other 要当前 app 在
 *   题问的那天买(ranges 由这张图眼下现算的结果取;那天不买、图还没落定时答不了,只能 drop、later);选择题的选项、
 *   起草题的 approve / reject 不看图,落不了图也答得了。存不了的原因见 problems。存了就关上这一格,作答记进 lastAnswer(那一页顶上一行 answered … undo,
 *   撤回 = 删掉那条记录,题又摆回来);再答一道就换成新的,刷新就没了。
 */
import { defineStore } from 'pinia'
import { computed, onScopeDispose, ref, shallowRef } from 'vue'
import { getQuestions } from '../api'
import { feedbackValue } from '../annotate/model'
import type { Bi } from '../i18n/tipText'
import type { OptionKey } from '../annotate/model'
import {
  FIRST_SCREEN, answerProblems, askedFeedback, buyRanges, chartOf, chatAnsweredKeys, isReplyChoice, openQuestions,
  questionKey, replyOf,
  type AnswerDraft, type AnswerProblem, type BuyRanges, type Question, type QuestionChoice, type QuestionScope,
} from '../annotate/questions'
import { useAnnotationStore } from './annotation'
import { useDirectLinkStore, type LinkProblem } from './directLinks'
import { useViewStore } from './view'

export type QuestionsStatus = 'idle' | 'loading' | 'ready' | 'load_failed'

/** 刚答的那一道:撤回要删的那条记录;option 是选择题点的选项键(其余为 null)。 */
export interface LastAnswer {
  kind: 'feedback' | 'reply'; id: string; question: Question; choice: QuestionChoice; option: OptionKey | null
}

const blank = (): AnswerDraft => ({ choice: null, option: null, scope: null, note: '' })

export const useQuestionsStore = defineStore('questions', () => {
  const view = useViewStore()
  const ann = useAnnotationStore()

  const all = shallowRef<Question[]>([])
  const chatAnswered = shallowRef<Set<string>>(new Set())
  const fileProblems = shallowRef<Bi[]>([])
  const status = ref<QuestionsStatus>('idle')
  const unfolded = ref(false)
  const currentKey = ref<string | null>(null)
  const draft = ref<AnswerDraft>(blank())
  const landProblem = ref<LinkProblem | null>(null)
  const lastAnswer = ref<LastAnswer | null>(null)

  let request = 0
  /** 取全部题;连着取时只认最后一次的结果。 */
  async function refresh(): Promise<void> {
    const mine = ++request
    if (status.value === 'idle') status.value = 'loading'
    try {
      const r = await getQuestions()
      if (mine !== request) return
      all.value = r.questions
      chatAnswered.value = chatAnsweredKeys(r.chat_answers)
      fileProblems.value = r.problems_bi
      status.value = 'ready'
    } catch {
      if (mine === request) status.value = 'load_failed'
    }
  }
  function onFocus() { void refresh() }
  window.addEventListener('focus', onFocus)
  onScopeDispose(() => window.removeEventListener('focus', onFocus))

  /** 还摆着的题(没作答的),排好。 */
  const shown = computed(() => openQuestions(all.value, ann.state, chatAnswered.value))
  /** 首屏摆开的几道与折起的几道(D3)。 */
  const folded = computed(() => (unfolded.value ? 0 : Math.max(0, shown.value.length - FIRST_SCREEN)))
  const visible = computed(() => (folded.value ? shown.value.slice(0, FIRST_SCREEN) : shown.value))
  /** 开着的那道(答完、被别处答了就不在了)。 */
  const current = computed(() => shown.value.find(q => questionKey(q.pattern, q.id) === currentKey.value) ?? null)
  /** q 是不是开着的那一道。 */
  const isCurrent = (q: Question): boolean => current.value !== null && questionKey(q.pattern, q.id) === currentKey.value

  /** 开一道题:摆开答题的那一格,贴着图的落到它那张图上;再点开着的那道就收起。 */
  async function select(q: Question): Promise<void> {
    const key = questionKey(q.pattern, q.id)
    if (currentKey.value === key) { currentKey.value = null; return }
    currentKey.value = key
    draft.value = blank()
    landProblem.value = null
    const chart = chartOf(q)
    if (!chart) return
    const problem = await useDirectLinkStore().openCompare({ kind: 'compare', symbol: chart.symbol, date: chart.date,
                                                             pattern: q.pattern })
    if (currentKey.value === key) landProblem.value = problem
  }

  /** 开着的那道该不该买的题在当前这张图上的范围;不是该不该买的题,或图还没落到它(不在 compare、不是这只股票或
   *  pattern、还没有现算结果)为 null。 */
  const ranges = computed<BuyRanges | null>(() => {
    const q = current.value
    const a = view.effectiveAnalysis
    if (!q || q.type !== 'buy' || !a || !view.comparing || view.symbol !== q.symbol
        || ann.currentPattern !== q.pattern) return null
    if (view.linkedRun?.symbol !== q.symbol) return null
    return buyRanges(a.hits, a.events, view.endNode, view.barDates, q.date, view.referenceNode)
  })
  /** 存不了的原因(那一格里标出来);没开着题为空。 */
  const problems = computed<AnswerProblem[]>(() => (current.value ? answerProblems(draft.value, ranges.value) : []))

  function choose(c: Exclude<QuestionChoice, 'option'>): void {
    const scope = c === 'no' || c === 'other' ? draft.value.scope : null
    draft.value = { ...draft.value, choice: c, option: null, scope }
  }
  /** 选择题点一个选项。 */
  function chooseOption(k: OptionKey): void { draft.value = { ...draft.value, choice: 'option', option: k, scope: null } }
  function setScope(s: QuestionScope): void { draft.value = { ...draft.value, scope: s } }
  function setNote(note: string): void { draft.value = { ...draft.value, note } }

  /** 存开着的那道题的作答:条件满足才存,存了关上那一格;返回存没存。 */
  function save(): boolean {
    const q = current.value
    if (!q || problems.value.length) return false
    const d = draft.value
    let rec: LastAnswer | null = null
    if (isReplyChoice(d.choice)) {
      const id = ann.saveAnswer('reply', id => ({ ...replyOf(q, d, id) }))
      if (id) rec = { kind: 'reply', id, question: q, choice: d.choice, option: d.option }
    } else if (q.type === 'buy') {
      const run = view.linkedRun
      const appVer = run?.scan.app_ver
      if (!run || !appVer || !ranges.value) return false
      const id = ann.saveAnswer('feedback', id => feedbackValue(q.symbol, askedFeedback(q, d, ranges.value!,
                                                                                      { id, app_id: run.app, app_ver: appVer })))
      if (id) rec = { kind: 'feedback', id, question: q, choice: d.choice!, option: null }
    }
    if (!rec) return false
    lastAnswer.value = rec
    currentKey.value = null
    draft.value = blank()
    return true
  }

  /** 撤回刚答的那一道(删掉那条记录,题又摆回来)。 */
  function undo(): void {
    const rec = lastAnswer.value
    if (!rec) return
    lastAnswer.value = null
    ann.deleteAnswer(rec.kind, rec.id)
  }
  function ackLast(): void { lastAnswer.value = null }

  return {
    all, fileProblems, status, isCurrent, unfolded, shown, visible, folded, current, draft, landProblem, lastAnswer, ranges, problems,
    refresh, select, choose, chooseOption, setScope, setNote, save, undo, ackLast,
  }
})
