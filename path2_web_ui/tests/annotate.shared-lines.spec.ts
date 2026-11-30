// 共享的一行(annotate/sharedLines.ts;原子反馈 spec 第 4 节「整行挑选在反馈之间是共享」、第 5 节、D10):保存时
// 各行带不带共享标识、同一批里改别处的哪几行。挑来的整行连着挑来的那一条(还没共享过的,存时取新值、同一批给那一行
// 也带上;正样本、盲看里挑来的只复制);打开的行带着 issue 的连着它;别处还共享着、原话改了要先问 all / only this;
// 内容没变不问;只有一处不问;挑来的记下 from。
import { describe, it, expect } from 'vitest'
import { planLineShares } from '../src/annotate/sharedLines'
import type { DraftLine } from '../src/annotate/draftLines'
import type { FeedbackRow } from '../src/annotate/feedback'
import type { AnnFeedback, AnnLine } from '../src/annotate/model'
import type { LinePick } from '../src/annotate/hints'

const fb = (id: string, lines: AnnLine[], extra: Partial<AnnFeedback> = {}): FeedbackRow => ({
  symbol: 'AAA',
  feedback: { id, pattern: 'p', app_id: 'app1', app_ver: 'v1', start: '2025-01-06', end: '2025-01-06', target: 'point',
              source: 'picked', lines, ...extra },
})
const picked = (from: string, line: number, body: AnnLine['body'], issue: string | null = null, share = true): LinePick =>
  ({ issue, from, line, share, nodes: [], body })
const draft = (text: string, extra: Partial<DraftLine> = {}): DraftLine => ({ text, nodes: [], ...extra })
let n = 0
const fresh = () => `i-pc-${++n}`
const plan = (lines: DraftLine[], rows: FeedbackRow[], choice: 'all' | 'only_this' | null = null, selfId: string | null = null) => {
  n = 0
  return planLineShares(lines, selfId, rows, choice, fresh)
}

const ROWS = [
  fb('f-pc-1', [{ body: ['追高'] }, { body: ['量不够'], issue: 'i-pc-7' }]),
  fb('f-pc-2', [{ body: ['量不够'], issue: 'i-pc-7', nodes: [{ node: 'step', seen: [], ver: 'v1' }] }]),
  fb('f-pc-3', [{ body: ['别处已改'], issue: 'i-pc-8' }]),
  fb('f-pc-4', [{ body: ['盲看'] }], { source: 'random', answer: 'neg' }),
]

describe('不共享的行', () => {
  it('没挑过、没带 issue:不带 issue,原来的 from 照带', () => {
    const p = plan([draft('自己写的'), draft('改过', { base: { body: ['原来'], from: 'f-pc-9' } })], ROWS)
    expect(p).toEqual({ ask: false, lines: [{}, { from: 'f-pc-9' }], writes: [], changed: [] })
  })
  it('正样本、盲看里挑来的只复制:只记 from', () => {
    const p = plan([draft('盲看', { pick: picked('f-pc-4', 0, ['盲看'], null, false) })], ROWS)
    expect(p).toEqual({ ask: false, lines: [{ from: 'f-pc-4' }], writes: [], changed: [] })
  })
})

describe('挑来一行还没共享过的', () => {
  const line = () => draft('追高', { pick: picked('f-pc-1', 0, ['追高']) })
  it('原话没改:取一个新值,同一批给挑来的那一行也带上', () => {
    expect(plan([line()], ROWS)).toEqual({
      ask: false, lines: [{ issue: 'i-pc-1', from: 'f-pc-1' }],
      writes: [{ issue: 'i-pc-1', body: ['追高'], join: { id: 'f-pc-1', line: 0 } }], changed: [] })
  })
  it('原话改了:先问;all 那一行也改成这一行、带上新值;only_this 只记 from', () => {
    const l = { ...line(), text: '追高了' }
    expect(plan([l], ROWS)).toMatchObject({ ask: true, writes: [], changed: [{ line: 0, places: 2 }] })
    expect(plan([l], ROWS, 'all')).toEqual({
      ask: false, lines: [{ issue: 'i-pc-1', from: 'f-pc-1' }],
      writes: [{ issue: 'i-pc-1', body: ['追高了'], join: { id: 'f-pc-1', line: 0 } }], changed: [{ line: 0, places: 2 }] })
    expect(plan([l], ROWS, 'only_this')).toMatchObject({ ask: false, lines: [{ from: 'f-pc-1' }], writes: [] })
  })
  it('同一行挑进两行:两行用同一个新值', () => {
    const p = plan([line(), line()], ROWS)
    expect(p.lines.map(l => l.issue)).toEqual(['i-pc-1', 'i-pc-1'])
  })
  it('挑来之后那一行已和别处共享了(有了 issue):照那个 issue 认', () => {
    const p = plan([draft('量不够', { pick: picked('f-pc-1', 1, ['量不够']) })], ROWS)
    expect(p).toEqual({ ask: false, lines: [{ issue: 'i-pc-7', from: 'f-pc-1' }], writes: [], changed: [] })
  })
  it('挑来的那一处已删:只有这一处,不带 issue、不问', () => {
    expect(plan([draft('改了', { pick: picked('f-pc-99', 0, ['原来']) })], ROWS))
      .toEqual({ ask: false, lines: [{ from: 'f-pc-99' }], writes: [], changed: [] })
  })
})

describe('连着已有 issue 的行', () => {
  const pickedShared = (text = '量不够') => draft(text, { pick: picked('f-pc-1', 1, ['量不够'], 'i-pc-7') })
  const opened = (text = '量不够') => draft(text, { base: { body: ['量不够'], issue: 'i-pc-7' } })
  it('原话没改:带上 issue,别处不动(挑来的、打开的一样)', () => {
    expect(plan([pickedShared()], ROWS)).toEqual({ ask: false, lines: [{ issue: 'i-pc-7', from: 'f-pc-1' }], writes: [], changed: [] })
    expect(plan([opened()], ROWS, null, 'f-pc-2')).toMatchObject({ ask: false, lines: [{ issue: 'i-pc-7' }], writes: [] })
  })
  it('原话改了:先问(连同这一处几处);all 带同一个 issue 的各行一起改;only_this 不带 issue', () => {
    expect(plan([pickedShared('量不够,缩量')], ROWS)).toMatchObject({ ask: true, changed: [{ line: 0, places: 3 }] })
    expect(plan([pickedShared('量不够,缩量')], ROWS, 'all')).toEqual({
      ask: false, lines: [{ issue: 'i-pc-7', from: 'f-pc-1' }], writes: [{ issue: 'i-pc-7', body: ['量不够,缩量'] }],
      changed: [{ line: 0, places: 3 }] })
    expect(plan([pickedShared('量不够,缩量')], ROWS, 'only_this'))
      .toMatchObject({ ask: false, lines: [{ from: 'f-pc-1' }], writes: [] })
    // 打开 f-pc-2 改字:别处只剩 f-pc-1,连同这一处 2 处
    expect(plan([opened('量也不够')], ROWS, null, 'f-pc-2')).toMatchObject({ ask: true, changed: [{ line: 0, places: 2 }] })
  })
  it('原子算原话的一部分:只标了原子也算改了', () => {
    const l = { ...opened(), atoms: [{ s: 0, e: 1 }] }
    expect(plan([l], ROWS, null, 'f-pc-2')).toMatchObject({ ask: true })
  })
  it('原来连着一个共享、又挑来另一整行:改连挑来的那一条,原来那个不问就离开(同旧形状的挑另一条就改指过去)', () => {
    const l = draft('别处已改', { base: { body: ['量不够'], issue: 'i-pc-7' }, pick: picked('f-pc-3', 0, ['别处已改'], 'i-pc-8') })
    expect(plan([l], ROWS, null, 'f-pc-2')).toEqual({ ask: false, lines: [{ issue: 'i-pc-8', from: 'f-pc-3' }], writes: [], changed: [] })
  })
  it('别处都没了(只有这一处):改了照存、issue 留着、不问', () => {
    expect(plan([draft('改了', { base: { body: ['别处已改'], issue: 'i-pc-8' } })], ROWS, null, 'f-pc-3'))
      .toEqual({ ask: false, lines: [{ issue: 'i-pc-8' }], writes: [], changed: [] })
  })
  it('跨 pattern 的别处也算(后端按 issue 值校验、不分 pattern)', () => {
    const rows = [...ROWS, fb('f-pc-5', [{ body: ['量不够'], issue: 'i-pc-7' }], { pattern: 'q' })]
    expect(plan([pickedShared('改了')], rows)).toMatchObject({ ask: true, changed: [{ line: 0, places: 4 }] })
  })
})
