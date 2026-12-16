// 对照窗的纯函数(src/annotate/atomPeek.ts;规格 `.scratch/feature-unification/spec.md` 第 8 节「对照窗、`places`、
// `locate`」):
// - 按特征翻:「这个特征」按名字认,同侧栏特征组(认出了特征的引用是它现在的名字,写着旧名的照名字历史认到它;没接上
//   的主动引用按它的字);
// - 翻哪几处:原话引用了这个特征的每一条记录(反馈、题带出的作答、盲看标记、正负样本,跨股票、跨 pattern;主动引用和自动匹配都算,
//   退出的不算;没带 lines 的旧写法也算),处数和提示列表里这个特征的处数是同一批;盲看标记里它的引用全退了的也列着
//   (在窗里恢复),不算处数;
// - 次序:当前 pattern 的在前,再按股票、日期;
// - 窗里只讲这个特征:只取引用了它的那几行(盲看标记另加它退在那里的行);图上标这几行指的范围,逐级退(那一行的现象
//   时段 → 行首各 node 存下的范围,一批候选合成一段 → 这条记录的日期范围);这个特征的框不翻;
// - 默认图窗:日期范围与各标记从最早到最晚,两边留一段。
import { describe, it, expect } from 'vitest'
import {
  mentionsFeature, peekCounts, peekLineNos, peekMarks, peekPlaces, peekWindow, placeOf, PEEK_PAD, type PeekMark,
} from '../src/annotate/atomPeek'
import { noteExitItems } from '../src/annotate/exits'
import { groupRefsOf, wordName } from '../src/annotate/feedback'
import { buildHintPool } from '../src/annotate/hints'
import { linesNote, type AnnFeedback, type AnnLine, type AnnSample, type AnnState, type NameHistory } from '../src/annotate/model'

const X = '持续阴跌'

function fb(id: string, pattern: string, day: string, lines: AnnLine[], extra: Partial<AnnFeedback> = {}): AnnFeedback {
  return { id, pattern, app_id: 'new_step', app_ver: 'v1', start: day, end: day, target: 'point', source: 'picked',
           note: linesNote(lines), lines, ...extra }
}
function smp(id: string, pattern: string | null, day: string, lines: AnnLine[], judgment: 'pos' | 'neg' = 'pos'): AnnSample {
  return { id, date: day, pattern, judgment, members: [], note: linesNote(lines), lines }
}

/** 特征:持续阴跌(w-1,框 b-1 画成它)、放量(w-2)、企稳(w-3,以前叫稳定)。
 *  BBB 上当前 pattern W底 一条主动引用、一条盲看标记(主动引用)、别的 pattern 一条自动匹配;
 *  AAA 上当前 pattern 一条(第一行两次主动引用、第二行自动匹配、第三行只有放量)、一个正样本(主动引用)、一个只标了
 *  还没建记录的「缩量」的样本、一条写着旧名「稳定」的;
 *  CCC 上 unsorted 的负样本一个(主动引用)、一条把「持续阴跌」退掉了的反馈、一条它全退了的盲看标记、一条没带 lines
 *  的旧写法反馈(note 里自动匹配)。 */
function state(): AnnState {
  const blindLines: AnnLine[] = [{ body: ['又持续阴跌'] }]
  return {
    machine: 'pc', data_fingerprint: null, patterns: [{ name: 'W底' }, { name: '其它' }],
    features: [{ id: 'w-1', name: X }, { id: 'w-2', name: '放量', definition: '量大' }, { id: 'w-3', name: '企稳' }],
    charts: [
      { symbol: 'BBB', boxes: [{ id: 'b-1', feature: 'w-1', start: '2025-03-03', end: '2025-03-04' }], samples: [],
        feedback: [
          fb('f-pc-4', 'W底', '2025-03-03', [{ body: [{ atom: X }] }]),
          fb('f-pc-5', '其它', '2025-01-02', [{ body: ['又持续阴跌'] }]),
          fb('f-pc-6', 'W底', '2025-02-03', [{ body: [{ atom: X }] }], { source: 'random', answer: 'neg' }),
        ] },
      { symbol: 'AAA', boxes: [],
        samples: [smp('s-pc-1', 'W底', '2025-04-01', [{ body: ['回踩', { atom: X }] }]),
                  smp('s-pc-2', 'W底', '2025-04-02', [{ body: [{ atom: '缩量' }] }])],
        feedback: [
          fb('f-pc-1', 'W底', '2025-05-06', [{ body: [{ atom: X }, '后又', { atom: X }] }, { body: ['别的持续阴跌'] },
                                              { body: ['放量'] }]),
          fb('f-pc-2', 'W底', '2025-05-07', [{ body: [{ atom: '稳定' }] }]),
        ] },
      { symbol: 'CCC', boxes: [], samples: [smp('s-pc-3', null, '2024-12-02', [{ body: [{ atom: X }] }], 'neg')],
        feedback: [
          fb('f-pc-7', 'W底', '2025-06-02', [{ body: ['又', { exit: X }] }]),
          fb('f-pc-8', 'W底', '2025-06-03', blindLines,
             { source: 'random', answer: 'neg', note_exits: noteExitItems(linesNote(blindLines), [[1, 5]]) }),
          { id: 'f-pc-9', pattern: 'W底', app_id: 'new_step', app_ver: 'v1', start: '2025-06-04', end: '2025-06-04',
            target: 'point', source: 'picked', note: '旧的\n持续阴跌放量' },
        ] },
    ],
  }
}
const HISTORY: NameHistory = { features: [{ id: 'w-3', former_names: ['稳定'] }], by_name: { 稳定: ['w-3'] } }
const read = () => ({ state: state(), name_history: HISTORY })
const refs = () => groupRefsOf(read())

describe('翻哪几处、怎么排', () => {
  it('主动引用、自动匹配、盲看标记、正负样本、旧写法都算;一条记录引用了几次算一处;退出的不在;当前 pattern 的在前,再按股票、日期', () => {
    const ps = peekPlaces(state(), refs(), X, 'W底')
    expect(ps.map(p => p.id)).toEqual(['s-pc-1', 'f-pc-1', 'f-pc-6', 'f-pc-4', 'f-pc-8', 'f-pc-9', 'f-pc-5', 's-pc-3'])
    expect(ps.map(p => p.kind)).toEqual(['sample', 'feedback', 'blind', 'feedback', 'blind', 'feedback', 'feedback', 'sample'])
    expect(ps[0]).toMatchObject({ symbol: 'AAA', start: '2025-04-01', end: '2025-04-01', judgment: 'pos', pattern: 'W底' })
    expect(ps[7]).toMatchObject({ symbol: 'CCC', pattern: null, judgment: 'neg' })
    expect(ps.map(p => p.id)).not.toContain('f-pc-7')                     // 退掉了的反馈不在(在原话编辑器里恢复)
  })

  it('题带出的作答归成 asked、带上答案(答「是」「不是」都算一处);是不是他的反馈照 isOwnFeedback;别的几处种类不变', () => {
    const s = state()
    s.charts.push({ symbol: 'DDD', boxes: [], samples: [], feedback: [
      fb('f-pc-10', 'W底', '2025-07-01', [{ body: [{ atom: X }] }], { source: 'asked', answer: 'neg', question: 'q-1' }),
      { id: 'f-pc-11', pattern: 'W底', app_id: 'new_step', app_ver: 'v1', start: '2025-07-02', end: '2025-07-02',
        target: 'point', source: 'asked', answer: 'pos', question: 'q-2', note: '还在持续阴跌' },   // 答「是」附的一句
    ] })
    const r = refs()
    const ps = peekPlaces(s, r, X, 'W底')
    expect(ps.filter(p => p.kind === 'asked').map(p => [p.id, p.answer, p.own]))
      .toEqual([['f-pc-10', 'neg', true], ['f-pc-11', 'pos', false]])        // 答「不是」的是他的反馈,答「是」的不是
    expect(new Set(ps.filter(p => p.kind !== 'asked').map(p => `${p.kind}:${p.own}`)))
      .toEqual(new Set(['feedback:true', 'blind:false', 'sample:false']))
    const before = peekPlaces(state(), r, X, 'W底')
    expect(ps.filter(p => p.kind !== 'asked')).toEqual(before)               // 别的几处种类、内容都不变
    expect(before.some(p => 'answer' in p)).toBe(false)                     // 答案只有作答带
    expect(peekCounts(s, r).get(X)).toBe(9)
  })

  it('盲看标记里它的引用全退了的列着(在窗里恢复),不算处数;别的都算', () => {
    const r = refs()
    const ps = peekPlaces(state(), r, X, 'W底')
    expect(ps.filter(p => !mentionsFeature(p, X, r)).map(p => p.id)).toEqual(['f-pc-8'])
    expect(peekCounts(state(), r).get(X)).toBe(7)
  })

  it('当前 pattern 换了,次序跟着换(unsorted 的样本排前面)', () => {
    expect(peekPlaces(state(), refs(), X, null).map(p => p.id))
      .toEqual(['s-pc-3', 's-pc-1', 'f-pc-1', 'f-pc-5', 'f-pc-6', 'f-pc-4', 'f-pc-8', 'f-pc-9'])
  })

  it('处数和提示列表里这个特征的处数一样;窗里多出来的只有盲看标记里全退了的', () => {
    const r = refs()
    const counts = peekCounts(state(), r)
    const pool = buildHintPool(read())
    expect(pool.features.length).toBeGreaterThan(0)
    for (const e of pool.features) {
      const ps = peekPlaces(state(), r, e.text, 'W底')
      expect(counts.get(e.text) ?? 0, e.text).toBe(e.places.length)
      expect(ps.filter(p => mentionsFeature(p, e.text, r)).length, e.text).toBe(e.places.length)
      expect(ps.filter(p => !mentionsFeature(p, e.text, r)).every(p => p.kind === 'blind'), e.text).toBe(true)
    }
  })

  it('写着旧名的主动引用照名字历史认到现在那个特征;还没建记录的主动引用按它的字;这个特征的框不翻', () => {
    const r = refs()
    expect(wordName(r, '稳定')).toBe('企稳')
    expect(peekPlaces(state(), r, '企稳', 'W底').map(p => p.id)).toEqual(['f-pc-2'])
    expect(peekPlaces(state(), r, '缩量', 'W底').map(p => p.id)).toEqual(['s-pc-2'])
    // 框 b-1 画成持续阴跌:它所在的日期上没有别的记录,窗里不会因为框多一处
    expect(peekPlaces(state(), r, X, 'W底').some(p => p.id === 'b-1')).toBe(false)
  })

  it('没人引用的特征一处都没有;按编号重取,删掉的为 null;旧写法按 note 的换行拆成几行', () => {
    expect(peekPlaces(state(), refs(), '没有这个', 'W底')).toEqual([])
    expect(placeOf(state(), 'f-pc-5')?.symbol).toBe('BBB')
    expect(placeOf(state(), 'f-pc-99')).toBeNull()
    expect(placeOf(state(), 'f-pc-9')?.lines).toEqual([{ body: ['旧的'] }, { body: ['持续阴跌放量'] }])
  })
})

describe('只讲这个特征', () => {
  const Y = '大阴线'
  const FS = { features: [{ id: 'w-1', name: X }, { id: 'w-9', name: Y }] }
  const node = (name: string, seen: [string, string][]) => ({ node: name, seen, ver: 'v1' })
  const place = (lines: AnnLine[]) => ({ lines, start: '2025-02-03', end: '2025-02-20' })
  const nos = (lines: AnnLine[], name: string) => peekLineNos({ kind: 'feedback', lines }, name, FS)

  it('只取引用了它的那几行(原来的行号);自动匹配的行也算,退出的行不算', () => {
    const lines: AnnLine[] = [{ body: ['出现', { atom: Y }] }, { body: ['持续阴跌'] }, { body: [{ atom: X }, '又', { atom: Y }] },
                              { body: [{ exit: Y }] }]
    expect(nos(lines, Y)).toEqual([0, 2])
    expect(nos(lines, X)).toEqual([1, 2])
    expect(nos(lines, '没有')).toEqual([])
  })

  it('盲看标记另加它的引用退在那里的行', () => {
    const lines: AnnLine[] = [{ body: ['大阴线'] }, { body: ['后来大阴线'] }]
    const note_exits = noteExitItems(linesNote(lines), [[0, 3]])
    expect(peekLineNos({ kind: 'blind', lines, note_exits }, Y, FS)).toEqual([0, 1])
    expect(peekLineNos({ kind: 'feedback', lines, note_exits }, Y, FS)).toEqual([1])
  })

  it('那一行声明了现象时段:只标它,行首的 node 不标;到当天的画到这一处范围的末日', () => {
    const lines: AnnLine[] = [
      { body: [{ atom: Y }], nodes: [node('step', [['2025-01-02', '2025-01-06']])], stretch: { start: '2025-01-03', end: '2025-01-07' } },
      { body: [{ atom: Y }], stretch: { start: '2025-01-10', to_day: true } },
    ]
    expect(peekMarks(place(lines), nos(lines, Y))).toEqual([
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
      { body: ['持续阴跌'], nodes: [node('plateau', family)] },
    ]
    expect(peekMarks(place(lines), nos(lines, Y))).toEqual([
      { kind: 'node', node: 'new_plat', line: 0, start: '2025-01-20', end: '2025-02-10', toDay: false },
    ])
    expect(peekMarks(place(lines), nos(lines, X))).toEqual([
      { kind: 'node', node: 'plateau', line: 1, start: '2025-01-06', end: '2025-01-29', toDay: false },
    ])
  })

  it('现象时段、node 都没有:标这条记录的日期范围;几行都这样也只标一次;和别的行的标记并存', () => {
    const range = { kind: 'range', node: null, line: null, start: '2025-02-03', end: '2025-02-20', toDay: false }
    const a: AnnLine[] = [{ body: [{ atom: Y }] }, { body: ['又', { atom: Y }], nodes: [node('today', [])] }]
    expect(peekMarks(place(a), nos(a, Y))).toEqual([range])
    const b: AnnLine[] = [{ body: [{ atom: Y }] }, { body: [{ atom: Y }], nodes: [node('step', [['2025-01-02', '2025-01-06']])] }]
    expect(peekMarks(place(b), nos(b, Y)))
      .toEqual([{ kind: 'node', node: 'step', line: 1, start: '2025-01-02', end: '2025-01-06', toDay: false }, range])
    // 这一处已经不引用它了(打开之后退掉了):没有列出的行,仍标日期范围
    expect(peekMarks(place([{ body: [{ exit: Y }] }]), [])).toEqual([range])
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
