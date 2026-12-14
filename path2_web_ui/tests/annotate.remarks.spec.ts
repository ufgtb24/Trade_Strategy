/**
 * 贴在页面上的说明的纯函数(src/annotate/remarks.ts):贴在哪、他点没点「不对」、点「不对」存成什么(和后端
 * path2_web/annotation/store.py「回答记录」同一形状:value wrong、question 是说明编号)、说明贴着的那张图、先后;
 * 以及「不对」不算题的作答(src/annotate/questions.ts 的 answeredKeys)。
 */
import { describe, it, expect } from 'vitest'
import {
  pinOf, remarkChart, remarkKey, remarkOrder, remarksOnFeedback, wrongMarks, wrongReply, type Remark,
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
