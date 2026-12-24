/**
 * 答题那一块(左栏 questions 页,components/QuestionList.vue)的状态:题从哪来、哪道开着、怎么答、刚答的怎么撤。
 * 题的形状、排法、作答存成什么是 annotate/questions.ts 的纯函数。
 *
 * - 题:GET /questions(会话侧脚本写进轮次目录的全部题,后端只读投影)。页面打开时取一次,窗口重新拿到焦点时再取
 *   (同 stores/appLink.ts 重读 mapping 的时机:会话摆完题,切回浏览器就看得到)。他改了、删了反馈、样本、拨过的切法存好以后
 *   也取一次:题引的标注过没过时(outdatedOf)由后端比,要当场标出来。只在页面内存里,不写浏览器存储。
 * - 逐天题:同一条反馈没答的几天并成清单上的一行(rows,annotate/questions.ts 的 questionRows),一张图、一次存完:逐天点 upheld /
 *   cleared(marks,再点一次取消;收起、换到别的题、没存成都留着),其余几天在 rest 那一排点一次(就是草稿的 choice);两样都没点的不存、照旧摆着。存下的是一天
 *   一条回答记录(同一批),撤回一起撤。答过的仍一天一行,各改各的。
 * - 摆着的题(shown):还没有作答的,按 rank、摆题时刻、题号排;跨轮常驻:题只要没答就一直在,换一轮、刷新都在。
 *   作答取当前显示的标注(含还没存完的),答完立刻不再摆;撤回、另一台机器的作答同步来了,照标注重算。
 *   要他判的几条全过时的(他改了标注)收到底下 outdated 那一段(withdrawn),不算还摆着;正开着的那道等他收起再挪过去;
 *   他改回原样,题就回来。
 * - 撤下的题(会话换成了新题、或不用再问了,后端不再给):正开着、有点了写了没存的那一行留着(ended;逐天点过的也算),写换成了
 *   哪道(endedOf),不算进题数(waiting),照样能存;存了、收起、换一道就撤,存了又撤回、没存成的连同写的放回来。别的当场就没了。
 * - 开着的题(current):有点了、写了没存的,收起、换一道之前先问一声(dirty,stores/leaveDraft.ts)。点一行就开它——贴着图的题落到它那张图上(compare、当前 pattern 换成题的 pattern、当前日竖线
 *   停在题问的那天,走直达链接同一条路 stores/directLinks.ts 的 openCompare),行下面摆开答题的那一格;落不了 compare
 *   的原因放在 landProblem,那一格里显示。不带图的选择题只摆开那一格,图不动。再点一次同一行收起。
 * - 答:先点答法——该不该买是 yes / no / other,选择题是它的一个选项(option,点的哪个在 draft.option),起草题是
 *   approve / reject,逐天题是 upheld / cleared(存成带反馈编号与日期的回答记录,不看图);都有 drop / later。no、other 再点这一天 / 这一族(缺省都不点,D4),可附几句(写在原话编辑器里,同写反馈的那个:选中字点 to feature,存的时候建特征);save 存。yes / no / other 要当前 app 在
 *   题问的那天买(ranges 由这张图眼下现算的结果取;那天不买、图还没落定时答不了,只能 drop、later);选择题的选项、
 *   起草题的 approve / reject 不看图,落不了图也答得了。存不了的原因见 problems。存了就关上这一格,作答记进 lastAnswer(那一页顶上一行 answered … undo,
 *   撤回 = 退回答之前的样子,没答过的题又摆回来);再答一道就换成新的,刷新就没了。
 * - 答过的题(answered):照样点得开(openAnswered 从顶上那一行开),草稿就是存着的作答;点另一个答法,不缺什么就当场存
 *   (缺范围、缺附话的补上那一样再存),附的话改了要点 save;存了题照开着。「不是」的反馈他在侧栏里写过、这一改会丢掉那些话的
 *   (loses),不当场存,点 save 才存。起草题已经写进定义的(written)不让改;逐天题的答案是他在对话里说的、或在反馈面板上
 *   改判的(dayElsewhere),只能在还算 / 不算之间改:那是他对那一天的判断,不是对这道题的,不能当成「不问了 / 先放着」抹掉。
 * - 没存成(stores/annotation.ts 的 ifLost):没答过的那道连同点的、写的重新开着;答过的退回存着的答案,附的话改过的,改的放回来。
 *   这时已经开着别的题的,写的字留在页头的通知里。
 */
import { defineStore } from 'pinia'
import { computed, onScopeDispose, ref, shallowRef, watch } from 'vue'
import { getQuestions } from '../api'
import { blankLine, draftText, fromNote } from '../annotate/draftLines'
import { withChange } from '../annotate/draftRename'
import type { HintSource } from '../annotate/hints'
import { feedbackValue, findFeedback } from '../annotate/model'
import type { Bi } from '../i18n/tipText'
import type { DayReply, OptionKey } from '../annotate/model'
import {
  FIRST_SCREEN, UNSAVED_AT, answerProblems, askedFeedback, buyRanges, chatAnsweredKeys, countText, dayAnswers, draftOf, isDay, isReplyChoice,
  isRevised, isWritten, landingOf, losesWords, openQuestions, questionKey, questionRows, replyOf, revisedFeedback, revisionProblems, rowKey,
  sameAnswer, savedAnswers, type AnswerDraft, type AnswerProblem, type AnswerRecord, type BuyRanges, type ChatAnswer, type DayQuestion,
  type EndedQuestion, type OutdatedQuestion, type Question, type QuestionChoice,
  type QuestionScope, type RowOf, type SavedAnswer,
} from '../annotate/questions'
import { useAnnotationStore } from './annotation'
import { useHintPoolStore } from './hintPool'
import { plainLineOps, type PlainDraft } from './plainLines'
import { useDirectLinkStore, type LinkProblem } from './directLinks'
import { mayLeave, mayLeaveQuestion, useLeaveDraftStore } from './leaveDraft'
import { useViewStore } from './view'

export type QuestionsStatus = 'idle' | 'loading' | 'ready' | 'load_failed'

/** 刚答(或刚改)的那一道:写下的那条记录(ids;逐天题一次答几天的是几条,said 是各答了几天,keys 是答了的几道);option 是选择题点的选项键(其余为
 *  null);was 是答之前的作答(没答过为 null),before 是那时页面上的记录(没有为空),撤回时写回它们。 */
export interface LastAnswer {
  kind: 'feedback' | 'reply'; ids: string[]; keys: string[]; said: string | null; question: Question; choice: QuestionChoice; option: OptionKey | null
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
  /** 开着的时候才过时的那几道:等他收起再挪走,不在他眼前消失。 */
  const held = ref<ReadonlySet<string>>(new Set())
  const currentKey = ref<string | null>(null)
  /** 后端已经撤下、因为开着又没存还留着的几道(都在开着的那一行里),在 all 里排在最后。 */
  const ended = shallowRef<Question[]>([])
  const endings = shallowRef<EndedQuestion[]>([])
  watch(currentKey, () => {
    if (!ended.value.length) return
    const gone = new Set(ended.value)
    ended.value = []
    all.value = all.value.filter(q => !gone.has(q))
  }, { flush: 'sync' })
  /** 开的是收走的那一段里的那一行(同一条反馈的逐天题,摆着的和收走的可以各有一行)。 */
  const fromWithdrawn = ref(false)
  const draft = ref<AnswerDraft>(blank())
  /** 附的话在原话编辑器里的样子(各行、标成特征的字);存的只有字,就是 draft 的 note。draft 从别处换了字(开另一道、撤回、
   *  没存成)时照它重开;noteOpens 每重开一次加一(编辑器据此清空撤销栈)。 */
  const note = ref<PlainDraft>({ lines: [blankLine()], cur: 0 })
  const noteOpens = ref(0)
  function openNote(text: string): void {
    note.value = { lines: fromNote(text), cur: 0 }
    noteOpens.value++
  }
  // 只差首尾空白的不算换了(他刚另起了一行空的,重取题时不该没了)
  watch(() => draft.value.note, (t) => { if (t.trim() !== draftText(note.value.lines).trim()) openNote(t) }, { flush: 'sync' })
  function putNote(d: PlainDraft): void {
    note.value = d
    draft.value = { ...draft.value, note: draftText(d.lines) }
  }
  const noteOps = plainLineOps(() => note.value, putNote)
  /** 附的话里亲手标成特征的字(不重复)。 */
  const marked = computed(() => [...new Set(note.value.lines.flatMap(l => (l.atoms ?? []).map(a => l.text.slice(a.s, a.e))))])
  /** 他逐天点的、还没存的(题的键 → 还带 / 不带),各行的都在。 */
  const marks = ref<Record<string, DayReply>>({})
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
      const given = new Set(r.questions.map(keyOf))
      const open = currentRow.value ? askedOf(currentRow.value) : []
      const kept = dirty.value || open.some(q => keyOf(q) in marks.value) ? open.filter(q => !given.has(keyOf(q))) : []
      const struck = outdated.value.filter(o => kept.some(q => q.id === o.question && q.pattern === o.pattern))      // 划掉的几条照旧划着
      all.value = [...r.questions, ...kept]
      ended.value = kept
      endings.value = r.ended ?? []
      chat.value = r.chat_answers ?? []
      if (currentRow.value && rows.value.includes(currentRow.value)) held.value = new Set(askedOf(currentRow.value).map(keyOf))
      outdated.value = [...(r.outdated ?? []), ...struck]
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
  const isWithdrawn = (q: Question): boolean => !!outdatedOf(q)?.gone && !held.value.has(keyOf(q))
  /** 还摆着的题(没作答、也没收走的),排好。 */
  const shown = computed(() => unanswered.value.filter(q => !isWithdrawn(q)))
  /** 收走的题:没作答,要他判的几条他后来全改了。 */
  const withdrawn = computed(() => unanswered.value.filter(isWithdrawn))
  /** 还摆着的题排成的几行(逐天题按反馈并成一行),题数按它数;收走的同样并。 */
  const rows = computed(() => questionRows(shown.value))
  const withdrawnRows = computed(() => questionRows(withdrawn.value))
  /** 要他答的有几行:撤下了、只因为没存还留着的不算。 */
  const waiting = computed(() => rows.value.filter(r => askedOf(r).some(q => !ended.value.includes(q))))
  /** 首屏摆开的几行(开着的那行总在里面:新题排到前面时不把它挤进折起的)与折起的几行(D3)。 */
  const visible = computed(() => {
    if (unfolded.value) return rows.value
    const first = rows.value.slice(0, FIRST_SCREEN)
    const open = fromWithdrawn.value ? undefined : rows.value.find(r => r.key === currentKey.value)
    return open && !first.includes(open) ? [...first, open] : first
  })
  const folded = computed(() => rows.value.length - visible.value.length)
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
  /** 开着的那一行,没答的、答过的都算(题从后端没了就不在了)。 */
  const currentRow = computed<RowOf | null>(() => {
    const key = currentKey.value
    if (key === null) return null
    const open = [rows.value, withdrawnRows.value]
    const row = (fromWithdrawn.value ? open.reverse() : open).flat().find(r => r.key === key)
    if (row) return row
    const q = all.value.find(q => keyOf(q) === key)
    return q ? { key, question: q, days: null } : null
  })
  const current = computed(() => currentRow.value?.question ?? null)
  /** 开着的那一行要他逐天答的几天(只有一天的也算);别的题、答过的为空。 */
  const days = computed<DayQuestion[]>(() => currentRow.value?.days ?? [])
  /** 这几天眼下各是什么答法(他逐天点的,与 rest 那一排点的):没点到的不在里面。 */
  const answers = computed(() => dayAnswers(days.value, days.value.length > 1 ? markOf : () => undefined, draft.value.choice))
  const markOf = (q: DayQuestion): DayReply | undefined => marks.value[keyOf(q)]
  /** 开着的那道存着的作答;没答过为 null。 */
  const saved = computed(() => (current.value ? saves.value.get(keyOf(current.value)) ?? null : null))
  /** 开着的那道起草题已经写进定义,不让改。 */
  const written = computed(() => !!current.value && isWritten(current.value, ann.state))
  /** 开着的那道是逐天题,答案是他在对话里说的、或在反馈面板上改判的:只能在还算 / 不算之间改。 */
  const dayElsewhere = computed(() => !!current.value && isDay(current.value) && !!saved.value
    && (saved.value.via === 'chat' || saved.value.records[0]?.value.question === null))
  /** 开着的那道,这一改会丢掉他在侧栏里写的话:要点 save 才存。 */
  const loses = computed(() => !!saved.value && losesWords(draft.value, saved.value))
  /** 开着的那道,点的、写的和存着的不一样,或附的话里标了要新建的特征(没答过的题恒为真)。 */
  const revised = computed(() => !saved.value || isRevised(draft.value, saved.value) || toMake.value.length > 0)
  /** 开着的那道有没有点了、写了还没存的,收起、换一道就丢(stores/leaveDraft.ts 先问):没答过的看点没点、写没写。只剩一天的
   *  逐天题,答法是照他点过的填进来的,没再改就不算(那一下收起也留着);撤下的那几天点过的,收起就没了,算。 */
  const dirty = computed(() => !!current.value && (saved.value ? revised.value
    : draft.value.choice !== (days.value.length === 1 ? markOf(days.value[0]) ?? null : null) || !!draft.value.note.trim()
      || ended.value.some(q => keyOf(q) in marks.value)))
  useLeaveDraftStore().hold('question', { dirty: () => dirty.value, drop: close })
  /** 刷新页面会丢的(stores/unsaved.ts):上面那些,加上逐天点的,收起了的也算。 */
  const unsaved = computed(() => dirty.value || unanswered.value.some(q => keyOf(q) in marks.value))
  /** 标了的字里还没有特征叫它的(存的时候要建)。 */
  const toMake = computed(() => marked.value.filter(n => !ann.state?.features.some(f => f.name === n)))
  /** 附的话里标了字、还没存:合并特征这类要等它存(stores/openDrafts.ts);改名时标着的字跟着换。 */
  const noteOpen = computed(() => !!current.value && marked.value.length > 0 && revised.value)
  ann.registerDraftHost({
    draft: () => (noteOpen.value ? { kind: 'feedback', record: null, lines: note.value.lines, fresh: note.value.fresh } : null),
    unsaved: () => noteOpen.value,
    apply: (c) => { putNote(withChange(note.value, c)) },
  })
  const pools = useHintPoolStore()
  /** 交给原话编辑器的提示来源(同反馈面板的,不列整行)。 */
  const noteHints = computed<HintSource | null>(() => (current.value
    ? { pool: pools.pool, pattern: current.value.pattern, mapped: pools.mappedOf(current.value.pattern), selfId: null, kind: 'feedback' } : null))
  // 存着的作答变了(存好了、撤回了、没存成退回去、别处改了)而这里没有没存的改动:草稿跟着它
  watch(saved, (now, was) => {
    if (was ? !isRevised(draft.value, was) : draft.value.choice === null && !draft.value.note) draft.value = now ? draftOf(now) : blank()
  }, { flush: 'sync' })
  /** 开着 q 时用的键:没答的逐天题是它并进的那一行,其余就是它自己。 */
  const openKey = (q: Question): string => (saves.value.has(keyOf(q)) ? keyOf(q) : rowKey(q))
  /** 一行里的几道题。 */
  const askedOf = (r: RowOf): Question[] => r.days ?? [r.question]
  /** q 撤下了、只因为他写着还没存才留着:接替它的是哪道(没有接替的 by 为空);没撤下的为 null。 */
  const endedOf = (q: Question): Pick<EndedQuestion, 'by'> | null =>
    (ended.value.includes(q) ? endings.value.find(e => e.question === q.id && e.pattern === q.pattern) ?? {} : null)
  /** q 在不在开着的那一行里。 */
  const isCurrent = (q: Question): boolean => !!currentRow.value && askedOf(currentRow.value).some(x => keyOf(x) === keyOf(q))

  /** 开一道题:摆开答题的那一格,贴着图的落到它那张图上;再点开着的那道就收起。 */
  async function select(q: Question): Promise<void> {
    const key = openKey(q)
    const shut = isCurrent(q)
    const to = shut ? null : landingOf(q, outdatedOf(q))
    // 开着的那道没存的会丢,开题又会换图:先问一声,他不要就都不动
    if (to ? !mayLeave({ symbol: to.symbol, pattern: q.pattern, question: true }) : !mayLeaveQuestion()) return
    held.value = new Set()
    if (shut) { currentKey.value = null; return }
    fromWithdrawn.value = withdrawn.value.includes(q)
    if (fromWithdrawn.value) withdrawnOpen.value = true
    currentKey.value = key
    draft.value = saved.value ? draftOf(saved.value) : blank()
    if (days.value.length === 1) draft.value.choice = markOf(days.value[0]) ?? null      // 只剩一天的不列逐天那几排,点过的写进答法
    openNote(draft.value.note)
    landProblem.value = null
    const chart = landingOf(days.value[0] ?? q, outdatedOf(q))
    if (!chart) return
    const problem = await useDirectLinkStore().openCompare({ kind: 'compare', symbol: chart.symbol, date: chart.date,
                                                             pattern: q.pattern })
    if (currentKey.value === key) landProblem.value = problem
  }

  /** q 还在不在(撤下以后才答的,存了就不在了:点不开)。 */
  const known = (q: Question): boolean => all.value.some(x => keyOf(x) === keyOf(q))
  /** 展开答过的题那一段,开着这一道(已经开着的不收起;不在了的不动)。 */
  async function openAnswered(q: Question): Promise<void> {
    if (!known(q)) return
    const was = answeredOpen.value
    answeredOpen.value = true
    if (isCurrent(q)) return
    const opening = select(q)
    if (!isCurrent(q)) answeredOpen.value = was               // 开着的那道有没存的,他不换
    await opening
  }
  /** 展开、收起答过的题那一段;收起时开着的那道一起收。 */
  function toggleAnswered(): void {
    if (answeredOpen.value && saved.value && !mayLeaveQuestion()) return
    answeredOpen.value = !answeredOpen.value
    if (!answeredOpen.value && saved.value) currentKey.value = null
  }

  /** 展开、收起收走的题那一段;收起时开着的那道一起收。 */
  function toggleWithdrawn(): void {
    if (withdrawnOpen.value && current.value && withdrawn.value.includes(current.value) && !mayLeaveQuestion()) return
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
  const problems = computed<AnswerProblem[]>(() => (!current.value || answers.value.size ? [] : saved.value
    ? revisionProblems(draft.value, saved.value, ranges.value) : answerProblems(draft.value, ranges.value)))

  /** 点了一个答法或范围:答过的题,和存着的不同、又不缺什么、不会丢掉他写的话,当场存。 */
  function pick(d: Partial<AnswerDraft>): void {
    if (written.value) return
    draft.value = { ...draft.value, ...d }
    if (saved.value && !sameAnswer(draft.value, saved.value) && !loses.value) save()
  }
  function choose(c: Exclude<QuestionChoice, 'option'>): void {
    if (days.value.length > 1 && draft.value.choice === c) { draft.value = { ...draft.value, choice: null }; return }
    pick({ choice: c, option: null, scope: c === 'no' || c === 'other' ? draft.value.scope : null })
  }
  /** 逐天题点其中一天的答法;再点一次取消。 */
  function markDay(q: DayQuestion, v: DayReply): void {
    const { [keyOf(q)]: was, ...rest } = marks.value
    marks.value = was === v ? rest : { ...rest, [keyOf(q)]: v }
  }
  /** 选择题点一个选项。 */
  function chooseOption(k: OptionKey): void { pick({ choice: 'option', option: k, scope: null }) }
  function setScope(s: QuestionScope): void { pick({ scope: s }) }

  /** 存开着的那道题的作答:条件满足才存;没答过的存了关上那一格,答过的照开着。返回存没存。 */
  function save(): boolean {
    const q = current.value
    if (!q || problems.value.length || !revised.value || written.value) return false
    const d = draft.value
    const was = saved.value
    const before = was?.records ?? []
    if (days.value.length) return saveDays(days.value.filter(x => answers.value.has(x.id)))
    let id: string | null = null
    if (isReplyChoice(d.choice)) {
      id = ann.saveAnswer('reply', id => ({ ...replyOf(q, d, id) }), before, marked.value)
    } else if (q.type === 'buy') {
      const run = view.linkedRun
      const origin = run?.scan.app_ver ? { app_id: run.app, app_ver: run.scan.app_ver } : null
      const old = before.find(x => x.kind === 'feedback')
      const had = old && ann.state ? findFeedback(ann.state, old.id)?.feedback ?? null : null
      if (!(was && had && sameAnswer(d, was)) && (!origin || !ranges.value)) return false
      id = ann.saveAnswer('feedback', id => feedbackValue(q.symbol, was && had
        ? revisedFeedback(had, q, d, was, ranges.value, origin) : askedFeedback(q, d, ranges.value!, { id, ...origin! })), before, marked.value)
    }
    if (!id) return false
    lastAnswer.value = { kind: isReplyChoice(d.choice) ? 'reply' : 'feedback', ids: [id], keys: [keyOf(q)], said: null, question: q, choice: d.choice!,
                         option: d.option, was, before }
    putBackIfLost()
    if (was) openNote(draft.value.note)      // 存下的只有字:标记不留着,免得再点别的答法时又建一遍
    else close()
    return true
  }
  /** 撤下以后才存的那一道(lastAnswer)撤回时怎么放回来;别的题为 null。 */
  let reopen: (() => void) | null = null
  /** 刚存的这一道(lastAnswer)没存成时,把点的、写的放回来(规则见模块说明)。在关上那一格之前调。 */
  function putBackIfLost(): void {
    const mine = lastAnswer.value!, key = currentKey.value, d = draft.value, n = note.value, h = held.value, kept = ended.value
    /** 那一行重新开着,撤下的几道也摆回来。 */
    const openAgain = (): void => {
      currentKey.value = key
      const back = kept.filter(q => !known(q))
      if (back.length) all.value = [...all.value, ...back]
      ended.value = kept
    }
    const fill = (): void => { held.value = h; draft.value = d; note.value = n; noteOpens.value++ }
    reopen = kept.length ? () => { openAgain(); fill() } : null
    const wrote = marked.value.length > 0 || d.note.trim() !== (mine.was ? draftOf(mine.was).note.trim() : '')
    ann.ifLost(`question:${key}`, () => true, () => {
      if (lastAnswer.value === mine) lastAnswer.value = null
      if (mine.was && !wrote) return
      if (currentKey.value === key && (mine.was ? revised.value : dirty.value)) return            // 又接着改了的不动
      const other = currentKey.value !== null && currentKey.value !== key
      if (!other) openAgain()
      if (other || !currentRow.value) {
        if (!other) currentKey.value = null
        if (wrote) ann.keepWords('question', mine.question.id, d.note)
        return
      }
      if (saved.value) answeredOpen.value = true
      fill()
    })
  }
  /** 存逐天题的这几天,一天一条、同一批;附的一句每条都带。没点到的几天照旧摆着。 */
  function saveDays(asked: DayQuestion[]): boolean {
    const say = answers.value
    const ids = ann.saveReplies(asked.map(q => id => ({ ...replyOf(q, { ...draft.value, choice: say.get(q.id)! }, id) })), marked.value)
    if (!ids) return false
    const q = asked.find(x => x.id === current.value?.id) ?? asked[0]      // 题号同行头上写的那个
    lastAnswer.value = { kind: 'reply', ids, keys: asked.map(keyOf), said: countText(say.values()), question: q,
                         choice: say.get(q.id)!, option: null, was: null, before: [] }
    putBackIfLost()
    close()
    return true
  }
  /** 存好一道没答过的:关上那一格。 */
  function close(): void {
    currentKey.value = null
    held.value = new Set()
    draft.value = blank()
  }

  /** 撤回刚答、刚改的那一道:退回答之前的样子(没答过的题又摆回来;撤下以后才答的,连同写的重新开着,开着的那道有没存的先问)。 */
  function undo(): void {
    const rec = lastAnswer.value
    if (!rec) return
    const again = reopen
    if (again && !mayLeaveQuestion()) return
    lastAnswer.value = null
    if (!rec.was && currentKey.value !== null && rec.keys.includes(currentKey.value)) currentKey.value = rowKey(rec.question)   // 逐天题回到它并进的那一行
    ann.swapAnswers(rec.ids.map(id => ({ kind: rec.kind, id })), rec.before)
    again?.()
  }
  function ackLast(): void { lastAnswer.value = null }

  return {
    all, fileProblems, status, isCurrent, endedOf, known, waiting, unfolded, shown, visible, folded, current, draft, landProblem, lastAnswer, ranges, problems,
    answered, answeredOpen, saved, revised, dirty, unsaved, written, dayElsewhere, loses, outdatedOf,
    withdrawn, withdrawnRows, withdrawnOpen, toggleWithdrawn, rows, days, markOf, answers,
    refresh, select, openAnswered, toggleAnswered, choose, markDay, chooseOption, setScope, note, noteOps, noteOpens, noteHints, noteOpen, save, undo, ackLast,
  }
})
