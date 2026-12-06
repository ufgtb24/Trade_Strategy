/**
 * 原话编辑器的提示列表(原子反馈 spec 第 1 节「提示」、第 4 节「原子」「整行挑选在反馈之间是共享」「挑来时」):
 * 纯函数,不碰网络和界面。编辑器(components/LinesEditor.vue)按这里的规则弹出、筛、排;候选从标注的全部记录里取
 * (buildHintPool),由装编辑器的一方给。
 *
 * 候选三种:
 * - 原子(atom):全部记录(反馈、正样本、盲看记录,跨 pattern)的 lines 里出现过的原子,按字去重(原子的身份就是
 *   它的字,D12:原子库不另存);
 * - 特征(feature):词表里的全部特征;点它只插入它的名字(纯文字,D13),悬停写释义(定义的头一句)。用过它的一处 =
 *   一条记录的原话里引用了它(annotate/mentions.ts 认引用的规则:主动引用和自动匹配都算,退出的不算);
 * - 整行(line):写过的一行原话(连同原子),按共享认:带同一个共享标识 issue 的各行是一条,没带的一行自成一条;
 *   原话一字不差的几条只列处数多的那条。正在写的这条记录自己的行不列;只有一个原子的行不列(和那个原子重了)。
 *   挑来是共享还是复制:挑来的那一处是同一个 pattern 里用户自己挑的反馈才共享;正样本、盲看记录里的(D14)、别的
 *   pattern 的(issue 是对一个 app 挑出的毛病)只复制;挑到正样本、盲看里的一律复制(装编辑器的一方给 copyOnly)。
 * 「一处」是用过它的一条记录(同一条里用了几次算一处)。每处记下股票、pattern、日期范围、编号的序号(最近用过
 * 按它比,没有时间戳可用,同 annotate/feedback.ts 的 issueChoices)和用到它的那几行挂的 node。
 *
 * 什么时候列什么(hintsFor):
 * - 一行挂着 node、话还空着:列这些 node 下用过的原子(同 pattern 的在前,再是别的 pattern 上同名 node 的);
 * - 打了触发字 `[` 或 `【`(triggerQuery / triggerHints):不管这一行有没有字,列全部原子、再列全部特征(编辑器分两列画;
 *   不限条数,各自照下面的排法),触发字后面接着打的字拿来筛;挑了连触发字一起换成那个原子或那个特征的名字。两样都筛
 *   不中时不列;
 * - 在一行里敲字:先是整行,再是原子和特征。整行拿这一行的全部字去筛(挑了就把这一行整个换成那一行),最多 LINE_MAX
 *   条;原子和特征拿「正在打的那一段」去筛(hintQuery:从光标往回到最近的标点、空白、原子或行首)。筛 = 候选的字里
 *   一字不差地含着筛的字(英文不分大小写),只留筛中的,筛中的那一段加粗;名字就是这一段的特征不列(挑了字不变);
 * - 排(用户定的次序):按档(同 pattern 同 node 用过 → 同 pattern 别的 node → 其余),同档处数多的在前,处数一样时
 *   最近用过的在前(D1),最后按字;一共最多 HINT_MAX 条(D1 约 8 条)。
 *
 * 原话里的特征名(featureMarks):一行原话里引用了特征的各处(annotate/mentions.ts 认引用的规则,和会话认「被点名的
 * 特征」是同一条:主动引用接上了特征的,以及自动匹配上的;主动引用是边界,它里面套着的短名字不另算;只认现在的名字;
 * 退出的那几处不算,它们也是边界),编辑器照它在字底下画线——有定义的实线、没定义的虚线。
 *
 * 退出(annotate/exits.ts):行里的 {exit} 和记录上的 note_exits 一起算。用过特征的处数照认引用的规则,退出的不算;
 * 原子的处数照旧只数原话里的原子元素(行里的退出已不是原子;盲看标记上由 note_exits 退出的原子仍在它的原话里、照旧算
 * 一处,和对照窗 annotate/atomPeek.ts 翻的是同一批,在那里能恢复)。
 *
 * 别的股票的日期(foreignDates):整行挑来的一行里,和挑来那一处原话里一样的日期标出(要改这类日期就是
 * only this,D17),用户改动过的日期不再标。
 */
import { counted, mentions, trimName, utf16Offsets, type MentionKind } from './mentions'
import { copyBody, idSeq, isAtomPart, lineText, type AnnBodyPart, type AnnFeature, type AnnLine, type AnnState, type NoteExit } from './model'
import { bodyMarks, recordMentionLines, toCodePoints, type AtomBody, type Span } from './exits'

/** 一次最多列几条(D1,待验证)。 */
export const HINT_MAX = 8
/** 其中整行最多几条(待验证):整行拿整行的字去筛,短的字时会把原子挤出列表。 */
export const LINE_MAX = 3

/** 用过一条候选的一处:那条记录的编号、股票、pattern、日期范围、编号的序号,和用到它的那几行挂的 node。 */
export interface HintPlace {
  id: string
  symbol: string
  pattern: string | null
  start: string
  end: string
  seq: number
  nodes: string[]
}

/** 整行挑来要用的:共享标识(那一行还没和谁共享过时为 null)、挑来的那一处(记录编号与第几行,从 0 起)、
 *  能不能共享(那一处是用户自己挑的反馈才能;正样本、盲看记录里的行只能复制)、那一行行首挂的 node、原话。 */
export interface LinePick {
  issue: string | null
  from: string
  line: number
  share: boolean
  nodes: string[]
  body: AnnBodyPart[]
}

/** 一条候选(还没按这一行筛、排):种类、键、字、用过它的各处;特征另带定义,整行另带挑来要用的。 */
interface Entry {
  kind: 'atom' | 'feature' | 'line'
  key: string
  text: string
  places: HintPlace[]
  definition?: string | null
  line?: LinePick
}

/** 全部候选(buildHintPool 从标注状态里取);featureList 是认引用用的特征清单(同标注状态里的 features)。 */
export interface HintPool { atoms: Entry[]; features: Entry[]; lines: Entry[]; featureList: readonly AnnFeature[] }

/** 列表里的一条。match 是筛中的那一段在 text 里的 [起, 止)(没筛为 null);latest 是悬停里附的那一处(最近用过的)。 */
export interface HintItem {
  kind: 'atom' | 'feature' | 'line'
  key: string
  text: string
  places: number
  latest: HintPlace | null
  match: [number, number] | null
  definition?: string | null
  line?: LinePick
}

/** 列表的上下文:当前 pattern、这一行挂的 node、正在写的这条记录的编号(它自己的行不当整行候选);copyOnly 为真时
 *  挑来的整行一律复制(正样本、盲看里写,D14)。 */
export interface HintCtx { pattern: string | null; nodes: readonly string[]; selfId: string | null; copyOnly?: boolean }

/** 提示列表的来源(装原话编辑器的一方给):全部候选、当前 pattern、正在写的这条记录的编号;copyOnly 见 HintCtx;
 *  kind 是正在写的原话是哪种记录(认引用的记录种类,不给为 feedback)。 */
export interface HintSource { pool: HintPool; pattern: string | null; selfId: string | null; copyOnly?: boolean; kind?: MentionKind }
/** 一行里别的股票的日期从哪来:挑来的那一处的股票与原话(两边写法一样的日期标出)。 */
export interface ForeignSource { symbol: string; source: string }

/** 一处用过的 node 并进已有的那一处(同一条记录用了几次算一处)。 */
function addPlace(places: HintPlace[], p: HintPlace): void {
  const had = places.find(x => x.id === p.id)
  if (!had) { places.push({ ...p, nodes: [...p.nodes] }); return }
  for (const n of p.nodes) if (!had.nodes.includes(n)) had.nodes.push(n)
}

/** 一条记录:编号、种类、股票、pattern、日期范围、原话各行(新写法)或 note 与点出的 node(旧写法)、能不能共享行。 */
interface Rec {
  id: string
  kind: MentionKind
  symbol: string
  pattern: string | null
  start: string
  end: string
  lines?: readonly AnnLine[]
  note?: string
  note_exits?: readonly NoteExit[]
  nodes?: readonly string[]
  share: boolean
}

/** 标注状态里的全部反馈(含盲看记录)与正样本,摊成一样的形状(正样本的日期范围是样本日那一天)。 */
function recordsOf(state: AnnState): Rec[] {
  const out: Rec[] = []
  for (const c of state.charts) {
    for (const f of c.feedback ?? []) {
      out.push({ id: f.id, kind: 'feedback', symbol: c.symbol, pattern: f.pattern, start: f.start, end: f.end, lines: f.lines,
                 note: f.note, note_exits: f.note_exits, nodes: f.nodes, share: f.source === 'picked' })
    }
    for (const s of c.samples) {
      out.push({ id: s.id, kind: 'sample', symbol: c.symbol, pattern: s.pattern, start: s.date, end: s.date, lines: s.lines,
                 note: s.note, note_exits: s.note_exits, share: false })
    }
  }
  return out
}

const bodyKey = (body: readonly AnnBodyPart[]): string => JSON.stringify(body)
/** 一条记录当一处(用到它的那几行挂的 node 另给)。 */
const placeOf = (r: Rec, nodes: string[]): HintPlace =>
  ({ id: r.id, symbol: r.symbol, pattern: r.pattern, start: r.start, end: r.end, seq: idSeq(r.id), nodes })

/**
 * 从标注状态里取全部候选:原子(按字去重)、特征(词表全部,用过它 = 原话里引用了它,认法同画线的 featureMarks:
 * annotate/mentions.ts 的规则,主动引用和自动匹配都算、退出的不算)、整行(按共享认)。
 * 跨股票、跨 pattern;盲看记录和正样本也算。
 */
export function buildHintPool(state: AnnState): HintPool {
  const recs = recordsOf(state)
  const atoms = new Map<string, Entry>()
  const groups = new Map<string, { body: AnnBodyPart[]; issue: string | null; places: HintPlace[];
                                   members: { rec: Rec; line: number; from?: string; nodes: string[] }[] }>()
  for (const r of recs) {
    ;(r.lines ?? []).forEach((l, k) => {
      const nodes = (l.nodes ?? []).map(b => b.node)
      for (const e of l.body) {
        if (!isAtomPart(e)) continue
        const a = atoms.get(e.atom) ?? { kind: 'atom' as const, key: `atom:${e.atom}`, text: e.atom, places: [] }
        addPlace(a.places, placeOf(r, nodes))
        atoms.set(e.atom, a)
      }
      // 没字的行不当整行;只有一个原子的行也不当(和那个原子重了,挑原子就是)
      if (!lineText(l).trim() || (l.body.length === 1 && isAtomPart(l.body[0]))) return
      const issue = r.share && l.issue ? l.issue : null
      const key = issue ? `issue:${issue}` : `${r.id}#${k}`
      const g = groups.get(key) ?? { body: copyBody(l.body), issue,
                                     places: [], members: [] }
      addPlace(g.places, placeOf(r, nodes))
      g.members.push({ rec: r, line: k, from: l.from, nodes })
      groups.set(key, g)
    })
  }
  // 特征用过几处:和画线同一条认法(annotate/mentions.ts),有「平台交界放量」这个特征时,写它的那一处不给「放量」记;
  // 主动引用「持续放量」里的「放量」也不记;退出的那几处(行里的、note_exits 的)不记
  const fidsIn = (body: AtomBody, exits: readonly Span[], kind: MentionKind) =>
    new Set(mentions(body, kind, state.features, { exits }).filter(counted).flatMap(m => m.fids))
  const usedAt = new Map<string, HintPlace[]>()
  const use = (fids: Set<string>, place: () => HintPlace) => {
    for (const id of fids) addPlace(usedAt.get(id) ?? usedAt.set(id, []).get(id)!, place())
  }
  for (const r of recs) {
    for (const m of recordMentionLines(r)) {
      use(fidsIn(m.body, m.exits, r.kind), () => placeOf(r, m.line ? (m.line.nodes ?? []).map(b => b.node) : [...(r.nodes ?? [])]))
    }
  }
  const features: Entry[] = state.features.map(f =>
    ({ kind: 'feature' as const, key: `feature:${f.id}`, text: f.name, places: [...(usedAt.get(f.id) ?? [])],
       definition: f.definition ?? null }))
  // 整行:一字不差的几条只留处数多的(一样多留最近用过的)
  const byBody = new Map<string, Entry>()
  for (const [key, g] of groups) {
    // 挑来的那一处:最早写下这一行的(没有 from 的里序号最小的;都有 from 时取序号最小的)
    const src = [...g.members].sort((a, b) => Number(!!a.from) - Number(!!b.from) || idSeq(a.rec.id) - idSeq(b.rec.id))[0]
    const e: Entry = {
      kind: 'line', key: `line:${key}`, text: lineText(g), places: g.places,
      line: { issue: g.issue, from: src.rec.id, line: src.line, share: g.members.some(m => m.rec.share),
              nodes: src.nodes, body: g.body },
    }
    const bk = bodyKey(g.body)
    const had = byBody.get(bk)
    if (!had || e.places.length > had.places.length
        || (e.places.length === had.places.length && latestSeq(e) > latestSeq(had))) byBody.set(bk, e)
  }
  return { atoms: [...atoms.values()], features, lines: [...byBody.values()], featureList: state.features }
}

const latestSeq = (e: Entry): number => Math.max(0, ...e.places.map(p => p.seq))
/** 最近用过的那一处(序号最大;一样大按编号)。 */
function latestOf(places: readonly HintPlace[]): HintPlace | null {
  let best: HintPlace | null = null
  for (const p of places) if (!best || p.seq > best.seq || (p.seq === best.seq && p.id > best.id)) best = p
  return best
}

/** 档:0 同 pattern 上在这一行挂的 node 下用过;1 同 pattern 上用过;2 其余。 */
function tierOf(e: Entry, ctx: HintCtx): 0 | 1 | 2 {
  const same = e.places.filter(p => p.pattern === ctx.pattern)
  if (same.some(p => p.nodes.some(n => ctx.nodes.includes(n)))) return 0
  return same.length ? 1 : 2
}

/** 正在打的那一段:从光标往回到最近的标点、空白、原子末尾或行首(D1 一带的默认,待验证)。 */
const BREAK = /[\s,.;:!?()[\]{}<>"'`~|/\\\-—…、，。；：？！（）【】「」『』《》〈〉“”‘’·]/

/**
 * 这一行里光标前正在打的那一段:start 是它的起点,q 是它的字(空串即光标前没有在打的字)。
 * @param text 这一行的字
 * @param atoms 这一行的原子区间
 * @param caret 光标
 */
export function hintQuery(text: string, atoms: readonly { s: number; e: number }[], caret: number): { start: number; q: string } {
  let start = 0
  for (const a of atoms) if (a.e <= caret && a.e > start) start = a.e
  for (let k = caret - 1; k >= start; k--) {
    if (BREAK.test(text[k])) { start = k + 1; break }
  }
  return { start, q: text.slice(start, caret) }
}

/** 触发字:打了它就列全部原子(半角 `[`、全角 `【`,中文输入法下也打得出)。 */
export const TRIGGERS = '[【'

/**
 * 光标前是不是「触发字 + 接着打的字」:是就返回触发字的位置 start(挑了从这里换到光标)和它后面的字 q(拿来筛,
 * 刚打完触发字时为空串);不是为 null。触发字后面打了标点、空白,或隔着原子,就不算了。
 * @param text 这一行的字
 * @param atoms 这一行的原子区间
 * @param caret 光标
 */
export function triggerQuery(text: string, atoms: readonly { s: number; e: number }[], caret: number): { start: number; q: string } | null {
  const { start, q } = hintQuery(text, atoms, caret)
  const at = start - 1
  if (at < 0 || !TRIGGERS.includes(text[at]) || atoms.some(a => a.s <= at && at < a.e)) return null
  return { start: at, q }
}

/** 候选的字里筛的字在哪(不分大小写);不含为 null。 */
function find(text: string, q: string): [number, number] | null {
  const at = text.toLowerCase().indexOf(q.toLowerCase())
  return at < 0 ? null : [at, at + q.length]
}

const cmpText = (a: string, b: string): number => (a < b ? -1 : a > b ? 1 : 0)

/** 同一组里的先后(用户定的次序):按档、处数(多的在前)、最近用过(D1)、字。 */
function rank(list: { e: Entry; tier: number; match: [number, number] | null }[]) {
  return list.sort((a, b) => a.tier - b.tier || b.e.places.length - a.e.places.length || latestSeq(b.e) - latestSeq(a.e)
    || cmpText(a.e.text, b.e.text))
}

/** 列表里的一条;整行的共享只在挑来的那一处和当前 pattern 相同、又不是只复制的地方时成立(别的 pattern 的只复制)。 */
const toItem = (ctx: HintCtx) => ({ e, match }: { e: Entry; match: [number, number] | null }): HintItem => {
  const it: HintItem = { kind: e.kind, key: e.key, text: e.text, places: e.places.length, latest: latestOf(e.places), match }
  if (e.kind === 'feature') it.definition = e.definition ?? null
  if (e.line) {
    const src = e.places.find(p => p.id === e.line!.from)
    it.line = { ...e.line, share: e.line.share && !ctx.copyOnly && src?.pattern === ctx.pattern }
  }
  return it
}

/**
 * 一行挂着 node、话还空着时列的:这些 node 下用过的原子(同 pattern 的在前,再是别的 pattern 上同名 node 的),
 * 同档处数多的在前、一样多时最近用过的在前;最多 HINT_MAX 条。没有挂 node 时为空。
 */
export function nodeHints(pool: HintPool, ctx: HintCtx): HintItem[] {
  if (!ctx.nodes.length) return []
  const on = (p: HintPlace) => p.nodes.some(n => ctx.nodes.includes(n))
  const list = pool.atoms.filter(e => e.places.some(on))
    .map(e => ({ e, tier: e.places.some(p => on(p) && p.pattern === ctx.pattern) ? 0 : 1, match: null }))
  return rank(list).slice(0, HINT_MAX).map(toItem(ctx))
}

/**
 * 在一行里敲字时列的(规则见模块说明):整行拿这一行的全部字 whole 去筛(为 null 时不列整行),原子和特征拿 q 去筛;
 * 都筛不中为空。
 * @param whole 这一行的全部字(装编辑器的一方不接整行时给 null)
 * @param q 正在打的那一段(hintQuery)
 */
export function typedHints(pool: HintPool, ctx: HintCtx, whole: string | null, q: string): HintItem[] {
  const all = whole?.trim() ?? ''
  const lines = all
    ? rank(pool.lines.filter(e => !e.places.every(p => p.id === ctx.selfId))
      .map(e => ({ e, tier: tierOf(e, ctx), match: find(e.text, all) })).filter(x => x.match))
      .slice(0, LINE_MAX)
    : []
  // 名字和正在打的那一段一字不差的特征不列:挑了字不变,白白吃掉一下 Enter
  const same = (e: Entry) => e.kind === 'feature' && e.text.toLowerCase() === q.toLowerCase()
  const rest = q
    ? rank([...pool.atoms, ...pool.features].filter(e => !same(e)).map(e => ({ e, tier: tierOf(e, ctx), match: find(e.text, q) }))
      .filter(x => x.match))
    : []
  return [...lines, ...rest].slice(0, HINT_MAX).map(toItem(ctx))
}

/**
 * 打了触发字时列的:先全部原子、再全部特征(编辑器分两列画),q 不空时各自只留字里含着 q 的(筛中的那一段加粗);
 * 两样各自按档、处数、最近用过、字排,不限条数(列表自己滚动)。
 * @param q 触发字后面接着打的字(triggerQuery;空串即全列)
 */
export function triggerHints(pool: HintPool, ctx: HintCtx, q: string): HintItem[] {
  const pickFrom = (es: readonly Entry[]) => rank(es.map(e => ({ e, tier: tierOf(e, ctx), match: q ? find(e.text, q) : null }))
    .filter(x => !q || x.match)).map(toItem(ctx))
  return [...pickFrom(pool.atoms), ...pickFrom(pool.features)]
}

/** 原话里的一处特征名:[s, e) 是它在这一行里的位置,name 是对上的名字,definition 是那个特征的定义(没写为 null),
 *  state 是主动引用(marked)还是自动匹配(auto_matched)。 */
export interface FeatureMark { s: number; e: number; name: string; definition: string | null; state: 'marked' | 'auto_matched' }

/**
 * 一行原话里引用了特征的各处(规则见模块说明「原话里的特征名」;认法是 annotate/mentions.ts 的 mentions,这里只把
 * 算数的那几处——主动引用接上了特征的、自动匹配上的——换成画线要的样子)。[s, e) 换成这一行的字(JS 字串)里的位置;
 * name 是那个特征现在的名字,几个特征同名时取有定义的那个的定义。
 * @param body 这一行原话(字串、原子与退出交替;编辑时由 annotate/atomText.ts 的 bodyOf 从字与原子、退出区间拼出),
 *   行里的退出不算、也是边界
 * @param features 认引用用的特征清单(HintPool.featureList)
 * @param kind 这一行写在哪种记录里(不给为 feedback)
 * @param outside 这一行上另外退出的各处(JS 下标;盲看标记的 note_exits 对到这一行上的,annotate/exits.ts 的
 *   exitSpans);不给为没有
 */
export function featureMarks(body: readonly AnnBodyPart[], features: readonly AnnFeature[],
                             kind: MentionKind = 'feedback', outside: readonly Span[] = []): FeatureMark[] {
  const m0 = bodyMarks(body)
  const at = utf16Offsets(m0.text)
  const byId = new Map(features.map(f => [f.id, f]))
  const exits = [...m0.exits, ...toCodePoints(m0.text, outside)]
  return mentions(m0.body, kind, features, { exits }).filter(counted).map((m) => {
    const fs = m.fids.map(id => byId.get(id)!)
    const f = fs.find(x => x.definition?.trim()) ?? fs[0]
    return { s: at[m.s], e: at[m.e], name: trimName(f.name), definition: f.definition?.trim() ? f.definition! : null,
             state: m.state === 'marked' ? 'marked' : 'auto_matched' }
  })
}

/** 一条候选的字按筛中的那一段切开(加粗那一段)。 */
export function matchParts(it: Pick<HintItem, 'text' | 'match'>): { text: string; bold: boolean }[] {
  if (!it.match) return [{ text: it.text, bold: false }]
  const [s, e] = it.match
  return [{ text: it.text.slice(0, s), bold: false }, { text: it.text.slice(s, e), bold: true },
          { text: it.text.slice(e), bold: false }].filter(p => p.text)
}

/** 特征的释义:定义的头一句(第一行);没有定义为 null。 */
export function glossOf(definition: string | null | undefined): string | null {
  const first = (definition ?? '').split('\n').map(s => s.trim()).find(s => s)
  return first ?? null
}

// ── 原话里的日期 ──

/** 认作日期的写法:2024-07-25、07-25、7/25、7月25日(待验证)。前后不能紧挨着数字。 */
const DATE_RE = /(?<![\d])(\d{4}-\d{1,2}-\d{1,2}|\d{1,2}-\d{1,2}|\d{1,2}\/\d{1,2}|\d{1,2}月\d{1,2}日?)(?![\d])/g

/** 一段字里的日期:各自的 [起, 止) 与字。 */
export function datesIn(text: string): { s: number; e: number; text: string }[] {
  return [...text.matchAll(DATE_RE)].map(m => ({ s: m.index!, e: m.index! + m[0].length, text: m[0] }))
}

/**
 * 挑来的一行里还带着的别的股票的日期:text 里和挑来那一处原话 source 里写法一样的日期(用户改过的就不再算)。
 */
export function foreignDates(text: string, source: string): { s: number; e: number; text: string }[] {
  const theirs = new Set(datesIn(source).map(d => d.text))
  return datesIn(text).filter(d => theirs.has(d.text))
}
