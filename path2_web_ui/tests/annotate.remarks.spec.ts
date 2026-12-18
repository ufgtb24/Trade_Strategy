/**
 * 贴在页面上的说明的纯函数(src/annotate/remarks.ts):贴在哪、他点没点「不对」、点「不对」存成什么(和后端
 * path2_web/annotation/store.py「回答记录」同一形状:value wrong、question 是说明编号)、说明贴着的那张图、先后;
 * 贴在题旁的:他对那道题的作答、哪几条画在还摆着的题下面;以及「不对」不算题的作答(src/annotate/questions.ts 的
 * answeredKeys);挪出去的旁注(deferred)贴在哪照样认、没有「不对」,只在别处看不出没处理时显示。
 */
import { describe, it, expect } from 'vitest'
import {
  canBeWrong, deferredShown,
  pinOf, questionAnswer, remarkChart, remarkKey, remarkOrder, remarksOnFeedback, remarksOnQuestions, wrongMarks, wrongReply,
  type Remark,
} from '../src/annotate/remarks'
import { answeredKeys, type BuyQuestion, type ChoiceQuestion } from '../src/annotate/questions'
import type { AnnState } from '../src/annotate/model'

const remark = (id: string, extra: Partial<Remark> = {}): Remark => ({
  schema: 1, id, pattern: 'new_step', created: '2026-12-14T10:00:00Z', machine: 'pc', round: '2026-12-14-1',
  kind: 'read_as', read: '按阶跃冲高时看', change: '这几天不再买', question: 'q-pc-1', ...extra,
} as Remark)
const state = (extra: Partial<AnnState> = {}): AnnState => ({
  machine: 'pc', data_fingerprint: null, features: [], patterns: [], charts: [], ...extra,
})

describe('贴在哪', () => {
  it('题、反馈、样本、一张图各认得出', () => {
    expect(pinOf(remark('x-pc-1'))).toBe('question')
    expect(pinOf(remark('x-pc-2', { question: undefined, feedback: 'f-pc-3' }))).toBe('feedback')
    expect(pinOf(remark('x-pc-3', { question: undefined, sample: 's-pc-3' }))).toBe('sample')
    expect(pinOf(remark('x-pc-4', { question: undefined, symbol: 'AAA', date: '2025-01-08' }))).toBe('chart')
  })

  it('说明贴着的那张图:题的图、样本那天、反馈那段的起点、给的那张图;不带图的题为 null', () => {
    const buy: BuyQuestion = { schema: 1, id: 'q-pc-1', pattern: 'new_step', type: 'buy', created: '', machine: 'pc',
                               rank: 1, symbol: 'AAA', date: '2025-01-08', unannotated: false }
    const bare: ChoiceQuestion = { schema: 1, id: 'q-pc-2', pattern: 'new_step', type: 'cap', created: '', machine: 'pc',
                                   rank: 1, topic: 't', text: 't', options: ['甲', '乙'], recommendation: 'a' }
    const st = state({ charts: [{ symbol: 'BBB', boxes: [],
      samples: [{ id: 's-pc-5', date: '2024-03-01', pattern: 'new_step', judgment: 'pos', members: [] }],
      feedback: [{ id: 'f-pc-6', pattern: 'new_step', app_id: 'a', app_ver: 'v', start: '2024-05-02', end: '2024-05-09',
                   target: 'range', source: 'picked', note: '放量不够' }] }] })
    expect(remarkChart(remark('x-pc-1'), [buy, bare], st)).toEqual({ symbol: 'AAA', date: '2025-01-08' })
    expect(remarkChart(remark('x-pc-1', { question: 'q-pc-2' }), [buy, bare], st)).toBeNull()
    expect(remarkChart(remark('x-pc-1', { question: undefined, sample: 's-pc-5' }), [], st))
      .toEqual({ symbol: 'BBB', date: '2024-03-01' })
    expect(remarkChart(remark('x-pc-1', { question: undefined, feedback: 'f-pc-6' }), [], st))
      .toEqual({ symbol: 'BBB', date: '2024-05-02' })
    expect(remarkChart(remark('x-pc-1', { question: undefined, symbol: 'CCC', date: '2023-01-03' }), [], null))
      .toEqual({ symbol: 'CCC', date: '2023-01-03' })
  })
})

describe('挪出去的旁注', () => {
  it('deferred 贴在哪照样认、落到那张图;不能点「不对」,读法与其余说明能', () => {
    const d = remark('x-pc-8', { kind: 'deferred', question: undefined, feedback: 'f-pc-6' } as Partial<Remark>)
    expect(pinOf(d)).toBe('feedback')
    const st = state({ charts: [{ symbol: 'BBB', boxes: [], samples: [],
      feedback: [{ id: 'f-pc-6', pattern: 'new_step', app_id: 'a', app_ver: 'v', start: '2024-05-02', end: '2024-05-09',
                   target: 'range', source: 'picked', note: '放量不够' }] }] })
    expect(remarkChart(d, [], st)).toEqual({ symbol: 'BBB', date: '2024-05-02' })
    expect(canBeWrong(d)).toBe(false)
    expect(canBeWrong(remark('x-pc-1'))).toBe(true)
    expect(canBeWrong(remark('x-pc-2', { kind: 'remark', text: '一句' } as Partial<Remark>))).toBe(true)
  })
})

describe('挪出去的旁注显不显示(deferredShown)', () => {
  const at = '2026-12-14T10:00:00Z'
  const pin = (p: Partial<Remark>) => remark('x-pc-8', { kind: 'deferred', question: undefined, created: at, ...p } as Partial<Remark>)
  const ask = (id: string, created: string, symbol = 'BBB', date = '2024-03-01'): BuyQuestion =>
    ({ schema: 1, id, pattern: 'new_step', type: 'buy', created, machine: 'pc', rank: 1, symbol, date, unannotated: false })
  const st = state({ charts: [{ symbol: 'BBB', boxes: [],
    samples: [{ id: 's-pc-5', date: '2024-03-01', pattern: 'new_step', judgment: 'pos', members: [] }],
    feedback: [{ id: 'f-pc-6', pattern: 'new_step', app_id: 'a', app_ver: 'v', start: '2024-05-02', end: '2024-05-09',
                 target: 'range', source: 'picked', note: '放量不够' }] }] })

  it('反馈的不显示,也不贴在那条反馈下面;别的说明照贴', () => {
    const d = pin({ feedback: 'f-pc-6' }), r = remark('x-pc-9', { question: undefined, feedback: 'f-pc-6' })
    expect(deferredShown(d, [], st)).toBe(false)
    expect(remarksOnFeedback([d, r], 'f-pc-6')).toEqual([r])
  })

  it('题、样本、图的显示;样本删掉了的不显示', () => {
    expect(deferredShown(pin({ question: 'q-pc-1' }), [ask('q-pc-1', at)], st)).toBe(true)
    expect(deferredShown(pin({ sample: 's-pc-5' }), [], st)).toBe(true)
    expect(deferredShown(pin({ sample: 's-pc-404' }), [], st)).toBe(false)
    expect(deferredShown(pin({ symbol: 'BBB', date: '2024-03-01' }), [], st)).toBe(true)
  })

  it('之后另摆了问同一张图的题就不显示;早先就有的题、别的图别的 pattern 的题不算', () => {
    const later = '2026-12-14T10:05:00Z', earlier = '2026-12-14T09:00:00Z'
    const d = pin({ sample: 's-pc-5' })
    expect(deferredShown(d, [ask('q-pc-2', later)], st)).toBe(false)
    expect(deferredShown(d, [ask('q-pc-2', earlier)], st)).toBe(true)
    expect(deferredShown(d, [ask('q-pc-2', later, 'BBB', '2024-03-04')], st)).toBe(true)
    expect(deferredShown(d, [{ ...ask('q-pc-2', later), pattern: 'other' }], st)).toBe(true)
  })
})

describe('「不对」', () => {
  it('点「不对」存成 value wrong、question 是说明编号的回答记录;读回按说明认,不当成题的作答', () => {
    const r = remark('x-pc-7')
    expect(wrongReply(r, 'r-pc-9')).toEqual({ id: 'r-pc-9', pattern: 'new_step', question: 'x-pc-7', value: 'wrong' })
    const st = state({ replies: [
      { id: 'r-pc-1', pattern: 'new_step', question: 'q-pc-1', value: 'choice', option: 'a' },
      { id: 'r-pc-9', pattern: 'new_step', question: 'x-pc-7', value: 'wrong' },
    ] })
    expect([...wrongMarks(st)]).toEqual([[remarkKey('new_step', 'x-pc-7'), 'r-pc-9']])
    expect([...answeredKeys(st)]).toEqual([`new_step\u0000q-pc-1`])
    expect(wrongMarks(null).size).toBe(0)
  })
})

describe('先后与挑出', () => {
  it('新写的在前;贴在某条反馈旁的挑得出', () => {
    const a = remark('x-pc-1', { created: '2026-12-14T10:00:00Z' })
    const b = remark('x-pc-2', { created: '2026-12-14T11:00:00Z', question: undefined, feedback: 'f-pc-3' })
    const c = remark('x-pc-3', { created: '2026-12-14T11:00:00Z', kind: 'remark', text: '两种对不上' } as Partial<Remark>)
    expect(remarkOrder([a, b, c]).map(x => x.id)).toEqual(['x-pc-3', 'x-pc-2', 'x-pc-1'])
    expect(remarksOnFeedback([a, b, c], 'f-pc-3').map(x => x.id)).toEqual(['x-pc-2'])
  })
})

describe('贴在题旁的', () => {
  const choice: ChoiceQuestion = { schema: 1, id: 'q-pc-1', pattern: 'new_step', type: 'reading', created: '', machine: 'pc',
                                   rank: 1, topic: '上方有前高', text: '前高按哪段看？', options: ['甲读法', '乙读法'], recommendation: 'a' }
  const buy: BuyQuestion = { schema: 1, id: 'q-pc-2', pattern: 'new_step', type: 'buy', created: '', machine: 'pc',
                             rank: 1, symbol: 'AAA', date: '2025-01-08', unannotated: false }

  it('他的作答:选择题带他点的选项原文;该不该买的题是题带出的作答;「不对」不算;没答为 null', () => {
    const st = state({
      replies: [{ id: 'r-pc-9', pattern: 'new_step', question: 'x-pc-1', value: 'wrong' },
                { id: 'r-pc-10', pattern: 'new_step', question: 'q-pc-1', value: 'choice', option: 'b' }],
      charts: [{ symbol: 'AAA', boxes: [], samples: [],
                 feedback: [{ id: 'f-pc-6', pattern: 'new_step', app_id: 'a', app_ver: 'v', start: '2025-01-08',
                              end: '2025-01-08', target: 'point', source: 'asked', answer: 'neg', question: 'q-pc-2', note: '' }] }],
    })
    expect(questionAnswer(choice, st)).toEqual({ value: 'choice', option: '乙读法' })
    expect(questionAnswer(buy, st)).toEqual({ value: 'neg', option: null })
    expect(questionAnswer(choice, state())).toBeNull()
    expect(questionAnswer({ ...choice, id: 'x-pc-1' } as ChoiceQuestion, st)).toBeNull()
  })

  it('画在题下面的:只挑贴在给的这几道题旁的,按原来的先后', () => {
    const rs = [remark('x-pc-3'), remark('x-pc-2', { question: 'q-pc-2' }), remark('x-pc-1'),
                remark('x-pc-4', { question: undefined, feedback: 'f-pc-6' }), remark('x-pc-5', { question: 'q-pc-1', pattern: 'W底' })]
    const m = remarksOnQuestions(rs, [choice])
    expect([...m.keys()]).toHaveLength(1)
    expect([...m.values()][0].map(r => r.id)).toEqual(['x-pc-3', 'x-pc-1'])
  })
})
