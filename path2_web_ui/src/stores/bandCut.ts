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
 * 已有那份就是它,之后在反馈、正样本里挂同一 node、相交的段,显示的也是这一份。
 * 补认(`add`)这里不能新补(原子反馈 spec 第 2 节「认可、否认、补认」:只在正样本行首的 none 块上补;这里的块都有
 * 事件)。按这次形状认(annotate/headCuts.ts 的 sameAdd;这一处是一个事件、不是样本日,只按形状):同一次形状里已经
 * 存着一份补认时,打开时就显示在块上,`add`
 * 亮着:点掉存时删掉它,点它的日期重新等你在主图上拖一段(点一根 = 一天;awaiting、takeSpan;叠一层 Esc 的
 * await_drag,Esc 只退出等待,补认留着,面板不关),点掉了还能再点回来;一块最多同时对着两份——一份拨过 / 认可 /
 * 否认的、一份补认。打开时块对着的已有那几份的那句话预填进来(拨的那份先,它没写过话时取补认的)。
 * 不给现象时段、`dates`、提示列表、原子;那句话是一行纯文字,写进这个面板存的每一份切法记录的 note
 * (拨过又补认时两份都带;没写就不带;改已有那份时清空就去掉)。
 *
 * 存(save):Enter 或点 save。这一块对着的切法与补认什么都没说(没拨、没认可、没否认,也没对着一份补认)而且之前也
 * 没有那几份时存不了(problems 的 end);拨到、补认的日期和同一个 node 上另一份相交时存不了(cut);两头都回到没动、否认也点掉了,
 * 就删掉已有的那份;补认点掉了,就删掉已有的那份补认(另一份不动)。只改了那句话(和打开时预填的不同)时,块对着的
 * 已有那几份里原来就是预填那句话的重写 note(两份各写一句不同的话时,没显示出来的那句不动)。只写切法记录,不碰反馈、样本(stores/annotation.ts 的 saveCuts)。存了关面板。
 * 关:Esc 逐层退(先退出等你在主图上拖一段,再关面板;escTop 是此刻 Esc 会退的那一层,显示栏的悬停用)、点面板外
 * (等你拖一段时按在主图上不算)、换股票、换模式、app 重跑、开了反馈面板、按键把选中挪离这个事件时关。有没存的时点面板外、
 * 按键挪开都不关,换股票、换模式、开反馈面板之前先问一句(stores/leaveDraft.ts)。存了没存成时放回来,规则同反馈面板
 * (failed;stores/feedback.ts)。
 */
import { defineStore } from 'pinia'
import { computed, ref, shallowRef, watch } from 'vue'
import { buyNodeOf, candidateShapes, eventAt, eventPlace, headBlock, hitShapes, type HeadPlace } from '../annotate/lineHeads'
import { isEmptyCut, type CutDraft } from '../annotate/headCuts'
import type { AnnCut } from '../annotate/model'
import { createEscLayers, type EscLayer } from '../annotate/escLayers'
import { useAtomPeekStore } from './atomPeek'
import type { HeadOps, LinesOps } from '../components/LinesEditor.vue'
import { placeOf, useAnnotationStore, type CutWrite } from './annotation'
import { useFeedbackStore } from './feedback'
import { mayClosePanel, useLeaveDraftStore } from './leaveDraft'
import { useLineDraft, type LineDraftCore } from './lineDraft'
import { useViewStore } from './view'

/** 副图上起的切法记录的草稿:一行一块;place 是选中的那个事件当作的这一处,instanceId 是它的编号,notePrefilled 是
 *  打开时预填的那句话(只改那句话时,照它判改没改、块对着的已有那几份改哪几份)。 */
export interface BandCutDraft extends LineDraftCore {
  place: HeadPlace
  instanceId: string
  notePrefilled: string
}

/** 存不了的原因:end = 这一块什么都没说(没拨、没认可、没否认、没补认);cut = 拨到、补认的日期和同一个 node 上另一份
 *  切法记录相交。 */
export type BandCutProblem = 'end' | 'cut'

export const useBandCutStore = defineStore('bandCut', () => {
  const ann = useAnnotationStore()
  const view = useViewStore()
  const fb = useFeedbackStore()

  const draft = ref<BandCutDraft | null>(null)
  /** 每打开一次加一(面板据此清掉保存提示、回到默认位置,编辑器清空撤销栈) */
  const opens = ref(0)

  // Esc 逐层退(annotate/escLayers.ts):这里只会叠「等你在主图上拖一段」那一层,对照窗开着时排在它上面
  // (stores/atomPeek.ts);叠上、退掉时 escSeq 加一,escTop 跟着重算
  const escSeq = ref(0)
  const escLayers = createEscLayers(() => { escSeq.value++ }, [useAtomPeekStore().escLayer, ann.toolEscLayer])
  watch(() => draft.value === null, (gone) => { if (gone) escLayers.clear() }, { flush: 'sync' })
  watch(opens, () => escLayers.clear(), { flush: 'sync' })
  /** 此刻 Esc 会退的那一层;没有叠着的层(Esc 关面板)或面板没开为 null */
  const escTop = computed<EscLayer | null>(() => { void escSeq.value; return draft.value ? escLayers.top() : null })
  function holdEsc(layer: EscLayer, exit: () => void): () => void {
    return draft.value ? escLayers.hold(layer, exit) : () => {}
  }

  /** 是哪一处的切法:股票、node 与 app 切的那几天(没存成、留在通知里时写)。 */
  const atOf = (d: BandCutDraft): string => {
    const b = d.lines[0].nodes[0]
    return placeOf(`${d.symbol} ${b.node}`, b.seen[0][0], b.seen.at(-1)![1])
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
    cutNote: d => noteOf(d),
  })

  /** 买点 node(只能挂、不能拨):它的事件不开 */
  const buyNode = computed(() => buyNodeOf(view.effectivePattern?.topology, view.endNode))

  /**
   * 一个事件能不能起切法记录(compare 下、这只股票的 app 跑完带着版本、事件在现算结果里、不是买点 node 的):能就给出
   * 它(eventAt)连同这一次的现算结果与版本,否则 null。
   */
  function eventHere(instanceId: string) {
    const a = view.effectiveAnalysis, run = view.linkedRun, sym = view.symbol, ver = run?.scan?.app_ver
    if (!view.comparing || !a || !sym || run?.symbol !== sym || !ver) return null
    const ev = eventAt(a.hits, a.events, view.barDates, instanceId, view.referenceNode)
    return ev && ev.node !== buyNode.value ? { ev, a, sym, ver } : null
  }
  /** 选中的是不是副图上一个能起切法记录的事件:是就给它的编号,否则 null。 */
  const target = computed<string | null>(() => {
    const last = view.selLast
    return last?.kind === 'event' && eventHere(last.instanceId) ? last.instanceId : null
  })

  /** 对一个事件打开面板(规则见模块说明);开不了返回 false。开着反馈面板时先关掉它(同时只开一个)。 */
  function open(instanceId: string): boolean {
    const here = eventHere(instanceId)
    if (!here) return false
    const { ev, a, sym, ver } = here
    const shapes = hitShapes(a.hits, a.events, view.endNode, view.barDates, view.referenceNode)
    const cands = candidateShapes(a.hits, a.events, view.endNode, view.barDates, view.referenceNode)
    const place = eventPlace(shapes, cands, ev)
    const block = headBlock(shapes, place, ev.node, null, ver, 0, { candidates: cands })
    if (!block.seen.length) return false
    if (unsaved.value && draft.value?.instanceId === instanceId) return true        // 正写着的就是这一个:接着写
    if (!mayClosePanel()) return false
    fb.close()
    draft.value = { symbol: sym, lines: [{ text: '', nodes: [block] }], cur: 0, cuts: [], place, instanceId, notePrefilled: '' }
    // 这一块对着的已有那几份(lineDraft 的认法;拨的那份先,它没写过话时取补认的)的那句话预填进来
    const note = lineDraft.cutAt(0, 0).stored?.note ?? lineDraft.addAt(0, 0).stored?.note
    if (note) draft.value = { ...draft.value, lines: [{ text: note, nodes: [block] }], notePrefilled: note }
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
  /** 按一下 Esc:退掉最上面那一层(等你在主图上拖一段),一层都没有就关面板。 */
  function escape(): void { if (escLayers.escape() === null) close() }

  // 换股票、换模式、app 重跑:关(块里的日期是那一次现算结果的);开了反馈面板:关(同时只开一个)
  watch([() => view.symbol, () => view.mode, () => view.linkedRun], () => close())
  watch(() => fb.opens, () => close())
  // 按键挪了选中(← / →、↑ / ↓),选中的已不是这个事件:关(同作答面板走出它对着的那一块就收起;有没存的字就留着)
  const movedAway = (): boolean => {
    const d = draft.value, last = view.selLast
    return !!d && !(last?.kind === 'event' && last.instanceId === d.instanceId)
  }
  watch(() => view.moveSeq, () => { if (movedAway() && !unsaved.value) close() })
  /** 有没存的、选中的已不是这个事件:这时在面板外按 Enter 是对新选中的打开(同 stores/feedback.ts 的 selMoved)。 */
  const selMoved = computed(() => unsaved.value && movedAway())

  /** 这一块对着的切法(拨过、认可、否认的那种)与补认:各是草稿里的,或已有的那份。 */
  const blockCut = computed(() => lineDraft.cutAt(0, 0))
  const blockAdd = computed(() => lineDraft.addAt(0, 0))
  /** 一份(草稿里的或已有的)说了话没有:草稿看它说没说,没有草稿就看有没有已有的那份 */
  const said = ({ draft: own, stored }: { draft: CutDraft | null; stored: AnnCut | null }): boolean =>
    (own ? !isEmptyCut(own) : !!stored)

  /** 存不了的原因;没有草稿为空。 */
  const problems = computed<BandCutProblem[]>(() => {
    const d = draft.value
    if (!d) return []
    const out: BandCutProblem[] = []
    const cut = blockCut.value, add = blockAdd.value
    // 两份都没说话、也不是在删已有的那份(点掉了的草稿对着已有记录)时,什么都没说
    if (!said(cut) && !said(add) && !cut.draft?.base && !add.draft?.base) out.push('end')
    if (lineDraft.clash.value.length) out.push('cut')
    return out
  })

  /** 要写的切法记录:草稿里改了的(连同那句话);那句话和打开时预填的不同时,块对着的、草稿没碰的已有那几份里原来就是
   *  预填那句话的另写一条(另一份上没显示出来的那句不动)。 */
  function writes(d: BandCutDraft): CutWrite[] {
    const out = lineDraft.cutWrites(d)
    const note = noteOf(d)
    if (note === d.notePrefilled) return out
    for (const { draft: own, stored } of [blockCut.value, blockAdd.value]) {
      if (own || !stored || (stored.note ?? '') !== d.notePrefilled) continue
      const { id, note: _old, ...value } = stored
      out.push({ id, value: note ? { ...value, note } : value })
    }
    return out
  }
  /** 有没存的改动 */
  const dirty = computed(() => (draft.value ? writes(draft.value).length > 0 : false))
  /** 刷新页面会丢的(stores/unsaved.ts):没存的改动,或写了那句话、切法还没拨(还存不了,字也会丢) */
  const unsaved = computed(() => dirty.value || (!!draft.value && noteOf(draft.value) !== draft.value.notePrefilled))

  /** 上一次没存成的那份草稿;failed:之后没改过 */
  const notSaved = shallowRef<BandCutDraft | null>(null)
  const failed = computed(() => {
    const a = notSaved.value, b = draft.value
    return !!a && !!b && a.lines === b.lines && a.cuts === b.cuts
  })
  const leaving = useLeaveDraftStore()

  /** 存:条件满足才存,存了关面板;没有改动时什么都不写、照样关。返回存没存。 */
  function save(): boolean {
    const d = draft.value
    if (!d || problems.value.length) return false
    const w = writes(d)
    if (w.length && !ann.saveCuts(d.symbol, w)) { notSaved.value = d; return false }
    const run = view.linkedRun, pattern = ann.currentPattern
    close()
    if (w.length) {
      ann.ifLost(`cut:${d.symbol}:${d.instanceId}`, () => true, () => {
        const here = view.comparing && view.symbol === d.symbol && view.linkedRun === run && ann.currentPattern === pattern
        if (!here || leaving.dirty('feedback') || leaving.dirty('cut')) { ann.keepWords('cut', atOf(d), noteOf(d)); return }
        fb.close()
        draft.value = d
        opens.value++
        notSaved.value = d
      })
    }
    return true
  }

  leaving.hold('cut', { dirty: () => unsaved.value, drop: close })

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
  /** 交给编辑器的行首改动:拨、认可、回到没动、否认、补认(没有 `dates`、现象时段) */
  const shared = lineDraft.headOps
  const headOps: HeadOps = {
    dial: shared.dial, agree: shared.agree, reset: shared.reset, cycle: shared.cycle, deny: shared.deny,
    add: shared.add, addDates: shared.addDates,
  }

  return {
    draft, opens, target, problems, dirty, unsaved, failed, selMoved, open, openSelected, close, escape, save, holdEsc, escTop,
    heads: lineDraft.heads, clash: lineDraft.clash, bars: lineDraft.bars, heldCuts: lineDraft.heldCuts,
    dialToHead: lineDraft.dialToHead, awaiting: lineDraft.awaiting, takeSpan: lineDraft.takeSpan, lineOps, headOps,
  }
})
