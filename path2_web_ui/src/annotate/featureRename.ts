/**
 * 特征改名一次改全(规格 `.scratch/feature-unification/spec.md` 第 6 节「改名一次改全」「只换主动引用里面的字」「改名前
 * 报两个数」):纯函数,不碰网络和界面。确认那一块在 components/FeatureRename.vue(名字加定义的那一块与侧栏特征组组头的 `rename`
 * 共用),保存与撤销在 stores/annotation.ts 的 renameFeature、undoToText。
 *
 * 一批里改(renameOps):
 * - 特征记录的名字;框和属性按编号指着它,不用改;
 * - 能改的记录(用户自己挑的、带 lines 的反馈,不分 pattern;带 lines 的样本;写了定义的 pattern;annotate/atomToText.ts 的
 *   editableRecords)原话里主动引用它的字换成新名字。「主动引用它的字」照认引用的规则(annotate/featureRecords.ts 的
 *   markedWordsOf):现在的名字,和照名字历史认到它的旧名;退出的不算(存下的是 {exit},不是主动引用)。反馈的 note、样本的
 *   note、pattern 定义的纯文字跟着重连;共享的一行各处同批改,改完仍一样。
 * - 不动:主动引用外面的字、没标的同样的字(pattern 定义里没标的也是)、特征定义、框的 note、盲看标记(创建后不能改;它们
 *   里面写着旧名的主动引用之后照名字历史认到这个特征)。
 * - 同名的几条(两台机器各建了一条同名的):改的是这一条;那个名字别的特征还叫着,写着它的主动引用照旧指着那一条,不换。
 *
 * 先把能标的标上(markFirst):没标、写着现在的名字、眼下自动匹配上它的那几处(认引用的规则:长名字盖住的、退出的、
 * 自动匹配关着时都不算),在能改的记录里的,同一批先标成主动引用,再随改名一起换成新名字。标不了的(盲看标记、特征定义、
 * 框的 note、不带 lines 的旧写法记录)不动。
 *
 * 改名前报的数(renameCounts;一处 = 一处引用,同一条记录里写了几次算几处,同会话那边报改名「换了几处」):
 * - feedback、samples、pattern_definition:会换的(能改的反馈、样本、pattern 定义里主动引用它的字;先标上时连同标上的);
 * - blind_kept:盲看标记里主动引用它的,不动;
 * - unmarked:没标、写着现在的名字、眼下自动匹配上它的,改名后不再算引用它(五种文字、全部 pattern;先标上时只剩标不了的);
 * - fixed:unmarked 里标不了的;markable:能先标上的(不随 markFirst 变)。
 * 开着的草稿(反馈面板、样本 note 与 pattern 定义没存的改动)另算(规格 `.scratch/feature-edit-complete/spec.md` D5):对着一条
 * 存下记录的草稿,那条记录在这里不数(renameCounts 的 drafted),换成草稿里的(annotate/draftRename.ts 的 draftCounts,
 * stores/annotation.ts 的 renameCountsOf 合起来)。改名时这几份草稿里主动引用它的字同样换成新名字(annotate/draftRename.ts)。
 *
 * 新名字(renameProblem):去掉首尾空白(认引用比名字的那一组字,annotate/mentions.ts 的 trimName)后不能为空、不能含
 * 换行;和别的特征现在的名字一样时拦住(name_taken;改成已有的名字是合并,annotate/featureMerge.ts);和原来一样时
 * 什么都不做(same)。
 *
 * 写着旧名的主动引用一键换成现名(规格同一 spec 第 6 节「写着旧名的残留主动引用照改名记录认」,D14;按钮是侧栏特征组
 * 组头、特征页的 `to current`,保存与撤销在 stores/annotation.ts 的 toCurrentName、undoToText):
 * - 旧名的字(formerWords):主动引用里照名字历史认到这个特征、字又不是它现在名字的那些;
 * - 一批(currentNameOps)只换能改的记录(含 pattern 定义)里的这些字,换成现在的名字;盲看标记改不了,照原样留着、照旧认到它;
 * - 处数(formerPlaces;一处 = 一条记录,一个 pattern 的定义算一处):能换的(editable)、盲看标记里的(blind);
 * - 「最近一次」的记录(currentNameRecord):ToTextRecord 带 to(现在的名字)、former(标出是这一种);atom 是换掉的旧名,
 *   几个旧名用「、」连起来。撤销同改名,换回原话、不动特征名。
 * 换字的那一步(swappedRecords)合并也用。
 */
import { sameBody } from './atomText'
import { editableRecords, recordWriteOps, type ToTextPlace, type ToTextRecord, type Touched } from './atomToText'
import { recordMentionLines } from './exits'
import { markedWordsOf, nameTakenByOther } from './featureRecords'
import { mentions, trimName, type Mention, type MentionKind } from './mentions'
import {
  baseOf, copyBody, definitionEditable, featureValue, isAtomPart, isBlindMark, partText,
  type AnnBodyPart, type AnnFeature, type AnnLine, type AnnOp, type AnnRead, type AnnState, type NoteExit,
} from './model'

/** 改名前报的数(见模块说明)。 */
export interface RenameCounts {
  feedback: number; samples: number; pattern_definition: number; blind_kept: number; unmarked: number; fixed: number; markable: number
}

/** 新名字不能用的原因:empty 空的(或含换行),same 和原来一样,name_taken 别的特征现在叫它。 */
export type RenameProblem = 'empty' | 'same' | 'name_taken'

/** 一条带文字的记录:记录种类、能不能在这里改(能改的记录)、文字(lines 或 note)与文字之外的退出、定义的主人。 */
interface TextRec {
  key: string
  kind: MentionKind
  bucket: 'feedback' | 'samples' | 'pattern_definition' | 'blind' | 'other'
  editable: boolean
  rec: { lines?: readonly AnnLine[]; note?: string; note_exits?: readonly NoteExit[] }
  owner?: string
}

/** 五种文字的全部记录(全部 pattern):反馈(含盲看标记)、样本、pattern 定义、特征定义、框的 note。 */
function textRecords(state: AnnState): TextRec[] {
  const out: TextRec[] = []
  for (const c of state.charts) {
    for (const f of c.feedback ?? []) {
      const picked = !isBlindMark(f)
      out.push({ key: `feedback:${f.id}`, kind: 'feedback', bucket: picked ? 'feedback' : 'blind', editable: picked && !!f.lines,
                 rec: f })
    }
    for (const s of c.samples) out.push({ key: `sample:${s.id}`, kind: 'sample', bucket: 'samples', editable: !!s.lines, rec: s })
    for (const b of c.boxes) {
      if (b.note) out.push({ key: `box:${b.id}`, kind: 'box_note', bucket: 'other', editable: false, rec: { note: b.note } })
    }
  }
  for (const p of state.patterns) {
    const rec = p.definition_lines ? { lines: p.definition_lines as AnnLine[] } : { note: p.definition }
    if (rec.lines || rec.note) {
      out.push({ key: `pattern:${p.name}`, kind: 'pattern_definition', bucket: 'pattern_definition', editable: definitionEditable(p),
                 rec })
    }
  }
  for (const f of state.features) {
    if (f.definition) {
      out.push({ key: `feature:${f.id}`, kind: 'feature_definition', bucket: 'other', editable: false, owner: f.id,
                 rec: { note: f.definition, note_exits: f.definition_exits } })
    }
  }
  return out
}

/** 能改的记录的种类 → 认引用的记录种类(pattern 改的是它的定义)。 */
const mentionKindOf = (k: Touched['kind']): MentionKind => (k === 'pattern' ? 'pattern_definition' : k)

/** 别的特征现在的名字(去掉首尾空白):这些字改名后照旧有特征叫,写着它们的不换、不算断开。 */
const keptNames = (state: AnnState, fid: string): Set<string> =>
  new Set(state.features.filter(f => f.id !== fid).map(f => trimName(f.name)))

/** 改名要换的主动引用的字:主动引用了这个特征的各种字(现在的名字、旧名),去掉别的特征现在还叫着的。 */
const renamedWords = (r: AnnRead, fid: string): string[] => {
  const kept = keptNames(r.state, fid)
  return markedWordsOf(r, [fid]).filter(w => !kept.has(w))
}

/** 一处自动匹配上这个特征、改名后不再算它的:自动匹配、指着它、那个名字别的特征不叫。 */
const breaks = (m: Mention, fid: string, kept: ReadonlySet<string>) =>
  m.state === 'auto_matched' && m.fids.includes(fid) && !kept.has(m.text)

/** 一条记录逐行认出的各处引用(带名字历史、文字之外的退出)。 */
function lineMentions(r: AnnRead, t: Pick<TextRec, 'kind' | 'rec' | 'owner'>): Mention[][] {
  return recordMentionLines(t.rec).map(m => mentions(m.body, t.kind, r.state.features,
                                                     { owner: t.owner, exits: m.exits, history: r.name_history?.by_name }))
}

/** 新名字 typed 能不能用(规则见模块说明);能用为 null。 */
export function renameProblem(state: AnnState, fid: string, typed: string): RenameProblem | null {
  const to = trimName(typed)
  if (!to || /[\r\n]/.test(to)) return 'empty'
  const f = state.features.find(x => x.id === fid)
  if (f && trimName(f.name) === to) return 'same'
  return nameTakenByOther(state, fid, to) ? 'name_taken' : null
}

/** 要改名的特征与整理好的新名字;特征不在、新名字不能用(renameProblem)时为 null。 */
function target(r: AnnRead, fid: string, typed: string): { f: AnnFeature; to: string } | null {
  const f = r.state.features.find(x => x.id === fid)
  return f && !renameProblem(r.state, fid, typed) ? { f, to: trimName(typed) } : null
}

/**
 * 改名前报的数(见模块说明);markFirst 为真时按先把能标的标上算。drafted 是有开着的草稿的记录(`feedback:<编号>`、
 * `sample:<编号>`、`pattern:<名字>`):这几条不在这里数,由调用方换成草稿里的数(annotate/draftRename.ts 的 draftCounts;
 * 规格 `.scratch/feature-edit-complete/spec.md` D5)。
 */
export function renameCounts(r: AnnRead, fid: string, markFirst: boolean,
                             drafted: ReadonlySet<string> = new Set()): RenameCounts {
  const out: RenameCounts = { feedback: 0, samples: 0, pattern_definition: 0, blind_kept: 0, unmarked: 0, fixed: 0, markable: 0 }
  if (!r.state.features.some(f => f.id === fid)) return out
  const kept = keptNames(r.state, fid)
  const words = new Set(renamedWords(r, fid))
  for (const t of textRecords(r.state)) {
    if (drafted.has(t.key)) continue
    for (const m of lineMentions(r, t).flat()) {
      if (m.state === 'marked' && m.fids.includes(fid) && words.has(m.text)) {
        if (t.bucket === 'blind') out.blind_kept++
        else if (t.editable && t.bucket !== 'other') out[t.bucket]++
      } else if (breaks(m, fid, kept)) {
        if (t.editable && t.bucket !== 'blind' && t.bucket !== 'other') {
          out.markable++
          if (markFirst) out[t.bucket]++
          else out.unmarked++
        } else {
          out.fixed++
          out.unmarked++
        }
      }
    }
  }
  return out
}

/**
 * 存下的原话(五种文字、全部 pattern)里有没有写着 word、又没接上任何特征的主动引用(没有特征现在叫它、名字历史也认不到
 * 恰好一个还在的特征):这样的说法早先存下了、却没建上特征记录,不能只换草稿里的字给它改名(规格
 * `.scratch/feature-edit-complete/spec.md` D6b)。
 */
export function unlinkedStored(r: AnnRead, word: string): boolean {
  return textRecords(r.state).some(t => lineMentions(r, t).flat()
    .some(m => m.state === 'marked' && m.text === word && m.fids.length === 0))
}

/**
 * 一行存下的原话改名后的样子:spans(按改之前的字数的 [起, 止),每处都在一个字串里;存下的原话相邻两个字串已并成一个)
 * 先标成字为 to 的主动引用,words 里的主动引用换成 to;别的主动引用、退出、普通的字照旧。返回新的一份。
 */
export function renamedBody(body: readonly AnnBodyPart[], words: readonly string[], to: string,
                            spans: readonly [number, number][]): AnnBodyPart[] {
  const out: AnnBodyPart[] = []
  let at = 0
  for (const part of copyBody(body)) {
    if (typeof part !== 'string') {
      out.push(isAtomPart(part) && words.includes(part.atom) ? { atom: to } : part)
      at += Array.from(partText(part)).length
      continue
    }
    const cs = Array.from(part)
    let from = 0
    for (const [s, e] of spans) {
      if (s < at || e > at + cs.length) continue
      if (s - at > from) out.push(cs.slice(from, s - at).join(''))
      out.push({ atom: to })
      from = e - at
    }
    if (from < cs.length) out.push(cs.slice(from).join(''))
    at += cs.length
  }
  return out
}

/** 能改的各条记录里写着 words 的主动引用换成 to 之后的样子(拷贝上改,changed 标出改了的);合并也用它。 */
export function swappedRecords(r: AnnRead, words: readonly string[], to: string): Map<string, Touched> {
  const all = editableRecords(r.state)
  if (!words.length) return all
  for (const t of all.values()) {
    t.lines.forEach((l, k) => {
      if (!l.body.some(x => isAtomPart(x) && words.includes(x.atom))) return
      t.lines[k] = { ...l, body: renamedBody(l.body, words, to, []) }
      t.changed = true
    })
  }
  return all
}

/** before 里的各条能改的记录到 after(swappedRecords 等的结果)里改了的那几行(撤销照它换回)。 */
export function swappedPlaces(before: ReadonlyMap<string, Touched>, after: ReadonlyMap<string, Touched>): ToTextPlace[] {
  const places: ToTextPlace[] = []
  for (const [key, rec] of after) {
    if (rec.changed) places.push({ kind: rec.kind, id: rec.id, lines: changedLines(before.get(key)!.lines, rec.lines) })
  }
  return places
}

/** 一条记录改前改后,原话变了的那几行(按行号对;改后多出的行不算)。 */
export function changedLines(before: readonly AnnLine[], after: readonly AnnLine[]): ToTextPlace['lines'] {
  return after.flatMap((l, k) => (before[k] && !sameBody(before[k].body, l.body)
    ? [{ k, before: copyBody(before[k].body), after: copyBody(l.body) }] : []))
}

/** 能改的各条记录改名后的样子(拷贝上改,changed 标出改了的;to、markFirst 见模块说明)。 */
function renamedRecords(r: AnnRead, fid: string, to: string, markFirst: boolean): Map<string, Touched> {
  const all = editableRecords(r.state)
  const words = renamedWords(r, fid)
  const kept = keptNames(r.state, fid)
  for (const t of all.values()) {
    const ms = markFirst ? lineMentions(r, { kind: mentionKindOf(t.kind), rec: { lines: t.lines } }) : []
    t.lines.forEach((l, k) => {
      const spans = (ms[k] ?? []).filter(m => breaks(m, fid, kept)).map(m => [m.s, m.e] as [number, number])
      if (!spans.length && !l.body.some(x => isAtomPart(x) && words.includes(x.atom))) return
      t.lines[k] = { ...l, body: renamedBody(l.body, words, to, spans) }
      t.changed = true
    })
  }
  return all
}

/**
 * 改名这一批的写操作(在 r 上算):特征记录的名字与能改的记录里主动引用它的字(markFirst 时连同先标上的)。特征不在、
 * 新名字不能用(renameProblem)时不写。
 */
export function renameOps(r: AnnRead, fid: string, typed: string, markFirst: boolean): AnnOp[] {
  const t = target(r, fid, typed)
  if (!t) return []
  return [{ kind: 'feature', id: fid, base: baseOf(r, 'feature', fid), value: featureValue({ ...t.f, name: t.to }) },
          ...recordWriteOps(r, renamedRecords(r, fid, t.to, markFirst).values())]
}

/**
 * 一次改名记下的「最近一次」(撤销照它换回;ToTextRecord 的写法):原来的名字、新名字、特征编号、改了哪几条记录的哪几行
 * (改前改后的原话),以及换了几处引用的字(n:各行改后比改前多出的写着新名字的主动引用,即 renameCounts 的
 * feedback + samples)。新名字不能用时为 null。
 */
export function renameRecord(r: AnnRead, fid: string, typed: string, markFirst: boolean): ToTextRecord | null {
  const t = target(r, fid, typed)
  if (!t) return null
  const places = swappedPlaces(editableRecords(r.state), renamedRecords(r, fid, t.to, markFirst))
  const named = (b: readonly AnnBodyPart[]) => b.filter(x => isAtomPart(x) && x.atom === t.to).length
  const n = places.reduce((a, p) => a + p.lines.reduce((m, x) => m + named(x.after) - named(x.before), 0), 0)
  return { atom: trimName(t.f.name), to: t.to, feature: fid, n, places }
}

/**
 * 撤销一次改名时把特征名改回的写操作:特征还在、眼下还叫新名字时改回原来的名字;已不叫新名字(之后又改过)时不改。
 * 原来的名字眼下已被别的特征叫着时(undoBlocked)整个撤销都不做,由调用方判。
 */
export function renameBackOps(r: AnnRead, rec: ToTextRecord): AnnOp[] {
  const f = rec.feature ? r.state.features.find(x => x.id === rec.feature) : undefined
  if (!f || rec.to === undefined || trimName(f.name) !== rec.to) return []
  return [{ kind: 'feature', id: f.id, base: baseOf(r, 'feature', f.id), value: featureValue({ ...f, name: rec.atom }) }]
}

/** 撤销这次改名会不会弄出两个同名的特征:原来的名字眼下已被别的特征叫着(那时撤销点不了)。不是改名为假。 */
export const undoBlocked = (state: AnnState, rec: ToTextRecord): boolean =>
  !!rec.feature && nameTakenByOther(state, rec.feature, rec.atom)

/** 主动引用里写着这个特征旧名的字(照名字历史认到它、字又不是它现在的名字),按第一次出现的先后、不重复。 */
export function formerWords(r: AnnRead, fid: string): string[] {
  const f = r.state.features.find(x => x.id === fid)
  return f ? markedWordsOf(r, [fid]).filter(w => w !== trimName(f.name)) : []
}

/** 写着这个特征旧名的主动引用在几处(一处 = 一条记录):editable 能换成现名的(能改的记录),blind 盲看标记里的。 */
export function formerPlaces(r: AnnRead, fid: string): { editable: number; blind: number } {
  const out = { editable: 0, blind: 0 }
  const words = new Set(formerWords(r, fid))
  if (!words.size) return out
  for (const t of textRecords(r.state)) {
    if (t.bucket === 'other' || (t.bucket !== 'blind' && !t.editable)) continue
    const hit = lineMentions(r, t).flat().some(m => m.state === 'marked' && m.fids.includes(fid) && words.has(m.text))
    if (hit) out[t.bucket === 'blind' ? 'blind' : 'editable']++
  }
  return out
}

/** 写着旧名的主动引用换成现名这一批的写操作(在 r 上算):能改的记录里旧名的字换成这个特征现在的名字。 */
export function currentNameOps(r: AnnRead, fid: string): AnnOp[] {
  const f = r.state.features.find(x => x.id === fid)
  return f ? recordWriteOps(r, swappedRecords(r, formerWords(r, fid), trimName(f.name)).values()) : []
}

/** 一次换成现名记下的「最近一次」(见模块说明);一处可换的都没有时为 null。 */
export function currentNameRecord(r: AnnRead, fid: string): ToTextRecord | null {
  const f = r.state.features.find(x => x.id === fid)
  const words = formerWords(r, fid)
  if (!f || !words.length) return null
  const places = swappedPlaces(editableRecords(r.state), swappedRecords(r, words, trimName(f.name)))
  return places.length ? { atom: words.join('、'), to: trimName(f.name), former: true, places } : null
}
