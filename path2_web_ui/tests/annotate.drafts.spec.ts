/**
 * 写进定义(票 12):起草题在答题那一块里的纯函数(src/annotate/questions.ts:起草题不带图、approve / reject 不看图就存得了、
 * 存成回答记录、会话加的字单独成段)与定义上看得出出处(src/annotate/lineAuthors.ts:读结果的 drafted_lines 对到显示的
 * 定义上,行数对不上不标)。
 */
import { describe, it, expect } from 'vitest'
import {
  DRAFT_CHOICES, addedSegs, answerProblems, chartOf, isChoice, isDraft, replyOf, type AnswerDraft, type DraftQuestion,
} from '../src/annotate/questions'
import { definitionRows, draftedTip, lineAuthors, segLines } from '../src/annotate/lineAuthors'
import type { AnnRead } from '../src/annotate/model'
import { tipLang, tipText } from '../src/i18n/tipText'

const draft: DraftQuestion = {
  schema: 1, id: 'q-pc-3', pattern: 'new_step', type: 'draft', created: '2026-12-14T10:00:00Z', machine: 'pc', rank: 1,
  topic: '你 12-14 说的「这种别买」写进定义',
  parts: [{ target: 'pattern', name: 'new_step', base: '甲', definition: '甲\n几天之内跌回的别买',
            pieces: [{ new: '几天之内跌回的别买' }], sources: ['对话 2026-12-14「跌回的别买」'], added: ['几天之内'] }],
}
const d = (extra: Partial<AnswerDraft>): AnswerDraft => ({ choice: null, option: null, scope: null, note: '', ...extra })

describe('起草题', () => {
  it('不是选择题、不带图;推荐的 approve 排第一', () => {
    expect(isDraft(draft)).toBe(true)
    expect(isChoice(draft)).toBe(false)
    expect(chartOf(draft)).toBeNull()
    expect(DRAFT_CHOICES[0]).toBe('approve')
  })

  it('approve / reject 不看图就存得了,存成回答记录(附的话去掉首尾空白)', () => {
    expect(answerProblems(d({ choice: 'approve' }), null)).toEqual([])
    expect(answerProblems(d({ choice: 'reject' }), null)).toEqual([])
    expect(replyOf(draft, d({ choice: 'approve' }), 'r-pc-9'))
      .toEqual({ id: 'r-pc-9', pattern: 'new_step', question: 'q-pc-3', value: 'approve' })
    expect(replyOf(draft, d({ choice: 'reject', note: ' 别加几天之内 ' }), 'r-pc-9'))
      .toEqual({ id: 'r-pc-9', pattern: 'new_step', question: 'q-pc-3', value: 'reject', note: '别加几天之内' })
  })

  it('新句里会话加的字单独成段,出现几处标几处;没有会话加的整句一段', () => {
    expect(addedSegs('几天之内跌回，几天之内', ['几天之内']))
      .toEqual([{ text: '几天之内', added: true }, { text: '跌回，', added: false }, { text: '几天之内', added: true }])
    expect(addedSegs('跌回的别买', undefined)).toEqual([{ text: '跌回的别买', added: false }])
    expect(addedSegs('跌回', ['', '没有的字'])).toEqual([{ text: '跌回', added: false }])
  })
})

describe('定义上看得出出处', () => {
  const server = { drafted_lines: { pattern: { new_step: [null, { question: 'q-pc-3' }] }, feature: {} } } as unknown as AnnRead

  it('行数和显示的定义对得上才标;没有会话起草的行、没被会话代写过的为 null', () => {
    expect(lineAuthors(server, 'pattern', 'new_step', '甲\n乙')).toEqual([null, { question: 'q-pc-3' }])
    expect(lineAuthors(server, 'pattern', 'new_step', '甲\n乙\n他刚加的一行')).toBeNull()
    expect(lineAuthors(server, 'pattern', 'other', '甲')).toBeNull()
    expect(lineAuthors(null, 'feature', 'w-pc-1', '甲')).toBeNull()
    const his = { drafted_lines: { pattern: { p: [null] }, feature: {} } } as unknown as AnnRead
    expect(lineAuthors(his, 'pattern', 'p', '甲')).toBeNull()
  })

  it('只读显示分块:有会话起草的行时一行一块(段里的换行切掉),否则整段一块', () => {
    const segs = [{ text: '甲\n乙' }, { text: '丙' }, { text: '\n丁' }]
    expect(segLines(segs).map(r => r.map(g => g.text))).toEqual([['甲'], ['乙', '丙'], ['丁']])
    const authors = [null, { question: 'q-pc-3' }, null]
    expect(definitionRows(segs, authors).authors).toEqual(authors)
    expect(definitionRows(segs, null)).toEqual({ rows: [segs], authors: null })
    expect(definitionRows(segs, [null, null]).authors).toBeNull()          // 对不上不标
  })

  it('会话起草的那一行悬停写是哪道起草题;旧批次没有题号;他写的没有悬停', () => {
    tipLang.value = 'zh'
    expect(tipText(draftedTip({ question: 'q-pc-3' }))).toContain('题 q-pc-3')
    expect(tipText(draftedTip({ question: null }))).toContain('起草题出现之前写的')
    expect(draftedTip(null)).toBeNull()
    tipLang.value = 'en'
  })
})
