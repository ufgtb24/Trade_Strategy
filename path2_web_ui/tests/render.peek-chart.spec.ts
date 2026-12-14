// 对照窗小图的 option(src/render/peekChart.ts):照主图的 K 线 + 成交量,K 线区贴着容器顶;上面只叠这个原子指的范围
// (每个标记一个占满 K 线区的框,现象时段实线、其余虚线,左上角小字写它是哪一级),样本另画三角;一个 inside 缩放
// 管两条 x 轴、拖动平移不关。
import { describe, it, expect } from 'vitest'
import { peekMarkLabel, peekOption, PEEK_MARKS_SERIES, PEEK_TOP } from '../src/render/peekChart'
import { SAMPLES_SERIES } from '../src/render/annotateLanes'
import type { Bar } from '../src/types'
import type { PeekMark } from '../src/annotate/atomPeek'

const bars: Bar[] = Array.from({ length: 60 }, (_, i) => {
  const date = new Date(Date.UTC(2025, 0, 1) + i * 86400000).toISOString().slice(0, 10)
  return { date, o: 10, h: 11, l: 9, c: 10.5, v: 1000 + i, rv: 1 }
})
const d = (i: number) => bars[i].date
const seriesOf = (opt: any, name: string) => opt.series.find((s: any) => s.name === name)
const mark = (kind: PeekMark['kind'], node: string | null, line: number | null, i0: number, i1: number): PeekMark =>
  ({ kind, node, line, start: d(i0), end: d(i1), toDay: false })

describe('标记的小字', () => {
  it('stretch / node 名 / range;窗里列了几行原话时前两种带行号', () => {
    const ms = [mark('stretch', null, 0, 1, 3), mark('node', 'new_plat', 1, 2, 9), mark('range', null, null, 4, 5)]
    expect(ms.map(m => peekMarkLabel(m, false))).toEqual(['stretch', 'new_plat', 'range'])
    expect(ms.map(m => peekMarkLabel(m, true))).toEqual(['stretch 1', 'new_plat 2', 'range'])
  })
})

describe('peekOption', () => {
  const fbPlace = { id: 'f-pc-1', kind: 'feedback' as const, start: d(18) }
  const marks = [mark('node', 'step', 0, 10, 20), mark('node', 'old_plat', 0, 15, 25), mark('stretch', null, 1, 30, 31)]

  it('只有 K 线区和成交量带两个 grid,K 线区贴着容器顶:没有另起的窄带', () => {
    const opt = peekOption(bars, fbPlace, marks, true, { start: 10, end: 90 }, 400)
    expect(opt.grid).toHaveLength(2)
    expect(opt.grid[0].top).toBe(PEEK_TOP)
    expect(opt.xAxis).toHaveLength(2)
    // 标记再多,K 线区也不让位
    const many = Array.from({ length: 40 }, (_, i) => mark('node', 'plateau', 0, 5, 10 + i))
    expect(peekOption(bars, fbPlace, many, false, null, 400).grid[0]).toEqual(opt.grid[0])
  })

  it('每个标记一个框:起止下标、交叠的小字错行、现象时段实线;字按 dataIndex 对上', () => {
    const s = seriesOf(peekOption(bars, fbPlace, marks, true, null, 400), PEEK_MARKS_SERIES)
    expect(s.xAxisIndex).toBe(0)
    expect(s.data).toEqual([[10, 20, 0, 0], [15, 25, 1, 0], [30, 31, 0, 1]])
    expect(s.labels).toEqual(['step 1', 'old_plat 1', 'stretch 2'])
  })

  it('悬停提示留在窗里(不挂 body):窗在最上层,挂 body 的会被窗自己盖住', () => {
    expect(peekOption(bars, fbPlace, marks, true, null, 400).tooltip).toMatchObject({ appendToBody: false, confine: true })
  })

  it('整段在图外的标记不画', () => {
    const out: PeekMark = { kind: 'range', node: null, line: null, start: '2030-01-01', end: '2030-01-02', toDay: false }
    expect(seriesOf(peekOption(bars, fbPlace, [out], false, null, 400), PEEK_MARKS_SERIES).data).toEqual([])
  })

  it('一个 inside 缩放管两条 x 轴,拖动平移没关;没有滑块;图窗照给的', () => {
    const opt = peekOption(bars, fbPlace, marks, true, { start: 10, end: 90 }, 400)
    expect(opt.dataZoom).toEqual([{ type: 'inside', xAxisIndex: [0, 1], start: 10, end: 90, filterMode: 'weakFilter' }])
  })

  it('反馈不画三角;样本在样本日画(正实心)', () => {
    expect(seriesOf(peekOption(bars, fbPlace, marks, true, null, 400), SAMPLES_SERIES)).toBeUndefined()
    const smp = peekOption(bars, { id: 's-pc-1', kind: 'sample', start: d(30), judgment: 'pos' },
                           [mark('range', null, null, 30, 30)], false, null, 400)
    expect(seriesOf(smp, PEEK_MARKS_SERIES).data).toEqual([[30, 30, 0, 0]])
    expect(seriesOf(smp, SAMPLES_SERIES).data).toEqual([[30, bars[30].l]])
  })
})
