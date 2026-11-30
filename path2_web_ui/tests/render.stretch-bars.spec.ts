// 主图顶上的现象时段(render/stretchBars.ts;原子反馈 spec 第 2 节「图上」):各行的现象时段 → 要画的几段(到当天的画到
// 这一处范围的末日、几行时写行号、当前行加粗),图上落不下的丢掉、交叠的错行。
import { describe, it, expect } from 'vitest'
import { STRETCH_SERIES, stretchBarsOf, stretchLabelText, stretchSeries } from '../src/render/stretchBars'

const DATES = ['2025-01-02', '2025-01-03', '2025-01-06', '2025-01-07', '2025-01-08', '2025-01-09']

describe('stretchBarsOf', () => {
  it('只取有现象时段的行;到当天的终点取范围末日(早于起点时取起点);几行时写行号;cur 那一行加粗', () => {
    const lines = [{}, { stretch: { start: '2025-01-03', end: '2025-01-06' } }, { stretch: { start: '2025-01-07', to_day: true as const } }]
    expect(stretchBarsOf(lines, '2025-01-08', 2)).toEqual([
      { start: '2025-01-03', end: '2025-01-06', toDay: false, label: 'stretch 2', short: '2', bold: false },
      { start: '2025-01-07', end: '2025-01-08', toDay: true, label: 'stretch 3', short: '3', bold: true }])
    expect(stretchBarsOf([{ stretch: { start: '2025-01-09', to_day: true as const } }], '2025-01-08', null))
      .toEqual([{ start: '2025-01-09', end: '2025-01-09', toDay: true, label: 'stretch', short: '', bold: false }])
  })
  it('横杠短时字退成行号,再短不写(相邻两段的字不叠在一起)', () => {
    const b = { label: 'stretch 2', short: '2' }
    expect(stretchLabelText(b, 200)).toBe('stretch 2')
    expect(stretchLabelText(b, 20)).toBe('2')
    expect(stretchLabelText(b, 5)).toBe('')
    expect(stretchLabelText({ label: 'stretch', short: '' }, 20)).toBe('')
  })
})

describe('stretchSeries', () => {
  it('交叠的错行;图上落不下的、起点晚于终点的丢掉;字按 dataIndex 取', () => {
    const b = (start: string, end: string, label = 'stretch') => ({ start, end, toDay: false, label, short: '', bold: false })
    const s: any = stretchSeries(DATES, [b('2025-01-02', '2025-01-06', 'a'), b('2025-01-06', '2025-01-08', 'b'),
                                         b('2025-01-09', '2025-01-09', 'c'), b('2025-02-01', '2025-02-03'),
                                         b('2025-01-08', '2025-01-03')])
    expect(s.name).toBe(STRETCH_SERIES)
    expect(s.data).toEqual([[0, 2, 0, 0, 0], [2, 4, 1, 0, 0], [5, 5, 0, 0, 0]])
  })
})
