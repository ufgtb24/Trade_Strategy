/**
 * 同原子的对照窗(原子反馈 spec 第 1 节「对照窗」、第 4 节「原子」:同一个原子 = 同一件事):纯函数,不碰网络和界面。
 * 窗在 components/AtomPeek.vue(图在 components/PeekChart.vue,option 在 render/peekChart.ts),开关、翻页与行情缓存在
 * stores/atomPeek.ts。原子的身份就是它的字(D12:原子库不另存),「这个原子」就是原话里字为它的那些原子。
 *
 * 翻哪几处(peekPlaces):用到这个原子的每一条记录算一处(同一条里用了几次算一处),跨股票、跨 pattern——全部反馈
 * (用户自己挑的 feedback、盲看标记)和全部样本(正、负)。和提示列表里这个原子的处数(annotate/hints.ts 的
 * buildHintPool)数的是同一批,所以编辑器工具行 `places n` 的 n 就是窗里能翻的处数。次序:当前 pattern 的在前,
 * 再按股票、日期(起点;样本是样本日),最后按编号。
 *
 * 一处(PeekPlace)是一条记录的只读视图:种类(feedback 用户自己挑的反馈、blind 盲看标记、sample 样本)、编号、股票、
 * pattern、日期范围(样本是样本日那一天)、样本的正负、各行原话(直接引用状态里的,不复制)。placeOf 按编号重新从
 * 状态里取(窗里翻到的那条已删时为 null)。
 *
 * 窗里只讲这个原子:原话只取含它的那几行(atomLineNos),图上只标它指的范围(peekMarks),这条记录别的行、别的
 * 行首都不出现。
 *
 * 图上标什么(peekMarks):含这个原子的每一行各取一级,不为它跑 app——
 * - 这一行声明了现象时段:标现象时段(到当天的画到这一处范围的末日);
 * - 没声明、行首挂了 node:每个 node 标一段,从它写下时存的各段(seen,常是一批候选)里最早的起点到最晚的终点;
 *   没存下段的 node 不算;
 * - 都没有:标这条记录的日期范围(样本是样本日那一天),几行都落到这一级也只标一次。
 * 所以每一处至少有一个标记。每个标记带行号(从 0 起;记录范围那一级没有)。
 *
 * 默认图窗(peekWindow):这一处的日期范围、上面那些标记,从最早到最晚,两边各留 max(PEEK_PAD, 这一截一半) 根 K 线;
 * 一根都不在图上时为 null(调用方按全图画)。
 *
 * 原话一行切成几段(peekLineSegs):普通字、原子、退出;盲看标记那几处另认出自动匹配上的字(认引用的规则
 * annotate/mentions.ts,连同它的 note_exits)。盲看标记的原话在页面上只在这里出现,所以它的逐处退出与恢复也在这里
 * (`.scratch/feature-unification/spec.md` 第 4 节「`to text` 管这一处」;盲看标记创建后只有 note_exits 能增删):
 * 原子、自动匹配上的字点了退出,退出点了恢复(blindExitsToggled 给出点完之后的 note_exits)。别的几处的原话在面板里改,
 * 这里只读、只照样子画出行里的退出。
 */
import { endIndex, startIndex } from './boxGeometry'
import { toDayEnd } from './draftLines'
import { bodyHasAtom } from './atomText'
import { mentions, utf16Offsets } from './mentions'
import { exitSpans, noteExitItems, recordMentionLines, type Span } from './exits'
import { copyNoteExits, isAtomPart, isExitPart, lineText, linesNote, partText, type AnnFeature, type AnnLine, type AnnState,
  type NoteExit } from './model'

/** 一处的种类:feedback 用户自己挑的反馈、blind 盲看标记(反馈那种记录、来源不是 picked)、sample 样本。 */
export type PeekKind = 'feedback' | 'blind' | 'sample'

/** 一处:见模块说明。 */
export interface PeekPlace {
  kind: PeekKind
  id: string
  symbol: string
  pattern: string | null
  start: string
  end: string
  /** 样本的正负;反馈没有 */
  judgment?: 'pos' | 'neg'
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

/** 状态里的全部反馈与样本,摊成一处一处(不管用没用到哪个原子)。 */
function allPlaces(state: AnnState): PeekPlace[] {
  const out: PeekPlace[] = []
  for (const c of state.charts) {
    for (const f of c.feedback ?? []) {
      const p: PeekPlace = { kind: f.source === 'picked' ? 'feedback' : 'blind', id: f.id, symbol: c.symbol, pattern: f.pattern,
                             start: f.start, end: f.end, lines: f.lines ?? [] }
      if (f.note_exits) p.note_exits = f.note_exits
      out.push(p)
    }
    for (const s of c.samples) {
      out.push({ kind: 'sample', id: s.id, symbol: c.symbol, pattern: s.pattern, start: s.date, end: s.date,
                 judgment: s.judgment, lines: s.lines ?? [] })
    }
  }
  return out
}

/** 这一处的原话里用没用到原子 atom。 */
export const usesAtom = (p: Pick<PeekPlace, 'lines'>, atom: string): boolean => p.lines.some(l => bodyHasAtom(l.body, atom))

const cmp = (a: string, b: string): number => (a < b ? -1 : a > b ? 1 : 0)

/**
 * 用到原子 atom 的各处,按次序排好(见模块说明)。
 * @param state 标注状态
 * @param atom 原子的字
 * @param pattern 当前 pattern(它的排在前面;null 为 unsorted)
 */
export function peekPlaces(state: AnnState, atom: string, pattern: string | null): PeekPlace[] {
  const first = (p: PeekPlace) => (p.pattern === pattern ? 0 : 1)
  return allPlaces(state).filter(p => usesAtom(p, atom))
    .sort((a, b) => first(a) - first(b) || cmp(a.symbol, b.symbol) || cmp(a.start, b.start) || cmp(a.end, b.end)
      || cmp(a.id, b.id))
}

/** 编号为 id 的那条反馈或样本(找不到为 null:已删)。 */
export function placeOf(state: AnnState, id: string): PeekPlace | null {
  return allPlaces(state).find(p => p.id === id) ?? null
}

/** 这一处的原话里含原子 atom 的那几行的行号(从 0 起,升序)。 */
export function atomLineNos(p: Pick<PeekPlace, 'lines'>, atom: string): number[] {
  return p.lines.flatMap((l, k) => (bodyHasAtom(l.body, atom) ? [k] : []))
}

/** 这一处图上要标的范围(见模块说明):含原子 atom 的每一行,现象时段 → 行首各 node 的范围 → 这条记录的日期范围。 */
export function peekMarks(p: Pick<PeekPlace, 'lines' | 'start' | 'end'>, atom: string): PeekMark[] {
  const out: PeekMark[] = []
  let bare = false
  for (const k of atomLineNos(p, atom)) {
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
 * 对照窗里一行原话的一段:普通字(text)、原子(atom)、自动匹配上的字(auto_matched,只在盲看标记那几处认)、退出(exit);
 * s、e 是这一段在这条记录整段原话(各行连起来)里的位置(JS 下标);defined 是自动匹配上的那个特征写没写定义;
 * click 为真的能点(盲看标记上的原子、自动匹配、退出)。
 */
export interface PeekSeg { text: string; kind: 'text' | 'atom' | 'auto_matched' | 'exit'; s: number; e: number; defined: boolean; click: boolean }

/**
 * 这一处第 k 行原话切成的各段(见 PeekSeg;规则见模块说明)。盲看标记:按认引用的规则(记录种类 feedback,连同
 * note_exits)认出原子(主动引用,接没接上特征都算)、自动匹配、退出,都能点;别的几处:照存下的原话画原子与行里的
 * 退出,不能点。
 * @param features 认引用用的特征清单(标注里的全部特征)
 */
export function peekLineSegs(p: Pick<PeekPlace, 'kind' | 'lines' | 'note_exits'>, k: number,
                             features: readonly AnnFeature[]): PeekSeg[] {
  const offset = p.lines.slice(0, k).reduce((n, l) => n + lineText(l).length + 1, 0)
  const line = p.lines[k]
  if (!line) return []
  if (p.kind !== 'blind') {
    let at = offset
    return line.body.map((e) => {
      const text = partText(e)
      const seg: PeekSeg = { text, kind: isAtomPart(e) ? 'atom' : isExitPart(e) ? 'exit' : 'text', s: at, e: at + text.length,
                             defined: false, click: false }
      at += text.length
      return seg
    })
  }
  const m = recordMentionLines(p)[k]
  const text = lineText(line)
  const u = utf16Offsets(text)
  const byId = new Map(features.map(f => [f.id, f]))
  const out: PeekSeg[] = []
  let at = 0
  const plain = (to: number) => {
    if (to > at) out.push({ text: text.slice(at, to), kind: 'text', s: offset + at, e: offset + to, defined: false, click: false })
  }
  for (const x of mentions(m.body, 'feedback', features, { exits: m.exits })) {
    const s = u[x.s], e = u[x.e]
    plain(s)
    out.push({ text: text.slice(s, e), kind: x.state === 'marked' ? 'atom' : x.state === 'exited' ? 'exit' : 'auto_matched',
               s: offset + s, e: offset + e, defined: x.fids.some(id => !!byId.get(id)?.definition?.trim()), click: true })
    at = e
  }
  plain(text.length)
  return out
}

/**
 * 盲看标记上点了一段之后的 note_exits:点的是退出就恢复(拿掉对到这一段上的各项),点的是原子、自动匹配上的字就退出
 * (清单末尾加一项,写法见 annotate/exits.ts 的 noteExitItems)。别的项原样留着;返回新的一份。
 */
export function blindExitsToggled(p: Pick<PeekPlace, 'lines' | 'note_exits'>, seg: Pick<PeekSeg, 'kind' | 's' | 'e'>): NoteExit[] {
  const note = linesNote(p.lines)
  const now = copyNoteExits(p.note_exits ?? [])
  if (seg.kind === 'exit') {
    const hits = (x: NoteExit) => exitSpans(note, [x]).some(([a, b]) => a < seg.e && seg.s < b)
    return now.filter(x => !hits(x))
  }
  const span: Span = [seg.s, seg.e]
  return [...now, ...noteExitItems(note, [span])]
}
