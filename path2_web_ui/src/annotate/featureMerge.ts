/**
 * 特征合并带上主动引用(规格 `.scratch/feature-unification/spec.md` 第 6 节「改成已有的名字就是合并」,D13、D17):纯函数,
 * 不碰网络和界面。预览那一块在 components/MergePreview.vue(特征页的 merge、改名时打了一个已有的名字共用),保存、拆回与撤销
 * 在 stores/annotation.ts 的 applyMerge、unmerge、undoMerge。
 *
 * 把 from 并进 into 的一批(mergeOps):
 * - 框:当特征用 from 的改成 into,属性里的 from 挪到 into 上(annotate/model.ts 的 mergePlan,原有的做法);
 * - 原话:能改的记录(用户自己挑的、带 lines 的反馈,不分 pattern;带 lines 的样本;写了定义的 pattern;annotate/atomToText.ts
 *   的 editableRecords)里主动引用 from 的字换成 into 现在的名字(pattern 定义的纯文字跟着重连)。「主动引用 from 的字」同改名
 *   (annotate/featureRecords.ts 的 markedWordsOf):现在的名字,和照名字历史认到它的旧名,去掉别的特征现在还叫着的(同名的
 *   两条并掉时字不用换)。退出的、引用外面的字、没标的同样的字、特征定义、框的 note 不动;盲看标记改不了,照原样留着,那几处
 *   从此没接上(被删的特征叫过的名字不再指向任何特征,规格同一节「合并那一半不另记」);
 * - 删掉 from,连同它的定义;into 的定义不变。
 * 这一批只用已有的几种写操作(框、反馈、样本、pattern、特征),后端照它认出「并进了谁」(path2_web/annotation/store.py 模块说明
 * 「改名、合并与名字历史」的两种形状)。
 *
 * 一次合并的记录(MergeRecord):被并的特征删之前的值、并进的编号、改过的框(改前改后)、按框数的当特征与当属性的个数,以及
 * 原话改了的那几条记录的那几行(改前改后的原话,annotate/atomToText.ts 的 ToTextPlace)。两个来处、一种形状:
 * - 当场的「最近一次」(mergeRecordOf,点 merge 那一刻按当时显示的状态算);
 * - 读结果里还能拆回的合并(mergeRecords,后端从批次里认出、带着那一批改前改后的值),刷新、换机器之后照样能拆回。
 * 被并的特征没有框和属性、主动引用只在盲看标记里时,那一批只剩一条删除,后端认不出,只有当场的「最近一次」能撤。
 *
 * 拆回(unmergeOps,两个来处走同一个):被并的特征用原编号放回原值(连同定义);改过的框改回去(之后又动过的只改回特征
 * 和属性,annotate/model.ts 的 unmergedBox);原话里换掉的字换回来(只换现在还是合并后那样的行,之后又改过的不动,
 * annotate/atomToText.ts 的 undoToTextOps)。被并的特征原来的名字眼下已被别的特征叫着时不拆(unmergeBlocked:放回去就有
 * 两个同名的特征)。
 *
 * 预览两边的数(mergeSides;一处 = 一条记录,同特征页):box、attr 是用它的框数、把它记成属性的框数;marked 是反馈、样本里
 * 主动引用了它的处数(含盲看标记里的、写着旧名照名字历史认到它的,annotate/featureRecords.ts 的 markedPlaces);blind 是其中
 * 盲看标记里的处数(被并的那一边:合并后照原样留着、从此没接上);pattern 是 pattern 定义里主动引用了它的处数(一处 = 一个
 * pattern 的定义;被并的那一边合并后换成留下那个的名字)。
 */
import { editableRecords, recordWriteOps, undoToTextOps, type Touched, type ToTextPlace } from './atomToText'
import { recordMentionLines } from './exits'
import { markedPlaces, markedWordsOf, nameTakenByOther } from './featureRecords'
import { changedLines, swappedPlaces, swappedRecords } from './featureRename'
import { mentions, trimName } from './mentions'
import {
  baseOf, boxValue, featureUsage, featureValue, findBox, isBlindMark, mergePlan, patternLines, unmergedBox,
  type AnnFeature, type AnnLine, type AnnMergeText, type AnnOp, type AnnRead, type AnnState, type MergeChange,
} from './model'

/** 预览一边的数(见模块说明)。 */
export interface MergeSide { box: number; attr: number; marked: number; blind: number; pattern: number }

/** 一次合并(见模块说明「一次合并的记录」)。 */
export interface MergeRecord {
  from: AnnFeature
  into: string
  changes: MergeChange[]
  box: number
  attr: number
  places: ToTextPlace[]
}

/** 盲看标记里主动引用了 fid 的处数(一处 = 一条盲看标记;退出的不算;照名字历史认出的旧名也算)。 */
function blindPlaces(r: AnnRead, fid: string): number {
  let n = 0
  for (const c of r.state.charts) {
    for (const f of c.feedback ?? []) {
      if (!isBlindMark(f)) continue
      const hit = recordMentionLines(f).some(m => mentions(m.body, 'feedback', r.state.features,
        { exits: m.exits, history: r.name_history?.by_name }).some(x => x.state === 'marked' && x.fids.includes(fid)))
      if (hit) n++
    }
  }
  return n
}

/** 把 from 并进 into 之前,两边各自的数(见模块说明)。 */
export function mergeSides(r: AnnRead, from: string, into: string): { from: MergeSide; into: MergeSide } {
  const usage = featureUsage(r.state)
  const marked = markedPlaces(r, ['feedback', 'sample'])
  const pattern = markedPlaces(r, ['pattern_definition'])
  const side = (fid: string): MergeSide => ({
    box: usage.get(fid)?.box ?? 0, attr: usage.get(fid)?.attr ?? 0, marked: marked.get(fid) ?? 0, blind: blindPlaces(r, fid),
    pattern: pattern.get(fid) ?? 0,
  })
  return { from: side(from), into: side(into) }
}

/** 合并要换的主动引用的字:主动引用了 from 的各种字,去掉别的特征(含 into)现在还叫着的。 */
function mergedWords(r: AnnRead, from: string): string[] {
  const kept = new Set(r.state.features.filter(f => f.id !== from).map(f => trimName(f.name)))
  return markedWordsOf(r, [from]).filter(w => !kept.has(w))
}

/** 两个特征都在、不是同一个时,给出它们;否则为 null。 */
function pair(s: AnnState, from: string, into: string): { f: AnnFeature; t: AnnFeature } | null {
  const f = s.features.find(x => x.id === from)
  const t = s.features.find(x => x.id === into)
  return f && t && from !== into ? { f, t } : null
}

/** 能改的各条记录合并后的样子(拷贝上改,changed 标出改了的):主动引用 from 的字换成 to。 */
const mergedRecords = (r: AnnRead, from: string, to: string): Map<string, Touched> =>
  swappedRecords(r, mergedWords(r, from), to)

/** 把 from 并进 into 这一批的写操作(在 r 上算;见模块说明)。两个不都在、或是同一个时不写。 */
export function mergeOps(r: AnnRead, from: string, into: string): AnnOp[] {
  const p = pair(r.state, from, into)
  if (!p) return []
  const plan = mergePlan(r.state, from, into)
  return [
    ...plan.changes.map(c => ({ kind: 'box' as const, id: c.after.id, base: baseOf(r, 'box', c.after.id),
                                value: boxValue(c.symbol, c.after) })),
    ...recordWriteOps(r, mergedRecords(r, from, trimName(p.t.name)).values()),
    { kind: 'feature', id: from, base: baseOf(r, 'feature', from), value: null },
  ]
}

/** 框改前改后的几条 → 当特征、当属性各改了几个框。 */
const boxCounts = (fid: string, changes: readonly MergeChange[]) => ({
  box: changes.filter(c => c.before.feature === fid).length,
  attr: changes.filter(c => !!c.before.attrs && fid in c.before.attrs).length,
})

/** 当场合并的记录(点 merge 那一刻按 r 算;见模块说明)。两个不都在、或是同一个时为 null。 */
export function mergeRecordOf(r: AnnRead, from: string, into: string): MergeRecord | null {
  const p = pair(r.state, from, into)
  if (!p) return null
  const changes = mergePlan(r.state, from, into).changes
  const places = swappedPlaces(editableRecords(r.state), mergedRecords(r, from, trimName(p.t.name)))
  return { from: { ...p.f }, into, changes, ...boxCounts(from, changes), places }
}

/** 合并那一批里一条记录改前或改后的各行:反馈、样本是 lines,pattern 是定义的各行(patternLines)。 */
const textLines = (t: AnnMergeText, side: 'before' | 'after'): readonly AnnLine[] =>
  (t.kind === 'pattern' ? patternLines(t[side]) : t[side].lines ?? [])

/** 读结果里还能拆回的合并(后端认出的,按合并的先后;见模块说明)。原话那一项收反馈、样本与 pattern 定义的。 */
export function mergeRecords(r: AnnRead): MergeRecord[] {
  return (r.merges ?? []).map((m) => {
    const changes = m.boxes.map(b => ({ symbol: b.before.symbol, before: b.before, after: b.after }))
    const places: ToTextPlace[] = []
    for (const t of m.texts ?? []) {
      const lines = changedLines(textLines(t, 'before'), textLines(t, 'after'))
      if (lines.length) places.push({ kind: t.kind, id: t.id, lines })
    }
    return { from: m.feature, into: m.into, changes, ...boxCounts(m.feature.id, changes), places }
  })
}

/** 拆回会不会弄出两个同名的特征:被并的特征原来的名字眼下已被别的特征叫着(那时拆回、撤销点不了)。 */
export const unmergeBlocked = (state: AnnState, rec: MergeRecord): boolean =>
  nameTakenByOther(state, rec.from.id, rec.from.name)

/** 拆回一次合并的写操作(在 r 上算;见模块说明)。unmergeBlocked 时不写。 */
export function unmergeOps(r: AnnRead, rec: MergeRecord): AnnOp[] {
  if (unmergeBlocked(r.state, rec)) return []
  const ops: AnnOp[] = []
  if (!r.state.features.some(f => f.id === rec.from.id)) {
    ops.push({ kind: 'feature', id: rec.from.id, base: baseOf(r, 'feature', rec.from.id), value: featureValue(rec.from) })
  }
  for (const c of rec.changes) {
    const hit = findBox(r.state, c.after.id)
    const next = hit ? unmergedBox(c, hit.box, rec.from.id, rec.into) : null
    if (hit && next) ops.push({ kind: 'box', id: next.id, base: baseOf(r, 'box', next.id), value: boxValue(hit.chart.symbol, next) })
  }
  return [...ops, ...undoToTextOps(r, { atom: trimName(rec.from.name), places: rec.places })]
}
