/**
 * 改名时开着的草稿跟着换(规格 `.scratch/feature-edit-complete/spec.md` 第一节,D1～D6;存下的记录怎么换见
 * annotate/featureRename.ts):纯函数,不碰网络和界面。哪几份草稿算开着、什么时候调这里,见 stores/annotation.ts 的
 * 「开着的草稿跟着改名」;原话编辑器里光标怎么跟着走见 components/LinesEditor.vue。
 *
 * 一份草稿(DraftText):记录种类、改的是哪条存下的记录(新建的为 null)、各行(annotate/draftLines.ts 的 DraftLine)、
 * 这份草稿里亲手标时选了另起新特征的名字(fresh)。
 *
 * 改名时一行怎么换(renameDraft):
 * - 这一行和它的来处一字不差(打开已存的那一行原来的样子 base,或整行挑来的那一条 pick;来处是这次改名改到的那一行,
 *   即改名记录 places 里 before 和它一样的那一行):照那一行改后的样子换(after),同存下的那份一模一样(连「先把能标的
 *   标上」标上的也一样)。共享的一行因此和别处仍一样,存的时候不会因为改名问 all / only this(D3)。
 * - 别的行(用户改过的、新写的):只换主动引用这个特征的字(D2),规则同存下的记录:现在的名字、照名字历史认到它的旧名
 *   换成新名字;别的特征现在还叫着的字、这份草稿里选了另起新特征的旧名(fresh,编辑器同样不把它认作旧名)不换;主动引用
 *   外面的字、没标的同样的字、退出的字不动;「先把能标的标上」不作用在这里(D5)。
 * - base、pick 里记着的来处跟着那一行改后的样子(存下的那份同一批也改了);不是这次改到的照旧。
 *
 * 撤销改名、或这次改名没保存成时换回(revertDraft):
 * - 这一行还是改后的样子(和来处那一行的 after 一样):换回 before;
 * - 别的行按一处一处的主动引用换回:写着新名字的主动引用换回原来的名字(主动引用里的字改不了,只能整删,所以还写着新名字
 *   的就是没动过的;改名之后新标的同名的也指着这个特征,一并换回,不然撤销后它们只能照名字历史认到它);用户之后改过的字、
 *   删掉的主动引用、退出的字不动(D4)。
 * - base、pick 还是那一行改后的样子的换回 before。
 *
 * 还没有特征记录的说法改名(renameUnrecordedDraft,D6):只换草稿里写着它、又没接上任何特征的主动引用(没有特征现在叫它、
 * 名字历史也认不到;或它在这份草稿的 fresh 里),fresh 里的这个名字拿掉;新名字是别的特征现在的名字(或照名字历史认得到)
 * 时,这几处就算到那个特征上,不另建。能不能改见 unrecordedProblem。
 *
 * 改名前报的数(draftCounts,D5):各份草稿里主动引用它的处数(一处 = 一处引用),按草稿种类归 feedback、samples、
 * pattern_definition;没标、自动匹配上它的另数(和来处一字不差的行能先标上,别的行不能);对着存下记录的草稿,那条记录的数
 * 整个换成草稿里的(annotate/featureRename.ts 的 renameCounts 跳过它)。
 *
 * 光标(caretMap):一行只是主动引用里的字换了(主动引用的个数、它们之间的普通字都没变)时,改之前的光标位置 → 改之后的:
 * 普通字里的照它在那一段里的位置,挨着主动引用两头的落在同一处主动引用的同一头;别的改动给 null。
 */
import { bodyOf, fromBody, sameBody, type AtomSpan } from './atomText'
import type { EditableKind, ToTextLine, ToTextRecord } from './atomToText'
import { withText, type DraftLine } from './draftLines'
import { bodyMarks } from './exits'
import { renamedBody } from './featureRename'
import type { LinePick } from './hints'
import { mentions, trimName, type MentionKind } from './mentions'
import { copyBody, isAtomPart, type AnnBodyPart, type AnnFeature, type AnnLine, type AnnRead } from './model'

/** 一份开着的草稿:记录种类(认引用用)、改的是哪条存下的记录(新建的为 null)、各行、选了另起新特征的名字。 */
export interface DraftText {
  kind: Extract<MentionKind, 'feedback' | 'sample' | 'pattern_definition'>
  record: { kind: EditableKind; id: string } | null
  lines: readonly DraftLine[]
  fresh?: readonly string[]
}

/** 一份草稿改完的样子:各行(没改的那几行是原来的对象)、fresh,changed 为真表示有一行变了。 */
export interface DraftChange { lines: DraftLine[]; fresh?: string[]; changed: boolean }

/** 一行草稿的原话(字、主动引用、退出连成存储的 body)。 */
const bodyOfLine = (l: DraftLine): AnnBodyPart[] => bodyOf(l.text, l.atoms, l.exits)

/** 一行换成 body 那样的字、主动引用、退出,别的键照旧。 */
function withBody(l: DraftLine, body: readonly AnnBodyPart[]): DraftLine {
  const t = fromBody(body)
  return withText(l, t.text, t.atoms, t.exits)
}

/** 一条记录被这次改名改到的那几行(改名记录的 places;找不到为空)。 */
function placeLines(rec: ToTextRecord, id: string, kind?: EditableKind): ToTextLine[] {
  return rec.places.filter(p => p.id === id && (!kind || p.kind === kind)).flatMap(p => p.lines)
}

/** 来处 body 在这次改名里换成了什么:dir 为 forward 时找 before 和它一样的那一行给 after,back 时反过来;没有为 null。 */
function moved(lines: readonly ToTextLine[], body: readonly AnnBodyPart[], dir: 'forward' | 'back'): AnnBodyPart[] | null {
  const hit = lines.find(x => sameBody(dir === 'forward' ? x.before : x.after, body))
  return hit ? copyBody(dir === 'forward' ? hit.after : hit.before) : null
}

/** 一行的两个来处(base、pick)在这次改名里各自换成的样子(没换为 null)。 */
function sourcesMoved(l: DraftLine, d: DraftText, rec: ToTextRecord, dir: 'forward' | 'back'):
  { base: AnnBodyPart[] | null; pick: AnnBodyPart[] | null } {
  const base = l.base && d.record ? moved(placeLines(rec, d.record.id, d.record.kind), l.base.body, dir) : null
  const pick = l.pick ? moved(placeLines(rec, l.pick.from), l.pick.body, dir) : null
  return { base, pick }
}

/** 一行换上来处改后的样子:base、pick 里的原话换成 body(其余键照旧,给新对象)。 */
function withSources(l: DraftLine, s: { base: AnnBodyPart[] | null; pick: AnnBodyPart[] | null }): DraftLine {
  const out: DraftLine = { ...l }
  if (s.base && l.base) out.base = { ...l.base, body: s.base } as AnnLine
  if (s.pick && l.pick) out.pick = { ...l.pick, body: s.pick } as LinePick
  return out
}

/** 这一行没改过时的来处 body:base(打开已存的)或 pick(整行挑来的;挑来的优先,它盖过了 base);都没有为 null。 */
const sourceBody = (l: DraftLine): readonly AnnBodyPart[] | null => l.pick?.body ?? l.base?.body ?? null

/**
 * 这份草稿里主动引用 fid 的字(认法同原话编辑器:认引用的规则,这份草稿 fresh 里的旧名不算;别的特征现在叫着的不算):
 * 按第一次出现的先后、不重复。
 */
export function draftWordsOf(d: DraftText, r: Pick<AnnRead, 'state' | 'name_history'>, fid: string): string[] {
  const fresh = new Set(d.fresh ?? [])
  const kept = new Set(r.state.features.filter(f => f.id !== fid).map(f => trimName(f.name)))
  const out: string[] = []
  for (const m of draftMentions(d, r.state.features, r.name_history?.by_name)) {
    if (m.state !== 'marked' || !m.fids.includes(fid) || kept.has(m.text)) continue
    if (m.link === 'former' && fresh.has(m.text)) continue
    if (!out.includes(m.text)) out.push(m.text)
  }
  return out
}

/** 一份草稿各行认出的引用(按行摊平)。 */
function draftMentions(d: DraftText, features: readonly AnnFeature[], history?: Readonly<Record<string, readonly string[]>>) {
  return d.lines.flatMap((l) => {
    const flat = bodyMarks(bodyOfLine(l))
    return mentions(flat.body, d.kind, features, { exits: flat.exits, history })
  })
}

/**
 * 改名时一份草稿换成什么样(规则见模块说明)。
 * @param d 草稿
 * @param r 改名之前的读结果(认这份草稿里哪些字指着 fid)
 * @param fid 改名的特征
 * @param rec 这次改名的记录(annotate/featureRename.ts 的 renameRecord:改了哪几条记录的哪几行、新名字 to)
 */
export function renameDraft(d: DraftText, r: Pick<AnnRead, 'state' | 'name_history'>, fid: string,
                            rec: ToTextRecord): DraftChange {
  const words = draftWordsOf(d, r, fid)
  const to = rec.to ?? ''
  return eachLine(d, rec, 'forward', (l, body, src) => {
    const from = sourceBody(l)
    const mirror = from && sameBody(body, from) ? (l.pick ? src.pick : src.base) : null
    return mirror ?? (words.length ? renamedBody(body, words, to, []) : body)
  })
}

/**
 * 撤销改名、或改名没保存成时,一份草稿换回什么样(规则见模块说明)。
 * @param d 草稿
 * @param rec 那次改名的记录(atom 是原来的名字,to 是新名字)
 */
export function revertDraft(d: DraftText, rec: ToTextRecord): DraftChange {
  const newWords = rec.to && !(d.fresh ?? []).includes(rec.to) ? [rec.to] : []
  return eachLine(d, rec, 'back', (l, body) => {
    const own = l.pick ? placeLines(rec, l.pick.from) : d.record ? placeLines(rec, d.record.id, d.record.kind) : []
    return moved(own, body, 'back') ?? (newWords.length ? renamedBody(body, newWords, rec.atom, []) : body)
  })
}

/** 逐行换:next 给出这一行的原话换成什么(拿到这一行、它现在的原话、来处在这次改名里换成的样子);来处一并换。
 *  没变的行留着原来的对象。 */
function eachLine(d: DraftText, rec: ToTextRecord, dir: 'forward' | 'back',
                  next: (l: DraftLine, body: AnnBodyPart[], src: ReturnType<typeof sourcesMoved>) => AnnBodyPart[]): DraftChange {
  let changed = false
  const lines = d.lines.map((l) => {
    const src = sourcesMoved(l, d, rec, dir)
    const body = bodyOfLine(l)
    const after = next(l, body, src)
    const same = sameBody(after, body)
    if (same && !src.base && !src.pick) return l
    changed = true
    return withSources(same ? l : withBody(l, after), src)
  })
  return d.fresh ? { lines, fresh: [...d.fresh], changed } : { lines, changed }
}

/** 给还没有特征记录的说法改名为什么不行(D6、D6b):empty 新名字是空的(或含换行);same 和原来一样;recorded 有特征
 *  现在叫它(走 stores/annotation.ts 的 renameFeature);stored 存下的原话里有写着它、却没接上任何特征的主动引用(先存一次
 *  那条记录、建出特征后再改);absent 开着的草稿里没有写着它、又没接上特征的主动引用。 */
export type UnrecordedProblem = 'empty' | 'same' | 'recorded' | 'stored' | 'absent'

/** 这份草稿里写着 name、又没接上任何特征的主动引用(没有特征现在叫它、名字历史认不到;或 name 在这份草稿的 fresh 里)
 *  有几处。 */
export function unrecordedIn(d: DraftText, r: Pick<AnnRead, 'state' | 'name_history'>, name: string): number {
  const fresh = (d.fresh ?? []).includes(name)
  return draftMentions(d, r.state.features, r.name_history?.by_name)
    .filter(m => m.state === 'marked' && m.text === name && (m.fids.length === 0 || (fresh && m.link === 'former'))).length
}

/**
 * 给还没有特征记录的说法 name 改名成 typed 行不行(见 UnrecordedProblem);行为 null。
 * @param r 当前显示的读结果
 * @param drafts 开着的各份草稿
 * @param storedUnlinked 存下的原话里写着 name、又没接上任何特征的主动引用有没有(D6b)
 */
export function unrecordedProblem(r: Pick<AnnRead, 'state' | 'name_history'>, drafts: readonly DraftText[], name: string,
                                  typed: string, storedUnlinked: boolean): UnrecordedProblem | null {
  const to = trimName(typed)
  if (!to || /[\r\n]/.test(to)) return 'empty'
  if (to === name) return 'same'
  return unrecordedOff(r, drafts, name, storedUnlinked)
}

/** 不看新名字就知道改不了的原因(recorded、stored、absent,见 UnrecordedProblem);改名按钮据此灰不灰。能改为 null。
 *  参数同 unrecordedProblem。 */
export function unrecordedOff(r: Pick<AnnRead, 'state' | 'name_history'>, drafts: readonly DraftText[], name: string,
                              storedUnlinked: boolean): Exclude<UnrecordedProblem, 'empty' | 'same'> | null {
  if (r.state.features.some(f => trimName(f.name) === name)) return 'recorded'
  if (storedUnlinked) return 'stored'
  return drafts.some(d => unrecordedIn(d, r, name) > 0) ? null : 'absent'
}

/** 给还没有特征记录的说法 name 改名成 to 时一份草稿换成什么样(规则见模块说明;能不能改由调用方先照 unrecordedProblem 判)。 */
export function renameUnrecordedDraft(d: DraftText, r: Pick<AnnRead, 'state' | 'name_history'>, name: string,
                                      to: string): DraftChange {
  const fresh = d.fresh ? d.fresh.filter(w => w !== name) : undefined
  if (!unrecordedIn(d, r, name)) return { lines: [...d.lines], fresh: d.fresh ? [...d.fresh] : undefined, changed: false }
  let changed = false
  const lines = d.lines.map((l) => {
    const body = bodyOfLine(l)
    if (!body.some(x => isAtomPart(x) && x.atom === name)) return l
    changed = true
    return withBody(l, renamedBody(body, [name], to, []))
  })
  return fresh ? { lines, fresh, changed } : { lines, changed }
}

/** 改名前报的数里草稿那一份(见 draftCounts)。 */
export interface DraftCounts { feedback: number; samples: number; pattern_definition: number; unmarked: number; markable: number }

/**
 * 改名前报的数里各份草稿那一份(D5;一处 = 一处引用):
 * - 主动引用它的,按草稿种类归 feedback、samples、pattern_definition;
 * - 没标、写着现在的名字、眼下自动匹配上它的:这一行和来处一字不差时(改名时照存下那一行改后的样子换,见 renameDraft)
 *   能先标上(markable),markFirst 为真时跟着换、算进对应那一项,不然算 unmarked;别的行里的算 unmarked(先标上不作用在
 *   草稿里,由用户自己标)。
 */
export function draftCounts(drafts: readonly DraftText[], r: Pick<AnnRead, 'state' | 'name_history'>, fid: string,
                            markFirst = false): DraftCounts {
  const out: DraftCounts = { feedback: 0, samples: 0, pattern_definition: 0, unmarked: 0, markable: 0 }
  const kept = new Set(r.state.features.filter(f => f.id !== fid).map(f => trimName(f.name)))
  const history = r.name_history?.by_name
  for (const d of drafts) {
    const bucket = d.kind === 'feedback' ? 'feedback' : d.kind === 'sample' ? 'samples' : 'pattern_definition'
    const words = new Set(draftWordsOf(d, r, fid))
    for (const l of d.lines) {
      const body = bodyOfLine(l)
      out[bucket] += body.filter(x => isAtomPart(x) && words.has(x.atom)).length
      const from = sourceBody(l)
      const follows = !!from && sameBody(body, from)
      const flat = bodyMarks(body)
      const auto = mentions(flat.body, d.kind, r.state.features, { exits: flat.exits, history })
        .filter(m => m.state === 'auto_matched' && m.fids.includes(fid) && !kept.has(m.text)).length
      if (follows) out.markable += auto
      if (follows && markFirst) out[bucket] += auto
      else out.unmarked += auto
    }
  }
  return out
}

/** 草稿换上改好的样子(各行、fresh;别的键照旧)。各宿主的 apply 用它。 */
export function withChange<T extends { lines: DraftLine[]; fresh?: string[] }>(d: T, c: DraftChange): T {
  return { ...d, lines: c.lines, ...(c.fresh ? { fresh: c.fresh } : {}) }
}

/** 一行按主动引用切开的普通字各段(主动引用的个数 + 1 段)。 */
function plainSegments(text: string, atoms: readonly AtomSpan[]): string[] {
  const out: string[] = []
  let at = 0
  for (const a of atoms) { out.push(text.slice(at, a.s)); at = a.e }
  out.push(text.slice(at))
  return out
}

/**
 * 一行只是主动引用里的字换了时,改之前的光标位置 → 改之后的(见模块说明);别的改动为 null。
 * @param prev 改之前的那一行
 * @param next 改之后的那一行
 */
export function caretMap(prev: Pick<DraftLine, 'text' | 'atoms'>, next: Pick<DraftLine, 'text' | 'atoms'>):
  ((pos: number) => number) | null {
  const pa = prev.atoms ?? [], na = next.atoms ?? []
  if (pa.length !== na.length) return null
  const ps = plainSegments(prev.text, pa), ns = plainSegments(next.text, na)
  if (ps.some((s, k) => s !== ns[k])) return null
  return (pos: number) => {
    let at = 0                                        // 第 k 段普通字在改之前的起点
    for (let k = 0; k < pa.length; k++) {
      if (pos <= pa[k].s) return (k ? na[k - 1].e : 0) + (pos - at)
      if (pos < pa[k].e) return na[k].e               // 落在主动引用中间(编辑器里吸到边上,到不了):放到它末尾
      at = pa[k].e
    }
    return (pa.length ? na[pa.length - 1].e : 0) + (pos - at)
  }
}
