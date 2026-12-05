// 对照窗小图的 option(src/render/peekChart.ts):照主图的 K 线 + 成交量,K 线区上面另起一条窄带画写下时存的各段
// (node 名或 stretch,几行时带行号),日期范围画成虚线框,样本另画三角;一个 inside 缩放管三条 x 轴、拖动平移不关。
import { describe, it, expect } from 'vitest'
import { peekOption, peekStretchBars, PEEK_SPANS_SERIES, PEEK_BARE_TOP, PEEK_TOP } from '../src/render/peekChart'
import { MAIN_MARKS_SERIES, SAMPLES_SERIES } from '../src/render/annotateLanes'
import type { Bar } from '../src/types'
import type { PeekSpan } from '../src/annotate/atomPeek'

const bars: Bar[] = Array.from({ length: 60 }, (_, i) => {
  const date = new Date(Date.UTC(2025, 0, 1) + i * 86400000).toISOString().slice(0, 10)
  return { date, o: 10, h: 11, l: 9, c: 10.5, v: 1000 + i, rv: 1 }
})
const d = (i: number) => bars[i].date
const seriesOf = (opt: any, name: string) => opt.series.find((s: any) => s.name === name)

describe('各段的字', () => {
  it('一行时只写 node 名或 stretch;几行时带行号(放不下时写行号)', () => {
    const spans: PeekSpan[] = [{ node: 'step', line: 0, start: d(1), end: d(3), toDay: false },
                               { node: null, line: 1, start: d(2), end: d(9), toDay: true }]
    expect(peekStretchBars(spans, 1).map(b => [b.label, b.short])).toEqual([['step', ''], ['stretch', '']])
    expect(peekStretchBars(spans, 2).map(b => [b.label, b.short, b.toDay])).toEqual([['step 1', '1', false], ['stretch 2', '2', true]])
  })
})

describe('peekOption', () => {
  const spans: PeekSpan[] = [{ node: 'step', line: 0, start: d(10), end: d(20), toDay: false },
                             { node: 'old_plat', line: 0, start: d(15), end: d(25), toDay: false },
                             { node: null, line: 0, start: d(18), end: d(19), toDay: false }]
  const fbPlace = { id: 'f-pc-1', kind: 'feedback' as const, start: d(18), end: d(22), lines: [{ body: ['a'] }] }

  it('三个 grid:K 线区、成交量带、上面的窄带;窄带按错开的行数高,K 线区让到它下面', () => {
    const opt = peekOption(bars, fbPlace, spans, { start: 10, end: 90 }, 400)
    expect(opt.grid).toHaveLength(3)
    const strip = seriesOf(opt, PEEK_SPANS_SERIES)
    expect(strip.xAxisIndex).toBe(2)
    const lanes = new Set(strip.data.map((x: number[]) => x[2]))
    expect(lanes.size).toBe(3)                                       // 三段两两交叠:三行
    expect(opt.grid[2].top).toBe(PEEK_TOP)
    expect(opt.grid[0].top).toBeGreaterThan(opt.grid[2].top + opt.grid[2].height)
    expect(strip.data.map((x: number[]) => [x[0], x[1]])).toEqual([[10, 20], [15, 25], [18, 19]])
    // 窄带的 x 轴是全部日期,不按窄带上的数据缩(类目轴的 dataMin / dataMax 会缩成各段那一截)
    expect(opt.xAxis[2]).toMatchObject({ gridIndex: 2, data: bars.map(b => b.date) })
    expect(opt.xAxis[2].min).toBeUndefined()
    expect(opt.xAxis[2].max).toBeUndefined()
  })

  it('没有段时没有窄带的高度,K 线区贴上来', () => {
    const opt = peekOption(bars, fbPlace, [], null, 400)
    expect(opt.grid[2].height).toBe(0)
    expect(opt.grid[0].top).toBe(PEEK_BARE_TOP)
  })

  it('一个 inside 缩放管三条 x 轴,拖动平移没关;没有滑块;图窗照给的', () => {
    const opt = peekOption(bars, fbPlace, spans, { start: 10, end: 90 }, 400)
    expect(opt.dataZoom).toEqual([{ type: 'inside', xAxisIndex: [0, 1, 2], start: 10, end: 90, filterMode: 'weakFilter' }])
  })

  it('日期范围画成虚线框;反馈不画三角,样本在样本日画(正实心)', () => {
    const opt = peekOption(bars, fbPlace, spans, null, 400)
    expect(seriesOf(opt, MAIN_MARKS_SERIES).data).toEqual([[18, 22, 1]])
    expect(seriesOf(opt, SAMPLES_SERIES)).toBeUndefined()
    const smp = peekOption(bars, { id: 's-pc-1', kind: 'sample', start: d(30), end: d(30), judgment: 'pos', lines: [] }, [], null, 400)
    expect(seriesOf(smp, MAIN_MARKS_SERIES).data).toEqual([[30, 30, 1]])
    expect(seriesOf(smp, SAMPLES_SERIES).data).toEqual([[30, bars[30].l]])
  })
})
