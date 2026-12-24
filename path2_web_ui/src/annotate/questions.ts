/**
 * 答题那一块(左栏 questions 页)的纯函数:题的形状、哪些题还摆着、答「不是」时这一天 / 这一族的范围、作答存成什么。
 * 不碰网络和界面;状态在 stores/questions.ts,界面在 components/QuestionList.vue。
 *
 * 题只经会话侧脚本写进轮次目录,后端 GET /questions 原样投影(格式见后端 path2_web/annotation/questions.py,接口,
 * 改要先问用户)。题型三类:buy(该不该买,贴着 app 的一个买点日)、选择题(CHOICE_TYPES,字段相同、type 只说来源:
 * 一句关于哪件事 topic、题干 text、两三个白话选项 options、推荐的选项键 recommendation,可贴着一张图也可不带)和
 * 起草题(draft:会话照他的原话起草的定义改动,一处或几处,每处给新句、被换掉的旧句、出处原话与会话加的字;不带图;
 * 他点 approve 才写进定义,形状见后端 path2_web/annotation/draft.py「一处(part)存成什么」)和逐天题(day:同一次形状上
 * 新挪出来、skill 拿他标的那天比着判不出的买点日,问这天还带不带那条反馈说的毛病;题里照标注备齐他标的那几天 marked、
 * 他的原话 lines(每行挂的阶段 nodes、现象时段 stretch)与引到的特征定义 features;不带推荐)。
 * 回答由页面写进标注(格式见后端 store.py「题带出的作答」「回答记录」):
 * - yes / no(该不该买):一条反馈这种记录,source 为 asked、question 为题号、answer 为 pos / neg;yes 是题问的那一天
 *   (point);no 是他点的这一天(point)或这一族(family);other(题带了 about 时才有)也是 no,另带 other,必须附话;
 *   附的一句存在 note。和他自己挑的反馈一样带 reference(这天或这一族在买的 hit 的基准 event 起止),所以只有当前 app
 *   在题问的那天买时才答得了 yes / no / other;
 * - 选择题点了一个选项:一条回答记录(kind reply),value 为 choice、option 为选项键(a / b / c,题里第几个),附的一句
 *   存在 note;不看当前 app 买不买,任何时候都能答;
 * - 起草题点了 approve(好,照这稿写)/ reject(不好):一条回答记录(kind reply),value 就是它,附的一句存在 note;
 *   任何时候都能答;
 * - 逐天题点了 upheld(还带着这个毛病)/ cleared(不带):一条回答记录(kind reply),value 就是它,另带 feedback 与
 *   date(问的那条反馈、那一天),附的一句存在 note;任何时候都能答。他在反馈面板上改判了那一天(question 为 null 的
 *   同种记录),这道题也不再摆(他对那一天说过了);
 * - drop(不问了)/ later(先放着):一条回答记录(kind reply),附的一句存在 note;任何时候都能答;
 * - 一道题只留一个作答:标注里有这道题的作答(题带出的作答或回答记录),它就不再摆着(answeredKeys,和会话读回同一个
 *   判法,后端 questions.answers);答过的题随时能翻看、改答案(savedAnswers 读出现在答的是什么;改是原地改那条记录,
 *   换成另一种记录时同一批删旧写新)。会话在对话里替他记下的作答也一样翻得到,在页面上改了就是页面上的作答(取晚的)。
 * 排法(D3,待验证):按 rank(1 最要紧)、摆题时刻、题号;前 FIRST_SCREEN 道摆开,其余折起。
 * 题文件里逐天题一天一道;页面把同一条反馈没答的几天并成一行、一次答完(他 2026-12-23 定,questionRows),存下的仍是一天一条
 * 回答记录,题数按行数。
 * 他没标过的买点(unannotated)的题、逐天题不显示推荐;其余题带了 recommendation 的,推荐的那个答法排在第一个(选择题
 * 都带);起草题推荐 approve、排第一。
 */
import { buyDaysOf } from '../render/fold'
import { referenceSpans } from './feedback'
import {
  OPTION_KEYS, feedbackValue, idSeq, isDayReply, type AnnFeedback, type AnnRead, type AnnReply, type AnnState, type DayReply,
  type FeedbackReference, type OptionKey,
} from './model'
import type { EventDict, HitDict } from '../types'

/** 选择题的来源(后端 questions.CHOICE_TYPES,各是什么见那里的模块说明「选择题」)。 */
export const CHOICE_TYPES = ['reading', 'supersession', 'granularity', 'placement', 'cap', 'collision', 'orphan',
                             'escalation', 'deferral', 'chat'] as const
export type ChoiceType = typeof CHOICE_TYPES[number]

/** 各题型共有的字段(后端 questions.py「一道题的字段」)。 */
interface QuestionBase {
  schema: number
  id: string
  pattern: string
  created: string
  machine: string
  rank: number
  round?: string
  text?: string
}
/** 该不该买:问 symbol 这只股票 date 这天(app 的一个买点日)该不该买。 */
export interface BuyQuestion extends QuestionBase {
  type: 'buy'
  symbol: string
  date: string
  unannotated: boolean
  about?: string
  recommendation?: 'yes' | 'no'
}
/** 题引的一条标注(反馈、样本)在某一刻的样子:起止(样本同一天)、样本的正负、反馈的范围与该不该买、原话一行一个;一行另带他拨过的头尾
 *  cuts [node, cut / deny / add, 拨到的起, 拨到的止](没拨的那一头为 null)。 */
export interface RefSide {
  start: string; end: string; judgment?: 'pos' | 'neg'; target?: 'point' | 'family' | 'range'; answer?: 'pos' | 'neg'; other?: boolean
  lines: (DayLine & { cuts?: [string, string, string | null, string | null][] })[]
}
/** 一条在哪边:要他判的(asked)、拿来比的例子(compare)、他另一处和 asked 对不上的说法(against)。 */
export type ItemRole = 'asked' | 'compare' | 'against'
/** 分了格的题引着股票的一条(后端 path2_web/annotation/question_refs.py「一条」):ref 是引的标注编号,没有标注可指的不带;
 *  quote 是他的原话、said 是他写下它的日子,text 是会话写的一句事实;was 是写稿那一刻这条标注的样子。 */
export interface QuestionItem {
  role: ItemRole; symbol: string; start: string; end: string
  ref?: string; quote?: string; said?: string; text?: string; was?: RefSide
}
/** 不带股票的一句:他说过的原话(quote、出处 source、说的日子 said),或会话写的一句事实(只有 text)。 */
export interface QuestionWords { role: ItemRole; quote?: string; source?: string; said?: string; text?: string }
/** 选择题:topic 关于哪件事、text 最后那一句问话、options 两三个选项(键依次 a、b、c)、recommendation 推荐的选项键;
 *  symbol、date 两个都带(贴着那张图)或都不带;items、words 是几条事实,app 是 app 现在怎样(早先摆的题没有这三样,schema
 *  为 1,全写在 text 里)。 */
export interface ChoiceQuestion extends QuestionBase {
  type: ChoiceType
  topic: string
  text: string
  options: string[]
  recommendation: OptionKey
  symbol?: string
  date?: string
  items?: QuestionItem[]
  words?: QuestionWords[]
  app?: string
}
/** 起草题里的一条改动:at 是特征定义里那一条的位置;old 被换掉的旧句、new 新句(只有一边的是删掉或新加);特征定义的
 *  一条另带它新挂的出处 sources 与会话加的字 added。 */
export interface DraftPiece { at?: string; old?: string; new?: string; sources?: string[]; added?: string[] }
/** 起草题的一处:改哪个定义(pattern 名,或特征:feature 是编号,新建为 null)、起草时的全文 base、要写成的全文
 *  definition、摆给他看的几条改动;pattern 定义的出处与会话加的字放在这一处上(sources、added)。 */
export interface DraftPart {
  target: 'pattern' | 'feature'
  name: string
  feature?: string | null
  base: string
  definition: string
  pieces: DraftPiece[]
  sources?: string[]
  added?: string[]
}
/** 起草题:topic 关于哪件事、parts 一处或几处(同一次谈话里的几处合成一道题);transcripts 是会话核对话出处用的
 *  对话记录,页面不读。 */
export interface DraftQuestion extends QuestionBase {
  type: 'draft'
  topic: string
  parts: DraftPart[]
  transcripts?: string[]
}
/** 逐天题的一行原话:body 是他写的字;nodes 是这一行挂的阶段(node 名);stretch 是这一行标的现象时段({start, end},
 *  或标到买点当天的 {start, to_day: true})。 */
export interface DayLine { body: string; nodes?: string[]; stretch?: { start: string; end?: string; to_day?: true } }
/** 逐天题:问 symbol 这只股票 date 这天还带不带反馈 feedback 说的毛病;marked 是他标的那几天 [起, 止];lines 是他的
 *  原话;features 是原话引到的特征与定义原文(摆题时的)。不带推荐。 */
export interface DayQuestion extends QuestionBase {
  type: 'day'
  symbol: string
  date: string
  feedback: string
  marked: [string, string]
  lines: DayLine[]
  features?: { id: string; name: string; definition: string }[]
}
export type Question = BuyQuestion | ChoiceQuestion | DraftQuestion | DayQuestion

export const isChoice = (q: Question): q is ChoiceQuestion => (CHOICE_TYPES as readonly string[]).includes(q.type)
export const isDraft = (q: Question): q is DraftQuestion => q.type === 'draft'
export const isDay = (q: Question): q is DayQuestion => q.type === 'day'
/** 题贴着的那张图;不带图的选择题、起草题为 null。 */
export const chartOf = (q: Question): { symbol: string; date: string } | null =>
  'symbol' in q && q.symbol !== undefined && q.date !== undefined ? { symbol: q.symbol, date: q.date } : null

/** 页面上的答法:yes / no / other(该不该买)、option(选择题点了一个选项,点的哪个在草稿的 option;存成回答记录的
 *  value choice)、approve / reject(起草题)、upheld / cleared(逐天题)、drop / later。 */
export type QuestionChoice = 'yes' | 'no' | 'other' | 'option' | 'approve' | 'reject' | DayReply | 'drop' | 'later'
/** 存成回答记录(kind reply)的答法:除了该不该买的 yes / no / other(那三种存成题带出的作答),其余都是。 */
export const isReplyChoice = (c: QuestionChoice | null): c is Exclude<QuestionChoice, 'yes' | 'no' | 'other'> =>
  c !== null && c !== 'yes' && c !== 'no' && c !== 'other'
/** 起草题的答法,推荐的 approve 在前。 */
export const DRAFT_CHOICES = ['approve', 'reject'] as const
/** 逐天题的答法(不带推荐,照这个先后)。 */
export const DAY_CHOICES = ['upheld', 'cleared'] as const
/** 答 no / other 时的范围。 */
export type QuestionScope = 'point' | 'family'

/** 首屏摆开几道(其余折起;待验证)。 */
export const FIRST_SCREEN = 5

/** 一道题的键:pattern 加题号(题号只在一个 pattern 里唯一)。 */
export const questionKey = (pattern: string, id: string): string => `${pattern}\u0000${id}`

/** 标注里已有作答的题(题带出的作答与回答记录),键见 questionKey。说明上的「不对」(value wrong)、反馈面板上的改判
 *  (question 为 null)不是题的作答。 */
export function answeredKeys(state: AnnState | null): Set<string> {
  const out = new Set<string>()
  if (!state) return out
  for (const c of state.charts) {
    for (const f of c.feedback ?? []) if (f.source === 'asked' && f.question) out.add(questionKey(f.pattern, f.question))
  }
  for (const r of state.replies ?? []) if (r.value !== 'wrong' && r.question !== null) out.add(questionKey(r.pattern, r.question))
  return out
}

/** 一条反馈的一天的键(pattern、反馈编号、日期)。 */
export const dayKey = (pattern: string, feedback: string, date: string): string => `${pattern}\u0000${feedback}\u0000${date}`

/** 他在页面上对某一天说过的还算 / 不算(回答记录 upheld / cleared,答逐天题的与改判的都算),键见 dayKey。 */
export function saidDays(state: AnnState | null): Set<string> {
  const out = new Set<string>()
  for (const r of state?.replies ?? []) if (isDayReply(r) && r.feedback && r.date) out.add(dayKey(r.pattern, r.feedback, r.date))
  return out
}

/** 会话在对话里替他记下作答的一道题(GET /questions 的 chat_answers;作答写在账本里,不在标注里):value 是答法(选择题
 *  点了选项的是 choice,键在 option),note 是账本里记的他的原话,at 是他说的时刻(UTC;旧账本只到天)。 */
export interface ChatAnswer {
  pattern: string; question: string
  value: 'yes' | 'no' | Exclude<AnnReply['value'], 'wrong'>
  at?: string; option?: OptionKey; scope?: QuestionScope | 'range'; other?: true; note?: string
}

/** 题的一条,连同它过没过时:outdated 是摆题以后他改过、删过引的标注,now 是现在的样子(删掉了为 null)。 */
export interface ItemState extends QuestionItem { outdated: boolean; now?: RefSide | null }
/** 会话撤下的一道题(GET /questions 的 ended):by 是接替它的题号,不用再问了的没有。 */
export interface EndedQuestion { pattern: string; question: string; by?: string }
/** 引的标注有过时的一道题(GET /questions 的 outdated;怎么算见后端 question_refs.py):items 是它引的几条——分了条的题
 *  先后同题里的 items,逐天题就是它问的那条反馈,别的旧题是照题面认出来的;gone 是问的事不在了(要他判的,或和它对不上的那边,
 *  全过时了),没答就不摆。 */
export interface OutdatedQuestion { pattern: string; question: string; gone: boolean; items: ItemState[] }

/** 题卡片上摆的几条:分了条的题每条都摆,过时的排在最后;别的题只摆过时的(没过时的已经写在题面里)。 */
export function itemsOf(q: Question, seen: OutdatedQuestion | null): ItemState[] {
  if ('items' in q && q.items) {
    const all = seen?.items ?? q.items.map(x => ({ ...x, outdated: false }))
    return [...all.filter(x => !x.outdated), ...all.filter(x => x.outdated)]
  }
  return seen?.items.filter(x => x.outdated) ?? []
}
/** 点开一道题落到哪张图:它贴着的那张;那张图上他的回答管得到的那条过时了、还有别的有效的,落到第一条有效的。 */
export function landingOf(q: Question, seen: OutdatedQuestion | null): { symbol: string; date: string } | null {
  const own = chartOf(q)
  if (!own || !seen || !('items' in q && q.items)) return own
  const asked = seen.items.filter(isJudged)
  const mine = asked.find(x => x.symbol === own.symbol && x.start <= own.date && own.date <= x.end)
  const next = mine?.outdated ? asked.find(x => !x.outdated) : undefined
  return next ? { symbol: next.symbol, date: next.start } : own
}
/** 他的回答管得到的那几条(拿来比的不算)。 */
export const isJudged = (x: { role: ItemRole }): boolean => x.role !== 'compare'
/** 题面分了格的选择题(早先摆的不是)。 */
export const isLaid = (q: Question): boolean => isChoice(q) && q.schema > 1

/** 问话、app 那一格给他看的样子:{asked}、{compare}、{against} 换成那一边的几只股票(同一只有几条的带日子),过时的不列
 *  (全过时的照列)。和后端 question_refs.filled 一个写法。 */
export function filledText(text: string, items: readonly ItemState[]): string {
  return text.replace(/\{(asked|compare|against)\}/g, (_mark, role) => {
    const mine = items.filter(x => x.role === role)
    const left = mine.filter(x => !x.outdated)
    return [...new Set((left.length ? left : mine).map(x => (items.filter(y => y.symbol === x.symbol).length > 1 ? itemWhere(x) : x.symbol)))].join('、')
  })
}
const itemWhere = (x: QuestionItem): string => `${x.symbol} ${x.start}${x.end === x.start ? '' : `～${x.end}`}`
/** 一条写成一行字:股票、日子、原话(说明一览里带上题干时用)。 */
export const itemText = (x: QuestionItem): string =>
  `${itemWhere(x)}${x.quote ? `「${x.quote}」` : ''}${x.text ? ` ${x.text}` : ''}`

/** 一条标的是该买还是不该买:样本的正负,反馈缺省是不该买;没有标注的为 null。 */
export const markOf = (x: QuestionItem): 'pos' | 'neg' | null => (x.was ? x.was.judgment ?? x.was.answer ?? 'neg' : null)

/** 题面里挨着的几条,左边共用一个标签:you 他说的(said 是哪天)、pos / neg 他标的该买 / 不该买、chart 他没标过的图、fact 会话
 *  写的一句事实。 */
export interface FactGroup { label: 'you' | 'pos' | 'neg' | 'chart' | 'fact'; said?: string; rows: (ItemState | QuestionWords)[] }
export const isItem = (x: ItemState | QuestionWords): x is ItemState => 'symbol' in x

/** 题面的几条事实分成一边或两边(两边之间页面隔一行 VS),每边里按标签归拢:有拿来比的例子时标签是该买 / 不该买,别的题是他
 *  哪天说的。items 是 itemsOf 的结果。 */
export function sidesOf(q: ChoiceQuestion, items: readonly ItemState[]): FactGroup[][] {
  const contrast = items.some(x => x.role === 'compare')
  const groupOf = (x: ItemState | QuestionWords): Omit<FactGroup, 'rows'> =>
    !isItem(x) ? (x.quote ? { label: 'you', said: x.said } : { label: 'fact' })
      : !x.was ? { label: 'chart' }
        : contrast ? { label: markOf(x)! } : { label: 'you', said: x.said }
  return (['asked', 'compare', 'against'] as const).map(role => {
    const out: FactGroup[] = []
    for (const x of [...items, ...(q.words ?? [])].filter(y => y.role === role)) {
      const g = groupOf(x)
      const same = out.find(o => o.label === g.label && o.said === g.said)
      if (same) same.rows.push(x)
      else out.push({ ...g, rows: [x] })
    }
    return out
  }).filter(side => side.length)
}

/** 选择题是哪类题:有两边的照两边算,只有一边的照题型(后端 CHOICE_TYPES)。不写 app 现在买不买、分不分得开:那是 app 一格的事,
 *  app 一改,换上的题还是这一类。 */
const KIND_OF: Record<ChoiceType, string> = {
  reading: '这种情形该怎样',
  supersession: '新话盖不盖旧话',
  granularity: '说的是一个特征，还是整天',
  placement: '这句话挂在哪',
  cap: '过了上限还买不买',
  collision: '新条件和你的正样本相撞',
  orphan: '标了不该买，该怎么处理',
  escalation: '改过两轮，还差在哪',
  deferral: '两次挪到下一轮',
  chat: '这种情形该怎样',
}
export function kindText(q: ChoiceQuestion): string {
  const on = (role: ItemRole) => [...(q.items ?? []), ...(q.words ?? [])].filter(x => x.role === role)
  if (on('against').length) return '前后说法不一致'
  if (!on('compare').length) return KIND_OF[q.type]
  const marks = (role: ItemRole) => new Set((q.items ?? []).filter(x => x.role === role).map(markOf))
  const [a, b] = [marks('asked'), marks('compare')]
  return a.size === 1 && b.size === 1 && ![...a, ...b].includes(null) && ![...a].some(m => b.has(m))
    ? '该买的和不该买的，差在哪' : '放在一起比，差在哪'
}

/** 对话里答过的题的键(questionKey):后端照账本对好(逐天题对他在对话里说过的那一天),页面不再判。 */
export function chatAnsweredKeys(chat: readonly ChatAnswer[] | undefined): Set<string> {
  return new Set((chat ?? []).map(c => questionKey(c.pattern, c.question)))
}

/** 页面上答一道题的一条记录:value 是存进操作的值(反馈带 symbol)。 */
export interface AnswerRecord { kind: 'feedback' | 'reply'; id: string; value: Record<string, unknown> }

/** 一道答过的题现在的作答,翻看、改答案用。via:页面上答的(page)或会话在对话里替他记下的(chat);at 是时刻(UTC,可直接
 *  按字比先后);choice、option 同草稿;scope 答 no / other 时的范围(他后来在侧栏拖成一段的是 range);note 是附的一句,
 *  said 是对话里他的原话(只有 chat 有);records 是页面上答它的全部记录,改答案时换掉它们;ownNote 为假时这条反馈他在侧栏
 *  里写过(一行一行的话、挂的 node、和别处共享),附的话这里不改。 */
export interface SavedAnswer {
  via: 'page' | 'chat'; at: string
  choice: QuestionChoice; option: OptionKey | null; scope: QuestionScope | 'range' | null; note: string; said: string | null
  records: AnswerRecord[]; ownNote: boolean
}

/** 还没存完的作答的时刻:比哪个时刻都晚。 */
export const UNSAVED_AT = '9999'
/** 标注修改引用里的时刻(`<机器名>-<YYYYMMDDTHHMMSS.mmmZ>-<序号>#<第几条>`)写成 ISO;还没存完的(没有引用)为 UNSAVED_AT。 */
function refAt(ref: string | undefined): string {
  const m = /-(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})(\d{2}\.\d{3}Z)-\d+#\d+$/.exec(ref ?? '')
  return m ? `${m[1]}-${m[2]}-${m[3]}T${m[4]}:${m[5]}:${m[6]}` : UNSAVED_AT
}

function savedReply(r: AnnReply, at: string): SavedAnswer {
  return { via: 'page', at, choice: r.value === 'choice' ? 'option' : r.value as QuestionChoice, option: r.option ?? null,
           scope: null, note: r.note ?? '', said: null, records: [{ kind: 'reply', id: r.id, value: { ...r } }], ownNote: true }
}

function savedAsked(f: AnnFeedback, symbol: string, at: string): SavedAnswer {
  const neg = f.answer === 'neg'
  return { via: 'page', at, choice: !neg ? 'yes' : f.other ? 'other' : 'no', option: null, scope: neg ? f.target : null,
           note: f.note ?? '', said: null, records: [{ kind: 'feedback', id: f.id, value: feedbackValue(symbol, f) }],
           ownNote: !f.lines && !f.issue && !f.nodes?.length }
}

function savedChat(c: ChatAnswer): SavedAnswer {
  const choice = c.value === 'choice' ? 'option' : c.value === 'no' && c.other ? 'other' : c.value
  return { via: 'chat', at: c.at ?? '', choice, option: c.option ?? null, scope: c.scope ?? null, note: '', said: c.note ?? null,
           records: [], ownNote: true }
}

/** 每道答过的题现在的作答 {questionKey: 作答}(判法同后端 ledger.answer_of):页面上答的和对话里答的取晚的;一道题有几条
 *  页面记录(两台机器各答一次)取晚的,其余也在 records 里;逐天题没有自己的作答时,认他对那一天说过的还算 / 不算。 */
export function savedAnswers(questions: readonly Question[], read: Pick<AnnRead, 'state' | 'revs'> | null,
                             chat: readonly ChatAnswer[] = []): Map<string, SavedAnswer> {
  const own = new Map<string, SavedAnswer[]>()
  const days = new Map<string, SavedAnswer[]>()
  const put = (m: Map<string, SavedAnswer[]>, k: string, a: SavedAnswer) => { m.set(k, [...(m.get(k) ?? []), a]) }
  for (const c of read?.state.charts ?? []) for (const f of c.feedback ?? []) {
    if (f.source === 'asked' && f.question) put(own, questionKey(f.pattern, f.question), savedAsked(f, c.symbol, refAt(read?.revs.feedback?.[f.id])))
  }
  for (const r of read?.state.replies ?? []) {
    if (r.value === 'wrong') continue
    const a = savedReply(r, refAt(read?.revs.reply?.[r.id]))
    if (r.question !== null) put(own, questionKey(r.pattern, r.question), a)
    if (isDayReply(r) && r.feedback && r.date) put(days, dayKey(r.pattern, r.feedback, r.date), a)
  }
  const said = new Map(chat.map(c => [questionKey(c.pattern, c.question), savedChat(c)]))
  const out = new Map<string, SavedAnswer>()
  for (const q of questions) {
    const key = questionKey(q.pattern, q.id)
    const mine = own.get(key) ?? []
    const day = isDay(q) ? days.get(dayKey(q.pattern, q.feedback, q.date)) ?? [] : []
    const page = (mine.length ? mine : day).reduce<SavedAnswer | null>((a, b) => (a && a.at > b.at ? a : b), null)
    const inChat = said.get(key) ?? null
    // 逐天题在对话里说的还算 / 不算记在那一天上,不是记在题上:题自己在页面上有作答的,以题的为准
    const onDay = isDay(q) && (inChat?.choice === 'upheld' || inChat?.choice === 'cleared')
    const best = !page ? inChat : inChat && inChat.at > page.at && !(onDay && mine.length) ? inChat : page
    if (!best) continue
    const records = [...mine, ...day].flatMap(a => a.records).filter((r, i, all) => all.findIndex(x => x.id === r.id) === i)
    // 要原地改的那条排第一
    out.set(key, { ...best, records: [...records.filter(r => r.id === best.records[0]?.id),
                                      ...records.filter(r => r.id !== best.records[0]?.id)] })
  }
  return out
}

/** 还摆着的题:没有作答的(逐天题另要他没在页面上对那一天说过;会话在对话里替他记下作答的也算答过,见 chat),
 *  按 rank、摆题时刻、题号排。 */
export function openQuestions(questions: readonly Question[], state: AnnState | null,
                              chat: ReadonlySet<string> = new Set()): Question[] {
  const done = answeredKeys(state)
  const said = saidDays(state)
  return questions.filter(q => !done.has(questionKey(q.pattern, q.id)) && !chat.has(questionKey(q.pattern, q.id))
                               && !(isDay(q) && said.has(dayKey(q.pattern, q.feedback, q.date)))).sort((a, b) =>
    a.rank - b.rank || (a.created < b.created ? -1 : a.created > b.created ? 1 : 0)
    || idSeq(a.id) - idSeq(b.id) || (a.id < b.id ? -1 : a.id > b.id ? 1 : 0))
}

/** 清单上的一行:一道题;逐天题是同一条反馈的几天并成一行,days 是那几天(按日期排),question 是其中最新摆的那道(题面照
 *  它)。别的题 days 为 null。 */
export interface RowOf { key: string; question: Question; days: DayQuestion[] | null }
/** 一道题归在哪一行:逐天题按 pattern 加反馈,别的题就是它自己(questionKey)。 */
export const rowKey = (q: Question): string => questionKey(q.pattern, isDay(q) ? `day ${q.feedback}` : q.id)

/** 几道题排成清单上的几行,先后照给的题(并起来的一行排在它第一道的位置)。同一天摆了两道的(两台机器各摆了一次)只留一道:
 *  对一天只能说一次,说了另一道也就不摆了。 */
export function questionRows(questions: readonly Question[]): RowOf[] {
  const out = new Map<string, RowOf>()
  for (const q of questions) {
    const key = rowKey(q)
    const row = out.get(key)
    if (!row) out.set(key, { key, question: q, days: isDay(q) ? [q] : null })
    else if (isDay(q)) {
      if (!row.days!.some(d => d.date === q.date)) row.days!.push(q)
      if (q.created > row.question.created) row.question = q
    }
  }
  for (const r of out.values()) r.days?.sort((a, b) => (a.date < b.date ? -1 : a.date > b.date ? 1 : 0))
  return [...out.values()]
}

/** 并成一行的几天各自要存的答法:markOf 给出他逐天点的(还带 / 不带),没点的照 rest(「其余几天」那一排点的);两样都
 *  没有的不在里面,照旧摆着。 */
export function dayAnswers(days: readonly DayQuestion[], markOf: (q: DayQuestion) => DayReply | undefined,
                           rest: QuestionChoice | null): Map<string, DayReply | 'drop' | 'later'> {
  const all = rest === 'upheld' || rest === 'cleared' || rest === 'drop' || rest === 'later' ? rest : null
  return new Map(days.flatMap((q) => {
    const v = markOf(q) ?? all
    return v ? [[q.id, v] as const] : []
  }))
}
/** 几天的答法数成一句:「upheld 9 cleared 3」,一天的只写答法。 */
export function countText(values: Iterable<DayReply | 'drop' | 'later'>): string {
  const all = [...values]
  const n = (['upheld', 'cleared', 'drop', 'later'] as const).map(v => [v, all.filter(x => x === v).length] as const).filter(x => x[1])
  return all.length === 1 ? all[0] : n.map(([v, k]) => `${v} ${k}`).join(' ')
}

/** 该不该买的答法按钮的先后:yes、no(带了 about 再加 other);带了推荐(且不是没标过的买点)时推荐的那个排第一。 */
export function choiceOrder(q: BuyQuestion): ('yes' | 'no' | 'other')[] {
  const base: ('yes' | 'no' | 'other')[] = q.about ? ['yes', 'no', 'other'] : ['yes', 'no']
  const rec = shownRecommendation(q)
  return rec ? [rec, ...base.filter(c => c !== rec)] : base
}

/** 该不该买的题页面上显示的推荐:没标过的买点的题一律不显示。 */
export function shownRecommendation(q: BuyQuestion): 'yes' | 'no' | null {
  return q.unannotated ? null : q.recommendation ?? null
}

/** 选择题的选项按钮的先后:推荐的排第一,其余照题里的先后。 */
export function optionOrder(q: ChoiceQuestion): { key: OptionKey; text: string }[] {
  const all = q.options.map((text, i) => ({ key: OPTION_KEYS[i], text }))
  return [...all.filter(o => o.key === q.recommendation), ...all.filter(o => o.key !== q.recommendation)]
}

/** 一句新句切成几段:会话加的字(added 里的,按出现处)单独成段、标 added,其余是他原话里的字。重叠时先出现的那处
 *  为准;空的会话加不算。 */
export function addedSegs(text: string, added: readonly string[] | undefined): { text: string; added: boolean }[] {
  const hit = new Array<boolean>(text.length).fill(false)
  for (const w of added ?? []) {
    if (!w) continue
    for (let at = text.indexOf(w); at >= 0; at = text.indexOf(w, at + 1)) hit.fill(true, at, at + w.length)
  }
  const out: { text: string; added: boolean }[] = []
  for (let i = 0; i < text.length; i++) {
    const last = out[out.length - 1]
    if (last && last.added === hit[i]) last.text += text[i]
    else out.push({ text: text[i], added: hit[i] })
  }
  return out
}

/** 起草题一处摆出来的一行:kept 定义里原有、这次不动的字,或 piece 一条改动(旧句、新句)。 */
export type DraftRow = { kept: string } | { piece: DraftPiece }

/** 特征定义里挂在某一条下面的「出处:」「会话加:」行(写法见后端 path2_web/annotation/feature_definition.py)。 */
const ATTR_LINE = /^\s*(出处|会话加)\s*[:：]/

/** 起草题一处按先后摆出的几行,连不动的字一起:只摆改动,他会把要加的几句当成整个定义。
 *  - pattern 定义:照定义从头到尾,不动的几行(kept)和改动交错着排,kept 与新句合起来就是点 approve 之后的全文。改动对
 *    不上定义时(不是 draft.py 摆的题)只列改动;
 *  - 特征定义:改动按条列、每条写着在哪(at),不动的几行放在最前;其中的出处、会话加不列(features 页看得到)。新建的、
 *    整段改写的(旧全文是一条改动),改动已经是全文,没有不动的。 */
export function draftRows(part: DraftPart): DraftRow[] {
  const changes = part.pieces.map(piece => ({ piece }))
  const base = part.base ? part.base.split('\n') : []
  const text = part.definition ? part.definition.split('\n') : []
  if (part.target === 'feature') {
    if (part.pieces.some(p => p.at === undefined)) return changes
    const had = new Set(base)
    const kept = text.filter(t => had.has(t) && !ATTR_LINE.test(t))
    return kept.length ? [{ kept: kept.join('\n') }, ...changes] : changes
  }
  const startsWith = (lines: string[], at: number, want: string[]) => want.every((t, n) => lines[at + n] === t)
  /** 从旧的第 i 行、新的第 j 行起,把第 k 条及以后的改动安进去;安不下为 null。 */
  const place = (k: number, i: number, j: number): DraftRow[] | null => {
    const piece = part.pieces[k]
    const old = piece?.old?.split('\n') ?? []
    const fresh = piece?.new?.split('\n') ?? []
    for (let n = 0; ; n++) {
      const kept: DraftRow[] = n ? [{ kept: text.slice(j, j + n).join('\n') }] : []
      if (!piece && i + n === base.length && j + n === text.length) return kept
      if (piece && startsWith(base, i + n, old) && startsWith(text, j + n, fresh)) {
        const rest = place(k + 1, i + n + old.length, j + n + fresh.length)
        if (rest) return [...kept, { piece }, ...rest]
      }
      if (i + n >= base.length || j + n >= text.length || base[i + n] !== text[j + n]) return null
    }
  }
  return place(0, 0, 0) ?? changes
}

/** 选择题里键为 key 的那个选项的原文(题里没有为 null)。 */
export function optionText(q: ChoiceQuestion, key: OptionKey | null | undefined): string | null {
  const i = key ? OPTION_KEYS.indexOf(key) : -1
  return i >= 0 && i < q.options.length ? q.options[i] : null
}

/** 题问的那天在当前 app 下:这一天(point)、这一族(family)的范围与基准 event 起止;那天不买时 point 为 null,
 *  取不出一族时 family 为 null。refNode 是 mapping 声明的基准 node(没声明时取不出 reference,也为 null)。
 *  这一族:买点日含这天的第一个 hit 所在的那一族(hits 行里起点相同的那些 hit),范围是这一族全部买点日的首尾,
 *  起点 family_start 是这一族的起点日期(同侧栏选中一族时打开面板的取法,stores/feedback.ts 的 selTarget)。 */
export interface BuyRanges {
  point: { start: string; end: string; reference: FeedbackReference } | null
  family: { start: string; end: string; family_start: string; reference: FeedbackReference } | null
}

export function buyRanges(hits: readonly HitDict[], events: readonly EventDict[], endNode: string | null | undefined,
                          dates: readonly string[], date: string, refNode: string | null): BuyRanges {
  const none: BuyRanges = { point: null, family: null }
  const day = dates.indexOf(date)
  if (day < 0 || refNode === null) return none
  const byId = new Map(events.map(e => [e.instance_id, e]))
  const buying = hits.filter(h => buyDaysOf(h, byId, endNode).includes(day))
  if (!buying.length) return none
  const spans = referenceSpans(buying, events, refNode, dates)
  if (!spans.length) return none
  const point = { start: date, end: date, reference: { node: refNode, spans } }
  const fam = hits.filter(h => h.start_idx === buying[0].start_idx)
  const days = fam.flatMap(h => buyDaysOf(h, byId, endNode))
  const famSpans = referenceSpans(fam, events, refNode, dates)
  const start = dates[Math.min(...days)], end = dates[Math.max(...days)], famStart = dates[buying[0].start_idx]
  const family = start && end && famStart && famSpans.length
    ? { start, end, family_start: famStart, reference: { node: refNode, spans: famSpans } } : null
  return { point, family }
}

/** 一次作答的草稿:点了哪个答法、选择题点的哪个选项(其余为 null)、范围、附的一句。 */
export interface AnswerDraft {
  choice: QuestionChoice | null; option: OptionKey | null; scope: QuestionScope | null; note: string
}

/** 存不了的原因:choice 没点答法(选择题没点选项);scope 答 no / other 没点这一天 / 这一族;note 答 other 没写是
 *  什么毛病;not_bought 当前 app 不在题问的那天买(或这张图还没在 compare 里打开),答不了 yes / no / other;
 *  no_family 点了这一族、却取不出这一族。选择题的选项、drop、later 不看图,点了就存得了。 */
export type AnswerProblem = 'choice' | 'scope' | 'note' | 'not_bought' | 'no_family'

export function answerProblems(d: AnswerDraft, ranges: BuyRanges | null): AnswerProblem[] {
  if (d.choice === null) return ['choice']
  if (d.choice === 'option') return d.option ? [] : ['choice']
  if (isReplyChoice(d.choice)) return []
  const out: AnswerProblem[] = []
  if (!ranges?.point) out.push('not_bought')
  if (d.choice !== 'yes') {
    if (d.scope === null) out.push('scope')
    else if (d.scope === 'family' && ranges?.point && !ranges.family) out.push('no_family')
  }
  if (d.choice === 'other' && !d.note.trim()) out.push('note')
  return out
}

/** 答过的题打开时的草稿:就是现在的作答(范围是一段的,point / family 都不点)。 */
export function draftOf(a: SavedAnswer): AnswerDraft {
  return { choice: a.choice, option: a.option, scope: a.scope === 'range' ? null : a.scope, note: a.note }
}
/** 草稿里答的和存着的是不是同一个答案(附的话不算)。 */
export function sameAnswer(d: AnswerDraft, a: SavedAnswer): boolean {
  const was = draftOf(a)
  return d.choice === was.choice && d.option === was.option && d.scope === was.scope
}
/** 答过的题,草稿和存着的有没有不一样(答案或附的话)。 */
export const isRevised = (d: AnswerDraft, a: SavedAnswer): boolean => !sameAnswer(d, a) || d.note.trim() !== a.note.trim()
/** 改答过的题时存不了的原因:答案没变、只改附的话的不看图;其余同 answerProblems。 */
export function revisionProblems(d: AnswerDraft, a: SavedAnswer, ranges: BuyRanges | null): AnswerProblem[] {
  if (!a.records.length || !sameAnswer(d, a)) return answerProblems(d, ranges)
  return d.choice === 'other' && !d.note.trim() ? ['note'] : []
}

/** 这一改会丢掉他在侧栏里写的东西:写过的「不是」改成「是」、drop、later,那条反馈里一行一行的话、挂的 node 就没了。 */
export const losesWords = (d: AnswerDraft, a: SavedAnswer): boolean =>
  !a.ownNote && (a.choice === 'no' || a.choice === 'other') && d.choice !== 'no' && d.choice !== 'other'

/** 起草题已经照他点的 approve 写进定义了(状态的 drafted 里有它):改答案撤不回写进去的字,所以不让改。 */
export function isWritten(q: Question, state: AnnState | null): boolean {
  return isDraft(q) && (state?.drafted ?? []).some(d => d.question === q.id && q.parts.some(p =>
    p.target === d.kind && (p.target === 'pattern' ? p.name === d.id : !p.feature || p.feature === d.id)))
}

/** 题带出的作答改了之后的值:old 是存着的那条。只改附的话的,其余原样;改了答案的照新答案重写,范围没动的基准 event
 *  起止照旧(后端不许按当前这一版重算),还是「不是」的,他在侧栏里一行一行写的话、挂的 node、共享标识都留着。
 *  ranges、origin 只在改了答案时用到。 */
export function revisedFeedback(old: AnnFeedback, q: BuyQuestion, d: AnswerDraft, saved: SavedAnswer, ranges: BuyRanges | null,
                                origin: { app_id: string; app_ver: string } | null): AnnFeedback {
  const note = d.note.trim()
  if (sameAnswer(d, saved)) {
    if (!saved.ownNote) return old
    const { note: _n, note_exits: _x, ...rest } = old
    return note === saved.note.trim() ? old : note ? { ...rest, note } : rest
  }
  const next = askedFeedback(q, d, ranges!, { ...origin!, id: old.id })
  if (old.reference && next.start === old.start && next.end === old.end && next.target === old.target) {
    next.reference = old.reference
    next.app_id = old.app_id
    next.app_ver = old.app_ver
  }
  if (next.answer === 'neg' && old.answer === 'neg' && !saved.ownNote) {
    for (const k of ['note', 'nodes', 'issue', 'lines', 'note_exits'] as const) {
      if (old[k] === undefined) delete next[k]
      else (next as unknown as Record<string, unknown>)[k] = old[k]
    }
  }
  return next
}

/** 题带出的作答(yes / no / other;条件已满足时调用):状态里的反馈形状(不带 symbol,存时经 feedbackValue 带上)。
 *  附的一句去掉首尾空白,空的不带。 */
export function askedFeedback(q: BuyQuestion, d: AnswerDraft, ranges: BuyRanges,
                              origin: { id: string; app_id: string; app_ver: string }): AnnFeedback {
  const fam = d.choice !== 'yes' && d.scope === 'family' ? ranges.family! : null
  const range = fam ?? ranges.point!
  const fb: AnnFeedback = {
    id: origin.id, pattern: q.pattern, app_id: origin.app_id, app_ver: origin.app_ver,
    start: range.start, end: range.end, target: fam ? 'family' : 'point', source: 'asked',
    answer: d.choice === 'yes' ? 'pos' : 'neg', reference: range.reference, question: q.id,
  }
  const note = d.note.trim()
  if (note) fb.note = note
  if (fam) fb.family_start = fam.family_start
  if (d.choice === 'other') fb.other = true
  return fb
}

/** 回答记录(选择题的选项 / 起草题的 approve、reject / 逐天题的 upheld、cleared / drop / later;条件已满足时调用)
 *  的值。逐天题的 upheld、cleared 另带问的那条反馈与那一天。 */
export function replyOf(q: Question, d: AnswerDraft, id: string): AnnReply {
  const value = d.choice === 'option' ? 'choice' : isReplyChoice(d.choice) ? d.choice : 'later'
  const r: AnnReply = { id, pattern: q.pattern, question: q.id, value }
  const note = d.note.trim()
  if (note) r.note = note
  if (value === 'choice') r.option = d.option!
  if ((value === 'upheld' || value === 'cleared') && isDay(q)) {
    r.feedback = q.feedback
    r.date = q.date
  }
  return r
}

/** 反馈面板上把 skill 判的那天改判(他说这天还算 / 不算):一条 question 为 null 的回答记录。 */
export function dayVerdictReply(pattern: string, feedback: string, date: string, value: DayReply, id: string): AnnReply {
  return { id, pattern, question: null, value, feedback, date }
}
