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
 * 图上画什么(peekSpans):这条记录写下时存的东西,不为它跑 app——各行行首每个 node 存下的见到的段(seen,一段一条)、
 * 各行的现象时段(到当天的画到这一处范围的末日)。每条带行号(从 0 起)。
 *
 * 默认图窗(peekWindow):这一处的日期范围、上面那些段,从最早到最晚,两边各留 max(PEEK_PAD, 这一截一半) 根 K 线;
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

/** 图上的一段:node 存下的见到的段,或现象时段(node 为 null);line 是它所在的行(从 0 起)。 */
export interface PeekSpan { node: string | null; line: number; start: string; end: string; toDay: boolean }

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

/** 这一处要画的各段:各行行首每个 node 存下的每一段、各行的现象时段(到当天的画到这一处范围的末日)。 */
export function peekSpans(p: Pick<PeekPlace, 'lines' | 'end'>): PeekSpan[] {
  const out: PeekSpan[] = []
  p.lines.forEach((l, k) => {
    for (const b of l.nodes ?? []) {
      for (const [s, e] of b.seen) out.push({ node: b.node, line: k, start: s, end: e, toDay: false })
    }
    const stretch = l.stretch
    if (stretch) {
      const toDay = 'to_day' in stretch
      out.push({ node: null, line: k, start: stretch.start, end: toDay ? toDayEnd(stretch.start, p.end) : stretch.end, toDay })
    }
  })
  return out
}

/**
 * 这一处的默认图窗(dataZoom 起止百分比,同 annotate/viewWindow.ts 的 zoomForWindow 的算法):日期范围与各段从最早到
 * 最晚,两边各留 max(PEEK_PAD, 这一截的一半) 根 K 线,夹在图的两头之内。一根都不在图上时为 null。
 * @param dates 图上全部 K 线的日期(升序)
 */
export function peekWindow(dates: readonly string[], p: Pick<PeekPlace, 'lines' | 'start' | 'end'>): { start: number; end: number } | null {
  const n = dates.length
  if (!n) return null
  const days = [p.start, p.end, ...peekSpans(p).flatMap(s => [s.start, s.end])]
  const lo = days.reduce((a, b) => (b < a ? b : a)), hi = days.reduce((a, b) => (b > a ? b : a))
  if (hi < dates[0] || lo > dates[n - 1]) return null
  const i0 = startIndex(dates, lo), i1 = endIndex(dates, hi)
  if (i1 < i0) return null
  const pad = Math.max(PEEK_PAD, Math.round((i1 - i0 + 1) / 2))
  const a = Math.max(0, i0 - pad), b = Math.min(n - 1, i1 + pad)
  return { start: (a / n) * 100, end: ((b + 1) / n) * 100 }
}
