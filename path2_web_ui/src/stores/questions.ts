/**
 * 答题那一块(左栏 questions 页,components/QuestionList.vue)的状态:题从哪来、哪道开着、怎么答、刚答的怎么撤。
 * 题的形状、排法、作答存成什么是 annotate/questions.ts 的纯函数。
 *
 * - 题:GET /questions(会话侧脚本写进轮次目录的全部题,后端只读投影)。页面打开时取一次,窗口重新拿到焦点时再取
 *   (同 stores/appLink.ts 重读 mapping 的时机:会话摆完题,切回浏览器就看得到)。他改了、删了反馈、样本、拨过的切法存好以后
 *   也取一次:题引的标注过没过时(outdatedOf)由后端比,要当场标出来。只在页面内存里,不写浏览器存储。
 * - 摆着的题(shown):还没有作答的,按 rank、摆题时刻、题号排;跨轮常驻:题只要没答就一直在,换一轮、刷新都在。
 *   作答取当前显示的标注(含还没存完的),答完立刻不再摆;撤回、另一台机器的作答同步来了,照标注重算。
 *   要他判的几条全过时的(他改了标注)收到底下 outdated 那一段(withdrawn),不算还摆着;正开着的那道等他收起再挪过去;
 *   他改回原样,题就回来。
 * - 开着的题(current):点一行就开它——贴着图的题落到它那张图上(compare、当前 pattern 换成题的 pattern、当前日竖线
 *   停在题问的那天,走直达链接同一条路 stores/directLinks.ts 的 openCompare),行下面摆开答题的那一格;落不了 compare
 *   的原因放在 landProblem,那一格里显示。不带图的选择题只摆开那一格,图不动。再点一次同一行收起。
 * - 答:先点答法——该不该买是 yes / no / other,选择题是它的一个选项(option,点的哪个在 draft.option),起草题是
 *   approve / reject,逐天题是 upheld / cleared(存成带反馈编号与日期的回答记录,不看图);都有 drop / later。no、other 再点这一天 / 这一族(缺省都不点,D4),可附一句;save 存。yes / no / other 要当前 app 在
 *   题问的那天买(ranges 由这张图眼下现算的结果取;那天不买、图还没落定时答不了,只能 drop、later);选择题的选项、
 *   起草题的 approve / reject 不看图,落不了图也答得了。存不了的原因见 problems。存了就关上这一格,作答记进 lastAnswer(那一页顶上一行 answered … undo,
 *   撤回 = 退回答之前的样子,没答过的题又摆回来);再答一道就换成新的,刷新就没了。
 * - 答过的题(answered):照样点得开(openAnswered 从顶上那一行开),草稿就是存着的作答;点另一个答法,不缺什么就当场存
 *   (缺范围、缺附话的补上那一样再存),附的话改了要点 save;存了题照开着。「不是」的反馈他在侧栏里写过、这一改会丢掉那些话的
 *   (loses),不当场存,点 save 才存。起草题已经写进定义的(written)不让改;逐天题的答案是他在对话里说的、或在反馈面板上
 *   改判的(dayElsewhere),只能在还算 / 不算之间改:那是他对那一天的判断,不是对这道题的,不能当成「不问了 / 先放着」抹掉。
 */
import { defineStore } from 'pinia'
import { computed, onScopeDispose, ref, shallowRef, watch } from 'vue'
import { getQuestions } from '../api'
import { feedbackValue, findFeedback } from '../annotate/model'
import type { Bi } from '../i18n/tipText'
import type { OptionKey } from '../annotate/model'
import {
  FIRST_SCREEN, UNSAVED_AT, answerProblems, askedFeedback, buyRanges, chatAnsweredKeys, draftOf, isDay, isReplyChoice, isRevised,
  isWritten, landingOf, losesWords, openQuestions, questionKey, replyOf, revisedFeedback, revisionProblems, sameAnswer, savedAnswers,
  type AnswerDraft, type AnswerProblem, type AnswerRecord, type BuyRanges, type ChatAnswer,
  type OutdatedQuestion, type Question, type QuestionChoice,
  type QuestionScope, type SavedAnswer,
} from '../annotate/questions'
import { useAnnotationStore } from './annotation'
import { useDirectLinkStore, type LinkProblem } from './directLinks'
import { useViewStore } from './view'

export type QuestionsStatus = 'idle' | 'loading' | 'ready' | 'load_failed'

/** 刚答(或刚改)的那一道:写下的那条记录;option 是选择题点的选项键(其余为 null);was 是答之前的作答(没答过为 null),
 *  before 是那时页面上的记录(没有为空),撤回时写回它们。 */
export interface LastAnswer {
  kind: 'feedback' | 'reply'; id: string; question: Question; choice: QuestionChoice; option: OptionKey | null
  was: SavedAnswer | null; before: AnswerRecord[]
}
/** 一道答过的题与它现在的作答。 */
export interface AnsweredQuestion { question: Question; saved: SavedAnswer }

const blank = (): AnswerDraft => ({ choice: null, option: null, scope: null, note: '' })

export const useQuestionsStore = defineStore('questions', () => {
  const view = useViewStore()
  const ann = useAnnotationStore()

  const all = shallowRef<Question[]>([])
  const chat = shallowRef<ChatAnswer[]>([])
  const chatAnswered = computed(() => chatAnsweredKeys(chat.value))
  const outdated = shallowRef<OutdatedQuestion[]>([])
  const fileProblems = shallowRef<Bi[]>([])
  const status = ref<QuestionsStatus>('idle')
  const unfolded = ref(false)
  const answeredOpen = ref(false)
  const withdrawnOpen = ref(false)
  /** 开着的时候才过时的那道:等他收起再挪走,不在他眼前消失。 */
  const heldKey = ref<string | null>(null)
  const currentKey = ref<string | null>(null)
  const draft = ref<AnswerDraft>(blank())
  const landProblem = ref<LinkProblem | null>(null)
  const lastAnswer = shallowRef<LastAnswer | null>(null)

  const keyOf = (q: Question): string => questionKey(q.pattern, q.id)

  let request = 0
  /** 取全部题;连着取时只认最后一次的结果。 */
  async function refresh(): Promise<void> {
    const mine = ++request
    if (status.value === 'idle') status.value = 'loading'
    try {
      const r = await getQuestions()
      if (mine !== request) return
      all.value = r.questions
      chat.value = r.chat_answers ?? []
      if (current.value && shown.value.includes(current.value)) heldKey.value = currentKey.value
      outdated.value = r.outdated ?? []
      fileProblems.value = r.problems_bi
      status.value = 'ready'
    } catch {
      if (mine === request) status.value = 'load_failed'
    }
  }
  function onFocus() { void refresh() }
  window.addEventListener('focus', onFocus)
  onScopeDispose(() => window.removeEventListener('focus', onFocus))

  // 他改了、删了反馈、样本或拨过的切法并且存好了:重取一次,引着它的题当场标出来
  watch(() => (ann.server?.revs ? JSON.stringify((['feedback', 'sample', 'annotated_cut'] as const).map(k => ann.server!.revs[k] ?? null)) : null),
        (_now, was) => { if (was !== null) void refresh() })

  /** 题 q 引的标注里有他后来改过、删过的:哪几条、改成了什么(没有为 null)。 */
  const outdatedOf = (q: Question): OutdatedQuestion | null =>
    outdated.value.find(x => x.pattern === q.pattern && x.question === q.id) ?? null
  const unanswered = computed(() => openQuestions(all.value, ann.state, chatAnswered.value))
  const isWithdrawn = (q: Question): boolean => !!outdatedOf(q)?.gone && keyOf(q) !== heldKey.value
  /** 还摆着的题(没作答、也没收走的),排好。 */
  const shown = computed(() => unanswered.value.filter(q => !isWithdrawn(q)))
  /** 收走的题:没作答,要他判的几条他后来全改了。 */
  const withdrawn = computed(() => unanswered.value.filter(isWithdrawn))
  /** 首屏摆开的几道与折起的几道(D3)。 */
  const folded = computed(() => (unfolded.value ? 0 : Math.max(0, shown.value.length - FIRST_SCREEN)))
  const visible = computed(() => (folded.value ? shown.value.slice(0, FIRST_SCREEN) : shown.value))
  const saves = computed(() => savedAnswers(all.value, ann.state ? { state: ann.state, revs: ann.server?.revs ?? {} } : null, chat.value))
  /** 这次打开页面以来第一次见到一道题答过时,它那个作答的时刻(刚答、还没存完的取此刻):列表按它排,改答案不换位置。 */
  const firstAt = new Map<string, string>()
  /** 答过的题(各 pattern、各轮都在),后答的在前。 */
  const answered = computed<AnsweredQuestion[]>(() => {
    for (const k of [...firstAt.keys()]) if (!saves.value.has(k)) firstAt.delete(k)
    for (const [k, a] of saves.value) if (!firstAt.has(k)) firstAt.set(k, a.at === UNSAVED_AT ? new Date().toISOString() : a.at)
    const at = (x: AnsweredQuestion) => firstAt.get(keyOf(x.question))!
    return all.value.filter(q => saves.value.has(keyOf(q))).map(question => ({ question, saved: saves.value.get(keyOf(question))! }))
      .sort((a, b) => (at(a) < at(b) ? 1 : at(a) > at(b) ? -1 : 0))
  })
  /** 开着的那道,没答的、答过的都算(题从后端没了就不在了)。 */
  const current = computed(() => all.value.find(q => keyOf(q) === currentKey.value) ?? null)
  /** 开着的那道存着的作答;没答过为 null。 */
  const saved = computed(() => (current.value ? saves.value.get(keyOf(current.value)) ?? null : null))
  /** 开着的那道起草题已经写进定义,不让改。 */
  const written = computed(() => !!current.value && isWritten(current.value, ann.state))
  /** 开着的那道是逐天题,答案是他在对话里说的、或在反馈面板上改判的:只能在还算 / 不算之间改。 */
  const dayElsewhere = computed(() => !!current.value && isDay(current.value) && !!saved.value
    && (saved.value.via === 'chat' || saved.value.records[0]?.value.question === null))
  /** 开着的那道,这一改会丢掉他在侧栏里写的话:要点 save 才存。 */
  const loses = computed(() => !!saved.value && losesWords(draft.value, saved.value))
  /** 开着的那道,点的、写的和存着的不一样(没答过的题恒为真)。 */
  const revised = computed(() => !saved.value || isRevised(draft.value, saved.value))
  /** 开着的那道有没有点了、写了还没存的(刷新页面会丢,stores/unsaved.ts):没答过的看点没点、写没写。 */
  const unsaved = computed(() => !!current.value
    && (saved.value ? revised.value : draft.value.choice !== null || !!draft.value.note.trim()))
  // 存着的作答变了(存好了、撤回了、没存成退回去、别处改了)而这里没有没存的改动:草稿跟着它
  watch(saved, (now, was) => {
    if (was ? !isRevised(draft.value, was) : draft.value.choice === null && !draft.value.note) draft.value = now ? draftOf(now) : blank()
  }, { flush: 'sync' })
  /** q 是不是开着的那一道。 */
  const isCurrent = (q: Question): boolean => current.value !== null && keyOf(q) === currentKey.value

  /** 开一道题:摆开答题的那一格,贴着图的落到它那张图上;再点开着的那道就收起。 */
  async function select(q: Question): Promise<void> {
    const key = keyOf(q)
    heldKey.value = null
    if (currentKey.value === key) { currentKey.value = null; return }
    if (withdrawn.value.includes(q)) withdrawnOpen.value = true
    currentKey.value = key
    draft.value = saved.value ? draftOf(saved.value) : blank()
    landProblem.value = null
    const chart = landingOf(q, outdatedOf(q))
    if (!chart) return
    const problem = await useDirectLinkStore().openCompare({ kind: 'compare', symbol: chart.symbol, date: chart.date,
                                                             pattern: q.pattern })
    if (currentKey.value === key) landProblem.value = problem
  }

  /** 展开答过的题那一段,开着这一道(已经开着的不收起)。 */
  async function openAnswered(q: Question): Promise<void> {
    answeredOpen.value = true
    if (!isCurrent(q)) await select(q)
  }
  /** 展开、收起答过的题那一段;收起时开着的那道一起收。 */
  function toggleAnswered(): void {
    answeredOpen.value = !answeredOpen.value
    if (!answeredOpen.value && saved.value) currentKey.value = null
  }

  /** 展开、收起收走的题那一段;收起时开着的那道一起收。 */
  function toggleWithdrawn(): void {
    withdrawnOpen.value = !withdrawnOpen.value
    if (!withdrawnOpen.value && current.value && withdrawn.value.includes(current.value)) currentKey.value = null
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
  const problems = computed<AnswerProblem[]>(() => (!current.value ? [] : saved.value
    ? revisionProblems(draft.value, saved.value, ranges.value) : answerProblems(draft.value, ranges.value)))

  /** 点了一个答法或范围:答过的题,和存着的不同、又不缺什么、不会丢掉他写的话,当场存。 */
  function pick(d: Partial<AnswerDraft>): void {
    if (written.value) return
    draft.value = { ...draft.value, ...d }
    if (saved.value && !sameAnswer(draft.value, saved.value) && !loses.value) save()
  }
  function choose(c: Exclude<QuestionChoice, 'option'>): void {
    pick({ choice: c, option: null, scope: c === 'no' || c === 'other' ? draft.value.scope : null })
  }
  /** 选择题点一个选项。 */
  function chooseOption(k: OptionKey): void { pick({ choice: 'option', option: k, scope: null }) }
  function setScope(s: QuestionScope): void { pick({ scope: s }) }
  function setNote(note: string): void { draft.value = { ...draft.value, note } }

  /** 存开着的那道题的作答:条件满足才存;没答过的存了关上那一格,答过的照开着。返回存没存。 */
  function save(): boolean {
    const q = current.value
    if (!q || problems.value.length || !revised.value || written.value) return false
    const d = draft.value
    const was = saved.value
    const before = was?.records ?? []
    let id: string | null = null
    if (isReplyChoice(d.choice)) {
      id = ann.saveAnswer('reply', id => ({ ...replyOf(q, d, id) }), before)
    } else if (q.type === 'buy') {
      const run = view.linkedRun
      const origin = run?.scan.app_ver ? { app_id: run.app, app_ver: run.scan.app_ver } : null
      const old = before.find(x => x.kind === 'feedback')
      const had = old && ann.state ? findFeedback(ann.state, old.id)?.feedback ?? null : null
      if (!(was && had && sameAnswer(d, was)) && (!origin || !ranges.value)) return false
      id = ann.saveAnswer('feedback', id => feedbackValue(q.symbol, was && had
        ? revisedFeedback(had, q, d, was, ranges.value, origin) : askedFeedback(q, d, ranges.value!, { id, ...origin! })), before)
    }
    if (!id) return false
    lastAnswer.value = { kind: isReplyChoice(d.choice) ? 'reply' : 'feedback', id, question: q, choice: d.choice!,
                         option: d.option, was, before }
    if (!was) {
      currentKey.value = null
      heldKey.value = null
      draft.value = blank()
    }
    return true
  }

  /** 撤回刚答、刚改的那一道:退回答之前的样子(没答过的题又摆回来)。 */
  function undo(): void {
    const rec = lastAnswer.value
    if (!rec) return
    lastAnswer.value = null
    ann.swapAnswers([{ kind: rec.kind, id: rec.id }], rec.before)
  }
  function ackLast(): void { lastAnswer.value = null }

  return {
    all, fileProblems, status, isCurrent, unfolded, shown, visible, folded, current, draft, landProblem, lastAnswer, ranges, problems,
    answered, answeredOpen, saved, revised, unsaved, written, dayElsewhere, loses, outdatedOf,
    withdrawn, withdrawnOpen, toggleWithdrawn,
    refresh, select, openAnswered, toggleAnswered, choose, chooseOption, setScope, setNote, save, undo, ackLast,
  }
})
