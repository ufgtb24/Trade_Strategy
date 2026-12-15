/**
 * 答题那一块的纯函数(src/annotate/questions.ts):哪些题还摆着、怎么排、答法的先后与推荐、答「不是」时这一天 / 这一族的
 * 范围、存不了的原因、作答存成什么(和后端 path2_web/annotation/store.py「题带出的作答」「回答记录」同一形状);
 * 选择题(票 06):选项的先后与推荐、不看图就存得了、点了选项存成 choice 回答记录、带不带图。
 * 逐天题与改判(票 11):upheld / cleared 存成自带反馈编号与日期的回答记录;改判不算题的作答;页面上对那一天说过的
 * 逐天题不再摆;悬停里 skill 判的两组单列。会话在对话里替他记下作答的题(账本,后端对好)也不再摆。
 */
import { describe, it, expect } from 'vitest'
import {
  CHOICE_TYPES, answerProblems, answeredKeys, askedFeedback, buyRanges, chartOf, chatAnsweredKeys, choiceOrder,
  dayVerdictReply, isChoice, isDay, openQuestions, optionOrder, optionText, replyOf, shownRecommendation,
  type AnswerDraft, type BuyQuestion, type ChoiceQuestion, type DayQuestion,
} from '../src/annotate/questions'
import { feedbackDaysLines } from '../src/render/feedbackStrip'
import type { AnnState } from '../src/annotate/model'
import type { EventDict, HitDict } from '../src/types'

const q = (id: string, extra: Partial<BuyQuestion> = {}): BuyQuestion => ({
  schema: 1, id, pattern: 'new_step', type: 'buy', created: '2026-12-14T10:00:00Z', machine: 'pc', rank: 1,
  symbol: 'AAA', date: '2025-01-08', unannotated: false, ...extra,
})
const state = (extra: Partial<AnnState> = {}): AnnState => ({
  machine: 'pc', data_fingerprint: null, features: [], patterns: [], charts: [], ...extra,
})

describe('摆着的题', () => {
  it('有作答(题带出的作答或回答记录)的不再摆;别的 pattern 同号的题照摆;按 rank、摆题时刻、题号排', () => {
    const qs = [q('q-pc-1', { rank: 2 }), q('q-pc-2'), q('q-pc-3', { created: '2026-12-14T09:00:00Z' }), q('q-pc-10'),
                q('q-pc-4'), q('q-pc-5'), q('q-pc-1', { pattern: 'bb' })]
    const st = state({
      charts: [{ symbol: 'AAA', boxes: [], samples: [], feedback: [
        { id: 'f-pc-9', pattern: 'new_step', app_id: 'a', app_ver: 'v', start: '2025-01-08', end: '2025-01-08',
          target: 'point', source: 'asked', answer: 'pos', question: 'q-pc-4' },
        { id: 'f-pc-8', pattern: 'new_step', app_id: 'a', app_ver: 'v', start: '2025-01-08', end: '2025-01-08',
          target: 'point', source: 'picked', note: '自己挑的不算作答' },
      ] }],
      replies: [{ id: 'r-pc-7', pattern: 'new_step', question: 'q-pc-5', value: 'later' }],
    })
    expect([...answeredKeys(st)].length).toBe(2)
    expect(openQuestions(qs, st).map(x => `${x.pattern}/${x.id}`))
      .toEqual(['new_step/q-pc-3', 'bb/q-pc-1', 'new_step/q-pc-2', 'new_step/q-pc-10', 'new_step/q-pc-1'])
    expect(openQuestions(qs, null)).toHaveLength(7)
  })
  it('会话在对话里替他记下作答的(GET /questions 的 chat_answers)也不再摆,只按 pattern 与题号对;没给照旧', () => {
    const qs = [q('q-pc-1'), q('q-pc-2'), q('q-pc-2', { pattern: 'bb' })]
    const chat = chatAnsweredKeys([{ pattern: 'new_step', question: 'q-pc-2', value: 'no', at: '2026-12-14T10:00:00Z',
                                     quote: '这天不该买' }])
    expect(openQuestions(qs, null, chat).map(x => `${x.pattern}/${x.id}`)).toEqual(['new_step/q-pc-1', 'bb/q-pc-2'])
    expect(chatAnsweredKeys(undefined).size).toBe(0)
    expect(openQuestions(qs, null)).toHaveLength(3)
  })
})

describe('答法的先后与推荐', () => {
  it('带了 about 才有 other;推荐的排第一;没标过的买点不显示推荐', () => {
    expect(choiceOrder(q('a'))).toEqual(['yes', 'no'])
    expect(choiceOrder(q('a', { about: '放量够不够' }))).toEqual(['yes', 'no', 'other'])
    expect(choiceOrder(q('a', { about: '放量够不够', recommendation: 'no' }))).toEqual(['no', 'yes', 'other'])
    expect(shownRecommendation(q('a', { recommendation: 'no' }))).toBe('no')
    expect(shownRecommendation(q('a', { unannotated: true, recommendation: 'no' }))).toBeNull()
    expect(choiceOrder(q('a', { unannotated: true, recommendation: 'no' }))).toEqual(['yes', 'no'])
  })
})

// 容器 plateau 引用 step / today;买点 node = plateau.today,基准 node = step。
// 一族(起点 0):阶跃到 2、今天 4;阶跃到 2、今天 5～6。另一族(起点 1):阶跃到 3、今天 6。
const ev = (node: string, s: number, e: number, idx = 0, child_refs: Record<string, string[]> = {}): EventDict =>
  ({ instance_id: `${node}_${s}_${e}#${idx}`, node_id: node, instance_idx: idx, start_idx: s, end_idx: e, child_refs })
const S2 = ev('step', 2, 2), S3 = ev('step', 3, 3), T4 = ev('today', 4, 4), T6 = ev('today', 5, 6), U6 = ev('today', 6, 6)
const P4 = ev('plateau', 0, 4, 0, { step: [S2.instance_id], today: [T4.instance_id] })
const P6 = ev('plateau', 0, 6, 0, { step: [S2.instance_id], today: [T6.instance_id] })
const Q6 = ev('plateau', 1, 6, 0, { step: [S3.instance_id], today: [U6.instance_id] })
const hit = (id: string, p: EventDict): HitDict => ({
  hit_id: id, start_idx: p.start_idx, end_idx: p.end_idx, node_index: { plateau: p.instance_id }, children: [] })
const EVENTS = [S2, S3, T4, T6, U6, P4, P6, Q6]
const HITS = [hit('h4', P4), hit('h6', P6), hit('k6', Q6)]
const DATES = ['2025-01-02', '2025-01-03', '2025-01-06', '2025-01-07', '2025-01-08', '2025-01-09', '2025-01-10']
const ranges = (date: string, ref: string | null = 'step') => buyRanges(HITS, EVENTS, 'plateau.today', DATES, date, ref)

describe('这一天 / 这一族的范围', () => {
  it('这一天:那天在买的 hit 的基准 event 起止;这一族:第一个在买的 hit 那一族的全部买点日、起点', () => {
    expect(ranges('2025-01-08')).toEqual({
      point: { start: '2025-01-08', end: '2025-01-08', reference: { node: 'step', spans: [['2025-01-06', '2025-01-06']] } },
      family: { start: '2025-01-08', end: '2025-01-10', family_start: '2025-01-02',
                reference: { node: 'step', spans: [['2025-01-06', '2025-01-06']] } },
    })
    // 01-10 两族都在买:这一天收两段;这一族取第一个在买的(起点 0 那族)
    const r = ranges('2025-01-10')
    expect(r.point?.reference.spans).toEqual([['2025-01-06', '2025-01-06'], ['2025-01-07', '2025-01-07']])
    expect(r.family?.family_start).toBe('2025-01-02')
  })

  it('那天不买、不是交易日、没声明基准 node:都取不出', () => {
    expect(ranges('2025-01-07')).toEqual({ point: null, family: null })
    expect(ranges('2025-01-04')).toEqual({ point: null, family: null })
    expect(ranges('2025-01-08', null)).toEqual({ point: null, family: null })
  })
})

describe('存不了的原因与存成什么', () => {
  const d = (extra: Partial<AnswerDraft>): AnswerDraft => ({ choice: null, option: null, scope: null, note: '', ...extra })
  const r8 = ranges('2025-01-08')

  it('没点答法;no / other 没点这一天 / 这一族;other 没写话;那天不买时答不了 yes / no,drop / later 照样能存', () => {
    expect(answerProblems(d({}), r8)).toEqual(['choice'])
    expect(answerProblems(d({ choice: 'yes' }), r8)).toEqual([])
    expect(answerProblems(d({ choice: 'no' }), r8)).toEqual(['scope'])
    expect(answerProblems(d({ choice: 'no', scope: 'family' }), r8)).toEqual([])
    expect(answerProblems(d({ choice: 'other', scope: 'point' }), r8)).toEqual(['note'])
    expect(answerProblems(d({ choice: 'other', scope: 'point', note: '是派发' }), r8)).toEqual([])
    expect(answerProblems(d({ choice: 'yes' }), null)).toEqual(['not_bought'])
    expect(answerProblems(d({ choice: 'no', scope: 'point' }), ranges('2025-01-07'))).toEqual(['not_bought'])
    expect(answerProblems(d({ choice: 'drop' }), null)).toEqual([])
    expect(answerProblems(d({ choice: 'later', note: '等改切法' }), null)).toEqual([])
  })

  it('yes 是那一天;no 点这一族存成 family;other 另带 other;附话去首尾空白、空的不带;drop / later 是回答记录', () => {
    const o = { id: 'f-pc-3', app_id: 'new_step', app_ver: 'v1' }
    expect(askedFeedback(q('q-pc-1'), d({ choice: 'yes', note: '  ' }), r8, o)).toEqual({
      id: 'f-pc-3', pattern: 'new_step', app_id: 'new_step', app_ver: 'v1', start: '2025-01-08', end: '2025-01-08',
      target: 'point', source: 'asked', answer: 'pos', reference: r8.point!.reference, question: 'q-pc-1',
    })
    expect(askedFeedback(q('q-pc-1'), d({ choice: 'no', scope: 'family', note: ' 派发了 ' }), r8, o)).toEqual({
      id: 'f-pc-3', pattern: 'new_step', app_id: 'new_step', app_ver: 'v1', start: '2025-01-08', end: '2025-01-10',
      target: 'family', source: 'asked', answer: 'neg', reference: r8.family!.reference, question: 'q-pc-1',
      note: '派发了', family_start: '2025-01-02',
    })
    const other = askedFeedback(q('q-pc-1'), d({ choice: 'other', scope: 'point', note: '是派发' }), r8, o)
    expect([other.target, other.answer, other.other, other.note]).toEqual(['point', 'neg', true, '是派发'])
    expect(replyOf(q('q-pc-2'), d({ choice: 'later', note: '等改切法' }), 'r-pc-4'))
      .toEqual({ id: 'r-pc-4', pattern: 'new_step', question: 'q-pc-2', value: 'later', note: '等改切法' })
    expect(replyOf(q('q-pc-2'), d({ choice: 'drop' }), 'r-pc-4'))
      .toEqual({ id: 'r-pc-4', pattern: 'new_step', question: 'q-pc-2', value: 'drop' })
  })
})

describe('选择题', () => {
  const c = (id: string, extra: Partial<ChoiceQuestion> = {}): ChoiceQuestion => ({
    schema: 1, id, pattern: 'new_step', type: 'reading', created: '2026-12-14T10:00:00Z', machine: 'pc', rank: 1,
    topic: '你 11-17 说的「上方有前高」', text: '前高按哪段看？', options: ['按阶跃冲高时看', '按之前的下跌横盘里看', '都算'],
    recommendation: 'b', ...extra,
  })
  const d = (extra: Partial<AnswerDraft>): AnswerDraft => ({ choice: null, option: null, scope: null, note: '', ...extra })

  it('推荐的选项排第一、其余照题里的先后;选项原文按键取;带不带图', () => {
    expect(optionOrder(c('q-pc-1')).map(o => o.key)).toEqual(['b', 'a', 'c'])
    expect(optionOrder(c('q-pc-1', { recommendation: 'a', options: ['甲', '乙'] })))
      .toEqual([{ key: 'a', text: '甲' }, { key: 'b', text: '乙' }])
    expect([optionText(c('q-pc-1'), 'c'), optionText(c('q-pc-1', { options: ['甲', '乙'] }), 'c')]).toEqual(['都算', null])
    expect([isChoice(c('q-pc-1')), isChoice(q('q-pc-2'))]).toEqual([true, false])
    expect(chartOf(c('q-pc-1'))).toBeNull()
    expect(chartOf(c('q-pc-1', { symbol: 'AAA', date: '2025-01-08' }))).toEqual({ symbol: 'AAA', date: '2025-01-08' })
    expect(CHOICE_TYPES).toHaveLength(11)
  })

  it('点了选项就存得了(不看图);没点选项存不了;存成 choice 回答记录、带选项键,附话去首尾空白', () => {
    expect(answerProblems(d({ choice: 'option' }), null)).toEqual(['choice'])
    expect(answerProblems(d({ choice: 'option', option: 'b' }), null)).toEqual([])
    expect(replyOf(c('q-pc-1'), d({ choice: 'option', option: 'b', note: ' 横盘里那个才算 ' }), 'r-pc-5')).toEqual({
      id: 'r-pc-5', pattern: 'new_step', question: 'q-pc-1', value: 'choice', note: '横盘里那个才算', option: 'b' })
    expect(replyOf(c('q-pc-1'), d({ choice: 'drop' }), 'r-pc-5'))
      .toEqual({ id: 'r-pc-5', pattern: 'new_step', question: 'q-pc-1', value: 'drop' })
  })

  it('选择题与该不该买的题混着摆:按 rank 排;回答记录 choice 也算作答', () => {
    const st = state({ replies: [{ id: 'r-pc-9', pattern: 'new_step', question: 'q-pc-3', value: 'choice', option: 'a' }] })
    expect(openQuestions([c('q-pc-3'), q('q-pc-1', { rank: 2 }), c('q-pc-2', { type: 'chat' })], st).map(x => x.id))
      .toEqual(['q-pc-2', 'q-pc-1'])
  })
})

describe('逐天题与他对某一天说的(票 11)', () => {
  const day = (id: string, extra: Partial<DayQuestion> = {}): DayQuestion => ({
    schema: 1, id, pattern: 'new_step', type: 'day', created: '2026-12-15T10:00:00Z', machine: 'pc', rank: 5,
    symbol: 'AAA', date: '2025-05-08', feedback: 'f-pc-92', marked: ['2025-03-18', '2025-03-25'],
    lines: [{ body: '相对成交量不够大', nodes: ['step'] }], ...extra,
  })
  it('逐天题不看图、点 upheld / cleared 就存得了,存成带反馈编号与日期的回答记录', () => {
    const d: AnswerDraft = { choice: 'upheld', option: null, scope: null, note: ' 还是不够 ' }
    expect(answerProblems(d, null)).toEqual([])
    expect(replyOf(day('q-pc-1'), d, 'r-pc-1')).toEqual({
      id: 'r-pc-1', pattern: 'new_step', question: 'q-pc-1', value: 'upheld', note: '还是不够',
      feedback: 'f-pc-92', date: '2025-05-08' })
    expect(isDay(day('q-pc-1')) && chartOf(day('q-pc-1'))).toEqual({ symbol: 'AAA', date: '2025-05-08' })
  })
  it('改判是 question 为 null 的回答记录,不算哪道题的作答;他在页面上对那一天说过,那道逐天题不再摆', () => {
    const said = dayVerdictReply('new_step', 'f-pc-92', '2025-05-08', 'cleared', 'r-pc-2')
    expect(said).toEqual({ id: 'r-pc-2', pattern: 'new_step', question: null, value: 'cleared', feedback: 'f-pc-92',
                           date: '2025-05-08' })
    const st = state({ replies: [said] })
    expect([...answeredKeys(st)]).toEqual([])
    expect(openQuestions([day('q-pc-1'), day('q-pc-2', { date: '2025-05-09' })], st).map(x => x.id)).toEqual(['q-pc-2'])
  })
})

describe('反馈悬停里的按天来由(票 11)', () => {
  it('skill 判的两组单列在他说的几组后面,没有就不写;老后端没这两个键照常', () => {
    const base = { in_range: [], upheld: ['2025-05-01'], unjudged: [], cleared: ['2025-05-02'], pos_sample: [] }
    expect(feedbackDaysLines({ ...base, skill_upheld: ['2025-05-08'], skill_cleared: ['2025-05-09', '2025-05-12'] }))
      .toEqual(['in_range: none', 'upheld: 2025-05-01', 'cleared: 2025-05-02', 'skill_upheld: 2025-05-08',
                'skill_cleared: 2025-05-09, 2025-05-12'])
    expect(feedbackDaysLines(base)).toEqual(['in_range: none', 'upheld: 2025-05-01', 'cleared: 2025-05-02'])
  })
})
