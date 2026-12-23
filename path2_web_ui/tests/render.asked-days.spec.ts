// 主图上给逐天题的几天编号(render/askedDays.ts):挨着的方块往下错行、不叠;快出 K 线区时整簇往上提;不在图上的丢掉。
import { describe, it, expect } from 'vitest'
import { ASKED_DAYS_SERIES, ASKED_H, ASKED_W, askedDaysSeries, askedTops } from '../src/render/askedDays'

describe('askedTops', () => {
  it('隔得开的各挂在自己的 K 线下;挨着的一簇从最低的那根往下错行,任两块不叠', () => {
    const [far, a, b, c] = askedTops([100, 300, 306, 312], [50, 80, 90, 70], 400)
    expect(far).toBe(60)
    expect(a).toBe(100)
    expect(b - a).toBeGreaterThanOrEqual(ASKED_H)
    expect(c - b).toBeGreaterThanOrEqual(ASKED_H)
  })
  it('一行放得下时回到上面那一行', () => {
    const t = askedTops([300, 312, 300 + ASKED_W + 4], [80, 80, 80], 400)
    expect([t[0] === t[2], t[1] > t[0]]).toEqual([true, true])
  })
  it('快出 K 线区时整簇往上提,最下面一块仍在里面', () => {
    const t = askedTops([300, 306, 312], [395, 395, 395], 400)
    expect(Math.max(...t) + ASKED_H).toBeLessThanOrEqual(400)
    expect(new Set(t).size).toBe(3)
  })
})

describe('askedDaysSeries', () => {
  const bars = ['2025-01-02', '2025-01-03', '2025-01-06'].map((date, i) => ({ date, h: 10 + i, l: 5 + i }))
  it('不在这张图上的那天丢掉;他标的那几天另占一项,落在最高的那根上;没有要编号的为空', () => {
    const s: any = askedDaysSeries(bars, [{ date: '2025-01-06', n: 2, value: null }, { date: '2024-01-02', n: 1, value: null }],
                                   ['2025-01-02', '2025-01-03'])
    expect([s.name, s.data]).toEqual([ASKED_DAYS_SERIES, [[2, 7], [1, 11]]])
    expect((askedDaysSeries(bars, [], null) as any).data).toEqual([])
    expect((askedDaysSeries(bars, [], ['2026-01-02', '2026-01-03']) as any).data).toEqual([])
  })
})
