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
 *   面板开着时再 open 就是关旧开新(switchTo 是它的别名;有没存的先问一句;要开的就是正写着的那一条、那一处时不重开,接着写);
 * - 面板没有「先选答案」这一步:一打开就能点 node、写字。草稿一行一行写(lines,行的规则见 annotate/draftLines.ts):
 *   每行是行首挂的 node 与现象时段加原话;cur 是当前行(光标在哪一行,focusLine 设;打开时是最后一行)。点 node 按钮
 *   (toggleNode)、改字、整行挑来(pickLine)、行首的日期拨两头与 deny / add、补认等你在主图上拖一段(awaiting、
 *   takeSpan)、`dates` 收起块的日期(toggleShow)、各块的样子(panelHeads)、副图 band 上的横杠(panelBars,当前行的
 *   端头拖得动,dialToHead;panelHeldCuts 是正在改或行首上显示着的切法记录)、存时一起写的切法记录与相交时存不了
 *   (panelClash)、别的股票的日期(panelForeign)都是和正样本的 note 共用的那一份(stores/lineDraft.ts,规则写在它的
 *   模块说明里);现象时段只有反馈挂(stretchable):`+stretch`(toggleStretch,当前行挂着时 panelCurStretch、
 *   等你拖一段时 stretchWaiting,拖完 stretchLanded 加一)、重拖(stretchDates,stretchRedrag)、`to_day`
 *   (stretchToDay)。这里给它反馈的几样:这一处是面板的范围;存下的基准 event
 *   起止是面板的 reference(基准 node 不是现在声明的那个时不用);
 *   见到的段的退路第 ② 档是改的这条反馈存下的段(它存下的块、基准 event 起止,版本照它存下的);新的一份切法记录写
 *   当前 pattern。提示列表(原话编辑器弹出,规则见 annotate/hints.ts):panelHints 是交给编辑器的候选与上下文;
 *   整行挑来的在反馈之间是共享(见下「共享的一行」)。
 *   存成哪种形状:挂了行首、标了原子或整行挑来了(或改的这条原来就是新形状)存成新形状(lines);都没有的照旧存一段
 *   note + 点出的 node。
 *   打开一条旧形状的反馈(一段 note + 点出的 node):note 按换行拆成没有行首的行,点出的 node 单独摆着(legacy,
 *   「原来点出的」),界面不替用户挂,用户把光标放进哪一行、点它(toggleNode(node, true))就挂到哪一行;
 *   只改字时存回仍是旧形状(点出的 node 照旧)。一旦给某行挂了行首或标了原子就存成新形状:
 *   往回连出的 note 与原来一字不差,还没挂到任何一行的原来点出的 node 存了就不再记(panelUnplaced,面板提示);
 *   原来连着一个还有别处的旧 issue 的,转成新形状就离开它(等于 only this,panelLeaves,面板提示),别处不动。
 *   打开一条新形状的反馈原样显示(行首各块原样带着,不按当前版重取);否认、补认和拨过的一样随反馈同一批写;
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
 * - 改名(stores/annotation.ts 的「开着的草稿跟着改名」):面板开着时照样能改名,草稿里主动引用它的字跟着换成新名字、
 *   撤销改名时换回;
 * - save(choice):保存条件满足才存(存了就关面板),返回存没存;problems 是还缺什么(面板里标出来)。
 *   dirty 为真表示有没存的改动(内容和存下的那条不一样,或有切法记录要写;面板据它写 unsaved、让 save 变灰);
 *   要问 all / only_this 而 choice 没给时不存。all 把那个 issue(旧形状)或那一行(新形状)的各处在同一批里一起改;
 * - resize(id, start, end):改一条已有反馈的起止(点亮 feedback 工具、拖选中那条竖带的左右边;手势在
 *   components/annotateGestures.ts),note、node、所属的 issue 不变,不经面板直接存(面板正开着它、有没存的时换进面板);说明见函数;
 * - close():关掉不存。换股票、换模式、app 重跑时自动关;点面板外(点一下,拖动不算)由界面调 close();
 *   按键挪了选中、当前那个出了面板对着的那一块时也关(见下面对 view.moveSeq 的 watch)。有没存的改动时后两样都不关,
 *   换股票、换模式、打开另一条之前先问一句(stores/leaveDraft.ts)。平移、缩放、副图滚动、
 *   主图上按住 Shift 复制都不关(面板组件与 components/KlineChart.vue);
 * - 存了没存成(stores/annotation.ts 的 ifLost):面板连同写的、拨的放回来,failed 为真(面板写 not saved),草稿一改就不算了;
 *   这时已经走到别处、或又写着别的,字留在页头的通知里。面板对着的那条已经不在了的(在别处删了,或新建它的那次没存成),再存就当
 *   新建;
 * - Esc 逐层退(annotate/escLayers.ts):面板上临时叠着的层(提示列表、等你在图上拖一段;亮着的画图工具也算一层)
 *   由叠上它的那一处 holdEsc(layer, exit) 登记(提示列表由原话编辑器登记)、自己收起时调返回的函数撤下;escape() 是面板上按一下 Esc:
 *   退掉最上面那一层,一层都没有才 close()。escTop 是此刻 Esc 会退的那一层(显示栏的 Esc 悬停用)。
 *   面板关掉、关旧开新时叠着的层全部退掉;对照窗(stores/atomPeek.ts)开着时也算一层(排在提示列表之下),
 *   它不归面板管,面板关了它照旧开着;
 * - opens:每打开一次(含关旧开新)加一。面板组件据此重挂「点面板外就关」的监听、清掉上一次的保存提示、回到默认位置。
 * selectedId:选中的那条反馈(图上记号描黑粗边、另有一条贯穿主副图的竖带;侧栏点行、点记号时设);删掉它时清掉。
 * editRequest:侧栏卡片的 edit 在落到那段日期之后提的「打开那条的面板」(requestEdit);图上有没有那条记号只有
 *   图表组件知道,所以由 components/KlineChart.vue 接下、打开面板后 takeEditRequest() 消费掉。
 *   换股票、换模式时作废。
 * 面板派生量:panelPosInside(范围里有没有当前 pattern 的正样本)、panelNodes(node 按钮)、panelNew(存成新形状)、
 * panelAsked(改的是题带出的作答,答「不是」的那条:附的话可以不写,来源、题号、答法原样带着,见 stores/annotation.ts)、
 * panelUnplaced、panelLeaves(见上)、canAttach(node 按钮点不点得了)。
 * placesById:当前 pattern 里每条用户的反馈和几处共享(图上记号的悬停用;口径见 annotate/feedback.ts 的 sharedPlaces)。
 */
import { defineStore } from 'pinia'
import { computed, onScopeDispose, ref, shallowRef, watch } from 'vue'
import { getFeedbackStatus } from '../api'
import { chartOf, findFeedback, isDayReply, isOwnFeedback, type AnnState, type NoteExit } from '../annotate/model'
import {
  findSameRange, issueChoices, issueGroups, issueKey, needsIssueChoice, nextIssueValue, planIssueSave,
  posSamplesInside, referenceSpans, referenceSpansIn, saveProblems, sharedPlaces, nodeChoices,
  type FeedbackDraft, type FeedbackProblem, type FeedbackRange, type FeedbackRow, type FeedbackStatusOf, type IssueChoice,
  type IssueGroup,
} from '../annotate/feedback'
import {
  blankLine, draftNodes, draftText, fromNote, fromStored, linesToStore, needsLines, noteExitsOf, toStoredLines, type DraftLine,
} from '../annotate/draftLines'
import type { HintSource } from '../annotate/hints'
import { planLineShares, type LineSharePlan } from '../annotate/sharedLines'
import { withChange } from '../annotate/draftRename'
import type { CutDraft } from '../annotate/headCuts'
import { buyDaysOf } from '../render/fold'
import { createEscLayers, type EscLayer } from '../annotate/escLayers'
import { useAtomPeekStore } from './atomPeek'
import type { AnnFeedback, FeedbackReference } from '../annotate/model'
import type { CutCheck, HitDict } from '../types'
import { placeOf, useAnnotationStore } from './annotation'
import { coveredIds, saidOn } from '../annotate/saidSamples'
import { useLineDraft } from './lineDraft'
import { mayClosePanel, useLeaveDraftStore } from './leaveDraft'
import { useViewStore } from './view'
import { biJoin, type Bi } from '../i18n/tipText'

/** 作答面板的状态:范围;editingId 是正在改的那条(新建时没有);lines 是一行一行的草稿,cur 是当前行;
 *  legacy 是原来点出的 node(旧形状的记录、挑了旧 issue 时是它的;别的为空);stored 为真表示改的这条原来就是
 *  新形状(带 lines);link 是连着的旧 issue 的组键(没连着就没有这个键);cuts 是这一次在行首上拨过的切法草稿
 *  (面板一级,按 node 与绑的那组认,不放进块里:两行挂同一组时是同一份);fresh 是亲手标时选了另起新特征的名字
 *  (stores/lineDraft.ts 的 freshName,存时同一批建)。 */
export interface FeedbackPanel extends FeedbackRange {
  editingId?: string
  lines: DraftLine[]
  cur: number
  legacy: string[]
  storedNew?: true
  link?: string
  cuts: CutDraft[]
  fresh?: string[]
}

/** 面板里标出来的缺项:保存条件(annotate/feedback.ts 的 saveProblems),外加 cut——拨出的切法记录和同一个 node 上
 *  另一份相交(存储只许一份,整批会被拒)。 */
export type PanelProblem = FeedbackProblem | 'cut'

/** 旧形状要比、要存的内容:各行连起来的字、原来点出的 node、字上的退出(issue 比的就是它们;退出写成文字之外的清单,
 *  对的是去掉首尾空白后存下的那段 note,annotate/draftLines.ts 的 noteExitsOf)。 */
function oldContent(p: FeedbackPanel): { note: string; nodes: string[]; note_exits?: NoteExit[] } {
  const exits = noteExitsOf(p.lines, true)
  const out: { note: string; nodes: string[]; note_exits?: NoteExit[] } = { note: draftText(p.lines), nodes: p.legacy }
  if (exits.length) out.note_exits = exits
  return out
}

/** 一条已有的反馈摊成面板草稿(取法见 openRecord 的说明)。 */
function panelOf(symbol: string, fb: AnnFeedback): FeedbackPanel {
  const lines = fb.lines ? fromStored(fb.lines) : fromNote(fb.note ?? '', fb.note_exits)
  const p: FeedbackPanel = {
    symbol, start: fb.start, end: fb.end, target: fb.target,
    editingId: fb.id, lines, cur: lines.length - 1, legacy: fb.lines ? [] : [...(fb.nodes ?? [])], link: issueKey(fb),
    cuts: [],
  }
  if (fb.lines) p.storedNew = true
  if (fb.target === 'family' && fb.family_start) p.family_start = fb.family_start
  if (fb.reference) p.reference = fb.reference
  return p
}

/** 眼下用着的全部 issue 值:旧形状的顶层 issue 与各行上的共享标识(取新值时不能撞上任何一个)。 */
function usedIssues(st: AnnState): string[] {
  return st.charts.flatMap(c => (c.feedback ?? []).flatMap(f => [f.issue, ...(f.lines ?? []).map(l => l.issue)]))
    .filter((v): v is string => !!v)
}

/** resize 的结果:saved 直接存了;same 已有另一条同范围的、不存;panel 没直接存、范围换进了它的面板(没写 note 的,或面板正开着它、有没存的)。 */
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
  /** reason 的悬停说明两版(后端的 reason_bi;老接口没有时按 reason 原样) */
  const reasonBi = ref<Bi | null>(null)

  const panel = ref<FeedbackPanel | null>(null)
  const opens = ref(0)
  // ── Esc 逐层退:叠在面板上的层;面板关掉、关旧开新时全部退掉(同步:新面板上同一轮叠上的层不被误清) ──
  const escSeq = ref(0)
  const escLayers = createEscLayers(() => { escSeq.value++ }, [useAtomPeekStore().escLayer, ann.toolEscLayer])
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
  /** 上一次没存成的那份草稿 */
  const notSaved = shallowRef<FeedbackPanel | null>(null)
  /** 上一次没存成,之后没改过 */
  const failed = computed(() => {
    const a = notSaved.value, b = panel.value
    return !!a && !!b && a.lines === b.lines && a.legacy === b.legacy && a.link === b.link && a.cuts === b.cuts
  })
  /** 改的这条反馈(新建的没有)。 */
  const editingRecord = (p: FeedbackPanel) => (p.editingId && ann.state ? findFeedback(ann.state, p.editingId)?.feedback ?? null : null)
  // ── 行、行首、切法草稿、补认的等待(和正样本的 note 共用,stores/lineDraft.ts) ──
  const lineDraft = useLineDraft<FeedbackPanel>({
    draft: panel,
    place: p => p,
    // 这一处存下的基准 event 起止:面板的 reference;基准 node 不是现在声明的那个时不用
    storedRefs: p => (p.reference && p.reference.node === view.referenceNode ? p.reference.spans : null),
    // 写反馈那一版存下的段:它存下的行首里的块(新写法)、存下的基准 event 起止,版本取它存下的 app 版本。
    // 新建的反馈只在 app 买的地方打开,用不着这一档
    old: (p) => {
      const rec = editingRecord(p)
      return rec ? { ver: rec.app_ver, blocks: (rec.lines ?? []).flatMap(l => l.nodes ?? []), reference: rec.reference ?? null }
        : null
    },
    recordApp: p => editingRecord(p)?.app_id ?? null,
    pattern: () => ann.currentPattern,
    attachable: () => true,
    cutChecks: () => cutChecks.value,
    holdEsc,
    stretchable: true,
  })
  // 改名时面板里的草稿跟着换(stores/annotation.ts 的「开着的草稿跟着改名」):面板开着就算有没存的改动
  ann.registerDraftHost({
    draft: () => (panel.value ? { kind: 'feedback', lines: panel.value.lines, fresh: panel.value.fresh,
                                  record: panel.value.editingId ? { kind: 'feedback', id: panel.value.editingId } : null } : null),
    unsaved: () => !!panel.value,
    apply: (c) => { if (panel.value) panel.value = withChange(panel.value, c) },
  })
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
      reasonBi.value = r.reason_bi ?? (r.reason ? biJoin([r.reason]) : null)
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
  /** 后端读结果里他对某一天说的还算 / 不算(回答记录 upheld / cleared:答逐天题的、在面板上改判的;同上只看已存进
   *  文件的)。它们算进他说的逐天判断,存进或撤回之后状态与按天拆开的日子要重取;别的回答记录不动状态,不跟着取。 */
  const daySig = computed(() => JSON.stringify((ann.server?.state.replies ?? []).filter(isDayReply)
    .map(r => [r.id, r.value, r.feedback, r.date])))

  watch(wanted, (on) => { if (on) requestRefresh() }, { immediate: true })
  watch(() => ann.currentPattern, () => { if (wanted.value) requestRefresh() })
  watch(() => view.linkedRun, (run) => { if (run && view.comparing) requestRefresh() })
  watch([savedSig, daySig], async () => {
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

  /** 这只股票、当前 pattern 上范围完全相同的那条反馈(要对这个范围打开时,打开的是它);没有为 null。 */
  const sameRange = (r: FeedbackRange) =>
    (ann.state && findSameRange(chartOf(ann.state, r.symbol), ann.currentPattern, r.start, r.end)) || null
  /** 要打开的就是面板开着的这一处:同一条反馈,或范围相同的新的一处。 */
  function isHere(what: FeedbackRange | { id: string }): boolean {
    const p = panel.value
    if (!p) return false
    const id = 'id' in what ? what.id : sameRange(what)?.id
    if (id) return p.editingId === id
    const r = what as FeedbackRange
    return !p.editingId && p.symbol === r.symbol && p.start === r.start && p.end === r.end && p.target === r.target
      && p.family_start === r.family_start
  }

  /**
   * 打开面板:给范围(选中的一天 / 一族、拖选)或给已有反馈的编号。只在 compare 下;返回开没开
   * (找不到那条、那条是盲看标记、或旧的有没存的而他不要换时不开)。面板开着时关旧开新,不存。
   */
  function open(what: FeedbackRange | { id: string }): boolean {
    if (!view.comparing || !ann.state) return false
    if (dirty.value && isHere(what)) return true                          // 正写着的就是这一处:接着写
    if ('id' in what) return openRecord(what.id)
    const same = sameRange(what)
    if (same) return openRecord(same.id)
    if (!mayClosePanel()) return false
    openedFrom = null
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
    const hit = ann.state ? findFeedback(ann.state, id) : null
    if (!hit || !isOwnFeedback(hit.feedback) || hit.feedback.pattern !== ann.currentPattern) return false
    if (dirty.value && panel.value?.editingId === id) return true          // 正写着的就是这一条:接着写
    if (!mayClosePanel()) return false
    openedFrom = null
    panel.value = panelOf(hit.chart.symbol, hit.feedback)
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
    const lines = fromNote(g.note, g.note_exits)
    panel.value = { ...rest, lines, cur: lines.length - 1, legacy: [...g.nodes], link: key }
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

  /** 面板里会存下的内容(比有没有没存的改动用):范围、连着的旧 issue、各行(旧形状的 note 存时去首尾空白,照样去)。
   *  行首的切法草稿另看 cutWrites。 */
  function contentOf(p: FeedbackPanel): string {
    const old = oldContent(p)
    return JSON.stringify([p.start, p.end, p.target, p.family_start ?? null, p.reference ?? null, p.link ?? null,
                           p.storedNew || needsLines(p.lines) ? toStoredLines(p.lines) : { ...old, note: old.note.trim() }])
  }
  /** 有没存的改动:内容和存下的那条(新建的和一张空面板)不一样,或有切法记录要写。只比存下的内容,不比
   *  反馈自己的 app 版本:app 换了版、只是打开看看不算改动(动过行首的块,块换成了当前版的,就算)。 */
  const dirty = computed(() => {
    const p = panel.value
    if (!p) return false
    const rec = editingRecord(p)
    const saved = rec ? panelOf(p.symbol, rec) : { ...p, lines: [blankLine()], legacy: [], link: undefined, storedNew: undefined }
    return contentOf(p) !== contentOf(saved) || lineDraft.cutWrites(p).length > 0
  })

  const leaving = useLeaveDraftStore()
  leaving.hold('feedback', { dirty: () => dirty.value, drop: close })
  /** 面板改的是题带出的作答(答「不是」的那条):附的话可以不写(面板上 note 的占位字随它)。 */
  const panelAsked = computed(() => !!panel.value && editingRecord(panel.value)?.source === 'asked')

  /** 保存条件还缺什么(面板里标出来);没开面板为空。 */
  const problems = computed<PanelProblem[]>(() => (panel.value
    ? [...saveProblems(draftOf(panel.value), !!panel.value.editingId, panelAsked.value),
       ...(lineDraft.clash.value.length ? ['cut' as const] : [])]
    : []))

  /**
   * 存面板里的这条:条件满足、存得下才关面板;返回存没存。新形状不带顶层 issue(连着的旧 issue 就此离开,别处不动),
   * 各行的共享照 planLineShares 排:共享的一行别处还有、原话又改了要 choice,all 同一批改别处那几行;旧形状时连着的
   * issue 还有别的处、内容又改了要 choice(all 各处一起改 / only_this 只这一处)。要问而没给就不存。行首上拨过的
   * 切法记录和反馈在同一批里写(cutWrites)。
   */
  function save(choice: IssueChoice | null = null): boolean {
    if (panel.value?.editingId && !editingRecord(panel.value)) panel.value = asNew(panel.value)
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
    const id = ann.saveFeedback({ ...draft, id: p.editingId }, others, lineDraft.cutWrites(p), shared?.writes ?? [], p.fresh ?? [])
    if (!id) { notSaved.value = p; return false }
    const from = openedFrom, sel = openedSel, run = view.linkedRun, pattern = ann.currentPattern
    panel.value = null
    const there = () => !!ann.state && !!findFeedback(ann.state, id)
    ann.ifLost(`feedback:${id}`, there, () => {
      const here = view.comparing && view.symbol === p.symbol && view.linkedRun === run && ann.currentPattern === pattern
      if (!here || leaving.dirty('feedback') || leaving.dirty('cut')) { ann.keepWords('feedback', placeOf(p.symbol, p.start, p.end), draftText(p.lines)); return }
      // 后端其实写进去了、只是回话丢了的:再存是改它,不另建一条
      const q = there() ? { ...asNew(p), editingId: id } : asNew(p)
      panel.value = q
      opens.value++
      openedFrom = from
      openedSel = sel
      notSaved.value = q
    })
    return true
  }

  /** 去掉对着的那条的编号:存的时候新建。 */
  function asNew(p: FeedbackPanel): FeedbackPanel {
    const { editingId: _id, ...rest } = p
    return rest
  }

  /** 删一条反馈(面板里的 delete、侧栏行上的 delete、图上按 Delete 都走这里):面板正开着它就关掉(有没存的先问一声:撤回
   *  删除只找得回存下的),选中的是它就清掉。 */
  function remove(id: string): void {
    if (panel.value?.editingId === id && !mayClosePanel()) return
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
   * - 'panel':没直接存,范围换进了它的面板,在面板里存:那条是以前存下的、没写 note 的(打开它的面板补上 note),
   *   或面板正开着这一条、有没存的(范围和写着的一起存);
   * - null:存不了(不在 compare、找不到那条、不是用户的反馈、不属于当前 pattern、这只股票还没有现算结果、
   *   新范围里取不出基准 event 起止)。
   * 范围里有没有 app 的买点由调用方先查(要现算结果,在图表组件里)。面板正开着这一条、没有没存的时关掉。
   */
  function resize(id: string, start: string, end: string): ResizeResult | null {
    if (!view.comparing || !ann.state) return null
    const hit = findFeedback(ann.state, id)
    if (!hit || !isOwnFeedback(hit.feedback) || hit.feedback.pattern !== ann.currentPattern) return null
    const same = findSameRange(hit.chart, ann.currentPattern, start, end)
    if (same && same.id !== id) return 'same'
    const f = hit.feedback
    const reference = referenceIn(start, end)
    // 一行一行写的照原样带着(行首各块不按新范围重取),note、nodes 由它派生
    const draft: FeedbackDraft & { id: string } = { id, symbol: hit.chart.symbol, start, end, target: 'range', reference,
                                                     note: f.note, nodes: f.nodes, issue: f.issue }
    if (f.lines) draft.lines = f.lines
    else if (f.note_exits) draft.note_exits = f.note_exits
    const problems = saveProblems(draft, false, f.source === 'asked')   // 按新建查:改了起止的必须带重取的 reference
    if (problems.includes('reference')) return null
    if (problems.includes('note') || (panel.value?.editingId === id && dirty.value)) {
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

  /** 这张图上当前 pattern 里用户的反馈,按起止排:选中模型里「同一层的反馈」就是它们。 */
  const chartFeedback = computed(() => {
    const sym = view.symbol
    const c = sym && ann.state ? chartOf(ann.state, sym) : null
    return (c?.feedback ?? []).filter(f => isOwnFeedback(f) && f.pattern === ann.currentPattern)
      .sort((a, b) => (a.start < b.start ? -1 : a.start > b.start ? 1 : a.end < b.end ? -1 : a.end > b.end ? 1 : a.id < b.id ? -1 : 1))
  })
  /** 这张图上当前 pattern 的用户正样本日:一条反馈收进来的 hit 按「不算」扣掉(同后端判颜色)。他在对话里对整天
   *  下的正判断同样算,被对话里更晚的判断盖掉的页面样本不算(annotate/saidSamples.ts,同后端 ledger.merge_samples;
   *  对话样本由 stores/appLink.ts 登记进 view)。 */
  const chartPosDays = computed(() => {
    const sym = view.symbol
    const c = sym && ann.state ? chartOf(ann.state, sym) : null
    const said = saidOn(view.saidSamples, sym, ann.currentPattern)
    const covered = coveredIds(said)
    const page = (c?.samples ?? []).filter(s => s.pattern === ann.currentPattern && s.judgment === 'pos' && !covered.has(s.id))
    return [...new Set([...page.map(s => s.date), ...said.filter(s => s.judgment === 'pos').map(s => s.date)])]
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
  // 收进来的那些 hit;拖出来的一段是那段日期)还包含当前那个就留着,出去了就关;有没存的时留着(同点面板外)
  function movedAway(p: FeedbackPanel): boolean {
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
    return !covered || left
  }
  watch(() => view.moveSeq, () => { if (panel.value && movedAway(panel.value) && !dirty.value) panel.value = null })
  /** 面板里有没存的,打开之后又去选中了别处(换条路选到面板这一处的不算)、走出了面板对着的那一块:这时在面板外按 Enter 是对新选中的打开(先问一声),
   *  不是存这里的(components/FeedbackPanel.vue、KlineChart.vue)。 */
  let openedSel = ''
  watch(opens, () => { openedSel = JSON.stringify(view.selPath) }, { flush: 'sync' })
  const selMoved = computed(() => !!panel.value && dirty.value && JSON.stringify(view.selPath) !== openedSel && movedAway(panel.value)
    && !(selTarget.value && isHere(selTarget.value)))
  watch(() => view.linkedRun, () => { panel.value = null })

  // ── issue ──

  /** 当前 pattern 里用户的全部反馈(跨股票,含还没存完的)。 */
  const pickedRows = computed(() => ann.feedbackOfPattern().filter(r => isOwnFeedback(r.feedback)))
  /** 它们按 issue 分的组,按组键查。 */
  const groupByKey = computed(() => new Map(issueGroups(pickedRows.value).map(g => [g.key, g] as const)))
  /** 每条反馈和几处共享(sharedPlaces)。 */
  const placesById = computed(() => sharedPlaces(pickedRows.value))

  /** 用户的全部反馈(全部股票、全部 pattern,含还没存完的):共享的一行按它找别处(后端校验不分 pattern)。 */
  const allPicked = computed<FeedbackRow[]>(() => (ann.state?.charts ?? [])
    .flatMap(c => (c.feedback ?? []).filter(isOwnFeedback).map(feedback => ({ symbol: c.symbol, feedback }))))
  /** 交给原话编辑器的提示来源:候选、当前 pattern 与它的 mapping 写了的特征、正在改的这条(它自己的行不当整行候选);
   *  不给记录种类即反馈(特征按反馈里用过的排前,见 annotate/hints.ts「写在哪一边」)。没开面板为 null。 */
  const panelHints = computed<HintSource | null>(() => (panel.value
    ? { pool: lineDraft.hintPool.value, pattern: ann.currentPattern, mapped: lineDraft.mappedOf(ann.currentPattern),
        selfId: panel.value.editingId ?? null } : null))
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
  return {
    statusById, loading, error, app, appVer, reason, reasonBi, refresh,
    panel, opens, failed, selectedId, editRequest, problems, dirty, panelPosInside, panelNodes, panelCurNodes: lineDraft.curNodes,
    panelNew, panelAsked, panelUnplaced, panelLeaves, canAttach: lineDraft.canAttach, panelHeads: lineDraft.heads, panelClash: lineDraft.clash,
    cutChecks,
    dialHead: lineDraft.dialHead, dialToHead: lineDraft.dialToHead, agreeHead: lineDraft.agreeHead,
    resetHead: lineDraft.resetHead, cycleGroup: lineDraft.cycleGroup, panelBars: lineDraft.bars, panelHeldCuts: lineDraft.heldCuts,
    denyHead: lineDraft.denyHead, addHead: lineDraft.addHead, addDatesHead: lineDraft.addDatesHead, awaiting: lineDraft.awaiting,
    stopAwait: lineDraft.stopAwait, takeSpan: lineDraft.takeSpan, buyNode: lineDraft.buyNode,
    panelCurStretch: lineDraft.curStretch, stretchWaiting: lineDraft.stretchWaiting, stretchRedrag: lineDraft.stretchRedrag,
    stretchLanded: lineDraft.stretchLanded, toggleStretch: lineDraft.toggleStretch,
    toggleShow: lineDraft.toggleShow, stretchToDay: lineDraft.stretchToDay, stretchDates: lineDraft.stretchDates,
    panelIssues, panelIssue, panelNeedsChoice, panelPlaces, panelShareLines, placesById, panelHints,
    panelForeign: lineDraft.foreign,
    selTarget, selMoved, openSelected, open, switchTo: open, close, toggleNode: lineDraft.toggleNode, focusLine: lineDraft.focusLine,
    setLineText: lineDraft.setLineText, splitLine: lineDraft.splitLine, mergeUp: lineDraft.mergeUp, replaceLines: lineDraft.replaceLines,
    pickLine: lineDraft.pickLine, lineOps: lineDraft.lineOps, headOps: lineDraft.headOps,
    pickIssue, save, remove, resize, select,
    requestEdit, takeEditRequest, escTop, holdEsc, escape,
  }
})
