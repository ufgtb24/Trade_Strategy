/**
 * 对照窗(规格 `.scratch/feature-unification/spec.md` 第 8 节「对照窗、`places`、`locate`」,D3;词条见
 * path2_web/GLOSSARY.md「对照窗」):纯函数,不碰网络和界面。窗在 components/AtomPeek.vue(图在 components/PeekChart.vue,
 * option 在 render/peekChart.ts),开关、翻页与行情缓存在 stores/atomPeek.ts。
 *
 * 窗按特征翻。「这个特征」按名字认,和侧栏 `feedback` 页的特征组同一种认法(annotate/feedback.ts 的 mentionName):
 * 认出了特征的引用算那个特征现在的名字(两台机器各建了一条同名的算一个,写着旧名、照名字历史认到它的也算它),没接上
 * 特征的主动引用按它自己的字。哪一处引用了谁只用认引用的规则(annotate/mentions.ts,连同名字历史和退出:行里的
 * {exit} 与记录上的 note_exits,annotate/exits.ts 的 recordMentionLines)。
 *
 * 翻哪几处(peekPlaces):全部反馈(他自己挑的、题带出的作答、盲看标记)和全部样本(正、负)里,原话引用了这个特征的每一条
 * 记录算一处(同一条里引用了几次算一处),跨股票、跨 pattern;主动引用和自动匹配都算,退出的不算。peekCounts 数的就是
 * 这些处,和提示列表里这个特征的处数(annotate/hints.ts 的 buildHintPool)是同一批。另外,盲看标记里这个特征的引用全退了
 * 的也列进来、不算处数:盲看标记的原话在页面上只在这里看得到,它上面的退出也只能在这里恢复(规格第 4 节「退掉的在页面
 * 上看得出,能恢复」)。用户写的反馈、样本里退掉的不列,它们在原话编辑器里恢复。这个特征的框、pattern 定义、特征
 * 定义、框的 note 都不翻(D3)。次序:当前 pattern 的在前,再按股票、日期(起点;样本是样本日),最后按编号。
 *
 * 一处(PeekPlace)是一条记录的只读视图:种类(feedback 用户自己挑的反馈、asked 题带出的作答、blind 盲看标记、sample
 * 样本)、是不是他的反馈(annotate/model.ts 的 isOwnFeedback)、编号、股票、pattern、日期范围(样本是样本日那一天)、
 * 样本的正负、作答的答案、各行原话(直接引用状态里的,不复制;没带 lines 的旧写法按 note 的换行拆成只有字的几行,
 * 同 recordMentionLines)、盲看标记与旧写法记录上的 note_exits。placeOf 按编号重新从状态里取(窗里翻到的那条已删时
 * 为 null)。
 *
 * 窗里只讲这个特征:原话只取引用了它的那几行(peekLineNos;盲看标记另加它的引用退在那里的行),图上只标这几行指的
 * 范围(peekMarks),这条记录别的行、别的行首都不出现。
 *
 * 图上标什么(peekMarks):列出的每一行各取一级,不为它跑 app——
 * - 这一行声明了现象时段:标现象时段(到当天的画到这一处范围的末日);
 * - 没声明、行首挂了 node:每个 node 标一段,从它写下时存的各段(seen,常是一批候选)里最早的起点到最晚的终点;
 *   没存下段的 node 不算;
 * - 都没有:标这条记录的日期范围(样本是样本日那一天),几行都落到这一级也只标一次。
 * 所以每一处至少有一个标记。每个标记带行号(从 0 起;记录范围那一级没有)。
 *
 * 默认图窗(peekWindow):这一处的日期范围、上面那些标记,从最早到最晚,两边各留 max(PEEK_PAD, 这一截一半) 根 K 线;
 * 一根都不在图上时为 null(调用方按全图画)。
 *
 * 原话一行切成几段(peekLineSegs):普通字、主动引用、自动匹配上的字、退出,照认引用的规则认(哪个特征的都画)。盲看标记
 * 的原话在页面上只在这里出现,所以它的逐处退出与恢复也在这里(规格第 4 节「`to text` 管这一处」;盲看标记创建后只有
 * note_exits 能增删):主动引用、自动匹配上的字点了退出,退出点了恢复(blindExitsToggled 给出点完之后的 note_exits)。
 * 别的几处的原话在面板里改,这里只读。
 */
import { endIndex, startIndex } from './boxGeometry'
import { toDayEnd } from './draftLines'
import { mentions, utf16Offsets, type Mention, type MentionKind } from './mentions'
import { exitsToggled, recordMentionLines } from './exits'
import { mentionName, type GroupRefs } from './feedback'
import { isBlindMark, isOwnFeedback, lineText, linesNote, type AnnFeature, type AnnLine, type AnnState, type NoteExit } from './model'

/** 一处的种类:feedback 用户自己挑的反馈(来源 picked)、asked 题带出的作答(他在答题那一块答「是 / 不是」,来源 asked)、
 *  blind 盲看标记(反馈那种记录、来源不是 picked、asked)、sample 样本。 */
export type PeekKind = 'feedback' | 'asked' | 'blind' | 'sample'

/** 一处:见模块说明。 */
export interface PeekPlace {
  kind: PeekKind
  /** 是不是他的反馈(isOwnFeedback:他自己挑的,与答「不是」的作答;侧栏列它、有状态);盲看标记、答「是」的作答、样本不是 */
  own: boolean
  id: string
  symbol: string
  pattern: string | null
  start: string
  end: string
  /** 样本的正负;反馈没有 */
  judgment?: 'pos' | 'neg'
  /** 题带出的作答的答案(pos 答「是」、neg 答「不是」);只有 asked 有 */
  answer?: 'pos' | 'neg'
  lines: readonly AnnLine[]
  /** 文字之外的退出(盲看标记的;别的几处的退出在行里) */
  note_exits?: readonly NoteExit[]
}

/** 图上的一个标记是哪一级:stretch 现象时段、node 行首 node 写下时存的范围、range 这条记录的日期范围。 */
export type PeekMarkKind = 'stretch' | 'node' | 'range'

/** 图上的一个标记:哪一级、node 名(只有 node 那一级有)、所在的行(从 0 起;range 为 null)、起止、到不到当天。 */
export interface PeekMark { kind: PeekMarkKind; node: string | null; line: number | null; start: string; end: string; toDay: boolean }

/** 默认图窗两边至少留几根 K 线(待验证)。 */
export const PEEK_PAD = 30

/** 认引用要的:特征清单(带定义,画线分实虚要它)与名字历史({旧名: [特征编号…]});读结果里取用 annotate/feedback.ts
 *  的 groupRefsOf。 */
export interface PeekRefs extends GroupRefs { features: readonly AnnFeature[] }

/** 没带 lines 的旧写法:按 note 的换行拆成只有字的几行(同 annotate/exits.ts 的 recordMentionLines)。 */
const noteLines = (note: string | undefined): AnnLine[] => (note ? note.split('\n').map(t => ({ body: t ? [t] : [] })) : [])

/** 状态里的全部反馈与样本,摊成一处一处(不管引用了哪个特征)。 */
function allPlaces(state: AnnState): PeekPlace[] {
  const out: PeekPlace[] = []
  for (const c of state.charts) {
    for (const f of c.feedback ?? []) {
      const kind: PeekKind = isBlindMark(f) ? 'blind' : f.source === 'asked' ? 'asked' : 'feedback'
      const p: PeekPlace = { kind, own: isOwnFeedback(f), id: f.id, symbol: c.symbol, pattern: f.pattern, start: f.start,
                             end: f.end, lines: f.lines ?? noteLines(f.note) }
      if (kind === 'asked') p.answer = f.answer === 'pos' ? 'pos' : 'neg'
      if (f.note_exits) p.note_exits = f.note_exits
      out.push(p)
    }
    for (const s of c.samples) {
      const p: PeekPlace = { kind: 'sample', own: false, id: s.id, symbol: c.symbol, pattern: s.pattern, start: s.date, end: s.date,
                             judgment: s.judgment, lines: s.lines ?? noteLines(s.note) }
      if (s.note_exits) p.note_exits = s.note_exits
      out.push(p)
    }
  }
  return out
}

/** 认引用的记录种类:反馈、作答与盲看标记是 feedback,样本是 sample。 */
const kindOf = (p: Pick<PeekPlace, 'kind'>): MentionKind => (p.kind === 'sample' ? 'sample' : 'feedback')

/** 这一处逐行认出的引用(认引用的规则,行里的退出与 note_exits 一起算,带名字历史)。 */
function lineMentions(p: Pick<PeekPlace, 'kind' | 'lines' | 'note_exits'>, refs: GroupRefs): Mention[][] {
  return recordMentionLines(p).map(m => mentions(m.body, kindOf(p), refs.features, { exits: m.exits, history: refs.history }))
}

/** 这一处里引用了特征 name 的行(counted)与它的引用退在那里的行(exited)的行号(从 0 起,升序)。 */
function linesOf(p: Pick<PeekPlace, 'kind' | 'lines' | 'note_exits'>, name: string,
                 refs: GroupRefs): { counted: number[]; exited: number[] } {
  const counted: number[] = []
  const exited: number[] = []
  lineMentions(p, refs).forEach((ms, k) => {
    const mine = ms.filter(m => mentionName(refs, m) === name)
    if (mine.some(m => m.state !== 'exited')) counted.push(k)
    if (mine.some(m => m.state === 'exited')) exited.push(k)
  })
  return { counted, exited }
}

/** 这一处算不算特征 name 的一处(原话里有一处没退出的引用指向它)。 */
export const mentionsFeature = (p: Pick<PeekPlace, 'kind' | 'lines' | 'note_exits'>, name: string, refs: GroupRefs): boolean =>
  linesOf(p, name, refs).counted.length > 0

/**
 * 这一处在特征 name 的窗里列哪几行(从 0 起,升序):引用了它的行;盲看标记另加它的引用退在那里的行(在窗里恢复)。
 */
export function peekLineNos(p: Pick<PeekPlace, 'kind' | 'lines' | 'note_exits'>, name: string, refs: GroupRefs): number[] {
  const { counted, exited } = linesOf(p, name, refs)
  return p.kind === 'blind' ? [...new Set([...counted, ...exited])].sort((a, b) => a - b) : counted
}

const cmp = (a: string, b: string): number => (a < b ? -1 : a > b ? 1 : 0)

/**
 * 特征 name 的窗里翻的各处,按次序排好(见模块说明):引用了它的各处,加上盲看标记里它的引用全退了的那几处。
 * @param state 标注状态
 * @param refs 认引用要的特征清单与名字历史
 * @param name 特征的名字(mentionName 认出的)
 * @param pattern 当前 pattern(它的排在前面;null 为 unsorted)
 */
export function peekPlaces(state: AnnState, refs: GroupRefs, name: string, pattern: string | null): PeekPlace[] {
  const first = (p: PeekPlace) => (p.pattern === pattern ? 0 : 1)
  return allPlaces(state).filter(p => peekLineNos(p, name, refs).length > 0)
    .sort((a, b) => first(a) - first(b) || cmp(a.symbol, b.symbol) || cmp(a.start, b.start) || cmp(a.end, b.end)
      || cmp(a.id, b.id))
}

/** 各个特征(按 mentionName 认出的名字)被引用的处数(peekPlaces 里算处数的那些;盲看标记里全退了的不算)。 */
export function peekCounts(state: AnnState, refs: GroupRefs): Map<string, number> {
  const out = new Map<string, number>()
  for (const p of allPlaces(state)) {
    const names = new Set(lineMentions(p, refs).flat().filter(m => m.state !== 'exited').map(m => mentionName(refs, m)))
    for (const n of names) out.set(n, (out.get(n) ?? 0) + 1)
  }
  return out
}

/** 编号为 id 的那条反馈或样本(找不到为 null:已删)。 */
export function placeOf(state: AnnState, id: string): PeekPlace | null {
  return allPlaces(state).find(p => p.id === id) ?? null
}

/**
 * 这一处图上要标的范围(见模块说明):列出的每一行,现象时段 → 行首各 node 的范围 → 这条记录的日期范围。
 * @param lineNos 窗里列出的行(peekLineNos)
 */
export function peekMarks(p: Pick<PeekPlace, 'lines' | 'start' | 'end'>, lineNos: readonly number[]): PeekMark[] {
  const out: PeekMark[] = []
  let bare = false
  for (const k of lineNos) {
    const l = p.lines[k]
    const stretch = l.stretch
    if (stretch) {
      const toDay = 'to_day' in stretch
      out.push({ kind: 'stretch', node: null, line: k, start: stretch.start, end: toDay ? toDayEnd(stretch.start, p.end) : stretch.end,
                 toDay })
      continue
    }
    const nodes = (l.nodes ?? []).filter(b => b.seen.length)
    if (!nodes.length) { bare = true; continue }
    for (const b of nodes) {
      const start = b.seen.reduce((m, [s]) => (s < m ? s : m), b.seen[0][0])
      const end = b.seen.reduce((m, [, e]) => (e > m ? e : m), b.seen[0][1])
      out.push({ kind: 'node', node: b.node, line: k, start, end, toDay: false })
    }
  }
  if (bare || !out.length) out.push({ kind: 'range', node: null, line: null, start: p.start, end: p.end, toDay: false })
  return out
}

/**
 * 这一处的默认图窗(dataZoom 起止百分比,同 annotate/viewWindow.ts 的 zoomForWindow 的算法):日期范围与各标记从最早到
 * 最晚,两边各留 max(PEEK_PAD, 这一截的一半) 根 K 线,夹在图的两头之内。一根都不在图上时为 null。
 * @param dates 图上全部 K 线的日期(升序)
 * @param marks 图上要标的范围(peekMarks)
 */
export function peekWindow(dates: readonly string[], p: Pick<PeekPlace, 'start' | 'end'>,
                           marks: readonly PeekMark[]): { start: number; end: number } | null {
  const n = dates.length
  if (!n) return null
  const days = [p.start, p.end, ...marks.flatMap(s => [s.start, s.end])]
  const lo = days.reduce((a, b) => (b < a ? b : a)), hi = days.reduce((a, b) => (b > a ? b : a))
  if (hi < dates[0] || lo > dates[n - 1]) return null
  const i0 = startIndex(dates, lo), i1 = endIndex(dates, hi)
  if (i1 < i0) return null
  const pad = Math.max(PEEK_PAD, Math.round((i1 - i0 + 1) / 2))
  const a = Math.max(0, i0 - pad), b = Math.min(n - 1, i1 + pad)
  return { start: (a / n) * 100, end: ((b + 1) / n) * 100 }
}

/**
 * 对照窗里一行原话的一段:普通字(text)、主动引用(atom)、自动匹配上的字(auto_matched)、退出(exit);s、e 是这一段在
 * 这条记录整段原话(各行连起来)里的位置(JS 下标);defined 是这一处指的特征写没写定义(自动匹配上的字按它画实线或
 * 虚线);click 为真的能点(盲看标记上的各处引用与退出)。主动引用另带 link(认引用的规则认出的:现在的名字 current、
 * 照名字历史认到的旧名 former、没接上 unlinked)与 name(接上了时那个特征现在的名字)。
 */
export interface PeekSeg {
  text: string; kind: 'text' | 'atom' | 'auto_matched' | 'exit'; s: number; e: number; defined: boolean; click: boolean
  link?: 'current' | 'former' | 'unlinked'; name?: string
}

/**
 * 这一处第 k 行原话切成的各段(见 PeekSeg;规则见模块说明):按认引用的规则(连同名字历史、行里的退出与 note_exits)
 * 认出主动引用(接没接上特征都算)、自动匹配、退出,哪个特征的都切出来;只有盲看标记上的能点。
 * @param refs 认引用要的特征清单(标注里的全部特征)与名字历史
 */
export function peekLineSegs(p: Pick<PeekPlace, 'kind' | 'lines' | 'note_exits'>, k: number, refs: PeekRefs): PeekSeg[] {
  const line = p.lines[k]
  if (!line) return []
  const offset = p.lines.slice(0, k).reduce((n, l) => n + lineText(l).length + 1, 0)
  const m = recordMentionLines(p)[k]
  const text = lineText(line)
  const u = utf16Offsets(text)
  const byId = new Map(refs.features.map(f => [f.id, f]))
  const click = p.kind === 'blind'
  const out: PeekSeg[] = []
  let at = 0
  const plain = (to: number) => {
    if (to > at) out.push({ text: text.slice(at, to), kind: 'text', s: offset + at, e: offset + to, defined: false, click: false })
  }
  for (const x of mentions(m.body, kindOf(p), refs.features, { exits: m.exits, history: refs.history })) {
    const s = u[x.s], e = u[x.e]
    plain(s)
    const seg: PeekSeg = { text: text.slice(s, e), kind: x.state === 'marked' ? 'atom' : x.state === 'exited' ? 'exit' : 'auto_matched',
                           s: offset + s, e: offset + e, defined: x.fids.some(id => !!byId.get(id)?.definition?.trim()), click }
    if (x.state === 'marked') {
      seg.link = x.link
      if (x.fids.length) seg.name = mentionName(refs, x)
    }
    out.push(seg)
    at = e
  }
  plain(text.length)
  return out
}

/**
 * 盲看标记上点了一段之后的 note_exits:点的是退出就恢复(拿掉对到这一段上的各项),点的是主动引用、自动匹配上的字就
 * 退出(清单末尾加一项)。别的项原样留着;返回新的一份(annotate/exits.ts 的 exitsToggled,对的是各行连起来的 note)。
 */
export function blindExitsToggled(p: Pick<PeekPlace, 'lines' | 'note_exits'>, seg: Pick<PeekSeg, 'kind' | 's' | 'e'>): NoteExit[] {
  return exitsToggled(linesNote(p.lines), p.note_exits, seg)
}
