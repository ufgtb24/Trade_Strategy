/**
 * 一行一行写的草稿连同行首(原子反馈 spec 第 1 节「一个组件三处用」、第 2 节行首、第 3 节切法记录):装原话编辑器
 * (components/LinesEditor.vue)的各处共用的状态逻辑,装它的有反馈面板(stores/feedback.ts)、样本的 note
 * (stores/sampleNote.ts)。各处的差别只由宿主给的几样决定(LineDraftHost),行、行首块、切法草稿、补认的等待在这里
 * 只有一份,所以几处拨的同一个 node、同一次形状认的是同一份切法记录。lineOps、headOps 是交给编辑器的那两组改动
 * (编辑器的 ops、headOps)。
 *
 * 用法:在 pinia 的 setup store 里调 useLineDraft(host),宿主持有草稿(host.draft,一个 ref;没开为 null),
 * 这里只换草稿里的 lines、cur、cuts 三个键,别的键原样留着。
 *
 * 草稿一行一行写(行的规则见 annotate/draftLines.ts):每行是行首挂的 node 加原话;cur 是当前行(光标在哪一行)。
 * - toggleNode 点一个 node 按钮:当前行行首已有它就拿掉,没有就加到当前行(还没写字时)或在它下面另起一行,块里的
 *   见到的段、版本、对应的基准 event 起止在这一下现取(annotate/lineHeads.ts 的 headBlock,取这只股票这一次现算的结果;
 *   还没有结果、或宿主说这一处挂不了时点不了,canAttach);setLineText / splitLine / mergeUp 改字(连同原子)、另起一行、
 *   并回上一行;replaceLines 是原话编辑器的撤销 / 重做把各行整个换掉;
 * - pickLine 是从提示里整行挑来一行:字与原子换成那一行的、记下挑来的那一条(草稿行的 pick),行首照这一处当前版
 *   现取那一行挂的 node(不拷那一处的段、现象时段);挑来是共享还是复制由宿主给提示列表的 copyOnly 定,这里不管。
 *   foreign 给出各行里别的股票的日期从哪来(挑来的那一处在别的股票上时,那只股票与那一处的原话);
 * - 行首的日期能拨(规则见 annotate/headCuts.ts):dialHead 挪一头几根、agreeHead 认可、resetHead 回到没动、
 *   cycleGroup 用 `×n` 换绑下一组(块里的四样按那一组重取)。拨的是切法记录:草稿的 cuts 里一份对着一份已有的
 *   记录(这只股票、这个 app、同一个 node、和这一块相交的那份,sameCut)或新的一份;同一次形状同一 node 只一份,
 *   所以几条记录、几行里这个 node 相交的块显示和改的都是它。块是以前那一版取的(版本和这一次现算的不同)时,拨或
 *   认可的那一下(回到没动不算)先换成当前版里和它相交的那一组(spec 第 5 节:版本在拨或认可时刷新;当前版里没有
 *   相交的组时照原样拨)。heads 是各块的样子(拨到哪、认可没有、几组、`≠app`:写前按眼前这一版算,存后照宿主给的
 *   核对事实)。cutWrites 是存记录时同一批要写的切法记录(两头都回到没动的,已有的那份删掉);行首上已经不挂着它的
 *   草稿不存。拨到和同一个 node 上另一份相交时存不了(clash 是哪几个 node);
 * - 见到的段的退路(块在挂上那一下取,annotate/lineHeads.ts 的 blockGroups):这一处当前版一个 hit 都没有时,依次取没成
 *   买点的候选(cands)、宿主给的写这条记录那一版存下的段(old)、空白;
 * - 买点 node(buyNode,eval_meta 的 end_node 经拓扑解析)只能挂:拨、认可、否认、补认都不做;denyHead(`deny`)否认
 *   一块,再点就点掉;addHead(`add`)补认,只有「这里该有一个」一种意思(原子反馈 spec 第 2 节「认可、否认、补认」):
 *   这次形状上(按 ref 认,sameAdd)记下一份不带日期的补认,并等你在主图上拖一段(awaiting;叠一层 Esc 的 await_drag,
 *   宿主的 Esc 逐层退会退它;takeSpan 接主图上拖出的一段,点一根 = 一天;addDatesHead 重新等),再点 `add` 就点掉。
 *   新补一份只在宿主说能补认(host.addOnNone,只有正样本 note)的 none 块(见到的段为空)上;一块已经对着一份补认时
 *   (已有的,或草稿里的,含点掉了的),不论哪个宿主、块上有没有事件,照样显示、能点掉、能重拖日期——已经存着的补认
 *   不能变成看不见、删不掉的记录(showsAdd);
 * - `dates`(toggleShow):只显示 / 收起一块的日期(块上的 show,只存 false),不刷新块、不碰切法草稿,会话不读;
 * - 现象时段(只有 host.stretchable 的宿主,即反馈面板;正样本不挂,spec 第 8 节;原子反馈 spec 第 2 节「两种槽」
 *   「起一行」「两个控件」):toggleStretch 是点 `+stretch`——当前行已有现象时段就拿掉,否则等你在主图上拖一段
 *   (同补认那一层 await_drag;Esc 退出等待、什么都不留),拖完那一刻照当前行定落到哪一行(draftLines.ts 的
 *   placeStretch:当前行还没写字、也没有现象时段就挂在这一行,否则另起一行),点一根 = 一天;stretchDates 重拖一行已有的
 *   现象时段(行数变了就不再等:行号对不上了);stretchToDay 切换终点「到当天」;toStretchHead 是块上的 `to stretch`:
 *   把那一块对着的、拨过或认可过的切法的用户那段(cutSpan)搬成这一行的现象时段,并撤回那份切法(草稿两头回到没动、
 *   记下 withdrawn,已有的那份存时删掉,之后把这个 node 从行首拿掉也照样删;块留着)。这一行已有现象时段时不搬(先拿掉)。
 * - 副图 band 上的横杠(原子反馈 spec 第 2 节「图上」,annotate/cutBars.ts):bars 是这份草稿各行行首的块画成的横杠,
 *   当前行拨得动的块能拖端头,dialToHead 把一头直接拨到松手那根 K 线(拦法同拨,走同一条改切法草稿的路);heldCuts 是
 *   这份草稿存时会改到的(usedCuts:拨过又把 node 从行首拿掉的那份不算,存时不写它)、或行首上显示着的切法记录,
 *   副图上不再另画它们的虚线。
 * - 宿主可以给切法记录带的那句话(cutNote;不给时照它对着的那份已有记录的)。cutAt、addAt 给出一块对着的切法、
 *   补认(草稿里的或已有的)。
 */
import { computed, ref, watch, type Ref } from 'vue'
import {
  chartOf, cutSpan, cutValue, findFeedback, findSample, lineText, type AnnCut, type AnnLineNode, type AnnState,
} from '../annotate/model'
import {
  mergeUp as mergeLineUp, placeStretch, setStretch, setText, splitLine as splitDraftLine, toDayEnd,
  toggleNode as toggleLineNode, withText, type DraftLine, type DraftStretch,
} from '../annotate/draftLines'
import { fromBody, type AtomSpan } from '../annotate/atomText'
import { buildHintPool, type ForeignSource, type HintPool, type LinePick } from '../annotate/hints'
import {
  blockGroups, buyNodeOf, candidateShapes, headBlock, hitShapes, overlaps, placeCandidates, placeShapes,
  type Fallback, type HeadPlace, type OldSegments, type Span,
} from '../annotate/lineHeads'
import {
  agree, blockHasCut, clashingNodes, cutEnds, dial, dialTo, endView, hullOf, isAdd, isBlank, isEmptyCut, pivotSpan, reset,
  sameAdd, sameCut, sameRef, tagTitle, type CutDraft, type HeadCtx, type HeadEnd, type HeadMoves, type HeadView,
} from '../annotate/headCuts'
import { headBars, type CutBar } from '../annotate/cutBars'
import { TRAIN_END } from '../annotate/directLinks'
import type { EscLayer } from '../annotate/escLayers'
import type { CutCheck } from '../types'
import type { Bi } from '../i18n/tipText'
import type { HeadOps, LinesOps } from '../components/LinesEditor.vue'
import { useAnnotationStore, type CutWrite } from './annotation'
import { useViewStore } from './view'

/** 草稿里这里要读写的几样:哪只股票、各行、当前行、行首上拨过的切法草稿(按 node 与绑的那组认,不放进块里:
 *  两行挂同一组时是同一份)。 */
export interface LineDraftCore { symbol: string; lines: DraftLine[]; cur: number; cuts: CutDraft[] }

/** 装编辑器的一方(宿主)给的几样;都按眼下的草稿现算。 */
export interface LineDraftHost<D extends LineDraftCore> {
  /** 草稿;没开为 null。这里只换 lines、cur、cuts */
  draft: Ref<D | null>
  /** 这一处(取块字段、拨的时候认哪次形状):反馈是它的范围,正样本是样本日那一天 */
  place: (d: D) => HeadPlace
  /** 这一处存下的基准 event 起止(反馈的 reference;正样本不存,为 null) */
  storedRefs: (d: D) => [string, string][] | null
  /** 见到的段的退路第 ② 档:写这条记录那一版存下的段;没有为 null */
  old: (d: D) => OldSegments | null
  /** 这只股票还没有现算结果、或这一处挂不了(现算的不是这条记录的 app)时,切法记录按哪个 app 认:反馈取改的这条
   *  记录存下的 app,样本取它的 pattern 的 app;没有为 null */
  recordApp: (d: D) => string | null
  /** 新的一份切法记录写哪个 pattern;没有为 null(这时不写切法记录) */
  pattern: (d: D) => string | null
  /** 这一处能不能挂 node、拨行首(另外还要有这只股票这一次的现算结果) */
  attachable: (d: D) => boolean
  /** 当前 pattern 每份切法记录在当前 app 下的核对事实(状态接口给的;存后的 `≠app` 照它) */
  cutChecks: () => Record<string, CutCheck | null>
  /** 叠一层 Esc(宿主的 Esc 逐层退);返回撤下它的函数 */
  holdEsc: (layer: EscLayer, exit: () => void) => () => void
  /** 这里的行能不能挂现象时段(反馈能;正样本不挂,依据在哪几天由成员框给)。不给为不能 */
  stretchable?: boolean
  /** 这一处的 none 块(见到的段为空)能不能新补一份补认(只有正样本 note 能,原子反馈 spec 第 2 节「认可、否认、补认」)。
   *  不给为不能;已经对着一份补认的块不受它管(见 showsAdd) */
  addOnNone?: (d: D) => boolean
  /** 存切法记录时带的那句话(空串 = 不带);不给时照它对着的那份已有记录的 */
  cutNote?: (d: D) => string
}

/** 正在等你在主图上拖一段:给一份补认日期(add:按 node 与 ref 认是哪一份,同 sameAdd);或给现象时段(stretch:line 为
 *  null 是点 `+stretch` 新挂一段,落到哪一行拖完那一刻照当前行定;是行号时是重拖那一行已有的现象时段)。 */
export type SpanWait = { kind: 'add'; node: string; ref?: Span } | { kind: 'stretch'; line: number | null }

/** 一条记录(反馈或样本)的股票与原话(各行连起来的字;旧形状是 note);找不到为 null。 */
function recordText(st: AnnState, id: string): { symbol: string; text: string } | null {
  const f = findFeedback(st, id)
  if (f) return { symbol: f.chart.symbol, text: f.feedback.note ?? '' }
  const smp = findSample(st, id)
  return smp ? { symbol: smp.chart.symbol, text: smp.sample.note ?? '' } : null
}

const sameSpans = (a: readonly (readonly [string, string])[], b: readonly (readonly [string, string])[]) =>
  JSON.stringify(a) === JSON.stringify(b)
/** 草稿和它对着的那份已有记录一样(没改):存后的核对事实照状态接口。 */
const unchangedFromBase = (d: CutDraft): boolean => !!d.base && d.start === d.base.start && d.end === d.base.end
  && sameSpans(d.seen, d.base.seen) && JSON.stringify(d.ref ?? null) === JSON.stringify(d.base.ref ?? null)
const movesOf = (c: HeadMoves): HeadMoves => {
  const m: HeadMoves = {}
  if (c.start !== undefined) m.start = c.start
  if (c.end !== undefined) m.end = c.end
  return m
}

/** 一行一行写的草稿连同行首的状态逻辑(说明见模块说明)。 */
export function useLineDraft<D extends LineDraftCore>(host: LineDraftHost<D>) {
  const view = useViewStore()
  const ann = useAnnotationStore()
  const draft = host.draft

  // ── 等你在图上拖一段(补认的日期、现象时段;Esc 逐层退的 await_drag 那一层):宿主清掉各层时随之退掉 ──
  /** 正在等什么在主图上拖一段(SpanWait);没在等为 null。 */
  const awaiting = ref<SpanWait | null>(null)
  let releaseAwait: () => void = () => {}
  function stopAwait(): void { releaseAwait(); releaseAwait = () => {}; awaiting.value = null }
  /** 这一块是不是正在等的那份补认的块(同一个 node、ref 对得上,同 sameAdd)。 */
  const isAwaited = (b: Pick<AnnLineNode, 'node' | 'ref'>): boolean => {
    const w = awaiting.value
    return w?.kind === 'add' && w.node === b.node && sameRef(w.ref, b.ref)
  }
  function startWait(w: SpanWait): void {
    stopAwait()
    awaiting.value = w
    releaseAwait = host.holdEsc('await_drag', () => { releaseAwait = () => {}; awaiting.value = null })
  }
  function startAwait(node: string, ref: Span | undefined): void {
    startWait(ref ? { kind: 'add', node, ref: [ref[0], ref[1]] } : { kind: 'add', node })
  }
  // 重拖一行的现象时段时,行数变了(另起、并行、挂 node 另起的行)就不再等:记着的行号对不上了
  watch(() => draft.value?.lines.length, (n, was) => {
    const w = awaiting.value
    if (w?.kind === 'stretch' && w.line !== null && n !== was) stopAwait()
  })

  // ── 行与字 ──

  function setLines(lines: DraftLine[], cur: number): void {
    if (draft.value) draft.value = { ...draft.value, lines, cur: Math.min(Math.max(cur, 0), lines.length - 1) }
  }
  /** 当前行换成第 i 行(光标进了哪一行)。 */
  function focusLine(i: number): void {
    const d = draft.value
    if (d && i >= 0 && i < d.lines.length && d.cur !== i) draft.value = { ...d, cur: i }
  }
  /** 第 i 行的字与原子改成 text、atoms(带换行的按换行拆成几行,当前行落到拆出的最后一行);返回当前行。 */
  function setLineText(i: number, text: string, atoms: readonly AtomSpan[] = []): number {
    const d = draft.value
    if (!d) return -1
    const lines = setText(d.lines, i, text, atoms)
    setLines(lines, i + lines.length - d.lines.length)
    return draft.value!.cur
  }
  /** 各行整个换成 lines、当前行换成 cur(原话编辑器的撤销 / 重做:只换各行的字与原子,行首由编辑器照现在的带上)。 */
  function replaceLines(lines: DraftLine[], cur: number): void {
    if (draft.value) setLines(lines, cur)
  }
  /** 第 i 行在第 at 个字处另起一行(Shift+Enter);当前行落到新的那一行。 */
  function splitLine(i: number, at: number): void {
    const d = draft.value
    if (d && d.lines[i]) setLines(splitDraftLine(d.lines, i, at), i + 1)
  }
  /** 第 i 行接到上一行末尾(行首按 Backspace);返回接缝处的光标位置,并不了(第一行、有行首的行)返回 null。 */
  function mergeUp(i: number): number | null {
    const d = draft.value
    const r = d ? mergeLineUp(d.lines, i) : null
    if (!r) return null
    setLines(r.lines, i - 1)
    return r.caret
  }

  // ── 这只股票这一次的现算结果(块字段从它取) ──

  /** 每个 hit 的四样;草稿的股票不是图上这只、还没有结果时为 null。 */
  const shapes = computed(() => {
    const d = draft.value, a = view.effectiveAnalysis
    if (!d || !a || view.symbol !== d.symbol) return null
    return hitShapes(a.hits, a.events, view.endNode, view.barDates, view.referenceNode)
  })
  /** 取块字段时的 app 版本:这只股票这一次现算结果的;没有为 null。 */
  const ver = computed(() => {
    const d = draft.value, run = view.linkedRun
    return d && run?.symbol === d.symbol ? run.scan?.app_ver ?? null : null
  })
  /** node 按钮点不点得了、行首拨不拨得动:宿主说这一处挂得了,且有这只股票这一次的现算结果、带着版本。 */
  const canAttach = computed(() => !!draft.value && host.attachable(draft.value) && !!shapes.value && !!ver.value)
  /** 这只股票这一次现算结果里没成买点的候选的四样(见到的段的退路第 ① 档);同 shapes 没有结果时为空。 */
  const cands = computed(() => {
    const d = draft.value, a = view.effectiveAnalysis
    if (!d || !a || view.symbol !== d.symbol) return []
    return candidateShapes(a.hits, a.events, view.endNode, view.barDates, view.referenceNode)
  })
  /** 见到的段的退路:候选;宿主给的写这条记录那一版存下的段。 */
  const fallback = computed<Fallback>(() => {
    const d = draft.value
    return { candidates: cands.value, old: d ? host.old(d) : null }
  })
  /** 买点 node(eval_meta 的 end_node 经拓扑解析成 node 名):行首上只能挂、不能拨,否认、补认也不给。 */
  const buyNode = computed(() => buyNodeOf(view.effectivePattern?.topology, view.endNode))

  /**
   * 从提示里整行挑来一行(原子反馈 spec 第 4 节「挑来时」):第 i 行的字与原子换成挑来的那一行的,记下挑来的那一条
   * (pick:共享标识、挑来的那一处;存的时候照宿主的规矩定带不带共享)。行首不拷挑来那一处的段:那一行挂的 node 里
   * 当前拓扑有、这一行还没挂的,照点 node 按钮一样按这一处当前版现取(headBlock),加在这一行已挂的后面;这一处
   * 挂不了(canAttach 为假)时不加。现象时段不跟过来。返回第 i 行(界面把光标放进去)。
   */
  function pickLine(i: number, pick: LinePick): number {
    const d = draft.value
    const line = d?.lines[i]
    if (!d || !line) return -1
    const { text, atoms } = fromBody(pick.body)
    const sh = shapes.value, v = ver.value
    const known = new Set((view.effectivePattern?.topology.nodes ?? []).map(n => n.node_id))
    const nodes = [...line.nodes]
    if (canAttach.value && sh && v) {
      for (const n of pick.nodes) {
        if (!known.has(n) || nodes.some(b => b.node === n)) continue
        nodes.push(headBlock(sh, host.place(d), n, host.storedRefs(d), v, 0, fallback.value))
      }
    }
    const next: DraftLine = { ...withText(line, text, atoms), nodes, pick }
    setLines(d.lines.map((l, k) => (k === i ? next : l)), i)
    return i
  }

  /**
   * 点一个 node 按钮(规则见 annotate/draftLines.ts 的 toggleNode):返回加到或拿掉的那一行(界面把光标放进去),
   * 点不了(没有草稿、canAttach 为假且是要加上)时返回 -1。加上时块里的四样现取(headBlock)。onLine 为真(点的是
   * 旧反馈里原来点出的 node)时,当前行写了字也挂在这一行:用户把光标放进哪一行,就挂到哪一行。
   */
  function toggleNode(node: string, onLine = false): number {
    const d = draft.value
    if (!d) return -1
    const sh = shapes.value, v = ver.value
    const onCur = d.lines[d.cur]?.nodes.some(b => b.node === node) ?? false
    if (!onCur && (!canAttach.value || !sh || !v)) return -1
    const r = toggleLineNode(d.lines, d.cur, node,
                             () => headBlock(sh!, host.place(d), node, host.storedRefs(d), v!, 0, fallback.value), onLine)
    setLines(r.lines, r.cur)
    return r.cur
  }

  // ── 行首的日期:拨两头(切法记录的草稿,规则见 annotate/headCuts.ts) ──

  /** 切法记录按哪个 app 认:这只股票这一次现算的 app;还没有结果、或宿主说这一处挂不了(现算的是别的 pattern 的 app,
   *  如 compare 下选中了别的 pattern 的样本)时取宿主给的。 */
  const app = computed<string | null>(() => {
    const d = draft.value, run = view.linkedRun
    if (!d) return null
    if (run?.symbol === d.symbol && host.attachable(d)) return run.app
    return host.recordApp(d)
  })
  /** 这只股票、这个 app 已有的切法记录(含还没存完的)。 */
  const storedCuts = computed<AnnCut[]>(() => {
    const d = draft.value, a = app.value
    const c = d && ann.state ? chartOf(ann.state, d.symbol) : null
    return a ? (c?.annotated_cuts ?? []).filter(x => x.app_id === a) : []
  })
  /** 拓扑里声明为点事件的 node(起止一起挪)。 */
  const pointNodes = computed(() => new Set((view.effectivePattern?.topology.nodes ?? [])
    .filter(n => n.is_point).map(n => n.node_id)))

  /** 一块拨起来要用的情况;见到的段为空(没有事件)时为 null。 */
  function headCtx(d: D, b: Pick<AnnLineNode, 'node' | 'seen'>): HeadCtx | null {
    if (!b.seen.length) return null
    const place = host.place(d)
    const places = [...(shapes.value ? placeShapes(shapes.value, place) : []), ...placeCandidates(cands.value, place)]
    return { seen: b.seen, pivot: pivotSpan(places, place, b.node, b.seen), point: pointNodes.value.has(b.node) }
  }
  /** 一块对着的切法(拨过、认可过、否认的那种;补认见 addOf):草稿里的(先找),或已有、没被草稿顶替的那一份;
   *  都没有时两个都是 null。 */
  function cutOf(d: D, b: AnnLineNode): { draft: CutDraft | null; stored: AnnCut | null } {
    const own = d.cuts.find(c => sameCut(c, b.node, b.seen)) ?? null
    if (own) return { draft: own, stored: null }
    return { draft: null,
             stored: storedCuts.value.find(c => !d.cuts.some(x => x.id === c.id) && sameCut(c, b.node, b.seen)) ?? null }
  }
  /** 一块对着的补认(按形状认,annotate/headCuts.ts 的 sameAdd):草稿里的(先找;点掉了的草稿也算,存时删掉已有
   *  的那份),或已有、没被草稿顶替的那一份。 */
  function addOf(d: D, b: AnnLineNode): { draft: CutDraft | null; stored: AnnCut | null } {
    const own = d.cuts.find(c => isAdd(c) && sameAdd(c, b.node, b.ref)) ?? null
    if (own) return { draft: own, stored: null }
    return { draft: null, stored: storedCuts.value.find(c => isAdd(c) && !d.cuts.some(x => x.id === c.id)
                                                             && sameAdd(c, b.node, b.ref)) ?? null }
  }
  /** 一块上给不给 `add`:买点 node 一律不给;宿主说这一处的 none 块能新补、块是 none 块;或这一块已经对着一份补认
   *  (已有的,或草稿里的——点掉了的也算,存之前还能点回来)。 */
  function showsAdd(d: D, b: AnnLineNode, a = addOf(d, b)): boolean {
    if (b.node === buyNode.value) return false
    return (!!host.addOnNone?.(d) && !b.seen.length) || a.draft !== null || a.stored !== null
  }
  /** 这一处这个 node 的事件组与来源(含见到的段的退路;取不到为空)。 */
  function groupsFrom(d: D, node: string) {
    const sh = shapes.value
    return sh ? blockGroups(sh, host.place(d), node, host.storedRefs(d), fallback.value) : { from: null, groups: [] }
  }
  function groupsOf(d: D, node: string) { return groupsFrom(d, node).groups }

  /** `≠app` 的悬停:没改过的已有记录照状态接口给的核对事实;写的当下(草稿改过、新的一份、接口还没给)按眼前这一版算。 */
  function tagOf(own: CutDraft | null, stored: AnnCut | null): Bi | null {
    const rec = own ?? stored
    if (!rec || isBlank(rec)) return null
    const id = own ? (unchangedFromBase(own) ? own.id : null) : stored!.id
    const check = id ? host.cutChecks()[id] : undefined
    if (check) return tagTitle(check.ends)
    const sh = shapes.value
    return sh ? tagTitle(cutEnds(rec, sh, view.barDates, view.referenceNode)) : null
  }

  /** 行首上各块的样子(按行、按块;编辑器照它画)。 */
  const heads = computed<HeadView[][]>(() => {
    const d = draft.value
    if (!d) return []
    return d.lines.map(l => l.nodes.map((b): HeadView => {
      const c = headCtx(d, b)
      const { draft: own, stored } = cutOf(d, b)
      const rec = own ?? stored
      const moves = rec ? movesOf(rec) : null
      // 动过的头是认可还是拨过,按记录自己的见到的段判(endView 的 anchor)
      const anchor = rec && rec.seen.length ? headCtx(d, { node: rec.node, seen: rec.seen }) : null
      const groups = groupsOf(d, b.node)
      const buy = b.node === buyNode.value
      const denied = !!rec?.deny
      const a = addOf(d, b)
      const addRec = a.draft ?? a.stored
      const on = !!addRec?.add
      const moved = !!rec && !buy && dialed(rec)
      return {
        dialable: canAttach.value && !!c && !buy && !denied,
        point: c?.point ?? false,
        start: c ? endView(denied ? null : moves, c, 'start', anchor ?? c) : null,
        end: c ? endView(denied ? null : moves, c, 'end', anchor ?? c) : null,
        groups: groups.length,
        group: groups.findIndex(g => sameSpans(g.seen, b.seen)),
        tag: denied ? null : tagOf(own, stored),
        buy,
        from: b.seen_from ?? null,
        deny: buy || !b.seen.length ? null : denied,
        add: !showsAdd(d, b, a) ? null : {
          on, start: on ? addRec!.start ?? null : null, end: on ? addRec!.end ?? null : null,
          waiting: isAwaited(b),
        },
        editable: canAttach.value && !buy,
        toStretch: !stretchable || !moved ? null : !l.stretch && !!stretchOfCut(rec!),
      }
    }))
  })

  /** 第 i 行第 j 块换成 nb(块里的四样按当前版重取过的)。 */
  function withBlock(d: D, i: number, j: number, nb: AnnLineNode): DraftLine[] {
    return d.lines.map((l, k) => (k === i ? { ...l, nodes: l.nodes.map((b, m) => (m === j ? nb : b)) } : l))
  }
  /** 第 k 组的块(组照 groupsFrom,含见到的段的退路),显示时段的开关照原来的带着。 */
  function blockAt(d: D, b: AnnLineNode, k: number): AnnLineNode | null {
    const sh = shapes.value, v = ver.value
    if (!sh || !v) return null
    const nb = headBlock(sh, host.place(d), b.node, host.storedRefs(d), v, k, fallback.value)
    if (b.show === false) nb.show = false
    return nb
  }

  /** 第 i 行第 j 块(有事件、不是买点 node、拨得动)。refresh 为真(拨、认可、否认)时,块是以前那一版取的就先换成
   *  当前版里和它相交的那一组(spec 第 5 节:版本在加进来、拨或认可时刷新;当前版这一处已不买时按候选那一档,写这条
   *  记录那一版存下的段不算当前版)。返回换过的草稿与块;不能动时为 null。 */
  function headAt(i: number, j: number, refresh: boolean): { d: D; b: AnnLineNode } | null {
    let d = draft.value
    let b = d?.lines[i]?.nodes[j]
    if (!d || !b || !b.seen.length || !canAttach.value || b.node === buyNode.value) return null
    if (refresh && b.ver !== ver.value) {
      const h = hullOf(b.seen)!
      const { from, groups } = groupsFrom(d, b.node)
      const k = from === 'hit' || from === 'candidate' ? groups.findIndex(g => overlaps(hullOf(g.seen)!, h)) : -1
      const nb = k >= 0 ? blockAt(d, b, k) : null
      if (nb?.seen.length) { d = { ...d, lines: withBlock(d, i, j, nb) }; b = nb }
    }
    return { d, b }
  }
  /** 把一块对着的切法草稿换成 next 的内容(id、base、node、seen、ver、ref 照这一块与它对着的那份),放回草稿。 */
  function putCut(d: D, b: AnnLineNode, own: CutDraft | null, stored: AnnCut | null,
                  body: Pick<CutDraft, 'start' | 'end' | 'deny' | 'withdrawn'>): void {
    const next: CutDraft = { id: own ? own.id : stored?.id ?? null, base: own ? own.base : stored,
                             node: b.node, seen: b.seen.map(([x, y]) => [x, y]), ver: b.ver }
    if (body.start !== undefined) next.start = body.start
    if (body.end !== undefined) next.end = body.end
    if (body.deny) next.deny = true
    if (body.withdrawn) next.withdrawn = true
    if (b.ref) next.ref = [b.ref[0], b.ref[1]]
    draft.value = { ...d, cuts: own ? d.cuts.map(c => (c === own ? next : c)) : [...d.cuts, next] }
  }
  /** 改第 i 行第 j 块对着的切法(change 给出动过的头的新值):拨不动的(买点 node、对着否认、没有事件)什么都不做。 */
  function editHead(i: number, j: number, change: (m: HeadMoves | null, c: HeadCtx) => HeadMoves, refresh = true): void {
    const at = headAt(i, j, refresh)
    if (!at) return
    const { d, b } = at
    const { draft: own, stored } = cutOf(d, b)
    const rec = own ?? stored
    if (rec?.deny) return                        // 对着否认的拨不动:否认只说「这里根本不该有」,要先点掉 deny
    putCut(d, b, own, stored, change(rec ? movesOf(rec) : null, headCtx(d, b)!))
  }
  /** 拨第 i 行第 j 块的一头 steps 根(正数往后);点事件起止一起挪。 */
  function dialHead(i: number, j: number, which: HeadEnd, steps: number): void {
    editHead(i, j, (m, c) => dial(m, c, which, steps, view.barDates, TRAIN_END))
  }
  /** 把第 i 行第 j 块的一头直接拨到 day(副图 band 上拖横杠的端头);点事件起止一起挪。 */
  function dialToHead(i: number, j: number, which: HeadEnd, day: string): void {
    editHead(i, j, (m, c) => dialTo(m, c, which, day, view.barDates, TRAIN_END))
  }
  /** 认可第 i 行第 j 块的一头(空格)。 */
  function agreeHead(i: number, j: number, which: HeadEnd): void { editHead(i, j, (m, c) => agree(m, c, which)) }
  /** 第 i 行第 j 块的一头回到没动(Backspace)。 */
  function resetHead(i: number, j: number, which: HeadEnd): void { editHead(i, j, (m, c) => reset(m, c, which), false) }
  /** `deny`:否认第 i 行第 j 块(这里根本不该有):对着的那份改成否认(去掉动过的头);已是否认就点掉(两头回到没动)。
   *  没有事件的块、买点 node 不能否认。 */
  function denyHead(i: number, j: number): void {
    const at = headAt(i, j, true)
    if (!at) return
    const { d, b } = at
    const { draft: own, stored } = cutOf(d, b)
    putCut(d, b, own, stored, (own ?? stored)?.deny ? {} : { deny: true })
  }

  // ── 补认:在图上拖一段设日期(等待的状态在上面 awaiting) ──

  /** 第 i 行第 j 块的补认草稿换成 body(add 为假 = 点掉)。 */
  function putAdd(d: D, b: AnnLineNode, body: { add: boolean; start?: string; end?: string }): void {
    const { draft: own, stored } = addOf(d, b)
    const next: CutDraft = { id: own ? own.id : stored?.id ?? null, base: own ? own.base : stored,
                             node: b.node, seen: [], ver: ver.value ?? b.ver }
    if (body.start !== undefined && body.end !== undefined) { next.start = body.start; next.end = body.end }
    if (body.add) next.add = true
    const r = own?.ref ?? stored?.ref ?? b.ref
    if (r) next.ref = [r[0], r[1]]
    draft.value = { ...d, cuts: own ? d.cuts.map(c => (c === own ? next : c)) : [...d.cuts, next] }
  }
  /**
   * `add`:第 i 行第 j 块补认(这里该有一个)。还没有就记下一份不带日期的补认,并开始等你在主图上拖一段设日期(点一根 =
   * 一天;Esc 退出等待,补认留着、不带日期);已有就点掉(存时删掉已有的那份)。不给 `add` 的块(showsAdd,含买点 node)
   * 什么都不做。
   */
  function addHead(i: number, j: number): void {
    const d = draft.value
    const b = d?.lines[i]?.nodes[j]
    if (!d || !b || !canAttach.value || !showsAdd(d, b)) return
    const { draft: own, stored } = addOf(d, b)
    if ((own ?? stored)?.add) {
      putAdd(d, b, { add: false })
      if (isAwaited(b)) stopAwait()
      return
    }
    putAdd(d, b, { add: true })
    startAwait(b.node, b.ref)
  }
  /** 点补认的日期:重新等你在主图上拖一段。 */
  function addDatesHead(i: number, j: number): void {
    const d = draft.value
    const b = d?.lines[i]?.nodes[j]
    if (!d || !b || !canAttach.value || !showsAdd(d, b)) return
    const { draft: own, stored } = addOf(d, b)
    if ((own ?? stored)?.add) startAwait(b.node, b.ref)
  }
  /** 主图上拖出了一段(点一根时起止同一天):交给正在等的那份补认或现象时段(见 SpanWait),不越过训练段末日;起点就在
   *  训练段末日之后时不收、接着等。没在等时返回 false。 */
  function takeSpan(start: string, end: string): boolean {
    const w = awaiting.value, d = draft.value
    if (!w || !d) return false
    if (start > TRAIN_END) return true
    const e = end > TRAIN_END ? TRAIN_END : end
    stopAwait()
    if (w.kind === 'add') {
      const at = d.lines.flatMap(l => l.nodes).find(b => b.node === w.node && sameRef(w.ref, b.ref))
      if (at) putAdd(d, at, { add: true, start, end: e })
    } else if (w.line === null) {
      const r = placeStretch(d.lines, d.cur, { start, end: e })
      setLines(r.lines, r.cur)
      stretchLanded.value++
    } else {
      const st = d.lines[w.line]?.stretch
      if (st) setLines(setStretch(d.lines, w.line, st.toDay ? { start, end: e, toDay: true } : { start, end: e }), d.cur)
    }
    return true
  }

  // ── 现象时段(host.stretchable 的宿主才有;规则见模块说明) ──

  const stretchable = host.stretchable ?? false
  /** 现象时段新挂上一段(拖完那一刻)加一:宿主据此把光标放进挂上的那一行(当前行) */
  const stretchLanded = ref(0)
  /** 当前行挂着现象时段(`+stretch` 按钮亮着,再点拿掉) */
  const curStretch = computed(() => {
    const d = draft.value
    return !!d && !!d.lines[d.cur]?.stretch
  })
  /** 正在等你拖一段新挂的现象时段(`+stretch` 按钮虚线框) */
  const stretchWaiting = computed(() => awaiting.value?.kind === 'stretch' && awaiting.value.line === null)
  /** 正在重拖哪一行的现象时段(那一行现象时段的日期虚线框);没在重拖为 null */
  const stretchRedrag = computed(() => {
    const w = awaiting.value
    return w?.kind === 'stretch' ? w.line : null
  })
  /** `+stretch`:当前行已有现象时段就拿掉(返回那一行);正等着新挂一段就不再等;否则开始等你在主图上拖一段
   *  (落到哪一行拖完那一刻定)。后两种返回 -1。 */
  function toggleStretch(): number {
    const d = draft.value
    if (!d || !stretchable) return -1
    const i = Math.min(Math.max(d.cur, 0), d.lines.length - 1)
    if (d.lines[i]?.stretch) {
      if (awaiting.value?.kind === 'stretch') stopAwait()
      setLines(setStretch(d.lines, i), i)
      return i
    }
    if (stretchWaiting.value) stopAwait()
    else startWait({ kind: 'stretch', line: null })
    return -1
  }
  /** 点第 i 行现象时段的日期:重新等你在主图上拖一段(拖完换成新的起止,「到当天」照旧)。 */
  function stretchDates(i: number): void {
    const d = draft.value
    if (d && stretchable && d.lines[i]?.stretch) startWait({ kind: 'stretch', line: i })
  }
  /** `to_day`:第 i 行现象时段的终点切换「到当天」;关掉时回到上一次拖出的终点,没有(打开的是已存的「到当天」)时
   *  取这一处范围的末日(早于起点时取起点)。 */
  function stretchToDay(i: number): void {
    const d = draft.value
    const st = d?.lines[i]?.stretch
    if (!d || !st) return
    const last = host.place(d).end
    const next: DraftStretch = st.toDay
      ? { start: st.start, end: st.end ?? toDayEnd(st.start, last) }
      : { ...st, toDay: true }
    setLines(setStretch(d.lines, i, next), d.cur)
  }
  /** 一份切法记录(或草稿)是不是拨过或认可过的那种(有动过的头;否认、补认不算)。 */
  const dialed = (c: CutDraft | AnnCut): boolean => !c.deny && !isAdd(c) && !isBlank(c)
  /** 拨过或认可过的那份要搬成的现象时段:它的用户那段(cutSpan);起止颠倒时为 null。 */
  function stretchOfCut(c: CutDraft | AnnCut): [string, string] | null {
    const sp = cutSpan(c)
    return sp && sp[0] <= sp[1] ? sp : null
  }
  /** `to stretch`:第 i 行第 j 块对着的、拨过或认可过的切法,用户那段搬成这一行的现象时段,并撤回那份切法(草稿两头
   *  回到没动,已有的那份存时删掉;块留着)。这一行已有现象时段、宿主不挂现象时段时什么都不做。 */
  function toStretchHead(i: number, j: number): void {
    const d = draft.value
    const line = d?.lines[i]
    const b = line?.nodes[j]
    if (!d || !line || !b || !stretchable || line.stretch) return
    const { draft: own, stored } = cutOf(d, b)
    const rec = own ?? stored
    const sp = rec && dialed(rec) ? stretchOfCut(rec) : null
    if (!sp) return
    putCut({ ...d, lines: setStretch(d.lines, i, { start: sp[0], end: sp[1] }) }, b, own, stored, { withdrawn: true })
  }
  /** `dates`:第 i 行第 j 块的日期显示 / 收起(块上的 show,只存 false);只管显示,块的别的样子、切法草稿都不动。 */
  function toggleShow(i: number, j: number): void {
    const d = draft.value
    const b = d?.lines[i]?.nodes[j]
    if (!d || !b) return
    const { show: _was, ...rest } = b
    draft.value = { ...d, lines: withBlock(d, i, j, b.show === false ? rest : { ...rest, show: false }) }
  }

  /** `×n`:第 i 行第 j 块换绑这一处这个 node 的下一组事件(块里的四样按那一组重取)。 */
  function cycleGroup(i: number, j: number): void {
    const d = draft.value
    const b = d?.lines[i]?.nodes[j]
    if (!d || !b) return
    const groups = groupsOf(d, b.node)
    if (groups.length < 2) return
    const nb = blockAt(d, b, (groups.findIndex(g => sameSpans(g.seen, b.seen)) + 1) % groups.length)
    if (nb) draft.value = { ...d, lines: withBlock(d, i, j, nb) }
  }

  /** 要存的切法草稿:行首上还挂着、对得上它的块的那些(拨过又把那一块拿掉的不存;补认按形状对),外加 `to stretch`
   *  撤回的(之后拿掉了那个 node,撤回照样算数)。 */
  function usedCuts(d: D): CutDraft[] {
    return d.cuts.filter(c => c.withdrawn || d.lines.some(l => l.nodes.some(b => blockHasCut(c, b))))
  }
  /** 拨到和同一个 node 上另一份切法记录相交的 node(存不了,界面标出来)。 */
  const clash = computed<string[]>(() => {
    const d = draft.value
    return d ? clashingNodes(usedCuts(d), storedCuts.value) : []
  })
  /** 存记录时一起写的切法记录:动过的、否认的、补认的写(新的一份编号存时取),什么都不再说的(两头回到没动、点掉了
   *  否认或补认)已有记录删掉,没改的不写。 */
  function cutWrites(d: D): CutWrite[] {
    const a = app.value, pattern = host.pattern(d)
    if (!a || pattern === null) return []
    return usedCuts(d).flatMap((c): CutWrite[] => {
      if (isEmptyCut(c)) return c.base ? [{ id: c.base.id, value: null }] : []
      const value: Omit<AnnCut, 'id'> = { pattern: c.base?.pattern ?? pattern, app_id: c.base?.app_id ?? a,
                                          app_ver: c.ver, node: c.node, seen: c.seen.map(([x, y]) => [x, y]) }
      if (c.start !== undefined && !c.deny) value.start = c.start
      if (c.end !== undefined && !c.deny) value.end = c.end
      if (c.deny) value.deny = true
      if (c.add) value.add = true
      if (c.ref) value.ref = [c.ref[0], c.ref[1]]
      const note = host.cutNote ? host.cutNote(d) : c.base?.note
      if (note) value.note = note
      if (c.base && JSON.stringify(cutValue(d.symbol, { ...value, id: c.base.id }))
          === JSON.stringify(cutValue(d.symbol, c.base))) return []
      return [{ id: c.id, value }]
    })
  }

  // ── 提示列表与别的股票的日期 ──

  /** 原话编辑器提示列表的候选(annotate/hints.ts;全部记录,跨股票、跨 pattern)。 */
  const hintPool = computed<HintPool>(() => (ann.state ? buildHintPool(ann.state) : { atoms: [], features: [], lines: [] }))
  /** 各行里别的股票的日期从哪来:整行挑来的(这一次挑的,或存下的 from)、挑来的那一处在别的股票上时,给那只股票和
   *  那一处的原话(编辑器标出两边写法一样的日期);别的为 null。 */
  const foreign = computed<(ForeignSource | null)[]>(() => {
    const d = draft.value, st = ann.state
    if (!d || !st) return []
    return d.lines.map((l) => {
      if (l.pick) {
        const src = recordText(st, l.pick.from)
        return src && src.symbol !== d.symbol ? { symbol: src.symbol, source: lineText({ body: l.pick.body }) } : null
      }
      const from = l.base?.from
      const src = from ? recordText(st, from) : null
      return src && src.symbol !== d.symbol ? { symbol: src.symbol, source: src.text } : null
    })
  })
  /** 第 i 行第 j 块对着的切法(拨过、认可过、否认的那种;cutOf):草稿里的,或已有、没被草稿顶替的那一份;没有块时
   *  两个都是 null。 */
  function cutAt(i: number, j: number): { draft: CutDraft | null; stored: AnnCut | null } {
    const d = draft.value
    const b = d?.lines[i]?.nodes[j]
    return d && b ? cutOf(d, b) : { draft: null, stored: null }
  }
  /** 第 i 行第 j 块对着的补认(按形状认;addOf):草稿里的,或已有、没被草稿顶替的那一份;没有块时两个都是 null。 */
  function addAt(i: number, j: number): { draft: CutDraft | null; stored: AnnCut | null } {
    const d = draft.value
    const b = d?.lines[i]?.nodes[j]
    return d && b ? addOf(d, b) : { draft: null, stored: null }
  }
  /** 正在编辑的切法记录(编号):草稿里存时会改到的(usedCuts),和行首上的块对着的已有记录(拨过、认可过、否认的与补认)。
   *  副图上这几份不再另画虚线(画成这一份草稿的横杠,或正在改) */
  const heldCuts = computed<Set<string>>(() => {
    const d = draft.value
    const out = new Set<string>()
    if (!d) return out
    for (const c of usedCuts(d)) if (c.id) out.add(c.id)
    for (const l of d.lines) {
      for (const b of l.nodes) {
        for (const r of [cutOf(d, b), addOf(d, b)]) { const id = r.draft?.id ?? r.stored?.id; if (id) out.add(id) }
      }
    }
    return out
  })
  /** 副图 band 上的横杠(annotate/cutBars.ts 的 headBars):各行行首的块,当前行拨得动的块能拖端头。 */
  const bars = computed<CutBar[]>(() => {
    const d = draft.value
    return d ? headBars(d.lines, heads.value, d.cur) : []
  })

  /** 当前行行首挂着的 node(按钮上标出,再点一下拿掉)。 */
  const curNodes = computed<string[]>(() => {
    const d = draft.value
    return d ? (d.lines[d.cur]?.nodes ?? []).map(b => b.node) : []
  })

  /** 交给原话编辑器的改动(编辑器的 ops) */
  const lineOps: LinesOps = {
    focus: focusLine, setText: setLineText, split: splitLine, mergeUp, restore: replaceLines, pickLine,
  }
  /** 交给原话编辑器的行首日期改动(编辑器的 headOps) */
  const headOps: HeadOps = {
    dial: dialHead, agree: agreeHead, reset: resetHead, cycle: cycleGroup, deny: denyHead, add: addHead, addDates: addDatesHead,
    show: toggleShow, toStretch: toStretchHead, stretchDates, stretchToDay,
  }

  return {
    awaiting, stopAwait, focusLine, setLineText, replaceLines, splitLine, mergeUp, pickLine, toggleNode,
    canAttach, buyNode, heads, dialHead, dialToHead, agreeHead, resetHead, denyHead, addHead, addDatesHead, takeSpan,
    cycleGroup, clash, cutWrites, hintPool, foreign, curNodes, lineOps, headOps,
    curStretch, stretchWaiting, stretchRedrag, stretchLanded, toggleStretch, stretchDates, stretchToDay, toStretchHead,
    toggleShow, cutAt, addAt, heldCuts, bars,
  }
}
