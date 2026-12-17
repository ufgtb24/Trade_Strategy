/**
 * 特征记录与原话里的主动引用(规格 `.scratch/feature-unification/spec.md` 第 4、5 节):纯函数,不碰网络和界面。
 * 保存在 stores/annotation.ts,按钮在 components/FeaturesPanel.vue、components/FeedbackPage.vue,升级时的提示在
 * 页头通知区的 same_name(components/NoticeDetail.vue)。
 *
 * 带原话的记录(textRecords):反馈(含盲看标记)、样本、pattern 定义里带引用的各行(definition_lines)。一处主动引用
 * 算不算、指哪个特征,一律照认引用的规则(annotate/mentions.ts);退掉的(行里的 {exit}、记录上的 note_exits)不算。
 *
 * 保存时补建(backfillNames、backfillOps):页面每次保存,把「被主动引用、却没有特征记录」的说法各建一条只有名字的特征,
 * 和那次保存同一批。一个说法(主动引用的字)建不建,看它的名字:
 * - 有特征现在叫它:不建(同名就是同一个特征);
 * - 还在的特征改名前叫过它(名字历史 name_history.features 里没删的那些的 former_names,加上这一批里改了名的):不建,
 *   照名字历史认;
 * - 只被已删的特征叫过(名字历史里已删的,加上这一批里删掉的):这次保存里亲手新标的照建(是一个新特征),已经存着的
 *   不建、显示没接上;「新标」= 这一批改到的某条记录里,这个说法的主动引用比改之前多;
 * - 都不是:建。
 * 字首尾带空白的主动引用永远接不上特征(认引用的规则拿它的字原样比去掉首尾空白的名字),不建。名字按在记录里第一次
 * 出现的先后排。补建只认存在特征上的东西,原话一个字不动。
 *
 * 写下定义就建(definitionTarget;规格 `.scratch/def-nearby-gray-disabled/spec.md` 第三节、D13):在原话编辑器的定义面板里
 * 给一处还没有特征记录的引用写下定义,写下的那一刻(离开那一格)就建出这个特征,带名字和定义(stores/annotation.ts 的
 * writeDefinition),和这条记录存不存无关:之后取消这条记录,特征和定义都还在;之后保存这条记录,补建看到已有这个名字,
 * 不再另建。只标了名字、没写定义的,照旧等保存时补建。写到哪个特征照上面同一套看名字的判据。
 *
 * 主动引用了一个特征的处数(markedPlaces):照认引用的规则(带名字历史),一处 = 一条记录,盲看标记里的也算。特征页的
 * merge 看它:有主动引用的特征先不能并(并了原话里的字还写着被并掉的名字,拆不回)。
 *
 * 主动引用了某几个特征的字(markedWordsOf、toTextWords):现在的名字和照名字历史认到它们的旧名,侧栏特征组的
 * `all to text` 照它们退回。
 *
 * 名字被再用(reusedNames;规格同上第 6 节「名字被再用时让它看得见」):别的特征(还在的、已删的)以前叫过、眼下没有特征
 * 叫的名字,各有几处主动引用写着它(一处 = 一条记录;盲看标记里的也算,退出的不算)。新建或改名成这样一个名字时,这几处
 * 就算到它上面(现在的名字优先),页面先告知、不拦。
 *
 * 升级时的同名(upgradeSameName):旧版里标的原子和某个已有特征同名时,这几处算到了那个特征上。存储里分不出哪处是
 * 旧版标的,只能在这个浏览器第一次读到时数一遍(记号在 stores/annotation.ts);「已有特征」只算有框、属性或定义的,
 * 只有名字的那些多半是补建出来的。
 *
 * 空着的特征与特征页的分段(usedBy、featureSegment、canDelete;规格同上第 5、8 节):一个特征用在哪,看五样——
 * 框、属性(框上记了 true 或 false 的)、定义、主动引用(同 markedPlaces)、对到 node(哪个 app 的 mapping 写了它的
 * 编号,mappedFeatures)。五样都没有的是空着的,只有它能删(删的动作在 stores/annotation.ts 的 deleteFeature)。自动匹配
 * 不算在内:字和名字一样、没标的那几处,删了之后不再算它。mapping 还没读到,或有一个 app 的 mapping 读不出(带着问题、
 * 一个特征编号都没读出来)时,说不清对没对到 node,先不能删。
 * 特征页按用在哪分三段:有框或属性的(box_attr);没有框和属性、但别的几样还用着的(words);空着的(empty),排最后。
 * 每个特征恰好落一段;能删的只在 empty 段。
 */
import { recordMentionLines } from './exits'
import { mentions, trimName, type MentionKind } from './mentions'
import {
  applyOps, featureUsage, featureValue, newId, baseOf,
  type AnnFeature, type AnnLine, type AnnOp, type AnnRead, type AnnState, type NoteExit,
} from './model'

/** 一条带原话的记录:认它的键(种类:编号,pattern 用名字)、记录种类、各行或旧写法的 note、文字之外的退出。 */
interface TextRec {
  key: string
  kind: MentionKind
  rec: { lines?: readonly AnnLine[]; note?: string; note_exits?: readonly NoteExit[] }
}

/** 状态里全部带原话的记录(反馈含盲看标记、样本、带引用的 pattern 定义),按标注里的先后。 */
function textRecords(state: AnnState): TextRec[] {
  const out: TextRec[] = []
  for (const c of state.charts) {
    for (const f of c.feedback ?? []) out.push({ key: `feedback:${f.id}`, kind: 'feedback', rec: f })
    for (const s of c.samples) out.push({ key: `sample:${s.id}`, kind: 'sample', rec: s })
  }
  for (const p of state.patterns) {
    if (p.definition_lines) out.push({ key: `pattern:${p.name}`, kind: 'pattern_definition', rec: { lines: p.definition_lines } })
  }
  return out
}

/** 一条记录里算数的主动引用(没退出的),按出现的先后;features、history 照认引用的规则给(不给时只看字)。 */
function markedIn(t: TextRec, features: readonly AnnFeature[] = [],
                  history?: Readonly<Record<string, readonly string[]>>) {
  return recordMentionLines(t.rec).flatMap(m =>
    mentions(m.body, t.kind, features, { exits: m.exits, history }).filter(x => x.state === 'marked'))
}

/** 一条记录里算数的主动引用的字,按出现的先后,重复的照列。 */
const markedWords = (t: TextRec): string[] => markedIn(t).map(x => x.text)

const countOf = (words: readonly string[]) => {
  const out = new Map<string, number>()
  for (const w of words) out.set(w, (out.get(w) ?? 0) + 1)
  return out
}

/** 只用到状态与名字历史的那几个函数要的读结果(手拼的读结果只带这两样也行)。 */
export type NamesRead = Pick<AnnRead, 'state' | 'name_history'>

/**
 * 名字的三种来历(都去掉首尾空白):current 是 after 里的特征现在的名字;alive 是还在的特征改名前叫过的(名字历史里
 * 没删的,加上 before → after 之间改了名的旧名);dead 是已删的特征叫过的(名字历史里已删的,加上 before → after 之间
 * 删掉的那些的名字)。名字历史里标着已删、after 里却还在的(拆回合并放回来的)算还在。
 */
function nameSets(before: NamesRead, after: AnnState): { current: Set<string>; alive: Set<string>; dead: Set<string> } {
  const current = new Set(after.features.map(f => trimName(f.name)).filter(Boolean))
  const alive = new Set<string>()
  const dead = new Set<string>()
  const afterById = new Map(after.features.map(f => [f.id, f]))
  for (const h of before.name_history?.features ?? []) {
    for (const n of h.former_names) (afterById.has(h.id) ? alive : dead).add(trimName(n))
  }
  for (const f of before.state.features) {
    const a = afterById.get(f.id)
    const n = trimName(f.name)
    if (!a) dead.add(n)
    else if (trimName(a.name) !== n) alive.add(n)
  }
  return { current, alive, dead }
}

/**
 * 这一批(ops,套在 before 上)保存时要补建的名字(规则见模块说明),按第一次出现的先后、不重复。ops 为空时为空。
 */
export function backfillNames(before: AnnRead, ops: readonly AnnOp[]): string[] {
  if (!ops.length) return []
  const after = applyOps(before, ops).state
  const { current, alive, dead } = nameSets(before, after)
  const recs = textRecords(after)
  // 这一批改到的记录里多出来的主动引用(亲手新标的)
  const touched = new Set(ops.filter(op => op.kind === 'feedback' || op.kind === 'sample' || op.kind === 'pattern')
    .map(op => `${op.kind}:${op.id}`))
  const old = new Map(textRecords(before.state).filter(t => touched.has(t.key)).map(t => [t.key, countOf(markedWords(t))]))
  const fresh = new Set<string>()
  const out: string[] = []
  for (const t of recs) {
    const words = markedWords(t)
    if (touched.has(t.key)) {
      const was = old.get(t.key)
      for (const [w, n] of countOf(words)) if (n > (was?.get(w) ?? 0)) fresh.add(w)
    }
    for (const w of words) {
      if (!w || trimName(w) !== w || out.includes(w) || current.has(w) || alive.has(w)) continue
      if (dead.has(w) && !fresh.has(w)) continue
      out.push(w)
    }
  }
  return out
}

/**
 * 补建这一批的写操作:backfillNames 的名字依次用 seqs 里预留的序号建只有名字的特征(编号带 before 的机器名);
 * 名字比预留的序号多时,多出的留给下一次保存。
 */
export function backfillOps(before: AnnRead, ops: readonly AnnOp[], seqs: readonly number[]): AnnOp[] {
  if (!seqs.length) return []
  return backfillNames(before, ops).slice(0, seqs.length).map((name, i) => {
    const id = newId('w', before.state.machine, seqs[i])
    return { kind: 'feature' as const, id, base: null, value: featureValue({ id, name }) }
  })
}

/** 名字历史里给认引用用的那一份({旧名: [特征编号…]});没有为 undefined。 */
const historyOf = (r: AnnRead) => r.name_history?.by_name

/**
 * 每个特征被主动引用的处数(一处 = 一条记录,同一条里引用了几次算一处;盲看标记里的也算;退出的不算;照名字历史
 * 认出的旧名也算)。没被主动引用的特征不在里面。kinds 给了时只数这几种记录(反馈含盲看标记、样本、pattern 定义)。
 */
export function markedPlaces(r: AnnRead, kinds?: readonly MentionKind[]): Map<string, number> {
  const out = new Map<string, number>()
  const history = historyOf(r)
  for (const t of textRecords(r.state)) {
    if (kinds && !kinds.includes(t.kind)) continue
    const fids = new Set(markedIn(t, r.state.features, history).flatMap(x => x.fids))
    for (const id of fids) out.set(id, (out.get(id) ?? 0) + 1)
  }
  return out
}

/**
 * 一个主动引用的字指的特征:有特征现在叫它就是那些(两台机器各建了一条同名的,一起算);没有时照
 * 名字历史恰好指向一个还在的特征就是它;都没有为空。同认引用的规则。
 */
export function featuresOfWord(r: AnnRead, word: string): AnnFeature[] {
  const same = r.state.features.filter(f => trimName(f.name) === word)
  if (same.length) return same
  const ids = [...new Set(historyOf(r)?.[word] ?? [])]
  const hit = r.state.features.filter(f => ids.includes(f.id))
  return hit.length === 1 ? hit : []
}

/**
 * 原话里一处引用的字 word 在定义面板里写定义时写到哪(规格 `.scratch/def-nearby-gray-disabled/spec.md` D13,同保存时补建
 * 的判据,只看名字):
 * - 有特征现在叫它:那个特征(同名几条取写了定义的那条,同原话里画线取的那条);
 * - 它在 fresh 里(这份草稿里亲手标时选了另起新特征的名字,保存时也照它新建):新的,feature 为 null;
 * - 名字历史里它恰好指向一个还在的特征:那个特征(同认引用的规则);
 * - 名字历史里它指向不止一个还在的特征:认不准,为 null(保存时也不补建);
 * - 都不是(没被叫过,或只被已删的特征叫过):新的,feature 为 null,写下定义时建出的特征就叫这几个字。
 * 空串、首尾带空白的字(永远接不上特征)为 null。
 * @param history 名字历史({旧名: [特征编号…]},HintPool.history);不给时只看现在的名字
 */
export function definitionTarget(features: readonly AnnFeature[], word: string, fresh: ReadonlySet<string>,
                                 history?: Readonly<Record<string, readonly string[]>>): { feature: AnnFeature | null } | null {
  if (!word || trimName(word) !== word) return null
  const same = features.filter(f => trimName(f.name) === word)
  if (same.length) return { feature: same.find(f => f.definition?.trim()) ?? same[0] }
  if (fresh.has(word)) return { feature: null }
  const ids = new Set(history?.[word] ?? [])
  const alive = features.filter(f => ids.has(f.id))
  if (alive.length > 1) return null
  return { feature: alive[0] ?? null }
}

/**
 * 主动引用了这几个特征(fids,同名的几条)的字,按第一次出现的先后、不重复:现在的名字,和照名字历史认到它们的旧名
 * (同认引用的规则;退出的不算)。侧栏特征组的 `all to text` 照它们去退回(annotate/atomToText.ts)。
 */
export function markedWordsOf(r: AnnRead, fids: readonly string[]): string[] {
  const out: string[] = []
  for (const t of textRecords(r.state)) {
    for (const m of markedIn(t, r.state.features, historyOf(r))) {
      if (m.fids.some(id => fids.includes(id)) && !out.includes(m.text)) out.push(m.text)
    }
  }
  return out
}

/**
 * 侧栏一组的 `all to text` 要退回的字:组指着特征(fids)时是 markedWordsOf;组没接上特征时只有组上的字 name。
 */
export const toTextWords = (r: AnnRead, name: string, fids: readonly string[]): string[] =>
  (fids.length ? markedWordsOf(r, fids) : [name])

/**
 * 主动引用的字 word 能不能在没有特征时新建一个:没有特征现在叫它、也没有哪个特征(还在的、已删的)以前叫过它。
 * `all to text` 在这时连同关着的开关建一条(同保存时补建的条件,只是不看有没有剩下的主动引用)。
 */
export function wordIsNew(r: NamesRead, word: string): boolean {
  if (!word || trimName(word) !== word) return false
  const { current, alive, dead } = nameSets(r, r.state)
  return !current.has(word) && !alive.has(word) && !dead.has(word)
}

/**
 * 把这几个特征的自动匹配开或关(on 为 true 是打开:去掉 auto_match;false 是关上:写 auto_match: false)的写操作。
 * 已经是那样的、找不到的不写。打开时同名的几条(两台机器各建了一条)一起打开:同名的几条当一个特征,有一条关着
 * 这个名字就不算(认引用的规则)。
 */
export function autoMatchOps(r: AnnRead, fids: readonly string[], on: boolean): AnnOp[] {
  const pick = new Set(fids)
  if (on) {
    const names = new Set(r.state.features.filter(f => pick.has(f.id)).map(f => trimName(f.name)))
    for (const f of r.state.features) if (names.has(trimName(f.name))) pick.add(f.id)
  }
  const ops: AnnOp[] = []
  for (const f of r.state.features) {
    if (!pick.has(f.id) || (f.auto_match !== false) === on) continue
    const next: AnnFeature = { ...f }
    if (on) delete next.auto_match
    else next.auto_match = false
    ops.push({ kind: 'feature', id: f.id, base: baseOf(r, 'feature', f.id), value: featureValue(next) })
  }
  return ops
}

/**
 * 一个特征眼下被什么用着:box、attr 是用它的框数、把它记成属性的框数(featureUsage),definition 是有没有写定义,marked
 * 是主动引用了它的处数(markedPlaces),mapped 是有没有 app 的 mapping 写了它(说不清时为 null,见 mappedFeatures)。
 */
export interface UsedBy { box: number; attr: number; definition: boolean; marked: number; mapped: boolean | null }

/** 特征页的一段:box_attr 有框或属性;words 没有框和属性,但有主动引用、定义或对到 node;empty 空着(能删)。 */
export type FeatureSegment = 'box_attr' | 'words' | 'empty'

/**
 * 全部 app 的 mapping 里写了的特征编号。说不清时为 null:mappings 还没读到,或有一个 mapping 带着问题、一个特征编号
 * 都没读出来(文件读不出、features 写坏了;后端这时给空的 features,里面写着哪些特征看不到)。
 */
export function mappedFeatures(mappings: readonly { features: Readonly<Record<string, string>>; problem: string | null }[] | null):
  Set<string> | null {
  if (mappings === null) return null
  if (mappings.some(m => m.problem !== null && !Object.keys(m.features).length)) return null
  return new Set(mappings.flatMap(m => Object.keys(m.features)))
}

/** 读结果 r 里每个特征被什么用着(规则见模块说明「空着的特征与特征页的分段」);mapped 是 mappedFeatures 的结果。 */
export function usedBy(r: AnnRead, mapped: ReadonlySet<string> | null): Map<string, UsedBy> {
  const usage = featureUsage(r.state)
  const marked = markedPlaces(r)
  return new Map(r.state.features.map(f => [f.id, {
    box: usage.get(f.id)?.box ?? 0, attr: usage.get(f.id)?.attr ?? 0, definition: !!f.definition?.trim(),
    marked: marked.get(f.id) ?? 0, mapped: mapped === null ? null : mapped.has(f.id),
  }]))
}

/** 这个特征落在特征页的哪一段;说不清对没对到 node 时按没对到排(能不能删另看 canDelete)。 */
export function featureSegment(u: UsedBy): FeatureSegment {
  if (u.box || u.attr) return 'box_attr'
  return u.definition || u.marked || u.mapped ? 'words' : 'empty'
}

/** 能不能删:空着的,并且说得清没对到 node。 */
export const canDelete = (u: UsedBy): boolean => featureSegment(u) === 'empty' && u.mapped !== null

/** 除了编号 id 那条,还有没有特征现在叫 name(去掉首尾空白比):撤销删除时有就不放回,免得两条同名。 */
export const nameTakenByOther = (state: AnnState, id: string, name: string): boolean =>
  state.features.some(f => f.id !== id && trimName(f.name) === trimName(name))

/**
 * 名字被再用(见模块说明):别的特征以前叫过、眼下没有特征叫的名字 → 主动引用写着它的处数(没有为 0)。
 */
export function reusedNames(r: NamesRead): Map<string, number> {
  const current = new Set(r.state.features.map(f => trimName(f.name)))
  const out = new Map<string, number>()
  for (const h of r.name_history?.features ?? []) {
    for (const n of h.former_names) if (!current.has(trimName(n))) out.set(trimName(n), 0)
  }
  if (!out.size) return out
  for (const t of textRecords(r.state)) {
    for (const w of new Set(markedWords(t))) if (out.has(w)) out.set(w, out.get(w)! + 1)
  }
  return out
}

/** 升级时同名的一个特征:编号、名字、主动引用了它的处数。 */
export interface SameName { fid: string; name: string; places: number }

/**
 * 主动引用的字和一个已有特征(有框、属性或定义的)现在的名字一样的,各几处(一处 = 一条记录;退出的不算),按名字排。
 * 规则见模块说明「升级时的同名」。
 */
export function upgradeSameName(state: AnnState): SameName[] {
  const usage = featureUsage(state)
  const real = state.features.filter(f => {
    const u = usage.get(f.id)
    return !!f.definition?.trim() || (u?.box ?? 0) > 0 || (u?.attr ?? 0) > 0
  })
  const words = textRecords(state).map(t => new Set(markedWords(t)))
  const out: SameName[] = []
  for (const f of real) {
    const name = trimName(f.name)
    const places = words.filter(w => w.has(name)).length
    if (places) out.push({ fid: f.id, name, places })
  }
  return out.sort((a, b) => (a.name < b.name ? -1 : a.name > b.name ? 1 : 0))
}
