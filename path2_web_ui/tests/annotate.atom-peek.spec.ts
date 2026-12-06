// 同原子的对照窗的纯函数(src/annotate/atomPeek.ts;原子反馈 spec 第 1 节「对照窗」):
// - 翻哪几处:用到这个原子的每一条记录(反馈、盲看标记、正负样本,跨股票、跨 pattern),和提示列表里的处数是同一批;
// - 次序:当前 pattern 的在前,再按股票、日期;
// - 窗里只讲这个原子:只取含它的那几行;图上标它指的范围,逐级退(那一行的现象时段 → 行首各 node 存下的范围,
//   一批候选合成一段 → 这条记录的日期范围);
// - 默认图窗:日期范围与各标记从最早到最晚,两边留一段。
import { describe, it, expect } from 'vitest'
import { atomLineNos, peekMarks, peekPlaces, peekWindow, placeOf, PEEK_PAD, type PeekMark } from '../src/annotate/atomPeek'
import { buildHintPool } from '../src/annotate/hints'
import { linesNote, type AnnFeedback, type AnnLine, type AnnSample, type AnnState } from '../src/annotate/model'

const X = '持续阴跌'

function fb(id: string, pattern: string, day: string, lines: AnnLine[], extra: Partial<AnnFeedback> = {}): AnnFeedback {
  return { id, pattern, app_id: 'new_step', app_ver: 'v1', start: day, end: day, target: 'point', source: 'picked',
           note: linesNote(lines), lines, ...extra }
}
function smp(id: string, pattern: string | null, day: string, lines: AnnLine[], judgment: 'pos' | 'neg' = 'pos'): AnnSample {
  return { id, date: day, pattern, judgment, members: [], note: linesNote(lines), lines }
}

/** BBB 上当前 pattern W底 两条(一条盲看标记)、别的 pattern 一条;AAA 上当前 pattern 一条、一个正样本、一个只用别的原子的;
 *  CCC 上 unsorted 的负样本一个。 */
function state(): AnnState {
  return {
    machine: 'pc', data_fingerprint: null, features: [], patterns: [{ name: 'W底' }, { name: '其它' }],
    charts: [
      { symbol: 'BBB', boxes: [], samples: [],
        feedback: [
          fb('f-pc-4', 'W底', '2025-03-03', [{ body: [{ atom: X }] }]),
          fb('f-pc-5', '其它', '2025-01-02', [{ body: ['又', { atom: X }] }]),
          fb('f-pc-6', 'W底', '2025-02-03', [{ body: [{ atom: X }] }], { source: 'random', answer: 'neg' }),
        ] },
      { symbol: 'AAA', boxes: [],
        samples: [smp('s-pc-1', 'W底', '2025-04-01', [{ body: ['回踩', { atom: X }] }]),
                  smp('s-pc-2', 'W底', '2025-04-02', [{ body: [{ atom: '缩量' }] }])],
        feedback: [fb('f-pc-1', 'W底', '2025-05-06', [{ body: [{ atom: X }, '后又', { atom: X }] }, { body: ['别的', { atom: X }] }])] },
      { symbol: 'CCC', boxes: [], samples: [smp('s-pc-3', null, '2024-12-02', [{ body: [{ atom: X }] }], 'neg')] },
    ],
  }
}

describe('翻哪几处、怎么排', () => {
  it('当前 pattern 的在前,再按股票、日期;一条记录用了几次算一处;反馈、盲看标记、正负样本都算', () => {
    const ps = peekPlaces(state(), X, 'W底')
    expect(ps.map(p => p.id)).toEqual(['s-pc-1', 'f-pc-1', 'f-pc-6', 'f-pc-4', 'f-pc-5', 's-pc-3'])
    expect(ps.map(p => p.kind)).toEqual(['sample', 'feedback', 'blind', 'feedback', 'feedback', 'sample'])
    expect(ps[0]).toMatchObject({ symbol: 'AAA', start: '2025-04-01', end: '2025-04-01', judgment: 'pos', pattern: 'W底' })
    expect(ps[5]).toMatchObject({ symbol: 'CCC', pattern: null, judgment: 'neg' })
  })

  it('当前 pattern 换了,次序跟着换(unsorted 的样本排前面)', () => {
    expect(peekPlaces(state(), X, null).map(p => p.id)).toEqual(['s-pc-3', 's-pc-1', 'f-pc-1', 'f-pc-5', 'f-pc-6', 'f-pc-4'])
  })

  it('处数和提示列表里这个原子的处数一样', () => {
    const st = state()
    const pool = buildHintPool(st)
    for (const a of pool.atoms) expect(peekPlaces(st, a.text, 'W底').length, a.text).toBe(a.places.length)
  })

  it('没人用的原子一处都没有;按编号重取,删掉的为 null', () => {
    expect(peekPlaces(state(), '没有这个', 'W底')).toEqual([])
    expect(placeOf(state(), 'f-pc-5')?.symbol).toBe('BBB')
    expect(placeOf(state(), 'f-pc-99')).toBeNull()
  })
})

describe('只讲这个原子', () => {
  const Y = '大阴线'
  const node = (name: string, seen: [string, string][]) => ({ node: name, seen, ver: 'v1' })
  const place = (lines: AnnLine[]) => ({ lines, start: '2025-02-03', end: '2025-02-20' })

  it('只取含这个原子的那几行(原来的行号)', () => {
    const lines: AnnLine[] = [{ body: ['出现', { atom: Y }] }, { body: [{ atom: X }] }, { body: [{ atom: X }, '又', { atom: Y }] }]
    expect(atomLineNos({ lines }, Y)).toEqual([0, 2])
    expect(atomLineNos({ lines }, X)).toEqual([1, 2])
    expect(atomLineNos({ lines }, '没有')).toEqual([])
  })

  it('那一行声明了现象时段:只标它,行首的 node 不标;到当天的画到这一处范围的末日', () => {
    const lines: AnnLine[] = [
      { body: [{ atom: Y }], nodes: [node('step', [['2025-01-02', '2025-01-06']])], stretch: { start: '2025-01-03', end: '2025-01-07' } },
      { body: [{ atom: Y }], stretch: { start: '2025-01-10', to_day: true } },
    ]
    expect(peekMarks(place(lines), Y)).toEqual([
      { kind: 'stretch', node: null, line: 0, start: '2025-01-03', end: '2025-01-07', toDay: false },
      { kind: 'stretch', node: null, line: 1, start: '2025-01-10', end: '2025-02-20', toDay: true },
    ])
  })

  it('没声明:行首每个 node 一段,一批候选合成最早的起点到最晚的终点;没存下段的 node 不算;别的行的 node 不标', () => {
    const family: [string, string][] = Array.from({ length: 30 }, (_, i) =>
      ['2025-01-06', `2025-01-${String(10 + (i % 20)).padStart(2, '0')}`] as [string, string])
    const lines: AnnLine[] = [
      { body: ['出现', { atom: Y }], nodes: [node('new_plat', [['2025-01-22', '2025-02-10'], ['2025-01-20', '2025-02-05']]),
                                           node('today', [])] },
      { body: [{ atom: X }], nodes: [node('plateau', family)] },
    ]
    expect(peekMarks(place(lines), Y)).toEqual([
      { kind: 'node', node: 'new_plat', line: 0, start: '2025-01-20', end: '2025-02-10', toDay: false },
    ])
    expect(peekMarks(place(lines), X)).toEqual([
      { kind: 'node', node: 'plateau', line: 1, start: '2025-01-06', end: '2025-01-29', toDay: false },
    ])
  })

  it('现象时段、node 都没有:标这条记录的日期范围;几行都这样也只标一次;和别的行的标记并存', () => {
    const range = { kind: 'range', node: null, line: null, start: '2025-02-03', end: '2025-02-20', toDay: false }
    expect(peekMarks(place([{ body: [{ atom: Y }] }, { body: ['又', { atom: Y }], nodes: [node('today', [])] }]), Y)).toEqual([range])
    expect(peekMarks(place([{ body: [{ atom: Y }] }, { body: [{ atom: Y }], nodes: [node('step', [['2025-01-02', '2025-01-06']])] }]), Y))
      .toEqual([{ kind: 'node', node: 'step', line: 1, start: '2025-01-02', end: '2025-01-06', toDay: false }, range])
    // 原子已经不在这条记录里(打开之后被退回了普通文字):仍标日期范围
    expect(peekMarks(place([{ body: ['大阴线'] }]), Y)).toEqual([range])
  })
})

describe('默认图窗', () => {
  const dates = Array.from({ length: 200 }, (_, i) => {
    const d = new Date(Date.UTC(2024, 0, 1) + i * 86400000)
    return d.toISOString().slice(0, 10)
  })
  const pct = (i0: number, i1: number) => ({ start: (i0 / 200) * 100, end: ((i1 + 1) / 200) * 100 })

  it('日期范围一天:两边各留 PEEK_PAD 根', () => {
    expect(peekWindow(dates, { start: dates[100], end: dates[100] }, [])).toEqual(pct(100 - PEEK_PAD, 100 + PEEK_PAD))
  })

  it('标记比范围宽时包住标记;这一截宽时两边留它的一半', () => {
    const marks: PeekMark[] = [{ kind: 'node', node: 'step', line: 0, start: dates[60], end: dates[150], toDay: false }]
    expect(peekWindow(dates, { start: dates[100], end: dates[100] }, marks)).toEqual(pct(60 - 46, 150 + 46))
  })

  it('一根都不在图上为 null', () => {
    expect(peekWindow(dates, { start: '2030-01-01', end: '2030-01-01' }, [])).toBeNull()
    expect(peekWindow([], { start: dates[0], end: dates[0] }, [])).toBeNull()
  })
})
