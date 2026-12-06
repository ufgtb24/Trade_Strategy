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
 */
import { endIndex, startIndex } from './boxGeometry'
import { toDayEnd } from './draftLines'
import { bodyHasAtom } from './atomText'
import type { AnnLine, AnnState } from './model'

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
      out.push({ kind: f.source === 'picked' ? 'feedback' : 'blind', id: f.id, symbol: c.symbol, pattern: f.pattern,
                 start: f.start, end: f.end, lines: f.lines ?? [] })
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
