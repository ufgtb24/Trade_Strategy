// 题面、说明里的「股票 + 日期」:认得的写法、省了年份的怎么补、不认的写法、切出来连起来还是原文、直达链接读得回。
import { describe, it, expect } from 'vitest'
import { chartRefHash, chartRefSegs } from '../src/annotate/chartRefs'
import { parseLink } from '../src/annotate/directLinks'

/** 能点的几段:[显示的字, 股票, 日期];顺带核对各段连起来就是原文。 */
function refs(text: string, context?: string): string[][] {
  const segs = chartRefSegs(text, context)
  expect(segs.map(s => s.text).join('')).toBe(text)
  return segs.flatMap(s => (s.ref ? [[s.text, s.ref.symbol, s.ref.date]] : []))
}

describe('认得的写法', () => {
  it('股票加日期,后面跟什么字都行;一段里有几处各是各的', () => {
    expect(refs('YYAI 2025-08-28（阶跃后第 22 根）、FNGR 2022-11-09（第 25 根）：还买吗？'))
      .toEqual([['YYAI 2025-08-28', 'YYAI', '2025-08-28'], ['FNGR 2022-11-09', 'FNGR', '2022-11-09']])
    expect(refs('CRNC 2025-01-07：你写「持续阴跌」')).toEqual([['CRNC 2025-01-07', 'CRNC', '2025-01-07']])
    expect(refs('看 BRK.B 2024-05-10')).toEqual([['BRK.B 2024-05-10', 'BRK.B', '2024-05-10']])
  })
  it('一段日期整段能点,指着起点那天', () => {
    expect(refs('CBUS 2023-01-20～03-15 你写')).toEqual([['CBUS 2023-01-20～03-15', 'CBUS', '2023-01-20']])
    expect(refs('YYAI 2025-08-28～29 你写')).toEqual([['YYAI 2025-08-28～29', 'YYAI', '2025-08-28']])
    expect(refs('例图：\nSMMT 2022-12-09～2023-01-04\nOPEN 2025-08'))
      .toEqual([['SMMT 2022-12-09～2023-01-04', 'SMMT', '2022-12-09']])
  })
  it('日期写在括号里的,能点的只是股票代码', () => {
    expect(refs('GOVX（2022-09-09 那条）写过')).toEqual([['GOVX', 'GOVX', '2022-09-09']])
  })
})

describe('省了年份的', () => {
  it('照同一道题里这只股票写全的日期补,取最近的那一年', () => {
    expect(refs('CAPR 2025-12-05 写了；CAPR 12-10 说'))
      .toEqual([['CAPR 2025-12-05', 'CAPR', '2025-12-05'], ['CAPR 12-10', 'CAPR', '2025-12-10']])
    expect(refs('IXHL 07-25 不算派发', 'IXHL 2025-07-25')).toEqual([['IXHL 07-25', 'IXHL', '2025-07-25']])
    expect(refs('KULR 01-05 又买', 'KULR 2024-12-16')).toEqual([['KULR 01-05', 'KULR', '2025-01-05']])
  })
  it('没有写全的、只有别的股票写全了、补出来的年份不一样:不认', () => {
    expect(refs('CAPR 12-10 说')).toEqual([])
    expect(refs('CAPR 12-10 说', 'IXHL 2025-07-25')).toEqual([])
    expect(refs('KULR 04-10', 'KULR 2022-04-01、KULR 2024-04-01')).toEqual([])
  })
})

describe('不认的写法', () => {
  it('没跟日期的代码、隔着字的日期、只写到月、不存在的日子、轮次名', () => {
    for (const t of ['GEVO 那天还有力', 'SMX 这一版认的阶跃 11-25', 'OPEN 2025-08', 'AAPL 2024-02-30', 'R 2026-12-18-1',
                     'step2 2024-05-10', '']) {
      expect(refs(t)).toEqual([])
    }
  })
})

it('直达链接:解析得回同一张图', () => {
  expect(parseLink(chartRefHash({ symbol: 'BRK.B', date: '2024-05-10' }, 'W 底')))
    .toEqual({ kind: 'compare', symbol: 'BRK.B', date: '2024-05-10', pattern: 'W 底' })
})
