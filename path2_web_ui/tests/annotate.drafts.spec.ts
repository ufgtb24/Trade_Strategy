/**
 * 写进定义(票 12):起草题在答题那一块里的纯函数(src/annotate/questions.ts:起草题不带图、approve / reject 不看图就存得了、
 * 存成回答记录、会话加的字单独成段、定义里不动的字和改动一起摆)与定义上看得出出处(src/annotate/lineAuthors.ts:读结果的 drafted_lines 对到显示的
 * 定义上,行数对不上不标)。
 */
import { describe, it, expect } from 'vitest'
import {
  DRAFT_CHOICES, addedSegs, answerProblems, chartOf, draftRows, isChoice, isDraft, replyOf,
  type AnswerDraft, type DraftPart, type DraftQuestion,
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

describe('起草题摆出整个定义:不动的字(kept)和改动一起', () => {
  const pattern = (base: string, definition: string, pieces: DraftPart['pieces']): DraftPart =>
    ({ target: 'pattern', name: 'new_step', base, definition, pieces })

  it('pattern 定义末尾加几句:原来那段在前、新句在后(只摆新句会被看成拿它当整个定义)', () => {
    const base = '跃迁函数走势，右侧企稳后站上新平台。\n新平台要缩量'
    const fresh = '「阶跃放量不够」是暂时利空。\n阶跃后时间较长，不该买。'
    expect(draftRows(pattern(base, `${base}\n${fresh}`, [{ new: fresh }]))).toEqual([{ kept: base }, { piece: { new: fresh } }])
  })

  it('pattern 定义中间换一句、删一句:不动的几行照定义的先后夹在中间', () => {
    const pieces = [{ old: '乙', new: '乙二' }, { old: '丁' }]
    expect(draftRows(pattern('甲\n乙\n丙\n丁\n戊', '甲\n乙二\n丙\n戊', pieces)))
      .toEqual([{ kept: '甲' }, { piece: pieces[0] }, { kept: '丙' }, { piece: pieces[1] }, { kept: '戊' }])
  })

  it('加的那句和定义里另一行一字不差:照样排得出全文', () => {
    const rows = draftRows(pattern('甲\n乙\n丙', '甲\n乙\n丙\n乙', [{ new: '乙' }]))
    expect(rows).toEqual([{ kept: '甲\n乙\n丙' }, { piece: { new: '乙' } }])
  })

  it('原来没有定义、整段换掉的没有不动的字;改动对不上定义的只列改动', () => {
    expect(draftRows(pattern('', '甲', [{ new: '甲' }]))).toEqual([{ piece: { new: '甲' } }])
    expect(draftRows(pattern('甲', '乙', [{ old: '甲', new: '乙' }]))).toEqual([{ piece: { old: '甲', new: '乙' } }])
    expect(draftRows(pattern('甲', '甲\n乙', [{ new: '丙' }]))).toEqual([{ piece: { new: '丙' } }])
  })

  it('特征定义加一条:不动的几行在前(不列出处、会话加),改动写着在哪', () => {
    const base = '在高位卖出离场。\n  出处：旧定义「离场」\n有一种就算：\n1. 快速跌回。\n  出处：f-pc-1「跌回」\n  会话加：快速'
    const piece = { at: '有一种就算 2', new: '持续阴跌', sources: ['f-pc-2「持续阴跌」'] }
    const part: DraftPart = { target: 'feature', name: '派发', feature: 'w-pc-1', base,
                              definition: `${base}\n2. 持续阴跌\n  出处：f-pc-2「持续阴跌」`, pieces: [piece] }
    expect(draftRows(part)).toEqual([{ kept: '在高位卖出离场。\n有一种就算：\n1. 快速跌回。' }, { piece }])
  })

  it('特征新建、旧写法整段改写:改动已经是全文,没有不动的字', () => {
    const entry = { at: '释义', new: '放大' }
    expect(draftRows({ target: 'feature', name: '放量', feature: null, base: '', definition: '放大', pieces: [entry] }))
      .toEqual([{ piece: entry }])
    expect(draftRows({ target: 'feature', name: '放量', feature: 'w-pc-4', base: '放大', definition: '放大\n都要有：\n1. 突破',
                       pieces: [{ old: '放大' }, entry] })).toEqual([{ piece: { old: '放大' } }, { piece: entry }])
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
