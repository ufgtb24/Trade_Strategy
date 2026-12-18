/**
 * 反馈(feedback,spec 6.13)界面侧的纯函数:图上(▼ / 族 / 拖选)、作答面板、侧栏 feedback 页共用。
 * 不碰网络和界面;记录形状见 annotate/model.ts 的 AnnFeedback,读写与面板状态见 stores/feedback.ts。
 *
 * - 同范围查重(findSameRange):这只股票、这个 pattern 已有 start、end 完全相同的反馈时,面板直接打开那条;
 *   只认用户的反馈(isOwnFeedback),盲看标记创建后不可改,不拿来打开;
 * - 范围里的正样本(posSamplesInside):这只股票上当前 pattern 的 pos 样本,样本日落在 [start, end] 里。
 *   面板与记号悬停提示 `pos sample inside`,不拦;
 * - 买点日(buyDatesIn / hitsBuyingIn):hit 的买点日按 eval_meta 的买点 node 取(render/fold.ts 的 buyDaysOf,
 *   与图上 ▼、后端判反馈状态同一口径),K 线下标经这只股票的交易日换成日期;
 * - 基准 event 起止(referenceSpans、referenceSpansIn):新建反馈时,从在买的 hit 里取 mapping 声明的基准 node 的
 *   event 起止,存进记录的 reference(spec 6.13;后端 path2_web/app_run.py 的 reference_events 同口径:hit 绑定的
 *   事件及其直接子段)。整族反馈取这一族的 hit;一天、一段的反馈(和拖边改起止)取买点日落在这一天、这段日期里的
 *   hit,跨了几次形状就几段。一条反馈收进来的 hit(feedbackHits,连同用户的逐天判断、正样本日与并上的切法记录)
 *   照后端判法(path2_web/annotation/match.py 的 feedback_hits)写。都与后端逐例通过同一份例子文件
 *   tests/path2_web/fixtures/reference_examples.json;
 * - 保存条件(saveProblems):与后端对不带 answer 的反馈的校验一致(path2_web/annotation/store.py 模块说明
 *   「反馈」),不满足的不送:note 必须写(去掉首尾空白后判空,比后端略严:全是空格的理由不算写了;带 lines 的
 *   按「至少一行有字」判);node 可点可不点(一个都不点 = 问题不在某一块上或说不清,由 note 说);新建的反馈
 *   (三种都是)必须带 reference(在买的 hit 里取不出基准 event 时存不了),改已有的 note、node、issue 时原样带着
 *   (原来没有的不补);
 * - 面板写出的反馈一律是不带 answer、不带 dag 的形状(draftToFeedback),两种写法:一行一行写、挂了行首的存成
 *   新形状(lines,note 与 nodes 由它派生,不 trim、不带顶层 issue);没挂行首的照旧存一段 note + 点出的 node
 *   (旧形状)。以前存下的带 answer(可能还带 dag)的记录照样读得出、打得开,经面板保存后就改写成不带它们的;
 * - node 按钮(nodeChoices):拓扑里的全部 node(含否定边上的、不在任何 hit 里的),按拓扑顺序(即 band 的顺序);
 *   记录里有、当前拓扑里已没有的排在最后。只读拓扑,不认任何具体事件类型;
 * - 旧形状的 issue(几处反馈共享同一份内容:pattern、note、nodes;各处只有股票和日期范围不同;一行一行写的共享挂在
 *   行上,见 annotate/sharedLines.ts):
 *   · 分组(issueGroups):组键 = 记录上的 issue 值,不带的用自己的编号(自成一个只有一处的 issue);只有用户自己
 *     挑的参与共享,盲看标记各自一组;
 *   · 面板里可挑的 issue(issueChoices):当前 pattern 里除了「只有正在改的这一处自己」以外的各组,
 *     最近用过的在前——没有时间戳可用,按组内各处编号里序号的最大值从大到小排(待验证);
 *   · 内容改没改(sameContent):note 去首尾空白后比、nodes 按集合比。旧记录上的 answer、dag 不属于内容,不比;
 *   · 新的 issue 值(nextIssueValue):`i-<机器名>-<n>`,n = 眼下全部股票、全部 pattern 已有 issue 值里同机器名的
 *     最大序号加一。不走对象编号的序列(那个序列只按对象编号推进,issue 值不是对象编号);
 *   · 一次保存要动哪些记录(planIssueSave):这一处带不带 issue 值、同一批里还要改哪些别的处。后端要求带同一个
 *     issue 值的各处内容相同,所以改共享内容必须一批改完;
 *   · 和几处共享(sharedPlaces,图上记号的悬停):旧形状数它的 issue,一行一行写的数它共享得最多的那一行。
 * - 侧栏分组(groupsOf、feedbackGroups;规格 `.scratch/feature-unification/spec.md` 第 8 节「侧栏 `feedback` 页按特征
 *   分组」,和会话侧 path2_web/annotation/heads.py 的 group_places 同一种分法,只在下面「没接上的主动引用」一处不同):
 *   一个特征一组,一处的原话里引用了几个特征(主动引用和自动匹配都算,退出的不算;认法是 annotate/mentions.ts 的同一条
 *   规则,连同名字历史),就同时在几组;一行一行写的反馈里没有引用的一行按这一行成组(共享的按共享标识);旧形状照旧
 *   一个 issue 一组。面板里挑旧 issue、改共享内容仍按上面的 issueGroups,和侧栏的分组是两回事;
 *   · 没接上的主动引用(标的字还没有特征叫它,多是新版第一次保存之前、补建还没做的那些):按它的字成一组,和保存补建
 *     之后那个特征的组是同一组(组名都按名字取)。会话侧把这种行按行成组;
 *   · 组的次序(sortFeedbackGroups):有朱红的组在前、其次有 unjudged 或不买了却还挂着原因标签的,其余在后;同档按组里
 *     排第一的那一处(sortFeedbackRows 的次序),组内各处也按它排;
 *   · 组头的计数(groupCount):颜色按处算、不按特征分,一处还在买,它所在的每一组都算它。
 * - 侧栏排序(sortFeedbackRows):朱红在前、其次是 unjudged(同一次形状上还在买你没评过的日子)和不买了却还挂着原因标签的、
 *   其余在后,同档按股票、start、end、编号(同后端状态接口)。状态与朱红与否只照后端给的 status、red,前端不自己判。
 */
import type { EventDict, FeedbackStatusItem, FeedbackVerdict, HitDict, Topology } from '../types'
import { buyDaysOf } from '../render/fold'
import { feedbackDaysLines } from '../render/feedbackStrip'
import { bi, biJoin, type Bi } from '../i18n/tipText'
import { TRAIN_END } from './directLinks'
import { recordMentionLines } from './exits'
import { mentions, trimName, type MentionFeature, type MentionState } from './mentions'
import {
  copyAnnLine, copyNoteExits, copyReference, cutSpan, idSeq, isOwnFeedback, lineText, linesNodes, linesNote, type AnnChart, type AnnRead,
  type AnnCut, type AnnFeature, type AnnFeedback, type AnnLine, type AnnSample, type FeedbackReference, type FeedbackTarget,
  type NoteExit,
} from './model'

/** 反馈落成的那段日期(还没作答):股票、起止、从哪来;family 另带这一族的起点日期;基准 event 起止 reference
 *  新建时现取(整族从这一族的 hit 取,一天、一段从这段日期里在买的 hit 取),改已有的一条时是它存下的(没存过
 *  就没有),拖边改起止时按当前版重取。 */
export interface FeedbackRange {
  symbol: string
  start: string
  end: string
  target: FeedbackTarget
  family_start?: string
  reference?: FeedbackReference
}

/** 面板里正在写的一条反馈:范围加理由、点出的 node(都可能还没填);issue 是这一处要带的
 *  issue 值(没有即不带,由 planIssueSave 定)。lines 是一行一行写的(新形状):带它时 note、nodes 由它派生,
 *  issue 不看。 */
export interface FeedbackDraft extends FeedbackRange {
  note?: string
  nodes?: string[]
  issue?: string | null
  lines?: AnnLine[]
  /** 旧形状 note 上的退出(文字之外的清单;对的是存下的那段 note,即去掉首尾空白后的);带 lines 的不带它 */
  note_exits?: NoteExit[]
}

/** 后端状态接口给的一条去掉编号(stores/feedback.ts 按编号存):status 读不到行情时为 null。 */
export type FeedbackStatusOf = Omit<FeedbackStatusItem, 'id'>

/** 侧栏一行:反馈连同它所在的股票。 */
export interface FeedbackRow { symbol: string; feedback: AnnFeedback }

/**
 * 保存条件没满足的地方(面板里标出缺什么):
 * - note:没写理由(去掉首尾空白后为空);
 * - nodes:点出的 node 有重复或空的;
 * - range:日期写法不对或 start 晚于 end;after_train_end:end 晚于训练段末日;
 * - point:point 的 start 与 end 不是同一天;
 * - family_start:family 没有起点或起点晚于 start,或不是 family 却带了起点;
 * - reference:新建的反馈没有基准 event 起止(在买的 hit 里取不出基准 node 的 event),或它的形状不对。
 * 后五种由图上取范围的代码保证,正常不会出现(reference 只在 app 的 hit 里没有声明的基准 node 时出现);列出来是为了
 * 和后端校验逐条对上。
 */
export type FeedbackProblem =
  | 'note' | 'nodes' | 'range' | 'after_train_end' | 'point' | 'family_start' | 'reference'

const DATE_RE = /^\d{4}-\d{2}-\d{2}$/

/** 同范围查重:这只股票上这个 pattern 已有 start、end 完全相同、用户的反馈就给出它,没有为 null。 */
export function findSameRange(chart: AnnChart | null | undefined, pattern: string | null,
                              start: string, end: string): AnnFeedback | null {
  if (!chart || pattern === null) return null
  return chart.feedback?.find(f => isOwnFeedback(f) && f.pattern === pattern
                                   && f.start === start && f.end === end) ?? null
}

/** 范围里当前 pattern 的正样本(这只股票的,样本日落在 [start, end] 里),按样本日。 */
export function posSamplesInside(chart: AnnChart | null | undefined, pattern: string | null,
                                 start: string, end: string): AnnSample[] {
  if (!chart || pattern === null) return []
  return chart.samples.filter(s => s.pattern === pattern && s.judgment === 'pos' && start <= s.date && s.date <= end)
}

/** 一次 hit 的买点日(日期,升序);下标超出交易日的丢掉。 */
function hitBuyDates(h: HitDict, byId: ReadonlyMap<string, EventDict>, endNode: string | null | undefined,
                     dates: readonly string[]): string[] {
  return buyDaysOf(h, byId, endNode).map(i => dates[i]).filter((d): d is string => d !== undefined)
}

/** 买点日落在 [start, end] 里的那些 hit(按结果里的先后)。dates 是这只股票的交易日(K 线下标 → 日期)。 */
export function hitsBuyingIn(hits: readonly HitDict[], events: readonly EventDict[], endNode: string | null | undefined,
                             dates: readonly string[], start: string, end: string): HitDict[] {
  const byId = new Map(events.map(e => [e.instance_id, e]))
  return hits.filter(h => hitBuyDates(h, byId, endNode, dates).some(d => start <= d && d <= end))
}

/** 一次 hit 的基准 event:它绑定的事件(node_index)和它们的直接子段(child_refs,只下一级)里,node 是 refNode 的;
 *  按编号去重,先后照遍历顺序。只下一级:单股预览的序列化只挖一级子段,后端 reference_events 同口径。 */
function hitReferenceEvents(h: HitDict, byId: ReadonlyMap<string, EventDict>, refNode: string): EventDict[] {
  const out = new Map<string, EventDict>()
  for (const iid of Object.values(h.node_index ?? {})) {
    const e = byId.get(iid)
    if (!e) continue
    if (e.node_id === refNode) out.set(e.instance_id, e)
    for (const ids of Object.values(e.child_refs ?? {})) for (const cid of ids) {
      const c = byId.get(cid)
      if (c && c.node_id === refNode) out.set(c.instance_id, c)
    }
  }
  return [...out.values()]
}

/** 事件的起止换成日期对,去重、按起止排序(不合并);下标超出交易日的丢掉。 */
function spansOf(events: readonly EventDict[], dates: readonly string[]): [string, string][] {
  const seen = new Map<string, [string, string]>()
  for (const e of events) {
    const a = dates[e.start_idx], b = dates[e.end_idx]
    if (a !== undefined && b !== undefined) seen.set(`${a}|${b}`, [a, b])
  }
  return [...seen.values()].sort((x, y) => (x[0] < y[0] ? -1 : x[0] > y[0] ? 1 : x[1] < y[1] ? -1 : x[1] > y[1] ? 1 : 0))
}

/**
 * 新建整族反馈时要存的基准 event 起止:这一族各 hit(hits,调用方按族起点挑好)的基准 node 的 event 起止,
 * 去重、按起止排序,不合并(同一族里起点相同、终点不同的几个阶跃各是一段)。没有一个时为空数组。
 */
export function referenceSpans(hits: readonly HitDict[], events: readonly EventDict[], refNode: string,
                               dates: readonly string[]): [string, string][] {
  const byId = new Map(events.map(e => [e.instance_id, e]))
  return spansOf(hits.flatMap(h => hitReferenceEvents(h, byId, refNode)), dates)
}

/**
 * 新建一天、一段的反馈(和拖边改起止)时要存的基准 event 起止:买点日落在 [start, end] 里的各 hit 的基准 node 的
 * event 起止(同 referenceSpans:去重、按起止排序、不合并;范围跨了几次形状就几段)。一个都没有时为空数组。
 */
export function referenceSpansIn(hits: readonly HitDict[], events: readonly EventDict[], endNode: string | null | undefined,
                                 dates: readonly string[], start: string, end: string, refNode: string): [string, string][] {
  return referenceSpans(hitsBuyingIn(hits, events, endNode, dates, start, end), events, refNode, dates)
}

/** 两段日期有没有共用的 K 线(两端都含;日期都是交易日)。 */
const overlaps = (a: readonly [string, string], b: readonly [string, string]): boolean => a[0] <= b[1] && b[0] <= a[1]

/**
 * 认一条反馈的同一次形状用的起止(同后端 path2_web/annotation/match.py 的 reference_spans_with_cuts):存下的基准 event 起止,
 * 并上这一次形状上用户对基准 node 的切法——cuts 里 node 是 refNode、拨过或认可过的(否认、补认不算)、用户那段
 * (cutSpan)或 ref、见到的段和存下的某一段共用 K 线的那几份,并进它们的用户那段。是并上不是替换,不改反馈存下的
 * 起止。存下的基准 node 不是 refNode、或没存时为 null(没有同一次形状,也就不并切法记录)。
 */
export function referenceSpansWithCuts(fb: { reference?: FeedbackReference | null }, refNode: string | null,
                           cuts: readonly AnnCut[] = []): readonly (readonly [string, string])[] | null {
  if (!fb.reference || refNode === null || fb.reference.node !== refNode) return null
  const stored = fb.reference.spans
  if (!stored.length) return stored
  const joined: [string, string][] = []
  for (const c of cuts) {
    if (c.node !== refNode || c.deny || c.add) continue
    const mine = cutSpan(c)
    if (!mine) continue
    const marks: (readonly [string, string])[] = [mine, ...c.seen, ...(c.ref ? [c.ref] : [])]
    if (marks.some(a => stored.some(b => overlaps(a, b)))) joined.push(mine)
  }
  return [...stored, ...joined]
}

/**
 * 一条反馈收进来的 hit(选中这条反馈时它牵出的 hit,stores/view.ts):和后端判它的颜色同一个口径
 * (path2_web/annotation/match.py 的 feedback_hits),即让它朱红或 unjudged 的那些 hit——有一个买点日:
 * 落在 [start, end] 里;或是用户说「还算」的(verdict.upheld,不论哪一族);或这个 hit 在同一次形状上(三种反馈
 * 一样:基准 event 与它存下的某一段共用 K 线;买点日不论在哪)、这天不是用户的正样本日。用户说「不算」的日子
 * (verdict.cleared)一律不计;用户的正样本日(posDays,这只股票上当前 pattern 的正样本的样本日)按「不算」算,
 * 但只扣同一次形状上、范围外、用户没评过的那几天(范围里的、说过还算的照收,同后端 feedback_check)。
 * 逐个 hit 判、不按族合并起止。存下的基准 node 不是 refNode(mapping 现在声明的)、或没存时没有同一次形状,
 * 不退回按 family_start 对。verdict 是 /mappings 的 verdicts 里这条反馈的那一项(没有记录给 null)。按结果里的先后。
 * 认同一次形状时并上用户对基准 node 的切法(referenceSpansWithCuts,同后端 match.reference_spans_with_cuts):
 * cuts 是这张图上当前 pattern 的切法记录。
 */
export function feedbackHits(hits: readonly HitDict[], events: readonly EventDict[], endNode: string | null | undefined,
                             dates: readonly string[],
                             fb: { start: string; end: string; target?: FeedbackTarget; reference?: FeedbackReference | null },
                             refNode: string | null, verdict: FeedbackVerdict | null,
                             posDays: readonly string[] = [], cuts: readonly AnnCut[] = []): HitDict[] {
  const byId = new Map(events.map(e => [e.instance_id, e]))
  const ref = referenceSpansWithCuts(fb, refNode, cuts)
  const upheld = new Set(verdict?.upheld ?? [])
  const cleared = new Set(verdict?.cleared ?? [])
  const pos = new Set(posDays)
  return hits.filter(h => {
    const days = hitBuyDates(h, byId, endNode, dates).filter(d => !cleared.has(d))
    if (days.some(d => upheld.has(d) || (fb.start <= d && d <= fb.end))) return true
    // 走到这里的日子都在范围外、没说过还算;同一次形状上扣掉正样本日后还剩一天才收
    if (!ref || !days.some(d => !pos.has(d))) return false
    return spansOf(hitReferenceEvents(h, byId, refNode!), dates).some(a => ref.some(b => overlaps(a, b)))
  })
}

/** [start, end] 里 app 的买点日(日期,升序去重);没有为空数组(拖选范围里没有 ▼ 时不弹面板)。 */
export function buyDatesIn(hits: readonly HitDict[], events: readonly EventDict[], endNode: string | null | undefined,
                           dates: readonly string[], start: string, end: string): string[] {
  const byId = new Map(events.map(e => [e.instance_id, e]))
  const out = new Set<string>()
  for (const h of hits) for (const d of hitBuyDates(h, byId, endNode, dates)) if (start <= d && d <= end) out.add(d)
  return [...out].sort()
}

/**
 * node 按钮:拓扑里的全部 node,按拓扑里的先后(含否定边上的、这一处没有事件的:说「这里该有一个它」也要点得到)。
 * keep 是记录里已经用着的 node(行首挂着的、原来点出的):当前拓扑里已没有的也留着,排在最后,好让用户看得见、
 * 拿得掉。拓扑为 null 时只有 keep。
 */
export function nodeChoices(topology: Topology | null | undefined, keep: readonly string[] = []): string[] {
  const ordered = (topology?.nodes ?? []).map(n => n.node_id).filter((id, i, xs) => xs.indexOf(id) === i)
  const known = new Set(ordered)
  return [...ordered, ...keep.filter((id, i) => !known.has(id) && keep.indexOf(id) === i)]
}

/** 基准 event 起止的形状(同后端校验):node 非空,spans 非空,每段 start ≤ end ≤ 训练段末日。 */
function referenceOk(r: FeedbackReference): boolean {
  return typeof r.node === 'string' && r.node !== '' && Array.isArray(r.spans) && r.spans.length > 0
    && r.spans.every(sp => Array.isArray(sp) && sp.length === 2 && DATE_RE.test(sp[0]) && DATE_RE.test(sp[1])
                           && sp[0] <= sp[1] && sp[1] <= TRAIN_END)
}

/** 保存条件(同后端校验):返回没满足的地方,空数组即可以存。editing 为真表示改一条已有反馈的 note、node、issue
 *  (以前存下的反馈可能没有 reference,改的时候照样存得进);新建的、拖边改起止的按 editing 为假查(必须带)。
 *  noteOptional 为真表示改的是题带出的作答(答「不是」的那条):附的话本来就可以不写,不查 note。 */
export function saveProblems(d: FeedbackDraft, editing = false, noteOptional = false): FeedbackProblem[] {
  const out: FeedbackProblem[] = []
  const picked = d.lines ? linesNodes(d.lines) : d.nodes ?? []
  if (!noteOptional && (d.lines ? !d.lines.some(l => lineText(l).trim()) : !(d.note ?? '').trim())) out.push('note')
  if (picked.some(s => typeof s !== 'string' || s === '') || new Set(picked).size !== picked.length) out.push('nodes')
  const datesOk = DATE_RE.test(d.start) && DATE_RE.test(d.end)
  if (!datesOk || d.start > d.end) out.push('range')
  if (datesOk && d.end > TRAIN_END) out.push('after_train_end')
  if (d.target === 'point' && d.start !== d.end) out.push('point')
  const fs = d.family_start ?? null
  if (d.target === 'family' ? !fs || !DATE_RE.test(fs) || fs > d.start : fs !== null) out.push('family_start')
  const ref = d.reference ?? null
  if (ref ? !referenceOk(ref) : !editing) out.push('reference')
  return out
}

/**
 * 面板里的草稿 → 要存的反馈(保存条件已满足时调用):不带 answer、不带 dag;family_start 只在 family 时带;
 * reference 有才带;source 恒为 picked。记录的出处(编号、pattern、app、app 版本)由调用方给。
 * - 带 lines(新形状):lines 拷一份,note 与 nodes 由它派生(linesNote 不 trim,同后端比对;nodes 有才带),
 *   不带顶层 issue(共享标识挂在行上);
 * - 不带(旧形状):理由去掉首尾空白(保存条件保证非空);nodes 点了才带;issue 有才带;note_exits 有才带(它对的就是
 *   去掉首尾空白后的这段,由调用方照它算好)。
 */
export function draftToFeedback(d: FeedbackDraft, origin: { id: string; pattern: string; app_id: string; app_ver: string }): AnnFeedback {
  const fb: AnnFeedback = {
    id: origin.id, pattern: origin.pattern, app_id: origin.app_id, app_ver: origin.app_ver,
    start: d.start, end: d.end, target: d.target, source: 'picked',
  }
  if (d.lines) {
    fb.note = linesNote(d.lines)
    const nodes = linesNodes(d.lines)
    if (nodes.length) fb.nodes = nodes
  } else {
    const note = (d.note ?? '').trim()
    if (note) fb.note = note
    if (d.nodes?.length) fb.nodes = [...d.nodes]
    if (d.issue) fb.issue = d.issue
    if (d.note_exits?.length) fb.note_exits = copyNoteExits(d.note_exits)
  }
  if (d.target === 'family' && d.family_start) fb.family_start = d.family_start
  if (d.reference) fb.reference = copyReference(d.reference)
  if (d.lines) fb.lines = d.lines.map(copyAnnLine)
  return fb
}

/** 侧栏里的档:0 朱红、1 unjudged(同一次形状上还在买你没评过的日子)或不买了却还挂着会话原因标签(认法变了、
 *  毛病还在)、2 其余(状态还没取到的算其余)。同后端状态接口的排序。 */
export function feedbackRank(st: FeedbackStatusOf | null | undefined): 0 | 1 | 2 {
  return st?.red ? 0 : st?.status === 'unjudged' || (st?.status === 'unmatched' && st.tag) ? 1 : 2
}

/**
 * 侧栏 feedback 页一行的颜色档,只由接口给的 red / status / tag 推出(朱红与否仍只看 red):
 * - red:朱红,app 还在你说不该买的日子买;
 * - unjudged:浅黄、状态写 unjudged——同一次形状上还在买你没评过的日子,等你逐天判;
 * - fixed:浅蓝,改好了——不买了且会话没挂原因标签,或还在买但定义改过(接口不算红的 matched);
 * - unsure:中灰,没有定论——不买了却挂着会话原因标签(认法变了、毛病还在),或状态还没取到、读不到行情。
 */
export function feedbackTone(st: FeedbackStatusOf | null | undefined): 'red' | 'unjudged' | 'fixed' | 'unsure' {
  if (!st || st.status === null) return 'unsure'
  if (st.red) return 'red'
  if (st.status === 'unjudged') return 'unjudged'
  return feedbackRank(st) === 1 ? 'unsure' : 'fixed'
}

/**
 * 会话原因标签各个取值的悬停说明(取值在后端 path2_web/mapping.py 的 SESSION_TAGS;这里没列的照样显示,
 * 悬停写通用的一句)。标签挂不挂由后端判(match.py 的 shown_tag),页面三处照接口给的写。
 */
const TAG_HINT: Record<string, Bi> = {
  unhandled: bi('not dealt with yet: its turn has not come, you chose to leave it for now, or this version changed it but the app still buys there',
                '还没处理好：没轮到、你选了先放着，或这一版改了但还在买'),
  for_tuning: bi('the condition is already there, only its threshold is off; left for parameter tuning',
                 '条件已经有了，只是门槛不对，留给调参'),
  not_worth: bi('measured: a condition for it would not be worth adding', '量过了，为它加一条条件不划算'),
  hindsight: bi('this problem cannot be seen on the day, only afterwards, so no condition can catch it',
                '这个毛病当天看不出来，事后才看得到，所以拦不住'),
  accepted: bi('you said buying like this is fine', '你说过这种可以买'),
  redefined: bi('you said this feedback no longer counts, e.g. because you changed the 定义; not counted against the app even if it still buys (blue)',
                '你说过这条 feedback 不再作数，比如你改了定义；app 还在买也不算错，显示蓝色'),
}
const TAG_HINT_OTHER = bi('reason the session gave for this feedback', '会话给这条 feedback 写的原因')
export function tagHint(tag: string): Bi {
  return TAG_HINT[tag] ?? TAG_HINT_OTHER
}
/** 侧栏列表上面 tag 小格子的悬停:标签是什么,和各个取值的意思(一行一个,同 tagHint)。 */
export const TAG_LEGEND_TIP: Bi = biJoin([
  bi('tag: why a feedback the app still buys is not fixed yet; the session writes it after changing the app each round',
     'tag：app 还在买的 feedback 为什么还没改好，会话每轮改完 app 后写上'),
  ...Object.entries(TAG_HINT).flatMap(([tag, hint]) => [`\n· ${tag}: `, hint]),
])

/** 侧栏行与面板里状态那一格的悬停:没取到写 status not read yet;读不到行情写原因(后端的 reason_bi;老接口只有
 *  reason 时按数据原样);取到了写来由(render/feedbackStrip.ts 的 feedbackDaysLines,同图上记号的悬停,一行一组,
 *  键与日期是数据,两版相同)。 */
export function feedbackStatusTip(st: FeedbackStatusOf | null | undefined): Bi {
  if (!st) return bi('status not read yet', '状态还没取到')
  if (st.reason_bi) return st.reason_bi
  if (st.reason) return biJoin([st.reason])
  return st.days ? biJoin([feedbackDaysLines(st.days).join('\n')])
    : bi('status under the current app', '当前 app 下的状态')
}

/** 侧栏排序(feedbackRank 的三档):朱红在前、其次是 unjudged 和不买了却还挂着原因标签的、其余在后;同档按股票、start、
 *  end、编号。不改入参。 */
export function sortFeedbackRows(rows: readonly FeedbackRow[],
                                 statusById: Readonly<Record<string, FeedbackStatusOf | undefined>>): FeedbackRow[] {
  const cmp = (a: string, b: string) => (a < b ? -1 : a > b ? 1 : 0)
  return [...rows].sort((a, b) =>
    feedbackRank(statusById[a.feedback.id]) - feedbackRank(statusById[b.feedback.id])
    || cmp(a.symbol, b.symbol) || cmp(a.feedback.start, b.feedback.start)
    || cmp(a.feedback.end, b.feedback.end) || cmp(a.feedback.id, b.feedback.id))
}

// ── issue:几处反馈共享同一份内容 ──

/** 一个 issue 的内容(issue 之间比的就是它):理由、点出的 node、理由上的退出(文字之外的清单;后端 issue_diverged
 *  同样比它)。 */
export interface IssueContent { note?: string; nodes?: readonly string[]; note_exits?: readonly NoteExit[] }

/** 一个 issue:组键、记录上的 issue 值(各处都不带时为 null,即只有一处、还没和谁共享过)、内容、它的各处。 */
export interface IssueGroup {
  key: string
  issue: string | null
  note: string
  nodes: string[]
  /** 理由上的退出(组里第一处的;没有为 []) */
  note_exits: NoteExit[]
  rows: FeedbackRow[]
}

/** 一条反馈属于哪个 issue:记录上的 issue 值;不带的(以及盲看标记)用自己的编号,自成一组。 */
export function issueKey(fb: Pick<AnnFeedback, 'id' | 'issue' | 'source'>): string {
  return isOwnFeedback(fb) && fb.issue ? fb.issue : fb.id
}

/** 按 issue 分组:组的先后照各组第一处在 rows 里的先后,组内各处照 rows 里的先后;内容取组里第一处的。 */
export function issueGroups(rows: readonly FeedbackRow[]): IssueGroup[] {
  const byKey = new Map<string, IssueGroup>()
  for (const r of rows) {
    const f = r.feedback
    const key = issueKey(f)
    const g = byKey.get(key)
    if (g) g.rows.push(r)
    else byKey.set(key, { key, issue: isOwnFeedback(f) ? f.issue ?? null : null,
                          note: f.note ?? '', nodes: [...(f.nodes ?? [])], note_exits: copyNoteExits(f.note_exits ?? []),
                          rows: [r] })
  }
  return [...byKey.values()]
}

/**
 * 面板里可挑的 issue:rows 是当前 pattern 的全部反馈(跨股票);只取用户的反馈里旧形状的各组(一行一行写的
 * 新形状不带顶层 issue,共享挂在行上,不在这里挑),去掉「只有 selfId 这一处自己」的那一组(没有别的处可共享)。
 * 最近用过的在前:按组内各处编号序号的最大值从大到小(待验证),同值按组键。
 */
export function issueChoices(rows: readonly FeedbackRow[], selfId: string | null = null): IssueGroup[] {
  const groups = issueGroups(rows.filter(r => isOwnFeedback(r.feedback) && !r.feedback.lines))
    .filter(g => g.rows.some(r => r.feedback.id !== selfId))
  const recent = (g: IssueGroup) => Math.max(...g.rows.map(r => idSeq(r.feedback.id)))
  return groups.sort((a, b) => recent(b) - recent(a) || (a.key < b.key ? -1 : a.key > b.key ? 1 : 0))
}

/** 两份内容一样不一样:note 去首尾空白后比,nodes、note_exits 按集合比(不论顺序;同后端 issue_diverged)。 */
export function sameContent(a: IssueContent, b: IssueContent): boolean {
  if ((a.note ?? '').trim() !== (b.note ?? '').trim()) return false
  const sameSet = (p: readonly string[], q: readonly string[]) => {
    const x = new Set(p), y = new Set(q)
    return x.size === y.size && [...x].every(n => y.has(n))
  }
  const key = (e: NoteExit) => JSON.stringify([e.line, e.line_nth, e.text, e.nth])
  return sameSet(a.nodes ?? [], b.nodes ?? []) && sameSet((a.note_exits ?? []).map(key), (b.note_exits ?? []).map(key))
}

/** 新的 issue 值:`i-<机器名>-<n>`,n = used(眼下全部 issue 值)里同机器名的最大序号加一,没有则 1。 */
export function nextIssueValue(used: Iterable<string | null | undefined>, machine: string): string {
  const head = `i-${machine}-`
  let max = 0
  for (const v of used) {
    if (!v || !v.startsWith(head)) continue
    const rest = v.slice(head.length)
    if (/^[1-9]\d*$/.test(rest)) max = Math.max(max, Number(rest))
  }
  return `${head}${max + 1}`
}

/** 改了共享的内容时用户的二选一:all 各处一起改;only_this 只这一处,另立成新 issue。 */
export type IssueChoice = 'all' | 'only_this'

/**
 * 一次保存的安排:issue 是这一处要带的 issue 值(null 即不带);others 是同一批里还要改的别的处(编号),
 * 它们的 note、nodes、note_exits 换成这一处的、issue 换成同一个值(并改写成不带 answer、不带 dag 的形状),其余不动;ask 为真表示还得先问 all / only_this,这次不存。
 */
export interface IssueSavePlan { ask: boolean; issue: string | null; others: string[] }

/**
 * 这一处保存时怎么带 issue(规则):
 * - 没连着哪个 issue(新写的、点掉不再共享的):不带 issue 值,别的处不动;
 * - 连着的 issue 只有这一处自己:照存,原来带的 issue 值留着,不问;
 * - 连着的 issue 还有别的处、内容没变:这一处带上它的 issue 值;那个 issue 还没有值(只有一处、头一回被共享)时
 *   现取一个,同一批里给原来那一处补上;
 * - 连着的 issue 还有别的处、内容变了:要先问。all = 各处一起改成这一处的内容(一批);only_this = 这一处不带
 *   issue 值、另立,别的处不动。
 * @param draft   这一处的内容
 * @param group   连着的 issue(没连着为 null)
 * @param selfId  正在改的那一处的编号(新标一处为 null)
 * @param choice  用户选的 all / only_this(还没选为 null)
 * @param newIssue 现取一个新的 issue 值
 */
export function planIssueSave(draft: IssueContent, group: IssueGroup | null, selfId: string | null,
                              choice: IssueChoice | null, newIssue: () => string): IssueSavePlan {
  if (!group) return { ask: false, issue: null, others: [] }
  const others = group.rows.map(r => r.feedback.id).filter(id => id !== selfId)
  if (!others.length) return { ask: false, issue: group.issue, others: [] }
  if (sameContent(draft, group)) {
    return group.issue ? { ask: false, issue: group.issue, others: [] }
                       : { ask: false, issue: newIssue(), others }
  }
  if (choice === 'only_this') return { ask: false, issue: null, others: [] }
  if (choice === 'all') return { ask: false, issue: group.issue ?? newIssue(), others }
  return { ask: true, issue: null, others: [] }
}

/** 连着的 issue 还有别的处、而这一处的内容和它不一样:保存前得先问 all / only_this。 */
export function needsIssueChoice(draft: IssueContent, group: IssueGroup | null, selfId: string | null): boolean {
  return planIssueSave(draft, group, selfId, null, () => '').ask
}

/**
 * 图上记号悬停的 `shared: n places`:每条反馈和几处共享(连同它自己;rows 是当前 pattern 里用户的反馈)。
 * 旧形状是它的 issue 有几处;一行一行写的,共享挂在行上,取它带共享标识的各行里共享的处数最多的那一行
 * (同面板 panelPlaces 取最多);不共享为 1。
 */
export function sharedPlaces(rows: readonly FeedbackRow[]): Record<string, number> {
  const byLine = new Map<string, Set<string>>()
  for (const { feedback: f } of rows) {
    for (const l of f.lines ?? []) {
      if (!l.issue) continue
      const s = byLine.get(l.issue) ?? new Set<string>()
      s.add(f.id)
      byLine.set(l.issue, s)
    }
  }
  const out: Record<string, number> = {}
  for (const g of issueGroups(rows.filter(r => !r.feedback.lines?.length))) {
    for (const r of g.rows) out[r.feedback.id] = g.rows.length
  }
  for (const { feedback: f } of rows) {
    if (!f.lines?.length) continue
    out[f.id] = Math.max(1, ...f.lines.map(l => (l.issue ? byLine.get(l.issue)!.size : 1)))
  }
  return out
}

// ── 侧栏分组:按特征(规格 `.scratch/feature-unification/spec.md` 第 8 节) ──

/**
 * 侧栏 feedback 页的一组:
 * - feature:一个特征,组名 `feature:<特征现在的名字>`,text 是这个名字,fids 是叫这个名字的各条特征(两台机器各建了
 *   一条同名的,一起算一个);写着旧名、照名字历史认到它的引用也进这一组。没接上的主动引用按它的字成组,组名
 *   `feature:<字>`,fids 为空(保存补建之后就是那个特征的组,组名不变)。autoOnly 是只靠自动匹配引用它的那几处(反馈
 *   编号;一处里有一个主动引用就不算);former 是有主动引用写着它旧名(照名字历史认到它)的那几处(反馈编号);
 * - line:一行一行写的反馈里没有引用的一行(只有退出的、只有行首没写字的一行也算),组名是它的共享标识,不共享的是
 *   `<反馈编号>/<第几行>`(行从 1 起);
 * - issue:旧形状(一段 note + 点出的 node)的一个 issue,组名是 issue 值,不带的是反馈编号(issueKey)。
 * text 是特征名、那一行的字或旧形状的 note;nodes 只有旧形状才有(点出的 node 是旧 issue 内容的一部分;行首各处各管
 * 各的,不属于组)。rows 是各处,一处在一组里只出现一次(同一个特征引用了几次也算一处)。
 */
export interface FeedbackGroup {
  kind: 'feature' | 'line' | 'issue'
  key: string
  text: string
  fids: string[]
  nodes: string[]
  rows: FeedbackRow[]
  autoOnly: string[]
  former: string[]
}

/** 认引用要的特征清单与名字历史({旧名: [特征编号…]},标注读结果的 name_history.by_name;没有为 undefined)。 */
export interface GroupRefs {
  features: readonly MentionFeature[]
  history?: Readonly<Record<string, readonly string[]>>
}

/** 读结果(当前显示的,含还没存完的)里认引用要的那两样(特征清单原样带着定义,对照窗画线要它);还没读到时是空的
 *  特征清单。 */
export const groupRefsOf = (r: Pick<AnnRead, 'state' | 'name_history'> | null | undefined):
  GroupRefs & { features: readonly AnnFeature[] } => ({ features: r?.state.features ?? [], history: r?.name_history?.by_name })

/** 一条反馈落进的一组(不带 rows、autoOnly、former);marked 是这一处在这一组里有没有主动引用,former 是有没有写着旧名的
 *  主动引用(认引用的规则认成 former 的)。 */
export type GroupOf = Omit<FeedbackGroup, 'rows' | 'autoOnly' | 'former'> & { marked: boolean; former: boolean }

/** 特征组的组名。 */
const featureKey = (name: string): string => `feature:${name}`

/** 叫 name(去掉首尾空白比)的各条特征的编号,按特征清单的次序。 */
const sameName = (refs: GroupRefs, name: string): string[] =>
  refs.features.filter(f => trimName(f.name) === name).map(f => f.id)

/**
 * 一处引用(认引用的规则认出的一处,三种状态都行)落在哪个特征上,按名字:认出了特征(fids 不空)是那个特征现在的
 * 名字(去掉首尾空白);没接上的是它自己的字。侧栏的特征组、对照窗(annotate/atomPeek.ts)都按它认「同一个特征」。
 */
export function mentionName(refs: GroupRefs, m: { text: string; fids: readonly string[] }): string {
  if (!m.fids.length) return m.text
  const f = refs.features.find(x => x.id === m.fids[0])
  return trimName(f?.name ?? m.text)
}

/**
 * 原话编辑器里一处引用的字(主动引用的字,或自动匹配上的特征名)指的特征的名字(mentionName):照认引用的规则把它当
 * 一个主动引用认,写着旧名的照名字历史认到现在那个特征;没接上的是它自己的字。
 */
export function wordName(refs: GroupRefs, word: string): string {
  const [m] = mentions([{ atom: word }], 'feedback', refs.features, { history: refs.history })
  return mentionName(refs, m)
}

/** 一处引用(没退出的)落进的特征组(不带 marked、former);退出的、不是引用的为 null。fids 为认出的特征(没接上为空)。 */
function featureGroupOf(refs: GroupRefs, m: { text: string; fids: readonly string[]; state: MentionState }):
  Omit<GroupOf, 'marked' | 'former'> | null {
  if (m.state === 'exited' || (!m.fids.length && m.state !== 'marked')) return null
  const name = mentionName(refs, m)
  return { kind: 'feature', key: featureKey(name), text: name, fids: m.fids.length ? sameName(refs, name) : [], nodes: [] }
}

/**
 * 一条反馈落进的各组(不带 rows):按原话里出现的先后(逐行,一行里按引用的先后),同一组只列一次;一处在一组里
 * 有一个主动引用 marked 就是 true,有一个写着旧名的主动引用 former 就是 true。
 * @param f 一条反馈
 * @param refs 特征清单与名字历史
 */
export function groupsOf(f: AnnFeedback, refs: GroupRefs): GroupOf[] {
  if (!f.lines?.length) {
    return [{ kind: 'issue', key: issueKey(f), text: f.note ?? '', fids: [], nodes: [...(f.nodes ?? [])], marked: false,
              former: false }]
  }
  const out: GroupOf[] = []
  const add = (g: Omit<GroupOf, 'marked' | 'former'>, marked: boolean, former = false) => {
    const had = out.find(x => x.key === g.key)
    if (had) { had.marked ||= marked; had.former ||= former }
    else out.push({ ...g, marked, former })
  }
  recordMentionLines(f).forEach((ml, k) => {
    let any = false
    for (const m of mentions(ml.body, 'feedback', refs.features, { exits: ml.exits, history: refs.history })) {
      const g = featureGroupOf(refs, m)
      if (!g) continue
      add(g, m.state === 'marked', m.state === 'marked' && m.link === 'former')
      any = true
    }
    const l = f.lines![k]
    if (!any) add({ kind: 'line', key: l.issue || `${f.id}/${k + 1}`, text: lineText(l), fids: [], nodes: [] }, false)
  })
  return out
}

/**
 * 按特征分组(groupsOf):组的先后照各组第一处在 rows 里的先后,组内各处照 rows 里的先后;字取组里第一处的。
 * @param rows 各处
 * @param refs 特征清单与名字历史
 */
export function feedbackGroups(rows: readonly FeedbackRow[], refs: GroupRefs): FeedbackGroup[] {
  const byKey = new Map<string, FeedbackGroup>()
  for (const r of rows) {
    for (const { marked, former, ...g } of groupsOf(r.feedback, refs)) {
      const had = byKey.get(g.key) ?? byKey.set(g.key, { ...g, rows: [], autoOnly: [], former: [] }).get(g.key)!
      had.rows.push(r)
      if (g.kind === 'feature' && !marked) had.autoOnly.push(r.feedback.id)
      if (former) had.former.push(r.feedback.id)
    }
  }
  return [...byKey.values()]
}

/**
 * 原话编辑器里一处引用的字(locate 从那里来;主动引用的字或自动匹配上的特征名)在侧栏落进的那一组的组名:组名按
 * wordName 认出的名字。
 */
export const wordGroupKey = (refs: GroupRefs, word: string): string => featureKey(wordName(refs, word))

/**
 * 侧栏的分组与次序:rows 先按 sortFeedbackRows 排(组内各处、同档的组都照它),再按特征分组(feedbackGroups);
 * 有朱红的组在前、其次有 unjudged 或「不买了却还挂着原因标签」的,其余在后。颜色按处算:一处在几组里,几组都按它排。
 * 不改入参。
 */
export function sortFeedbackGroups(rows: readonly FeedbackRow[],
                                   statusById: Readonly<Record<string, FeedbackStatusOf | undefined>>,
                                   refs: GroupRefs): FeedbackGroup[] {
  const rank = (g: FeedbackGroup) => Math.min(...g.rows.map(r => feedbackRank(statusById[r.feedback.id])))
  const groups = feedbackGroups(sortFeedbackRows(rows, statusById), refs)
  return groups.map((g, i) => ({ g, i })).sort((a, b) => rank(a.g) - rank(b.g) || a.i - b.i).map(x => x.g)
}

/**
 * 组头的计数:这一组的各处里状态为 status 的有几处(matched:app 还在买;unjudged:同一次形状上还有没评的日子)。
 * 读作「这些处里还在买几处」;颜色按处算、不按特征分,一处还在买,它所在的每一组都算它。
 */
export function groupCount(g: Pick<FeedbackGroup, 'rows'>, status: 'matched' | 'unjudged',
                           statusById: Readonly<Record<string, FeedbackStatusOf | undefined>>): number {
  return g.rows.filter(r => statusById[r.feedback.id]?.status === status).length
}
