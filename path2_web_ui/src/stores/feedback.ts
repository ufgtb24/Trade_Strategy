/**
 * 反馈(feedback,spec 6.13)的状态与作答面板(面板只在 compare 下)。记录的读写走 stores/annotation.ts(saveFeedback /
 * deleteFeedback,标注的追加写法);取法与保存条件是 annotate/feedback.ts 的纯函数。
 *
 * 状态(statusById):当前 pattern 的全部反馈在当前 app 下是 matched / unjudged / unmatched,连同会话写的原因标签
 * tag、画不画朱红 red 与按天拆开的来由 days,都照后端 GET /feedback/status 给的(状态与朱红与否只在后端判一次;
 * 用户的逐天判断由后端读 mapping 会话段、正样本日由后端读标注,前端不拿它们判状态)。用得着时才去取(wanted):
 * compare 下(图上的记号要),或 annotate 下侧栏停在 feedback 页(列表要)。重取的时机:
 * - 变成用得着(进入 compare、annotate 下翻到 feedback 页)、换当前 pattern;
 * - 反馈存进或删出标注文件之后(后端读结果里反馈的修改记录变了,等还没存完的动作都存完,ann.flushed());
 * - 当前 pattern 的正样本落在哪只股票哪一天变了之后(放、删、挪日子、改判正负、挪进挪出这个 pattern;同样只看
 *   已存进文件的、等都存完):后端把正样本日按「不算」算,所以样本一动反馈的颜色就要跟着变;
 * - app 重跑之后(view.setLinkedRun 放进新的现算结果:换股票、换 app、切进 compare 都会重跑);
 * - 窗口重新拿到焦点(同 stores/appLink.ts 重读 mapping 的时机:会话改完 app 或会话账本,切回浏览器就生效)。
 * 同一轮里几处同时触发只取一次;连着取时只认最后一次的结果。loading 为真时侧栏显示 loading。
 *
 * 作答面板(panel,同时只开一个;组件在 components/FeedbackPanel.vue,落在哪由它和图表组件定,这里不管):
 * - 点图上的东西只选中,不开面板。selTarget 是选中的那一个能作答的对象(买点日或它里面的一次 hit → 那一天;
 *   一族 → 整族;一条反馈 → 那条;别的为 null);openSelected() 对它打开面板(Enter、双击它、显示栏的 feedback 按钮);
 * - open(范围):拖选松手、openSelected 时打开。这只股票、当前 pattern 已有范围完全相同的反馈时直接打开
 *   那条(防重复);新建一天、一段的反馈在这里现取基准 event 起止(这段日期里在买的 hit 的,referenceIn;整族的由
 *   selTarget 从这一族的 hit 取好);open({id}):打开已有的那条(预填,editingId 为它的编号)。盲看标记、不属于
 *   当前 pattern 的不打开。
 *   面板开着时再 open 就是关旧开新(switchTo 是它的别名),不存;
 * - 面板没有「先选答案」这一步:一打开就能点 node、写字。草稿一行一行写(lines,行的规则见 annotate/draftLines.ts):
 *   每行是行首挂的 node 加原话;cur 是当前行(光标在哪一行,focusLine 设;打开时是最后一行)。
 *   toggleNode 点一个 node 按钮:当前行行首已有它就拿掉,没有就加到当前行(还没写字时)或在它下面另起一行,
 *   块里的见到的段、版本、对应的基准 event 起止在这一下现取(annotate/lineHeads.ts 的 headBlock,取当前这只股票
 *   这一次现算的结果;还没有结果时点不了,canAttach);setLineText / splitLine / mergeUp 改字(连同原子)、另起一行、
 *   并回上一行;replaceLines 是原话编辑器的撤销 / 重做把各行整个换掉(components/LinesEditor.vue)。
 *   提示列表(原话编辑器弹出,规则见 annotate/hints.ts):panelHints 是交给编辑器的候选(全部记录里的原子、特征、
 *   写过的整行,跨股票、跨 pattern;hintPool)。pickLine 是从提示里整行挑来一行:字与原子换成那一行的、记下挑来的
 *   那一条(草稿行的 pick),行首照这一处当前版现取那一行挂的 node(不拷那一处的段、现象时段)。panelForeign 给出
 *   各行里别的股票的日期从哪来(挑来的那一处在别的股票上时,那只股票与那一处的原话;编辑器标出两边写法一样的日期)。
 *   存成哪种形状:挂了行首、标了原子或整行挑来了(或改的这条原来就是新形状)存成新形状(lines);都没有的照旧存一段
 *   note + 点出的 node。
 *   打开一条旧形状的反馈(一段 note + 点出的 node):note 按换行拆成没有行首的行,点出的 node 单独摆着(legacy,
 *   「原来点出的」),界面不替用户挂,用户把光标放进哪一行、点它(toggleNode(node, true))就挂到哪一行;
 *   只改字时存回仍是旧形状(点出的 node 照旧)。一旦给某行挂了行首或标了原子就存成新形状:
 *   往回连出的 note 与原来一字不差,还没挂到任何一行的原来点出的 node 存了就不再记(panelUnplaced,面板提示);
 *   原来连着一个还有别处的旧 issue 的,转成新形状就离开它(等于 only this,panelLeaves,面板提示),别处不动。
 *   打开一条新形状的反馈原样显示(行首各块原样带着,不按当前版重取);
 *   行首的日期能拨(规则见 annotate/headCuts.ts):dialHead 挪一头几根、agreeHead 认可、resetHead 回到没动、
 *   cycleGroup 用 `×n` 换绑下一组(块里的四样按那一组重取)。拨的是切法记录:panel.cuts 里一份草稿对着一份已有的
 *   记录(这只股票、这个 app、同一个 node、和这一块相交的那份,annotate/headCuts.ts 的 sameCut)或新的一份;
 *   同一次形状同一 node 只一份,所以几条反馈、几行里这个 node 相交的块显示和改的都是它。块是以前那一版取的
 *   (版本和这一次现算的不同)时,拨或认可的那一下(回到没动不算)先换成当前版里和它相交的那一组(spec 第 5 节:版本在拨或认可时
 *   刷新;当前版里没有相交的组时照原样拨,见到的段与版本仍是原来那一对)。panelHeads 是各块的样子(拨到哪、
 *   认可没有、几组、`≠app`:写前按眼前这一版算,存后照状态接口的 cutChecks)。存反馈时把动过的切法草稿和反馈
 *   放在同一批里写(两头都回到没动的,已有的那份删掉);行首上已经不挂着它的草稿不存。拨到和同一个 node 上另一份
 *   相交时存不了(problems 里的 cut,panelClash 是哪几个 node);
 *   见到的段的退路(块在挂上那一下取,annotate/lineHeads.ts 的 blockGroups):当前版这一处一个 hit 都没有时,依次取没成
 *   买点的候选(panelCands)、改的这条反馈存下的段(它存下的块、基准 event 起止,版本照它存下的)、空白;`×n`、拨时换成
 *   当前版相交那一组都读同一份(写反馈那一版存下的段不算当前版,不换)。买点 node(buyNode,eval_meta 的 end_node 经拓扑
 *   解析)只能挂:拨、认可、否认、补认都不做,悬停指向正样本。denyHead(`deny`)否认一块:对着的那份改成否认、去掉
 *   动过的头,再点就点掉;addHead(`add`)补认:这次形状上(按 ref 认,annotate/headCuts.ts 的 sameAdd)记下一份不带日期的
 *   补认,并等你在主图上拖一段(awaiting,Esc 逐层退的 await_drag;takeSpan 接主图上拖出的一段,点一根 = 一天;
 *   addDatesHead 重新等),再点 `add` 就点掉。否认、补认和拨过的一样随反馈同一批写;
 *   打开一条以前存下的带 answer(可能还带 dag)的记录时只预填它的 note 与 nodes,保存后那条就改写成不带这两个键的形状;
 * - 共享的一行(新形状,规则见 annotate/sharedLines.ts):整行挑来的、打开时带着共享标识的行连着别处同一个 issue 的行
 *   (全部股票、全部 pattern;allPicked)。保存时排一次(planLineShares):还没共享过的取新值、同一批给挑来的那一行
 *   也带上;别处还共享着、原话改了要先问 all / only_this(panelNeedsChoice、panelShareLines、panelPlaces 一并管这
 *   一种),all 同一批把别处那几行一起改(stores/annotation.ts 的 saveFeedback 的 lines);取新值时避开顶层与各行上
 *   用着的全部 issue 值(usedIssues);
 * - issue(几处反馈共享同一份内容,规则见 annotate/feedback.ts;只管旧形状):草稿的 link 记着这一处连着哪个
 *   issue(组键)——打开已有的一处时是它自己的那个,新标一处时没有,pickIssue(key) 从列表里挑一条就连过去并把
 *   各行的字、原来点出的 node 填成它的(再点已连着的那条 = 不连了,内容留着);panelIssue 是 link 指的那一组。
 *   panelIssues 是面板里可挑的(当前 pattern 的全部旧形状 issue,一打开就有;草稿要存成新形状时没有);
 *   panelNeedsChoice 为真表示连着的 issue 还有别的处、内容又改了,得先问 all / only_this(新形状问的是共享的一行,见上);
 * - save(choice):保存条件满足才存(存了就关面板),返回存没存;problems 是还缺什么(面板里标出来)。
 *   要问 all / only_this 而 choice 没给时不存。all 把那个 issue(旧形状)或那一行(新形状)的各处在同一批里一起改;
 * - resize(id, start, end):改一条已有反馈的起止(点亮 feedback 工具、拖选中那条竖带的左右边;手势在
 *   components/annotateGestures.ts),note、node、所属的 issue 不变,不经面板直接存;说明见函数;
 * - close():关掉不存。换股票、换模式、app 重跑时自动关;点面板外(点一下,拖动不算)由界面调 close();
 *   按键挪了选中、当前那个出了面板对着的那一块时也关(见下面对 view.moveSeq 的 watch)。平移、缩放、副图滚动、
 *   主图上按住 Shift 复制都不关(面板组件与 components/KlineChart.vue);
 * - Esc 逐层退(annotate/escLayers.ts):面板上临时叠着的层(提示列表、等你在图上拖一段)
 *   由叠上它的那一处 holdEsc(layer, exit) 登记(提示列表由原话编辑器登记)、自己收起时调返回的函数撤下;escape() 是面板上按一下 Esc:
 *   退掉最上面那一层,一层都没有才 close()。escTop 是此刻 Esc 会退的那一层(显示栏的 Esc 悬停用)。
 *   面板关掉、关旧开新时叠着的层全部退掉;
 * - opens:每打开一次(含关旧开新)加一。面板组件据此重挂「点面板外就关」的监听、清掉上一次的保存提示、回到默认位置。
 * selectedId:选中的那条反馈(图上记号描黑粗边、另有一条贯穿主副图的竖带;侧栏点行、点记号时设);删掉它时清掉。
 * editRequest:侧栏卡片的 edit 在落到那段日期之后提的「打开那条的面板」(requestEdit);图上有没有那条记号只有
 *   图表组件知道,所以由 components/KlineChart.vue 接下、打开面板后 takeEditRequest() 消费掉。
 *   换股票、换模式时作废。
 * 面板派生量:panelPosInside(范围里有没有当前 pattern 的正样本)、panelNodes(node 按钮)、panelNew(存成新形状)、
 * panelUnplaced、panelLeaves(见上)、canAttach(node 按钮点不点得了)。
 * placesById:当前 pattern 里每条用户自己挑的反馈所在的 issue 有几处(图上记号的悬停用)。
 */
import { defineStore } from 'pinia'
import { computed, onScopeDispose, ref, shallowRef, watch } from 'vue'
import { getFeedbackStatus } from '../api'
import { chartOf, cutValue, findFeedback, findSample, lineText, type AnnCut, type AnnLineNode, type AnnState } from '../annotate/model'
import {
  findSameRange, issueChoices, issueGroups, issueKey, needsIssueChoice, nextIssueValue, planIssueSave,
  posSamplesInside, referenceSpans, referenceSpansIn, saveProblems, nodeChoices,
  type FeedbackDraft, type FeedbackProblem, type FeedbackRange, type FeedbackRow, type FeedbackStatusOf, type IssueChoice,
  type IssueGroup,
} from '../annotate/feedback'
import {
  blankLine, draftNodes, draftText, fromNote, fromStored, linesToStore, mergeUp as mergeLineUp, needsLines, setText,
  splitLine as splitDraftLine, toggleNode as toggleLineNode, toStoredLines, withText, type DraftLine,
} from '../annotate/draftLines'
import { fromBody, type AtomSpan } from '../annotate/atomText'
import { buildHintPool, type ForeignSource, type HintPool, type HintSource, type LinePick } from '../annotate/hints'
import { planLineShares, type LineSharePlan } from '../annotate/sharedLines'
import {
  blockGroups, buyNodeOf, candidateShapes, headBlock, hitShapes, overlaps, placeCandidates, placeShapes,
  type Fallback, type Span,
} from '../annotate/lineHeads'
import {
  agree, blockHasCut, clashingNodes, cutEnds, dial, endView, hullOf, isAdd, isBlank, isEmptyCut, pivotSpan, reset,
  sameAdd, sameCut, sameRef, tagTitle, type CutDraft, type HeadCtx, type HeadEnd, type HeadMoves, type HeadView,
} from '../annotate/headCuts'
import { TRAIN_END } from '../annotate/directLinks'
import { buyDaysOf } from '../render/fold'
import { createEscLayers, type EscLayer } from '../annotate/escLayers'
import type { FeedbackReference } from '../annotate/model'
import type { CutCheck, HitDict } from '../types'
import { useAnnotationStore, type CutWrite } from './annotation'
import { useViewStore } from './view'

/** 作答面板的状态:范围;editingId 是正在改的那条(新建时没有);lines 是一行一行的草稿,cur 是当前行;
 *  legacy 是原来点出的 node(旧形状的记录、挑了旧 issue 时是它的;别的为空);stored 为真表示改的这条原来就是
 *  新形状(带 lines);link 是连着的旧 issue 的组键(没连着就没有这个键);cuts 是这一次在行首上拨过的切法草稿
 *  (面板一级,按 node 与绑的那组认,不放进块里:两行挂同一组时是同一份)。 */
export interface FeedbackPanel extends FeedbackRange {
  editingId?: string
  lines: DraftLine[]
  cur: number
  legacy: string[]
  storedNew?: true
  link?: string
  cuts: CutDraft[]
}

/** 面板里标出来的缺项:保存条件(annotate/feedback.ts 的 saveProblems),外加 cut——拨出的切法记录和同一个 node 上
 *  另一份相交(存储只许一份,整批会被拒)。 */
export type PanelProblem = FeedbackProblem | 'cut'

/** 旧形状要比、要存的内容:各行连起来的字、原来点出的 node(issue 比的就是它们)。 */
function oldContent(p: FeedbackPanel): { note: string; nodes: string[] } {
  return { note: draftText(p.lines), nodes: p.legacy }
}

/** 眼下用着的全部 issue 值:旧形状的顶层 issue 与各行上的共享标识(取新值时不能撞上任何一个)。 */
function usedIssues(st: AnnState): string[] {
  return st.charts.flatMap(c => (c.feedback ?? []).flatMap(f => [f.issue, ...(f.lines ?? []).map(l => l.issue)]))
    .filter((v): v is string => !!v)
}

/** 一条记录(反馈或正样本)的股票与原话(各行连起来的字;旧形状是 note);找不到为 null。 */
function recordText(st: AnnState, id: string): { symbol: string; text: string } | null {
  const f = findFeedback(st, id)
  if (f) return { symbol: f.chart.symbol, text: f.feedback.note ?? '' }
  const smp = findSample(st, id)
  return smp ? { symbol: smp.chart.symbol, text: smp.sample.note ?? '' } : null
}

/** resize 的结果:saved 直接存了;same 已有另一条同范围的、不存;panel 那条没写 note、打开了它的面板。 */
export type ResizeResult = 'saved' | 'same' | 'panel'

export const useFeedbackStore = defineStore('feedback', () => {
  const view = useViewStore()
  const ann = useAnnotationStore()

  const statusById = shallowRef<Record<string, FeedbackStatusOf>>({})
  /** 当前 pattern 每份切法记录在当前 app 下的核对事实(状态接口的 cuts;读不到行情时为 null):存后的 `≠app` 照它 */
  const cutChecks = shallowRef<Record<string, CutCheck | null>>({})
  const loading = ref(false)
  /** 状态接口失败的原因(503 行情目录不在等);成功后清掉 */
  const error = ref<string | null>(null)
  /** 状态接口说的当前 app、它的版本;找不到 app 时 app 为 null,原因在 reason */
  const app = ref<string | null>(null)
  const appVer = ref<string | null>(null)
  const reason = ref<string | null>(null)

  const panel = ref<FeedbackPanel | null>(null)
  const opens = ref(0)
  // ── Esc 逐层退:叠在面板上的层;面板关掉、关旧开新时全部退掉(同步:新面板上同一轮叠上的层不被误清) ──
  const escSeq = ref(0)
  const escLayers = createEscLayers(() => { escSeq.value++ })
  watch(() => panel.value === null, (closed) => { if (closed) escLayers.clear() }, { flush: 'sync' })
  watch(opens, () => escLayers.clear(), { flush: 'sync' })
  /** 此刻 Esc 会退的那一层;没有叠着的层为 null(这时 Esc 关面板) */
  const escTop = computed<EscLayer | null>(() => { void escSeq.value; return panel.value ? escLayers.top() : null })
  /** 叠上一层(面板开着时才叠得上;没开返回空的撤下函数);返回撤下它的函数,见 createEscLayers 的 hold */
  function holdEsc(layer: EscLayer, exit: () => void): () => void {
    return panel.value ? escLayers.hold(layer, exit) : () => {}
  }
  /** 面板上按一下 Esc:退掉最上面那一层;一层都没有就关面板(不存)。 */
  function escape(): void {
    if (!escLayers.escape()) close()
  }
  // ── 等你在图上拖一段(补认的日期;Esc 逐层退的 await_drag 那一层):面板关掉、关旧开新时随各层一起退掉 ──
  /** 正在等哪一份补认在主图上拖一段:node 与 ref(补认按形状认,同 sameAdd);没在等为 null。 */
  const awaiting = ref<{ node: string; ref?: Span } | null>(null)
  let releaseAwait: () => void = () => {}
  function stopAwait(): void { releaseAwait(); releaseAwait = () => {}; awaiting.value = null }
  /** 这一块是不是正在等的那份补认的块(同一个 node、ref 对得上,同 sameAdd)。 */
  const isAwaited = (b: Pick<AnnLineNode, 'node' | 'ref'>): boolean =>
    !!awaiting.value && awaiting.value.node === b.node && sameRef(awaiting.value.ref, b.ref)
  function startAwait(node: string, ref: Span | undefined): void {
    stopAwait()
    awaiting.value = ref ? { node, ref: [ref[0], ref[1]] } : { node }
    releaseAwait = holdEsc('await_drag', () => { releaseAwait = () => {}; awaiting.value = null })
  }
  /** 面板是对选中的哪一节打开的:那时路径上的反馈编号与族键(openSelected 记下;别的打开法——拖选、侧栏 edit、
   *  改起止补 note——经 open / openRecord 清成 null) */
  let openedFrom: { feedback: string | null; family: string | null } | null = null
  /** 当前路径上的反馈编号与族键(没有为 null) */
  function pathMarks(): { feedback: string | null; family: string | null } {
    let feedback: string | null = null
    let family: string | null = null
    for (const s of view.selPath) {
      if (s.kind === 'feedback') feedback = s.id
      if (s.kind === 'hit_family') family = s.familyKey
    }
    return { feedback, family }
  }
  const selectedId = ref<string | null>(null)
  const editRequest = ref<string | null>(null)

  // ── 状态 ──

  /** 状态用不用得着:compare 下图上的记号要;annotate 下侧栏停在 feedback 页时列表要。别的时候不去后端现算。 */
  const wanted = computed(() => view.comparing || (view.mode === 'annotate' && ann.tab === 'feedback'))
  let request = 0                                   // 只认最后一次取的结果
  /** 取当前 pattern 全部反馈的状态;用不着(见 wanted)或没有当前 pattern 时什么都不做。 */
  async function refresh(): Promise<void> {
    const pattern = ann.currentPattern
    if (!wanted.value || pattern === null) return
    const mine = ++request
    loading.value = true
    try {
      const r = await getFeedbackStatus(pattern)
      if (mine !== request) return
      statusById.value = Object.fromEntries(r.items.map(({ id, ...rest }) => [id, rest]))
      cutChecks.value = Object.fromEntries((r.cuts ?? []).map(c => [c.id, c.check]))
      app.value = r.app
      appVer.value = r.app_ver
      reason.value = r.reason
      error.value = null
    } catch (e: any) {
      if (mine === request) error.value = String(e?.message ?? e)
    } finally {
      if (mine === request) loading.value = false
    }
  }

  let scheduled = false
  /** 同一轮里几处同时要重取只取一次。 */
  function requestRefresh(): void {
    if (scheduled) return
    scheduled = true
    queueMicrotask(() => { scheduled = false; void refresh() })
  }

  /** 后端读结果里每条反馈、每份切法记录的最后一次修改(只看已存进文件的,不看还没存完的):它变了说明有反馈或
   *  切法记录存进或删出了(只拨了行首、原话没改时只写切法记录,状态里的核对事实要跟着重取)。
   *  不按当前 pattern 筛:换 pattern 由下面另一处触发,这里不跟着再取一次。 */
  const savedSig = computed(() => JSON.stringify([ann.server?.revs.feedback ?? {}, ann.server?.revs.annotated_cut ?? {}]))

  watch(wanted, (on) => { if (on) requestRefresh() }, { immediate: true })
  watch(() => ann.currentPattern, () => { if (wanted.value) requestRefresh() })
  watch(() => view.linkedRun, (run) => { if (run && view.comparing) requestRefresh() })
  watch(savedSig, async () => {
    if (!wanted.value) return
    await ann.flushed()
    requestRefresh()
  })
  /** 后端读结果里当前 pattern 的正样本落在哪只股票哪一天(同上只看已存进文件的)。正样本日按「不算」算
   *  (path2_web/annotation/match.py 的 feedback_check),所以放、删、挪日子、改判正负、挪进挪出这个 pattern
   *  之后都要重取。换 pattern 时它也跟着变,那一次由上面换 pattern 那处取,这里不再取。 */
  const posSig = computed(() => {
    const pattern = ann.currentPattern
    const days: string[] = []
    for (const c of ann.server?.state.charts ?? []) {
      for (const s of c.samples) if (s.pattern === pattern && s.judgment === 'pos') days.push(`${c.symbol} ${s.date}`)
    }
    return JSON.stringify(days.sort())
  })
  watch([posSig, () => ann.currentPattern] as const, async ([, pattern], [, was]) => {
    if (!wanted.value || pattern !== was) return
    await ann.flushed()
    requestRefresh()
  })
  function onFocus() { if (wanted.value) requestRefresh() }
  window.addEventListener('focus', onFocus)
  onScopeDispose(() => window.removeEventListener('focus', onFocus))

  // ── 作答面板 ──

  /** 这段日期里在买的 hit 的基准 event 起止(新建一天、一段的反馈,和拖边改起止时按当前版重取):mapping 声明的
   *  基准 node 连同 referenceSpansIn 取出的各段;没声明基准 node、还没有现算结果时为 undefined(新建的存不了)。
   *  取不出一段时 spans 为空,面板标出 reference 存不了。 */
  function referenceIn(start: string, end: string): FeedbackReference | undefined {
    const node = view.referenceNode
    const a = view.effectiveAnalysis
    if (node === null || !a) return undefined
    return { node, spans: referenceSpansIn(a.hits, a.events, view.endNode, view.barDates, start, end, node) }
  }

  /**
   * 打开面板:给范围(选中的一天 / 一族、拖选)或给已有反馈的编号。只在 compare 下;返回开没开
   * (找不到那条、或那条是盲看标记时不开)。面板开着时关旧开新,不存。
   */
  function open(what: FeedbackRange | { id: string }): boolean {
    if (!view.comparing || !ann.state) return false
    openedFrom = null
    if ('id' in what) return openRecord(what.id)
    const same = findSameRange(chartOf(ann.state, what.symbol), ann.currentPattern, what.start, what.end)
    if (same) return openRecord(same.id)
    const base: FeedbackPanel = { symbol: what.symbol, start: what.start, end: what.end, target: what.target,
                                  lines: [blankLine()], cur: 0, legacy: [], cuts: [] }
    if (what.target === 'family' && what.family_start) base.family_start = what.family_start
    const ref = what.target === 'family' ? what.reference : what.reference ?? referenceIn(what.start, what.end)
    if (ref) base.reference = ref
    panel.value = base
    opens.value++
    return true
  }

  /** 打开一条已有的反馈:盲看标记、不属于当前 pattern 的不开(存不进去,见 annotation.saveFeedback)。
   *  新形状(带 lines)的原样显示;旧形状的 note 按换行拆成没有行首的行,点出的 node 单独摆着(legacy)。
   *  记录上以前存下的 answer、dag 不进面板(保存后那条就不再带它们);整族反馈存下的
   *  family_start,和三种反馈存下的 reference 原样带着(不按当前版 app 重算,没存过的不补)。 */
  function openRecord(id: string): boolean {
    openedFrom = null
    const hit = ann.state ? findFeedback(ann.state, id) : null
    if (!hit || hit.feedback.source !== 'picked' || hit.feedback.pattern !== ann.currentPattern) return false
    const fb = hit.feedback
    const lines = fb.lines ? fromStored(fb.lines) : fromNote(fb.note ?? '')
    const p: FeedbackPanel = {
      symbol: hit.chart.symbol, start: fb.start, end: fb.end, target: fb.target,
      editingId: fb.id, lines, cur: lines.length - 1, legacy: fb.lines ? [] : [...(fb.nodes ?? [])], link: issueKey(fb),
      cuts: [],
    }
    if (fb.lines) p.storedNew = true
    if (fb.target === 'family' && fb.family_start) p.family_start = fb.family_start
    if (fb.reference) p.reference = fb.reference
    panel.value = p
    opens.value++
    return true
  }

  /** 关掉面板,不存。 */
  function close(): void { panel.value = null }

  /** 从列表里挑一条 issue(只在旧形状时有列表):连过去,各行的字、原来点出的 node 填成它的;再点已连着的那条
   *  = 不连了(内容留着)。 */
  function pickIssue(key: string): void {
    const p = panel.value
    const g = groupByKey.value.get(key)
    if (!p || !g) return
    const { link, ...rest } = p
    if (link === key) { panel.value = rest; return }
    const lines = fromNote(g.note)
    panel.value = { ...rest, lines, cur: lines.length - 1, legacy: [...g.nodes], link: key }
  }

  function setLines(lines: DraftLine[], cur: number): void {
    if (panel.value) panel.value = { ...panel.value, lines, cur: Math.min(Math.max(cur, 0), lines.length - 1) }
  }
  /** 当前行换成第 i 行(光标进了哪一行)。 */
  function focusLine(i: number): void {
    const p = panel.value
    if (p && i >= 0 && i < p.lines.length && p.cur !== i) panel.value = { ...p, cur: i }
  }
  /** 第 i 行的字与原子改成 text、atoms(带换行的按换行拆成几行,当前行落到拆出的最后一行);返回当前行。 */
  function setLineText(i: number, text: string, atoms: readonly AtomSpan[] = []): number {
    const p = panel.value
    if (!p) return -1
    const lines = setText(p.lines, i, text, atoms)
    setLines(lines, i + lines.length - p.lines.length)
    return panel.value!.cur
  }
  /** 各行整个换成 lines、当前行换成 cur(原话编辑器的撤销 / 重做:只换各行的字与原子,行首由编辑器照现在的带上)。 */
  function replaceLines(lines: DraftLine[], cur: number): void {
    if (panel.value) setLines(lines, cur)
  }
  /**
   * 从提示里整行挑来一行(原子反馈 spec 第 4 节「挑来时」):第 i 行的字与原子换成挑来的那一行的,记下挑来的那一条
   * (pick:共享标识、挑来的那一处;存的时候照 annotate/sharedLines.ts 定带不带共享)。行首不拷挑来那一处的段:
   * 那一行挂的 node 里当前拓扑有、这一行还没挂的,照点 node 按钮一样按这一处当前版现取(headBlock),加在这一行已挂的
   * 后面;这只股票还没有现算结果时不加。现象时段不跟过来。返回第 i 行(界面把光标放进去)。
   */
  function pickLine(i: number, pick: LinePick): number {
    const p = panel.value
    const line = p?.lines[i]
    if (!p || !line) return -1
    const { text, atoms } = fromBody(pick.body)
    const shapes = panelShapes.value, ver = panelVer.value
    const known = new Set((view.effectivePattern?.topology.nodes ?? []).map(n => n.node_id))
    const nodes = [...line.nodes]
    if (shapes && ver) {
      for (const n of pick.nodes) {
        if (!known.has(n) || nodes.some(b => b.node === n)) continue
        nodes.push(headBlock(shapes, p, n, storedRefs(p), ver, 0, panelFallback.value))
      }
    }
    const next: DraftLine = { ...withText(line, text, atoms), nodes, pick }
    setLines(p.lines.map((l, k) => (k === i ? next : l)), i)
    return i
  }
  /** 第 i 行在第 at 个字处另起一行(Shift+Enter);当前行落到新的那一行。 */
  function splitLine(i: number, at: number): void {
    const p = panel.value
    if (p && p.lines[i]) setLines(splitDraftLine(p.lines, i, at), i + 1)
  }
  /** 第 i 行接到上一行末尾(行首按 Backspace);返回接缝处的光标位置,并不了(第一行、有行首的行)返回 null。 */
  function mergeUp(i: number): number | null {
    const p = panel.value
    const r = p ? mergeLineUp(p.lines, i) : null
    if (!r) return null
    setLines(r.lines, i - 1)
    return r.caret
  }

  /** 这只股票这一次现算结果里每个 hit 的四样(取块字段用);面板的股票不是图上这只、还没有结果时为 null。 */
  const panelShapes = computed(() => {
    const p = panel.value, a = view.effectiveAnalysis
    if (!p || !a || view.symbol !== p.symbol) return null
    return hitShapes(a.hits, a.events, view.endNode, view.barDates, view.referenceNode)
  })
  /** 取块字段时的 app 版本:这只股票这一次现算结果的;没有为 null。 */
  const panelVer = computed(() => {
    const p = panel.value, run = view.linkedRun
    return p && run?.symbol === p.symbol ? run.scan?.app_ver ?? null : null
  })
  /** node 按钮点不点得了:有这只股票这一次的现算结果、带着版本(块里的见到的段、版本都从它取)。 */
  const canAttach = computed(() => !!panelShapes.value && !!panelVer.value)
  /** 这只股票这一次现算结果里没成买点的候选的四样(见到的段的退路第 ① 档);同 panelShapes 没有结果时为空。 */
  const panelCands = computed(() => {
    const p = panel.value, a = view.effectiveAnalysis
    if (!p || !a || view.symbol !== p.symbol) return []
    return candidateShapes(a.hits, a.events, view.endNode, view.barDates, view.referenceNode)
  })
  /** 见到的段的退路(annotate/lineHeads.ts 的 blockGroups):候选;改一条已有的反馈时,写它那一版存下的段——它存下的
   *  行首里的块(新写法)、存下的基准 event 起止,版本取它存下的 app 版本。新建的反馈只在 app 买的地方打开,用不着第 ② 档。 */
  const panelFallback = computed<Fallback>(() => {
    const p = panel.value
    const rec = p?.editingId && ann.state ? findFeedback(ann.state, p.editingId)?.feedback ?? null : null
    return { candidates: panelCands.value,
             old: rec ? { ver: rec.app_ver, blocks: (rec.lines ?? []).flatMap(l => l.nodes ?? []), reference: rec.reference ?? null }
               : null }
  })
  /** 买点 node(eval_meta 的 end_node 经拓扑解析成 node 名):行首上只能挂、不能拨,否认、补认也不给。 */
  const buyNode = computed(() => buyNodeOf(view.effectivePattern?.topology, view.endNode))

  /**
   * 点一个 node 按钮(规则见 annotate/draftLines.ts 的 toggleNode):返回加到或拿掉的那一行(界面把光标放进去),
   * 点不了(没开面板、canAttach 为假且是要加上)时返回 -1。加上时块里的四样现取(headBlock):这一处是面板的范围,
   * 存下的基准 event 起止是面板的 reference(基准 node 不是现在声明的那个时不用)。onLine 为真(点的是 old nodes
   * 里原来点出的 node)时,当前行写了字也挂在这一行:用户把光标放进哪一行,就挂到哪一行。
   */
  function toggleNode(node: string, onLine = false): number {
    const p = panel.value
    if (!p) return -1
    const shapes = panelShapes.value, ver = panelVer.value
    const onCur = p.lines[p.cur]?.nodes.some(b => b.node === node) ?? false
    if (!onCur && (!shapes || !ver)) return -1
    const r = toggleLineNode(p.lines, p.cur, node, () => headBlock(shapes!, p, node, storedRefs(p), ver!, 0, panelFallback.value),
                             onLine)
    setLines(r.lines, r.cur)
    return r.cur
  }

  /** 这一处存下的基准 event 起止(面板的 reference;基准 node 不是现在声明的那个时不用,为 null)。 */
  function storedRefs(p: FeedbackPanel): [string, string][] | null {
    return p.reference && p.reference.node === view.referenceNode ? p.reference.spans : null
  }

  // ── 行首的日期:拨两头(切法记录的草稿,规则见 annotate/headCuts.ts) ──

  /** 切法记录按哪个 app 认:这只股票这一次现算的 app;还没有结果时取改的这条反馈的 app。 */
  const panelApp = computed<string | null>(() => {
    const p = panel.value, run = view.linkedRun
    if (!p) return null
    if (run?.symbol === p.symbol) return run.app
    return (p.editingId && ann.state ? findFeedback(ann.state, p.editingId)?.feedback.app_id : null) ?? null
  })
  /** 这只股票、这个 app 已有的切法记录(含还没存完的)。 */
  const panelStoredCuts = computed<AnnCut[]>(() => {
    const p = panel.value, app = panelApp.value
    const c = p && ann.state ? chartOf(ann.state, p.symbol) : null
    return app ? (c?.annotated_cuts ?? []).filter(x => x.app_id === app) : []
  })
  /** 拓扑里声明为点事件的 node(起止一起挪)。 */
  const pointNodes = computed(() => new Set((view.effectivePattern?.topology.nodes ?? [])
    .filter(n => n.is_point).map(n => n.node_id)))

  /** 一块拨起来要用的情况;见到的段为空(没有事件)时为 null。 */
  function headCtx(p: FeedbackPanel, b: Pick<AnnLineNode, 'node' | 'seen'>): HeadCtx | null {
    if (!b.seen.length) return null
    const shapes = panelShapes.value
    const places = [...(shapes ? placeShapes(shapes, p) : []), ...placeCandidates(panelCands.value, p)]
    return { seen: b.seen, pivot: pivotSpan(places, p, b.node, b.seen), point: pointNodes.value.has(b.node) }
  }
  /** 一块对着的切法(拨过、认可过、否认的那种;补认见 addOf):面板里的草稿(先找),或已有、没被草稿顶替的那一份;
   *  都没有时两个都是 null。 */
  function cutOf(p: FeedbackPanel, b: AnnLineNode): { draft: CutDraft | null; stored: AnnCut | null } {
    const draft = p.cuts.find(d => sameCut(d, b.node, b.seen)) ?? null
    if (draft) return { draft, stored: null }
    return { draft: null,
             stored: panelStoredCuts.value.find(c => !p.cuts.some(d => d.id === c.id) && sameCut(c, b.node, b.seen)) ?? null }
  }
  const movesOf = (c: HeadMoves): HeadMoves => {
    const m: HeadMoves = {}
    if (c.start !== undefined) m.start = c.start
    if (c.end !== undefined) m.end = c.end
    return m
  }
  /** 一块对着的补认(按形状认,annotate/headCuts.ts 的 sameAdd):面板里的草稿(先找;点掉了的草稿也算,存时删掉已有
   *  的那份),或已有、没被草稿顶替的那一份。 */
  function addOf(p: FeedbackPanel, b: AnnLineNode): { draft: CutDraft | null; stored: AnnCut | null } {
    const draft = p.cuts.find(d => isAdd(d) && sameAdd(d, b.node, b.ref)) ?? null
    if (draft) return { draft, stored: null }
    return { draft: null, stored: panelStoredCuts.value.find(c => isAdd(c) && !p.cuts.some(d => d.id === c.id)
                                                                   && sameAdd(c, b.node, b.ref)) ?? null }
  }
  /** 这一处这个 node 的事件组与来源(含见到的段的退路;取不到为空)。 */
  function groupsFrom(p: FeedbackPanel, node: string) {
    const shapes = panelShapes.value
    return shapes ? blockGroups(shapes, p, node, storedRefs(p), panelFallback.value) : { from: null, groups: [] }
  }
  function groupsOf(p: FeedbackPanel, node: string) { return groupsFrom(p, node).groups }
  const sameSpans = (a: readonly (readonly [string, string])[], b: readonly (readonly [string, string])[]) =>
    JSON.stringify(a) === JSON.stringify(b)
  /** 草稿和它对着的那份已有记录一样(没改):存后的核对事实照状态接口。 */
  const unchangedFromBase = (d: CutDraft): boolean => !!d.base && d.start === d.base.start && d.end === d.base.end
    && sameSpans(d.seen, d.base.seen) && JSON.stringify(d.ref ?? null) === JSON.stringify(d.base.ref ?? null)

  /** `≠app` 的悬停:没改过的已有记录照状态接口给的核对事实;写的当下(草稿改过、新的一份、接口还没给)按眼前这一版算。 */
  function tagOf(draft: CutDraft | null, stored: AnnCut | null): string | null {
    const rec = draft ?? stored
    if (!rec || isBlank(rec)) return null
    const id = draft ? (unchangedFromBase(draft) ? draft.id : null) : stored!.id
    const check = id ? cutChecks.value[id] : undefined
    if (check) return tagTitle(check.ends)
    const shapes = panelShapes.value
    return shapes ? tagTitle(cutEnds(rec, shapes, view.barDates, view.referenceNode)) : null
  }

  /** 行首上各块的样子(按行、按块;编辑器照它画)。 */
  const panelHeads = computed<HeadView[][]>(() => {
    const p = panel.value
    if (!p) return []
    return p.lines.map(l => l.nodes.map((b): HeadView => {
      const c = headCtx(p, b)
      const { draft, stored } = cutOf(p, b)
      const rec = draft ?? stored
      const moves = rec ? movesOf(rec) : null
      // 动过的头是认可还是拨过,按记录自己的见到的段判(endView 的 anchor)
      const anchor = rec && rec.seen.length ? headCtx(p, { node: rec.node, seen: rec.seen }) : null
      const groups = groupsOf(p, b.node)
      const buy = b.node === buyNode.value
      const denied = !!rec?.deny
      const a = addOf(p, b)
      const addRec = a.draft ?? a.stored
      const on = !!addRec?.add
      return {
        dialable: canAttach.value && !!c && !buy && !denied,
        point: c?.point ?? false,
        start: c ? endView(denied ? null : moves, c, 'start', anchor ?? c) : null,
        end: c ? endView(denied ? null : moves, c, 'end', anchor ?? c) : null,
        groups: groups.length,
        group: groups.findIndex(g => sameSpans(g.seen, b.seen)),
        tag: denied ? null : tagOf(draft, stored),
        buy,
        from: b.seen_from ?? null,
        deny: buy || !b.seen.length ? null : denied,
        add: buy ? null : {
          on, start: on ? addRec!.start ?? null : null, end: on ? addRec!.end ?? null : null,
          waiting: isAwaited(b),
        },
        editable: canAttach.value && !buy,
      }
    }))
  })

  /** 第 i 行第 j 块换成 nb(块里的四样按当前版重取过的)。 */
  function withBlock(p: FeedbackPanel, i: number, j: number, nb: AnnLineNode): DraftLine[] {
    return p.lines.map((l, k) => (k === i ? { ...l, nodes: l.nodes.map((b, m) => (m === j ? nb : b)) } : l))
  }
  /** 第 k 组的块(组照 groupsFrom,含见到的段的退路),显示时段的开关照原来的带着。 */
  function blockAt(p: FeedbackPanel, b: AnnLineNode, k: number): AnnLineNode | null {
    const shapes = panelShapes.value, ver = panelVer.value
    if (!shapes || !ver) return null
    const nb = headBlock(shapes, p, b.node, storedRefs(p), ver, k, panelFallback.value)
    if (b.show === false) nb.show = false
    return nb
  }

  /** 第 i 行第 j 块(有事件、不是买点 node、有这只股票这一次的现算结果)。refresh 为真(拨、认可、否认)时,块是以前
   *  那一版取的就先换成当前版里和它相交的那一组(spec 第 5 节:版本在加进来、拨或认可时刷新;当前版这一处已不买时
   *  按候选那一档,写反馈那一版存下的段不算当前版)。返回换过的面板与块;不能动时为 null。 */
  function headAt(i: number, j: number, refresh: boolean): { p: FeedbackPanel; b: AnnLineNode } | null {
    let p = panel.value
    let b = p?.lines[i]?.nodes[j]
    if (!p || !b || !b.seen.length || !canAttach.value || b.node === buyNode.value) return null
    if (refresh && b.ver !== panelVer.value) {
      const h = hullOf(b.seen)!
      const { from, groups } = groupsFrom(p, b.node)
      const k = from === 'hit' || from === 'candidate' ? groups.findIndex(g => overlaps(hullOf(g.seen)!, h)) : -1
      const nb = k >= 0 ? blockAt(p, b, k) : null
      if (nb?.seen.length) { p = { ...p, lines: withBlock(p, i, j, nb) }; b = nb }
    }
    return { p, b }
  }
  /** 把一块对着的切法草稿换成 next 的内容(id、base、node、seen、ver、ref 照这一块与它对着的那份),放回面板。 */
  function putCut(p: FeedbackPanel, b: AnnLineNode, draft: CutDraft | null, stored: AnnCut | null,
                  body: Pick<CutDraft, 'start' | 'end' | 'deny'>): void {
    const next: CutDraft = { id: draft ? draft.id : stored?.id ?? null, base: draft ? draft.base : stored,
                             node: b.node, seen: b.seen.map(([x, y]) => [x, y]), ver: b.ver }
    if (body.start !== undefined) next.start = body.start
    if (body.end !== undefined) next.end = body.end
    if (body.deny) next.deny = true
    if (b.ref) next.ref = [b.ref[0], b.ref[1]]
    panel.value = { ...p, cuts: draft ? p.cuts.map(d => (d === draft ? next : d)) : [...p.cuts, next] }
  }
  /** 改第 i 行第 j 块对着的切法(change 给出动过的头的新值):拨不动的(买点 node、对着否认、没有事件)什么都不做。 */
  function editHead(i: number, j: number, change: (m: HeadMoves | null, c: HeadCtx) => HeadMoves, refresh = true): void {
    const at = headAt(i, j, refresh)
    if (!at) return
    const { p, b } = at
    const { draft, stored } = cutOf(p, b)
    const rec = draft ?? stored
    if (rec?.deny) return                        // 对着否认的拨不动:否认只说「这里根本不该有」,要先点掉 deny
    putCut(p, b, draft, stored, change(rec ? movesOf(rec) : null, headCtx(p, b)!))
  }
  /** 拨第 i 行第 j 块的一头 steps 根(正数往后);点事件起止一起挪。 */
  function dialHead(i: number, j: number, which: HeadEnd, steps: number): void {
    editHead(i, j, (m, c) => dial(m, c, which, steps, view.barDates, TRAIN_END))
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
    const { p, b } = at
    const { draft, stored } = cutOf(p, b)
    putCut(p, b, draft, stored, (draft ?? stored)?.deny ? {} : { deny: true })
  }

  // ── 补认:在图上拖一段设日期(等待的状态在上面 awaiting) ──

  /** 第 i 行第 j 块的补认草稿换成 body(add 为假 = 点掉)。 */
  function putAdd(p: FeedbackPanel, b: AnnLineNode, body: { add: boolean; start?: string; end?: string }): void {
    const { draft, stored } = addOf(p, b)
    const next: CutDraft = { id: draft ? draft.id : stored?.id ?? null, base: draft ? draft.base : stored,
                             node: b.node, seen: [], ver: panelVer.value ?? b.ver }
    if (body.start !== undefined && body.end !== undefined) { next.start = body.start; next.end = body.end }
    if (body.add) next.add = true
    const ref = draft?.ref ?? stored?.ref ?? b.ref
    if (ref) next.ref = [ref[0], ref[1]]
    panel.value = { ...p, cuts: draft ? p.cuts.map(d => (d === draft ? next : d)) : [...p.cuts, next] }
  }
  /**
   * `add`:第 i 行第 j 块补认(这次形状上还该有一个 / 这里该有一个)。还没有就记下一份不带日期的补认,并开始等你在主图上
   * 拖一段设日期(点一根 = 一天;Esc 退出等待,补认留着、不带日期);已有就点掉(存时删掉已有的那份)。买点 node 不给。
   */
  function addHead(i: number, j: number): void {
    const p = panel.value
    const b = p?.lines[i]?.nodes[j]
    if (!p || !b || !canAttach.value || b.node === buyNode.value) return
    const { draft, stored } = addOf(p, b)
    if ((draft ?? stored)?.add) {
      putAdd(p, b, { add: false })
      if (isAwaited(b)) stopAwait()
      return
    }
    putAdd(p, b, { add: true })
    startAwait(b.node, b.ref)
  }
  /** 点补认的日期:重新等你在主图上拖一段。 */
  function addDatesHead(i: number, j: number): void {
    const p = panel.value
    const b = p?.lines[i]?.nodes[j]
    if (!p || !b || !canAttach.value) return
    const { draft, stored } = addOf(p, b)
    if ((draft ?? stored)?.add) startAwait(b.node, b.ref)
  }
  /** 主图上拖出了一段(点一根时起止同一天):交给正在等的那份补认,不越过训练段末日;起点就在训练段末日之后时不收、
   *  接着等。没在等时返回 false。 */
  function takeSpan(start: string, end: string): boolean {
    const w = awaiting.value, p = panel.value
    if (!w || !p) return false
    if (start > TRAIN_END) return true
    const at = p.lines.flatMap(l => l.nodes).find(isAwaited)
    if (at) putAdd(p, at, { add: true, start, end: end > TRAIN_END ? TRAIN_END : end })
    stopAwait()
    return true
  }

  /** `×n`:第 i 行第 j 块换绑这一处这个 node 的下一组事件(块里的四样按那一组重取)。 */
  function cycleGroup(i: number, j: number): void {
    const p = panel.value
    const b = p?.lines[i]?.nodes[j]
    if (!p || !b) return
    const groups = groupsOf(p, b.node)
    if (groups.length < 2) return
    const nb = blockAt(p, b, (groups.findIndex(g => sameSpans(g.seen, b.seen)) + 1) % groups.length)
    if (nb) panel.value = { ...p, lines: withBlock(p, i, j, nb) }
  }

  /** 要存的切法草稿:行首上还挂着、对得上它的块的那些(拨过又把那一块拿掉的不存;补认按形状对)。 */
  function usedCuts(p: FeedbackPanel): CutDraft[] {
    return p.cuts.filter(d => p.lines.some(l => l.nodes.some(b => blockHasCut(d, b))))
  }
  /** 拨到和同一个 node 上另一份切法记录相交的 node(存不了,面板标出来)。 */
  const panelClash = computed<string[]>(() => {
    const p = panel.value
    return p ? clashingNodes(usedCuts(p), panelStoredCuts.value) : []
  })
  /** 存反馈时一起写的切法记录:动过的、否认的、补认的写(新的一份编号存时取),什么都不再说的(两头回到没动、点掉了
   *  否认或补认)已有记录删掉,没改的不写。 */
  function cutWrites(p: FeedbackPanel): CutWrite[] {
    const app = panelApp.value, pattern = ann.currentPattern
    if (!app || pattern === null) return []
    return usedCuts(p).flatMap((d): CutWrite[] => {
      if (isEmptyCut(d)) return d.base ? [{ id: d.base.id, value: null }] : []
      const value: Omit<AnnCut, 'id'> = { pattern: d.base?.pattern ?? pattern, app_id: d.base?.app_id ?? app,
                                          app_ver: d.ver, node: d.node, seen: d.seen.map(([x, y]) => [x, y]) }
      if (d.start !== undefined && !d.deny) value.start = d.start
      if (d.end !== undefined && !d.deny) value.end = d.end
      if (d.deny) value.deny = true
      if (d.add) value.add = true
      if (d.ref) value.ref = [d.ref[0], d.ref[1]]
      if (d.base?.note) value.note = d.base.note
      if (d.base && JSON.stringify(cutValue(p.symbol, { ...value, id: d.base.id }))
          === JSON.stringify(cutValue(p.symbol, d.base))) return []
      return [{ id: d.id, value }]
    })
  }

  /** 草稿存成新形状:挂了行首或标了原子,或改的这条原来就是新形状。 */
  const panelNew = computed(() => !!panel.value && (!!panel.value.storedNew || needsLines(panel.value.lines)))
  /** 要存成新形状时,原来点出的 node 里还没挂到任何一行的(存了就不再记;面板提示)。 */
  const panelUnplaced = computed<string[]>(() => {
    const p = panel.value
    if (!p || !panelNew.value) return []
    const on = new Set(draftNodes(p.lines))
    return p.legacy.filter(n => !on.has(n))
  })
  /** 要存成新形状、而这一处连着的旧 issue 还有别的处:存了就离开那个 issue(等于 only this),返回别的处有几处;否则 0。 */
  const panelLeaves = computed(() => {
    const p = panel.value, g = panelIssue.value
    if (!p || !g || !panelNew.value) return 0
    return g.rows.filter(r => r.feedback.id !== p.editingId).length
  })

  /** 面板里的草稿 → 要存的反馈(issue 由保存时定):新形状带 lines,旧形状带各行连起来的字与原来点出的 node。 */
  function draftOf(p: FeedbackPanel): FeedbackDraft {
    const d: FeedbackDraft = { symbol: p.symbol, start: p.start, end: p.end, target: p.target,
                               family_start: p.family_start, reference: p.reference }
    if (panelNew.value) d.lines = toStoredLines(p.lines)
    else Object.assign(d, oldContent(p))
    return d
  }

  /** 保存条件还缺什么(面板里标出来);没开面板为空。 */
  const problems = computed<PanelProblem[]>(() => (panel.value
    ? [...saveProblems(draftOf(panel.value), !!panel.value.editingId), ...(panelClash.value.length ? ['cut' as const] : [])]
    : []))

  /**
   * 存面板里的这条:条件满足、存得下才关面板;返回存没存。新形状不带顶层 issue(连着的旧 issue 就此离开,别处不动),
   * 各行的共享照 planLineShares 排:共享的一行别处还有、原话又改了要 choice,all 同一批改别处那几行;旧形状时连着的
   * issue 还有别的处、内容又改了要 choice(all 各处一起改 / only_this 只这一处)。要问而没给就不存。行首上拨过的
   * 切法记录和反馈在同一批里写(cutWrites)。
   */
  function save(choice: IssueChoice | null = null): boolean {
    const p = panel.value
    if (!p || !ann.state) return false
    const draft = draftOf(p)
    if (problems.value.length) return false
    const st = ann.state
    let others: string[] = []
    let shared: LineSharePlan | null = null
    if (!draft.lines) {
      const plan = planIssueSave(oldContent(p), panelIssue.value, p.editingId ?? null, choice, () =>
        nextIssueValue(usedIssues(st), st.machine))
      if (plan.ask) return false
      draft.issue = plan.issue
      others = plan.others
    } else {
      const used = usedIssues(st)
      shared = planLineShares(linesToStore(p.lines), p.editingId ?? null, allPicked.value, choice, () => {
        const v = nextIssueValue(used, st.machine)
        used.push(v)
        return v
      })
      if (shared.ask) return false
      draft.lines = toStoredLines(p.lines, shared.lines)
    }
    const id = ann.saveFeedback({ ...draft, id: p.editingId }, others, cutWrites(p), shared?.writes ?? [])
    if (!id) return false
    panel.value = null
    return true
  }

  /** 删一条反馈(面板里的 delete、侧栏行上的 delete 都走这里):面板正开着它就关掉,选中的是它就清掉。 */
  function remove(id: string): void {
    ann.deleteFeedback(id)
    if (panel.value?.editingId === id) panel.value = null
    if (selectedId.value === id) selectedId.value = null
    // 图上选中的正是它(或正在它里面走):东西没了,选中一并清掉
    if (view.selPath.some(x => x.kind === 'feedback' && x.id === id)) view.clearFocus()
  }

  /**
   * 改一条已有反馈的起止:note、node、所属的 issue 都不变,target 改为 range、去掉 family_start(点或一族拖过边
   * 就成了一段日期),reference 按页面当前这一版重取新范围里在买的 hit 的基准 event 起止(旧值丢弃,没存过的也取;
   * 用户拖边是对着眼前这一版重新指认),app_ver 刷新为当前值(同在面板里改)。不经面板,直接存。返回:
   * - 'saved':存了;
   * - 'same':这只股票、当前 pattern 已有另一条范围完全相同的反馈,不存(防重复,同 open);
   * - 'panel':那条是以前存下的、没写 note 的,直接存不了:打开它的面板,范围已换成新的,补上 note 再存;
   * - null:存不了(不在 compare、找不到那条、不是用户自己挑的、不属于当前 pattern、这只股票还没有现算结果、
   *   新范围里取不出基准 event 起止)。
   * 范围里有没有 app 的买点由调用方先查(要现算结果,在图表组件里)。面板正开着这一条时关掉,不存面板里的草稿。
   */
  function resize(id: string, start: string, end: string): ResizeResult | null {
    if (!view.comparing || !ann.state) return null
    const hit = findFeedback(ann.state, id)
    if (!hit || hit.feedback.source !== 'picked' || hit.feedback.pattern !== ann.currentPattern) return null
    const same = findSameRange(hit.chart, ann.currentPattern, start, end)
    if (same && same.id !== id) return 'same'
    const f = hit.feedback
    const reference = referenceIn(start, end)
    // 一行一行写的照原样带着(行首各块不按新范围重取),note、nodes 由它派生
    const draft: FeedbackDraft & { id: string } = { id, symbol: hit.chart.symbol, start, end, target: 'range', reference,
                                                     note: f.note, nodes: f.nodes, issue: f.issue }
    if (f.lines) draft.lines = f.lines
    const problems = saveProblems(draft)          // 按新建查:改了起止的必须带重取的 reference
    if (problems.includes('reference')) return null
    if (problems.includes('note')) {
      if (!openRecord(id)) return null
      const { family_start: _f, reference: _r, ...rest } = panel.value!
      panel.value = { ...rest, start, end, target: 'range', reference }
      return 'panel'
    }
    if (panel.value?.editingId === id) panel.value = null
    return ann.saveFeedback(draft) ? 'saved' : null
  }

  function select(id: string | null): void {
    selectedId.value = id
    if (!id) return
    // 选中只有一个:框的选中取消(同图上点记号,components/KlineChart.ts 的 handleAppClick);侧栏点行也走这里,
    // 不取消的话按 Delete 删掉这条之后再按一下,会删到那个还选着的框
    ann.selectBox(null)
    // 选中一条反馈 = 图上的选中换成它(显示栏写 feedback、Shift+C 复制它);已经在它里面走着就不动
    if (view.comparing && !view.selPath.some(x => x.kind === 'feedback' && x.id === id)) view.clickFeedback({ id })
  }

  /** 这张图上当前 pattern 里用户自己挑的反馈,按起止排:选中模型里「同一层的反馈」就是它们。 */
  const chartFeedback = computed(() => {
    const sym = view.symbol
    const c = sym && ann.state ? chartOf(ann.state, sym) : null
    return (c?.feedback ?? []).filter(f => f.source === 'picked' && f.pattern === ann.currentPattern)
      .sort((a, b) => (a.start < b.start ? -1 : a.start > b.start ? 1 : a.end < b.end ? -1 : a.end > b.end ? 1 : a.id < b.id ? -1 : 1))
  })
  /** 这张图上当前 pattern 的用户正样本日:一条反馈收进来的 hit 按「不算」扣掉(同后端判颜色)。 */
  const chartPosDays = computed(() => {
    const sym = view.symbol
    const c = sym && ann.state ? chartOf(ann.state, sym) : null
    return (c?.samples ?? []).filter(s => s.pattern === ann.currentPattern && s.judgment === 'pos').map(s => s.date)
  })
  /** 这张图上当前 pattern 的切法记录:一条反馈收进来的 hit 认同一次形状时并上基准 node 上的切法(同后端判颜色)。 */
  const chartCuts = computed(() => {
    const sym = view.symbol
    const c = sym && ann.state ? chartOf(ann.state, sym) : null
    return (c?.annotated_cuts ?? []).filter(x => x.pattern === ann.currentPattern)
  })
  view.setSelSources({
    feedbacks: () => chartFeedback.value.map(f => ({
      id: f.id, start: f.start, end: f.end, target: f.target, reference: f.reference ?? null })),
    posDays: () => chartPosDays.value,
    cuts: () => chartCuts.value,
    feedbackOf: (id) => {
      const f = chartFeedback.value.find(x => x.id === id)
      return f ? { start: f.start, end: f.end, nodes: f.nodes ?? [],
                   familyStart: f.target === 'family' ? f.family_start ?? null : null } : null
    },
  })
  // 粗边与竖带跟着图上的选中走:路径上有一条反馈(点记号、按键换到旁边一条)就是它;
  // 选中换成了别的东西(路径上不再有反馈)就取消。路径清空时不动(侧栏点行后换图的那一下还要留着)。
  watch(() => view.selPath, (path) => {
    const on = path.find((x): x is Extract<typeof x, { kind: 'feedback' }> => x.kind === 'feedback')
    if (on) { if (selectedId.value !== on.id) selectedId.value = on.id }
    else if (selectedId.value && path.length > 0) selectedId.value = null
  })

  /**
   * 选中的那一个能作答的对象(只看路径最里面那一节):
   * - 买点日 → 那一天(point);它里面的一次 hit → 那一天,那天得是这次 hit 的买点日(从样本、框走进去的那次
   *   不在那天买时不能作答);
   * - 一族 → 整族(family):范围是这一族全部买点日的最早到最晚,另存族起点 family_start,以及这一族各 hit 的基准
   *   event 起止 reference(mapping 声明的基准 node;取不出时 spans 为空、面板标出 reference 存不了);
   *   一个买点日都没有的族为 null;
   * - 一条反馈 → 那条({id},打开来改);
   * - event、node、样本、框,或没选中:null。
   * 买点日和图上画 ▼ 同一口径(render/fold.ts 的 buyDaysOf,解析不到不退到终点),所以能作答的日子上一定有 ▼。
   * app 跑没跑完由调用方另看(图表组件的 compareReady)。
   */
  const eventsById = computed(() => new Map((view.effectiveAnalysis?.events ?? []).map(e => [e.instance_id, e] as const)))
  const buysOf = (m: HitDict): number[] => buyDaysOf(m, eventsById.value, view.endNode)
  const selTarget = computed<FeedbackRange | { id: string } | null>(() => {
    const sym = view.symbol
    const last = view.selLast
    const hits = view.effectiveAnalysis?.hits ?? []
    if (!view.comparing || !sym || !last) return null
    const date = (i: number): string | null => view.barDates[i] ?? null
    const point = (day: number): FeedbackRange | null => {
      const d = date(day)
      return d ? { symbol: sym, start: d, end: d, target: 'point' } : null
    }
    if (last.kind === 'feedback') return chartFeedback.value.some(f => f.id === last.id) ? { id: last.id } : null
    if (last.kind === 'buy') return hits.some(m => buysOf(m).includes(last.day)) ? point(last.day) : null
    if (last.kind === 'hit') {
      const m = hits.find(h => h.hit_id === last.hitId)
      return m && buysOf(m).includes(last.day) ? point(last.day) : null
    }
    if (last.kind === 'hit_family') {
      const st = Number(last.familyKey.slice(last.familyKey.lastIndexOf('@') + 1))
      const fam = hits.filter(m => m.start_idx === st)
      const days = fam.flatMap(buysOf)
      const start = days.length ? date(Math.min(...days)) : null
      const end = days.length ? date(Math.max(...days)) : null
      const familyStart = date(st)
      if (!start || !end || !familyStart) return null
      const out: FeedbackRange = { symbol: sym, start, end, target: 'family', family_start: familyStart }
      const node = view.referenceNode          // mapping 声明的基准 node(stores/appLink.ts 登记进 view)
      if (node !== null) {
        out.reference = { node, spans: referenceSpans(fam, view.effectiveAnalysis?.events ?? [], node, view.barDates) }
      }
      return out
    }
    return null
  })
  /** 对选中的那一个打开面板(Enter、显示栏的 feedback 按钮);不能作答时不开,返回开没开。
   *  记下打开时路径上的反馈与族(openedFrom),按键走动时据此判断还在不在它里面。 */
  function openSelected(): boolean {
    const what = selTarget.value
    if (!what || !open(what)) return false
    openedFrom = pathMarks()
    return true
  }

  /** 侧栏卡片的 edit:请图表打开那条的面板(图表落定后才提,见 components/FeedbackPage.vue)。 */
  function requestEdit(id: string): void { editRequest.value = id }
  /** 图表接下 edit 的请求:给出编号并消费掉;没有为 null。 */
  function takeEditRequest(): string | null {
    const id = editRequest.value
    editRequest.value = null
    return id
  }

  // 换股票、换模式:关面板、作废还没接下的 edit;app 重跑(含开始重跑时清掉旧结果):关面板
  watch([() => view.symbol, () => view.mode], () => { panel.value = null; editRequest.value = null })
  // 按键挪了选中(← / →、↑ / ↓):面板对着的那一块(point 是那一天;family 是这一族;点记号打开的是那条反馈
  // 收进来的那些 hit;拖出来的一段是那段日期)还包含当前那个就留着,出去了就关(没存的字丢掉,和 Esc、点别处一样)
  watch(() => view.moveSeq, () => {
    const p = panel.value
    if (!p) return
    const day = view.currentDay
    const date = day !== null ? view.barDates[day] ?? null : null
    const hit = view.selectedHit
    const covered = (!!p.editingId && view.selPath.some(x => x.kind === 'feedback' && x.id === p.editingId))
      || (p.target === 'family' && !!p.family_start && !!hit && view.barDates[hit.start_idx] === p.family_start)
      || (date !== null && p.start <= date && date <= p.end)
    // 竖线不动的换法(换到旁边一条反馈、旁边一族):面板对着的还是原来那一块,选中已经是另一个了。
    // 对选中打开的面板按打开时路径上的反馈与族比(同范围防重复打开的是另一条反馈时,路径上的反馈不是 editingId,
    // 不能拿它比);拖选、侧栏 edit 打开的照面板自己的那条反馈 / 那一族比
    const now = pathMarks()
    const famStart = now.family !== null
      ? view.barDates[Number(now.family.slice(now.family.lastIndexOf('@') + 1))] ?? null : null
    const left = openedFrom
      ? now.feedback !== openedFrom.feedback || now.family !== openedFrom.family
      : (!!p.editingId && now.feedback !== null && now.feedback !== p.editingId)
        || (p.target === 'family' && !!p.family_start && famStart !== null && famStart !== p.family_start)
    if (!covered || left) panel.value = null
  })
  watch(() => view.linkedRun, () => { panel.value = null })

  // ── issue ──

  /** 当前 pattern 里用户自己挑的全部反馈(跨股票,含还没存完的)。 */
  const pickedRows = computed(() => ann.feedbackOfPattern().filter(r => r.feedback.source === 'picked'))
  /** 它们按 issue 分的组,按组键查。 */
  const groupByKey = computed(() => new Map(issueGroups(pickedRows.value).map(g => [g.key, g] as const)))
  /** 每条反馈所在的 issue 有几处。 */
  const placesById = computed(() => {
    const out: Record<string, number> = {}
    for (const g of groupByKey.value.values()) for (const r of g.rows) out[r.feedback.id] = g.rows.length
    return out
  })

  /** 用户自己挑的全部反馈(全部股票、全部 pattern,含还没存完的):共享的一行按它找别处(后端校验不分 pattern)。 */
  const allPicked = computed<FeedbackRow[]>(() => (ann.state?.charts ?? [])
    .flatMap(c => (c.feedback ?? []).filter(f => f.source === 'picked').map(feedback => ({ symbol: c.symbol, feedback }))))
  /** 原话编辑器提示列表的候选(annotate/hints.ts;全部记录,跨股票、跨 pattern)。 */
  const hintPool = computed<HintPool>(() => (ann.state ? buildHintPool(ann.state) : { atoms: [], features: [], lines: [] }))
  /** 交给原话编辑器的提示来源:候选、当前 pattern、正在改的这条(它自己的行不当整行候选);没开面板为 null。 */
  const panelHints = computed<HintSource | null>(() => (panel.value
    ? { pool: hintPool.value, pattern: ann.currentPattern, selfId: panel.value.editingId ?? null } : null))
  /** 各行里别的股票的日期从哪来:整行挑来的(这一次挑的,或存下的 from)、挑来的那一处在别的股票上时,给那只股票和
   *  那一处的原话(编辑器标出两边写法一样的日期);别的为 null。 */
  const panelForeign = computed<(ForeignSource | null)[]>(() => {
    const p = panel.value, st = ann.state
    if (!p || !st) return []
    return p.lines.map((l) => {
      if (l.pick) {
        const src = recordText(st, l.pick.from)
        return src && src.symbol !== p.symbol ? { symbol: src.symbol, source: lineText({ body: l.pick.body }) } : null
      }
      const from = l.base?.from
      const src = from ? recordText(st, from) : null
      return src && src.symbol !== p.symbol ? { symbol: src.symbol, source: src.text } : null
    })
  })
  /** 共享的一行在保存时要不要先问(还没选 all / only this 时的安排);存成旧形状时为 null。 */
  const panelLinePlan = computed<LineSharePlan | null>(() => {
    const p = panel.value
    return p && panelNew.value ? planLineShares(linesToStore(p.lines), p.editingId ?? null, allPicked.value, null, () => '') : null
  })

  /** 面板里可挑的 issue:当前 pattern 的全部旧形状 issue(只有正在改的这一处自己的那个除外),最近用过的在前;
   *  草稿要存成新形状时没有(新形状不带顶层 issue)。 */
  const panelIssues = computed<IssueGroup[]>(() => {
    const p = panel.value
    return p && !panelNew.value ? issueChoices(pickedRows.value, p.editingId ?? null) : []
  })
  /** 这一处眼下连着的 issue:草稿的 link 指的那一组;没有为 null。 */
  const panelIssue = computed<IssueGroup | null>(() => {
    const link = panel.value?.link
    return (link ? groupByKey.value.get(link) : undefined) ?? null
  })
  /** 保存前得先问 all / only_this:存成旧形状、连着的 issue 还有别的处,内容又和它不一样;或存成新形状、有共享的一行
   *  别处还共享着、原话又改了(panelShareLines)。 */
  const panelNeedsChoice = computed(() => {
    const p = panel.value
    if (!p) return false
    return panelNew.value ? !!panelLinePlan.value?.ask : needsIssueChoice(oldContent(p), panelIssue.value, p.editingId ?? null)
  })
  /** 原话改了、别处还共享着的行:行号(从 0 起)与连同这一处一共几处;存成旧形状时为空。 */
  const panelShareLines = computed(() => panelLinePlan.value?.changed ?? [])
  /** 要问 all / only this 时,连同这一处一共几处:旧形状是连着的 issue 的处数;共享的一行取改了的各行里最多的(没连着为 0)。 */
  const panelPlaces = computed(() => {
    const p = panel.value, g = panelIssue.value
    if (p && panelNew.value) return Math.max(0, ...panelShareLines.value.map(c => c.places))
    return p && g ? g.rows.filter(r => r.feedback.id !== p.editingId).length + 1 : 0
  })

  // ── 面板派生量 ──

  /** 面板的范围里有没有当前 pattern 的正样本(这只股票的):有就提示 pos sample inside,不拦。 */
  const panelPosInside = computed(() => {
    const p = panel.value
    return !!p && !!ann.state
      && posSamplesInside(chartOf(ann.state, p.symbol), ann.currentPattern, p.start, p.end).length > 0
  })

  /** node 按钮(node_id):拓扑里的全部 node,按拓扑顺序;行首挂着的、原来点出的、当前拓扑里已没有的排在最后。
   *  面板的股票不是图上这只时只有用着的。 */
  const panelNodes = computed<string[]>(() => {
    const p = panel.value
    if (!p) return []
    const keep = [...draftNodes(p.lines), ...p.legacy]
    return nodeChoices(view.symbol === p.symbol ? view.effectivePattern?.topology : null, keep)
  })
  /** 当前行行首挂着的 node(按钮上标出,再点一下拿掉)。 */
  const panelCurNodes = computed<string[]>(() => {
    const p = panel.value
    return p ? (p.lines[p.cur]?.nodes ?? []).map(b => b.node) : []
  })

  return {
    statusById, loading, error, app, appVer, reason, refresh,
    panel, opens, selectedId, editRequest, problems, panelPosInside, panelNodes, panelCurNodes,
    panelNew, panelUnplaced, panelLeaves, canAttach, panelHeads, panelClash, cutChecks,
    dialHead, agreeHead, resetHead, cycleGroup, denyHead, addHead, addDatesHead, awaiting, stopAwait, takeSpan, buyNode,
    panelIssues, panelIssue, panelNeedsChoice, panelPlaces, panelShareLines, placesById, panelHints, panelForeign,
    selTarget, openSelected, open, switchTo: open, close, toggleNode, focusLine, setLineText, splitLine, mergeUp, replaceLines,
    pickLine,
    pickIssue, save, remove, resize, select,
    requestEdit, takeEditRequest, escTop, holdEsc, escape,
  }
})
