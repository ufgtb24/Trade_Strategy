/**
 * 样本的 note(selection 页选中一个样本时,components/SamplePanel.vue;原子反馈 spec 第 8 节「正样本 note 接新编辑器」):
 * 和反馈面板同一个原话编辑器与行首(components/LinesEditor.vue),行、行首块、切法草稿、补认的等待是共用的那一份
 * (stores/lineDraft.ts),这里给样本的几样。负样本的 note 是同一格,一样用它。
 *
 * 草稿(draft):选中哪个样本就对着哪个样本(换了选中、删了样本、取消选中、样本换了 pattern 时换掉或清掉,没存的
 * 丢掉;有没存的时,点空白、按键走开不取消选中,别的几样先问一声,见 stores/leaveDraft.ts);note 按它现在存下的打开:带 lines 的原样(行首各块原样带着,不按当前版重取),旧写法的一段 note 按换行
 * 拆成没有行首的行。opens 每打开一次加一(编辑器据此清空撤销栈)。
 *
 * 和反馈的差别(spec 第 8 节):
 * - 这一处是样本日那一天(point):块里的见到的段取这一天买的 hit 的,这一天不买时退到候选、空白;样本不存基准 event
 *   起止,块的 ref 退到这里基准 node 的事件起止(D18);退路没有「写反馈那一版存下的段」那一档;
 * - 挂 node、拨行首只在 compare 下、样本的 pattern 就是当前 pattern 时(node 按钮来自当前 pattern 的 app,块里的日期
 *   从这只股票这一次的现算结果取);拨的范围不受样本日限(D15,照常是考题),切法记录和反馈里拨的是同一份;
 *   annotate 下只能写字、标原子、整行挑来,存下的行首照样显示,拨不动;切法记录按样本的 pattern 的 app 认;
 * - 不挂现象时段(依据在哪几天由成员框给);
 * - 补认(`add`)只在正样本上新补,而且只在 none 块(这一天这个 node 没有事件)上:说的是没买到的这个地方,这个 node
 *   该在这几天(原子反馈 spec 第 2 节「认可、否认、补认」);有事件的块、负样本上不给,已经对着一份补认的块照样显示。
 *   新补的记下这个样本的样本日;补认对回块时,除了同一次形状(两边的基准 event 起止相交),样本日就是它记下的那一天
 *   也算(sampleDay,annotate/headCuts.ts 的 sameAdd):同一只股票上几个 app 什么都没认出的正样本各补各的,把 node
 *   从行首拿掉重挂、块按当前版重取后,说它的那个样本照样认得回;
 * - 整行挑来是复制、不共享(D14):提示列表带 copyOnly,存的时候只记出处(from),不问 all / only this;
 * - note 可以不写:草稿里什么都没有时存成不带 note(annotate/draftLines.ts 的 optionalNoteContent);挂了行首、标了
 *   原子或整行挑来的存成新形状(lines,note 由它派生),只有字的照旧存一段 note。存成新形状时整条至少一行有字才存得了
 *   (problems 的 note);拨到和同一个 node 上另一份切法记录相交时存不了(problems 的 cut)。
 *
 * `≠app` 的悬停存后照状态接口给的核对事实,和反馈面板同一份(stores/feedback.ts 的 cutChecks)。
 * 改名(stores/annotation.ts 的「开着的草稿跟着改名」):有没存的改动时草稿里主动引用它的字跟着换,没有的按存下的重开;
 * 撤销改名同样。
 * 存(save):Enter 或点 save;条件满足才存,样本与行首拨出的切法记录同一批写(stores/annotation.ts 的 saveSampleNote),
 * 存了按存下的重开一份草稿(切法草稿换成存下的那几份)。dirty 为真表示有没存的改动(内容和存下的不一样,或有切法
 * 记录要写)。没存成时(stores/annotation.ts 的 ifLost)写的、拨的都放回来;这时已经换了样本的,字留在页头的通知里。
 * Esc 逐层退(annotate/escLayers.ts):先收起提示列表、再关对照窗(开着时;stores/atomPeek.ts)、再退出「等你在图上
 * 拖一段」,都退完了 escape 返回 false,由界面丢掉没存的改动(discard)。
 */
import { defineStore } from 'pinia'
import { computed, ref, watch } from 'vue'
import { findSample, sameSampleNote } from '../annotate/model'
import { draftText, fromNote, fromStored, optionalNoteContent, saveable } from '../annotate/draftLines'
import { withChange } from '../annotate/draftRename'
import type { HintSource } from '../annotate/hints'
import { createEscLayers, type EscLayer } from '../annotate/escLayers'
import { useAtomPeekStore } from './atomPeek'
import { placeOf, useAnnotationStore } from './annotation'
import { useAppLinkStore } from './appLink'
import { useFeedbackStore } from './feedback'
import { useLeaveDraftStore } from './leaveDraft'
import { useLineDraft, type LineDraftCore } from './lineDraft'
import { useViewStore } from './view'

/** 样本 note 的草稿:对着哪个样本、样本日;storedNew 为真表示这个样本的 note 原来就是新写法(带 lines)。 */
export interface SampleDraft extends LineDraftCore {
  sampleId: string
  date: string
  storedNew?: true
}

/** 存不了的原因:note = 存成新形状却没有一行有字;cut = 拨出的切法记录和同一个 node 上另一份相交。 */
export type SampleNoteProblem = 'note' | 'cut'

export const useSampleNoteStore = defineStore('sampleNote', () => {
  const ann = useAnnotationStore()
  const view = useViewStore()
  const fb = useFeedbackStore()
  const appLink = useAppLinkStore()

  const draft = ref<SampleDraft | null>(null)
  const opens = ref(0)
  const sampleOf = (d: SampleDraft) => (ann.state ? findSample(ann.state, d.sampleId)?.sample ?? null : null)

  // ── Esc 逐层退:叠在编辑器上的层;换一份草稿、清掉时全部退掉 ──
  const escLayers = createEscLayers(() => {}, [useAtomPeekStore().escLayer, ann.toolEscLayer])
  watch(() => draft.value === null, (gone) => { if (gone) escLayers.clear() }, { flush: 'sync' })
  watch(opens, () => escLayers.clear(), { flush: 'sync' })
  function holdEsc(layer: EscLayer, exit: () => void): () => void {
    return draft.value ? escLayers.hold(layer, exit) : () => {}
  }
  /** 按一下 Esc:退掉最上面那一层,退了返回 true;一层都没有返回 false(由界面丢掉没存的改动)。 */
  function escape(): boolean { return escLayers.escape() !== null }

  const lineDraft = useLineDraft<SampleDraft>({
    draft,
    place: d => ({ target: 'point', start: d.date, end: d.date }),
    sampleDay: d => d.date,
    storedRefs: () => null,
    old: () => null,
    // 还没有这只股票的现算结果时(annotate 下),切法记录按样本的 pattern 的 app 认
    recordApp: (d) => {
      const pattern = sampleOf(d)?.pattern ?? null
      const own = (appLink.mappings ?? []).filter(m => m.pattern === pattern)
      return own.length === 1 && own[0].problem === null ? own[0].app : null
    },
    pattern: d => sampleOf(d)?.pattern ?? null,
    attachable: (d) => {
      const smp = sampleOf(d)
      return view.comparing && !!smp && smp.pattern !== null && smp.pattern === ann.currentPattern
    },
    cutChecks: () => fb.cutChecks,
    holdEsc,
    addOnNone: d => sampleOf(d)?.judgment === 'pos',
  })

  /** 按 sampleId 现在存下的 note 打开一份草稿(找不到为 null)。 */
  function open(sampleId: string | null): void {
    const hit = sampleId && ann.state ? findSample(ann.state, sampleId) : null
    if (!hit) { draft.value = null; return }
    const smp = hit.sample
    const lines = smp.lines ? fromStored(smp.lines) : fromNote(smp.note ?? '', smp.note_exits)
    const d: SampleDraft = { sampleId: smp.id, symbol: hit.chart.symbol, date: smp.date, lines, cur: lines.length - 1, cuts: [] }
    if (smp.lines) d.storedNew = true
    draft.value = d
    opens.value++
  }
  // 换了选中的样本(含取消选中、删掉):换一份草稿,没存的丢掉
  watch(() => ann.selectedSampleId, id => open(id), { immediate: true })
  // 样本换了 pattern(样本页的 pattern 一格):行首块、拨出的切法都是原来那个 pattern 的 app 的,按存下的重开,没存的丢掉
  watch(() => (draft.value ? sampleOf(draft.value)?.pattern : undefined), (now, was) => {
    if (draft.value && now !== undefined && was !== undefined && now !== was) open(draft.value.sampleId)
  })

  /** 要存的 note(annotate/draftLines.ts 的 optionalNoteContent)。 */
  const content = computed(() => (draft.value ? optionalNoteContent(draft.value.lines, !!draft.value.storedNew) : {}))
  /** 存不了的原因;没有草稿为空。 */
  const problems = computed<SampleNoteProblem[]>(() => {
    const out: SampleNoteProblem[] = []
    const lines = content.value.lines
    if (lines && !saveable(draft.value?.lines ?? [])) out.push('note')
    if (lineDraft.clash.value.length) out.push('cut')
    return out
  })
  /** 有没存的改动:内容和存下的不一样,或有切法记录要写。 */
  const dirty = computed(() => {
    const d = draft.value
    if (!d) return false
    const hit = ann.state ? findSample(ann.state, d.sampleId) : null
    return (!!hit && !sameSampleNote(hit.chart.symbol, hit.sample, content.value)) || lineDraft.cutWrites(d).length > 0
  })

  /** 存:条件满足、有改动才存;存了按存下的重开草稿。返回存没存(没有改动时什么都不写,也算存了)。 */
  function save(): boolean {
    const d = draft.value
    if (!d || problems.value.length) return false
    if (!dirty.value) return true
    if (!ann.saveSampleNote(d.sampleId, content.value, lineDraft.cutWrites(d), d.fresh ?? [])) return false
    open(d.sampleId)
    const reopened = draft.value
    ann.ifLost(`note:${d.sampleId}`, () => !!sampleOf(d), () => {
      const now = draft.value
      if (now?.sampleId !== d.sampleId) ann.keepWords('note', placeOf(d.symbol, d.date), draftText(d.lines))
      else if (now.lines === reopened?.lines && now.cuts === reopened.cuts) {
        draft.value = d
        opens.value++
      } else if (!now.cuts.length) draft.value = { ...now, cuts: d.cuts }      // 又接着写了的不动,那次拨的补回来
    })
    return true
  }
  /** 丢掉没存的改动:按存下的重开。 */
  function discard(): void {
    if (draft.value) open(draft.value.sampleId)
  }

  useLeaveDraftStore().hold('note', { dirty: () => dirty.value, drop: discard, sampleId: () => draft.value?.sampleId ?? null })

  // 改名时草稿跟着换(stores/annotation.ts 的「开着的草稿跟着改名」):有没存的改动的照改名换,没有的按存下的重开
  ann.registerDraftHost({
    draft: () => (draft.value ? { kind: 'sample', record: { kind: 'sample', id: draft.value.sampleId }, lines: draft.value.lines,
                                  fresh: draft.value.fresh } : null),
    unsaved: () => dirty.value,
    apply: (c) => { if (draft.value) draft.value = withChange(draft.value, c) },
    reopen: discard,
  })

  /** 交给原话编辑器的提示来源:候选、样本的 pattern 与它的 mapping 写了的特征、这个样本(它自己的行不当整行候选);
   *  挑来的整行一律复制;记录种类是 sample(认引用照它;特征按样本里用过的排前,见 annotate/hints.ts「写在哪一边」)。 */
  const hints = computed<HintSource | null>(() => {
    const d = draft.value
    const pattern = d ? sampleOf(d)?.pattern ?? null : null
    return d ? { pool: lineDraft.hintPool.value, pattern, mapped: lineDraft.mappedOf(pattern), selfId: d.sampleId,
                 copyOnly: true, kind: 'sample' as const }
      : null
  })

  return {
    draft, opens, problems, dirty, hints, save, discard, escape, holdEsc,
    canAttach: lineDraft.canAttach, heads: lineDraft.heads, clash: lineDraft.clash, curNodes: lineDraft.curNodes,
    foreign: lineDraft.foreign, awaiting: lineDraft.awaiting, takeSpan: lineDraft.takeSpan, toggleNode: lineDraft.toggleNode,
    lineOps: lineDraft.lineOps, headOps: lineDraft.headOps, bars: lineDraft.bars, heldCuts: lineDraft.heldCuts,
    dialToHead: lineDraft.dialToHead,
  }
})
