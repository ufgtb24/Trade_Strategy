/**
 * 从副图 band 上起切法记录(原子反馈 spec 第 3 节入口「副图 band 上选中一个 event 直接拨(从 band 上起的可以写一句)」;
 * 面板在 components/CutPanel.vue):compare 下在副图 band 上选中一个事件,按 Enter 或点显示栏的 `feedback`,
 * 打开一个只有一行的小面板——行首是这个事件的 node 块,下面一句话可写可不写。买对了、没买到、什么都不判、这一处
 * 已不买又没写过反馈的地方,都能直接说这个 node 怎么切,不必先写一句「买错了」。
 *
 * 块(lineHeads.ts 的 eventAt / eventPlace / headBlock):这一处就是选中的那个事件——node 取 hit 里绑它的那个 node,
 * 见到的段是绑着它的 hit(没有就候选)里含它的那一组,hit、候选都不绑它时就是它自己;ref 取这里基准 node 的事件起止,
 * 没有就不带(spec 第 3 节「存什么」:从 band 上起的,这里有基准 node 的事件就存它的起止,没有就不存)。
 * 买点 node 的事件不开(买点 node 只能挂、不能拨)。
 *
 * 行、行首块、切法草稿是和反馈面板、样本 note 共用的那一份(stores/lineDraft.ts):块上照样先点再滚 / ↑↓ 拨、空格认可、
 * Backspace 回到没动、`deny`,副图 band 上当前行横杠的端头照样拖;同一只股票、同一个 app、同一个 node 上和这一块相交的
 * 已有那份就是它(打开时那份的那句话预填进来),之后在反馈、正样本里挂同一 node、相交的段,显示的也是这一份。
 * 不给补认(它对着的是选中的这一个事件)、现象时段、`dates`、`to stretch`、提示列表、原子;那句话是一行纯文字,
 * 存进切法记录的 note(没写就不带;改已有那份时清空就去掉)。
 *
 * 存(save):Enter 或点 save。这一块对着的切法什么都没说(没拨、没认可、没否认)而且之前也没有那一份时存不了
 * (problems 的 end);拨到和同一个 node 上另一份相交时存不了(cut);两头都回到没动、否认也点掉了,就删掉已有的那份。
 * 只写切法记录,不碰反馈、样本(stores/annotation.ts 的 saveCuts)。存了关面板。
 * 关:Esc 逐层退(这里只有面板自己,一下就关)、点面板外、换股票、换模式、app 重跑、开了反馈面板、按键把选中挪离
 * 这个事件时关,没存的丢掉。
 */
import { defineStore } from 'pinia'
import { computed, ref, watch } from 'vue'
import { chartOf, type AnnCut } from '../annotate/model'
import { buyNodeOf, candidateShapes, eventAt, eventPlace, headBlock, hitShapes, type HeadPlace } from '../annotate/lineHeads'
import { isEmptyCut, sameCut } from '../annotate/headCuts'
import { createEscLayers, type EscLayer } from '../annotate/escLayers'
import type { DraftLine } from '../annotate/draftLines'
import type { HeadOps, LinesOps } from '../components/LinesEditor.vue'
import { useAnnotationStore, type CutWrite } from './annotation'
import { useFeedbackStore } from './feedback'
import { useLineDraft, type LineDraftCore } from './lineDraft'
import { useViewStore } from './view'

/** 副图上起的切法记录的草稿:一行一块;place 是选中的那个事件当作的这一处,instanceId 是它的编号。 */
export interface BandCutDraft extends LineDraftCore {
  place: HeadPlace
  instanceId: string
}

/** 存不了的原因:end = 这一块什么都没说(没拨、没认可、没否认);cut = 拨到和同一个 node 上另一份切法记录相交。 */
export type BandCutProblem = 'end' | 'cut'

export const useBandCutStore = defineStore('bandCut', () => {
  const ann = useAnnotationStore()
  const view = useViewStore()
  const fb = useFeedbackStore()

  const draft = ref<BandCutDraft | null>(null)
  /** 每打开一次加一(面板据此清掉保存提示、回到默认位置,编辑器清空撤销栈) */
  const opens = ref(0)

  const escLayers = createEscLayers()
  watch(() => draft.value === null, (gone) => { if (gone) escLayers.clear() }, { flush: 'sync' })
  function holdEsc(layer: EscLayer, exit: () => void): () => void {
    return draft.value ? escLayers.hold(layer, exit) : () => {}
  }

  /** 那句话:唯一一行的字(去首尾空白)。 */
  const noteOf = (d: BandCutDraft): string => (d.lines[0]?.text ?? '').trim()

  const lineDraft = useLineDraft<BandCutDraft>({
    draft,
    place: d => d.place,
    storedRefs: () => null,
    old: () => null,
    recordApp: () => view.linkedRun?.app ?? null,
    pattern: () => ann.currentPattern,
    attachable: () => true,
    cutChecks: () => fb.cutChecks,
    holdEsc,
    addable: false,
    cutNote: d => noteOf(d),
  })

  /** 买点 node(只能挂、不能拨):它的事件不开 */
  const buyNode = computed(() => buyNodeOf(view.effectivePattern?.topology, view.endNode))

  /**
   * 选中的是不是副图上一个能起切法记录的事件(compare 下、这只股票的 app 跑完带着版本、事件在现算结果里、不是买点
   * node 的):是就给它的编号,否则 null。
   */
  const target = computed<string | null>(() => {
    const last = view.selLast
    const a = view.effectiveAnalysis, run = view.linkedRun
    if (!view.comparing || last?.kind !== 'event' || !a || !view.symbol || run?.symbol !== view.symbol
        || !run.scan?.app_ver) return null
    const ev = eventAt(a.hits, a.events, view.barDates, last.instanceId, view.referenceNode)
    return ev && ev.node !== buyNode.value ? last.instanceId : null
  })

  /** 对一个事件打开面板(规则见模块说明);开不了返回 false。开着反馈面板时先关掉它(同时只开一个)。 */
  function open(instanceId: string): boolean {
    const a = view.effectiveAnalysis, run = view.linkedRun, sym = view.symbol, ver = run?.scan?.app_ver
    if (!view.comparing || !a || !sym || run?.symbol !== sym || !ver) return false
    const ev = eventAt(a.hits, a.events, view.barDates, instanceId, view.referenceNode)
    if (!ev || ev.node === buyNode.value) return false
    const shapes = hitShapes(a.hits, a.events, view.endNode, view.barDates, view.referenceNode)
    const cands = candidateShapes(a.hits, a.events, view.endNode, view.barDates, view.referenceNode)
    const place = eventPlace(shapes, cands, ev)
    const block = headBlock(shapes, place, ev.node, null, ver, 0, { candidates: cands })
    if (!block.seen.length) return false
    fb.close()
    // 这一块对着的已有那份(同 lineDraft 的认法)的那句话预填进来
    const had = (ann.state ? chartOf(ann.state, sym)?.annotated_cuts ?? [] : [])
      .find(c => c.app_id === run.app && sameCut(c, ev.node, block.seen))
    const line: DraftLine = { text: had?.note ?? '', nodes: [block] }
    draft.value = { symbol: sym, lines: [line], cur: 0, cuts: [], place, instanceId }
    opens.value++
    return true
  }
  /** 对选中的那一个打开(Enter、显示栏的 feedback 按钮);返回开没开。 */
  function openSelected(): boolean {
    const id = target.value
    return id !== null && open(id)
  }
  /** 关掉,不存。 */
  function close(): void { draft.value = null }
  /** 按一下 Esc:退掉最上面那一层,一层都没有就关面板。 */
  function escape(): void { if (escLayers.escape() === null) close() }

  // 换股票、换模式、app 重跑:关(块里的日期是那一次现算结果的);开了反馈面板:关(同时只开一个)
  watch([() => view.symbol, () => view.mode, () => view.linkedRun], () => close())
  watch(() => fb.opens, () => close())
  // 按键挪了选中(← / →、↑ / ↓),选中的已不是这个事件:关(同作答面板走出它对着的那一块就收起)
  watch(() => view.moveSeq, () => {
    const d = draft.value, last = view.selLast
    if (d && !(last?.kind === 'event' && last.instanceId === d.instanceId)) close()
  })

  /** 这一块对着的切法:草稿里的,或已有的那份。 */
  const rec = computed<{ draft: ReturnType<typeof lineDraft.cutAt>['draft']; stored: AnnCut | null }>(() =>
    (draft.value ? lineDraft.cutAt(0, 0) : { draft: null, stored: null }))

  /** 存不了的原因;没有草稿为空。 */
  const problems = computed<BandCutProblem[]>(() => {
    const d = draft.value
    if (!d) return []
    const out: BandCutProblem[] = []
    const { draft: own, stored } = rec.value
    const said = own ? !isEmptyCut(own) : !!stored
    if (!said && !own?.base) out.push('end')
    if (lineDraft.clash.value.length) out.push('cut')
    return out
  })

  /** 要写的切法记录:草稿里改了的(连同那句话);只改了那句话的已有那份另写一条。 */
  function writes(d: BandCutDraft): CutWrite[] {
    const out = lineDraft.cutWrites(d)
    const { draft: own, stored } = rec.value
    if (!own && stored && (stored.note ?? '') !== noteOf(d)) {
      const { id, note: _old, ...value } = stored
      const note = noteOf(d)
      out.push({ id, value: note ? { ...value, note } : value })
    }
    return out
  }
  /** 有没存的改动 */
  const dirty = computed(() => (draft.value ? writes(draft.value).length > 0 : false))

  /** 存:条件满足才存,存了关面板;没有改动时什么都不写、照样关。返回存没存。 */
  function save(): boolean {
    const d = draft.value
    if (!d || problems.value.length) return false
    const w = writes(d)
    if (w.length && !ann.saveCuts(d.symbol, w)) return false
    close()
    return true
  }

  /** 交给原话编辑器的改动:只有一行、只写字(不另起行、不并行、不标原子;带换行的换成空格)。 */
  const lineOps: LinesOps = {
    focus: () => {},
    setText: (i, text) => {
      const d = draft.value
      if (d && d.lines[i]) {
        draft.value = { ...d, lines: d.lines.map((l, k) => (k === i ? { ...l, text: text.replace(/\n/g, ' ') } : l)) }
      }
      return 0
    },
    split: () => {},
    mergeUp: () => null,
    restore: (lines) => {
      const d = draft.value
      if (d && d.lines[0]) {
        const text = lines.map(l => l.text).join(' ')
        draft.value = { ...d, lines: [{ ...d.lines[0], text }], cur: 0 }
      }
    },
  }
  /** 交给编辑器的行首改动:拨、认可、回到没动、否认(没有 `dates`、`to stretch`、现象时段;补认不给,块上也不出) */
  const full = lineDraft.headOps
  const headOps: HeadOps = {
    dial: full.dial, agree: full.agree, reset: full.reset, cycle: full.cycle, deny: full.deny, add: () => {}, addDates: () => {},
  }

  return {
    draft, opens, target, problems, dirty, open, openSelected, close, escape, save, holdEsc,
    heads: lineDraft.heads, clash: lineDraft.clash, bars: lineDraft.bars, heldCuts: lineDraft.heldCuts,
    dialToHead: lineDraft.dialToHead, lineOps, headOps,
  }
})
