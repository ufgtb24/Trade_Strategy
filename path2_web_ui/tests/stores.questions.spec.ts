/**
 * 答题那一块的 store(src/stores/questions.ts)里答过的题:点开就是存着的答案;点别的选项当场原地改那条记录(编号不变、只有
 * 一条);undo 退回改之前;附的话要 save 才存;第一次答的照旧关上那一格、undo 又摆回来;对话里答的在页面上改成页面记录;
 * 没存成的退回存着的答案;写进定义的起草题不让改;改答案不换位置;「不是」的反馈在侧栏里写过的,改成别的要 save 才存;
 * 逐天题的答案是在反馈面板上改判的,只能在还算 / 不算之间改。引的标注改过的:他改了反馈、存好就重取一次题,当场标得出;
 * 只存别的(答题、画框)不重取;要他判的全过时的题收走、不算还摆着,正开着的等他收起再收,改回来就回来。后端换成内存里的假实现(同 stores.feedback-deny-add.spec.ts)。
 */
import { describe, it, expect, beforeEach, vi } from 'vitest'
import { setActivePinia, createPinia } from 'pinia'
import type { AnnOp, AnnRead } from '../src/annotate/model'
import type { ChoiceQuestion, DraftQuestion } from '../src/annotate/questions'

const fake = vi.hoisted(() => ({ read: null as any, batches: [] as any[], n: 0, questions: [] as any[], chat: [] as any[], outdated: [] as any[], fetched: 0, refuse: false }))

vi.mock('../src/api', async (orig) => {
  const m: Record<string, any> = await orig()
  const model = await vi.importActual<typeof import('../src/annotate/model')>('../src/annotate/model')
  const out: Record<string, any> = Object.fromEntries(Object.entries(m).map(([k, v]) =>
    [k, typeof v === 'function' && /^[a-z]/.test(k) ? vi.fn(() => new Promise(() => {})) : v]))
  return {
    ...out,
    getAnnotations: async () => structuredClone(fake.read),
    getQuestions: async () => {
      fake.fetched += 1
      return structuredClone({ questions: fake.questions, chat_answers: fake.chat, outdated: fake.outdated, problems: [], problems_bi: [] })
    },
    postAnnotationBatch: async (ops: AnnOp[]) => {
      if (fake.refuse) throw new Error('refused')
      fake.batches.push(structuredClone(ops))
      const stem = `pc-20261220T${String(10 + ++fake.n).padStart(2, '0')}0000.000Z-${fake.n}`
      const next = model.applyOps(fake.read, ops)
      const revs = structuredClone(fake.read.revs)
      ops.forEach((op, i) => { (revs[op.kind] ??= {})[op.id] = `${stem}#${i}` })
      fake.read = { ...next, revs }
      return { file: `${stem}.json`, ...structuredClone(fake.read) }
    },
  }
})

import { useAnnotationStore } from '../src/stores/annotation'
import { useQuestionsStore } from '../src/stores/questions'

const P = 'new_step'
const choice = (n: number): ChoiceQuestion => ({
  schema: 1, id: `q-pc-${n}`, pattern: P, type: 'cap', created: '2026-12-14T10:00:00Z', machine: 'pc', rank: n,
  topic: `第 ${n} 件事`, text: '该怎样？', options: ['甲', '乙', '丙'], recommendation: 'a' })
const replies = () => fake.read.state.replies ?? []

async function setup(extra: { replies?: any[]; drafted?: any[]; revs?: AnnRead['revs']; chat?: any[]; questions?: any[]; charts?: any[] } = {}) {
  fake.read = {
    state: { machine: 'pc', data_fingerprint: null, features: [], patterns: [], charts: extra.charts ?? [],
             ...(extra.replies ? { replies: extra.replies } : {}), ...(extra.drafted ? { drafted: extra.drafted } : {}) },
    conflicts: [], unsynced: [], violations: [], merges: [], ignored_files: [], next_seq: 50, revs: extra.revs ?? {},
    fingerprint: { local: 'x', local_error: null, recorded: [], consistent: true }, membership: { gap: 0, near: 0 },
    match: { pos: 0, neg: 0, sub: 0 },
  }
  fake.questions = extra.questions ?? [choice(1), choice(2), choice(3)]
  fake.chat = extra.chat ?? []
  const ann = useAnnotationStore()
  await ann.load()
  const qs = useQuestionsStore()
  await qs.refresh()
  return { ann, qs }
}
const answer = (n: number, option: string, extra = {}) => ({ id: `r-pc-${n}`, pattern: P, question: `q-pc-${n}`, value: 'choice', option, ...extra })
const rev = (hh: number) => `pc-20261219T${hh}0000.000Z-1#0`

beforeEach(() => {
  setActivePinia(createPinia())
  Object.assign(fake, { batches: [], n: 0, outdated: [], fetched: 0, refuse: false })
})

describe('答过的题', () => {
  it('点开就是存着的答案;点别的选项当场原地改,仍只有一条,题照开着、不换位置;undo 退回去', async () => {
    const { ann, qs } = await setup({ replies: [answer(1, 'a', { note: '先不买' }), answer(2, 'b')],
                                      revs: { reply: { 'r-pc-1': rev(10), 'r-pc-2': rev(11) } } })
    expect(qs.shown.map(q => q.id)).toEqual(['q-pc-3'])
    expect(qs.answered.map(x => x.question.id)).toEqual(['q-pc-2', 'q-pc-1'])
    await qs.openAnswered(qs.all[0])
    expect([qs.answeredOpen, qs.draft.option, qs.draft.note, qs.revised]).toEqual([true, 'a', '先不买', false])
    qs.chooseOption('a')                                   // 点的就是存着的那个:不写
    expect(qs.save()).toBe(false)
    qs.chooseOption('c')
    await ann.flushed()
    expect(fake.batches).toEqual([[{ kind: 'reply', id: 'r-pc-1', base: rev(10), value: answer(1, 'c', { note: '先不买' }) }]])
    expect(replies()).toHaveLength(2)
    expect([qs.isCurrent(qs.all[0]), qs.draft.option, qs.revised]).toEqual([true, 'c', false])
    expect(qs.answered.map(x => x.question.id)).toEqual(['q-pc-2', 'q-pc-1'])
    qs.undo()
    await ann.flushed()
    expect(replies()[0]).toEqual(answer(1, 'a', { note: '先不买' }))
    expect([qs.draft.option, qs.lastAnswer]).toEqual(['a', null])
  })

  it('附的话改了要 save 才存;drop / later 也是点了就存', async () => {
    const { ann, qs } = await setup({ replies: [answer(1, 'a')] })
    await qs.openAnswered(qs.all[0])
    qs.setNote('补一句')
    expect([qs.revised, fake.batches.length]).toEqual([true, 0])
    expect(qs.save()).toBe(true)
    await ann.flushed()
    expect(replies()).toEqual([answer(1, 'a', { note: '补一句' })])
    qs.choose('later')
    await ann.flushed()
    expect(replies()).toEqual([{ id: 'r-pc-1', pattern: P, question: 'q-pc-1', value: 'later', note: '补一句' }])
  })

  it('第一次答的:点了不存,save 才存、关上那一格;undo 又摆回来', async () => {
    const { ann, qs } = await setup()
    await qs.select(qs.shown[0])
    qs.chooseOption('b')
    expect(fake.batches).toHaveLength(0)
    expect(qs.save()).toBe(true)
    await ann.flushed()
    expect([qs.current, qs.shown.length, qs.answered.length, qs.draft.choice]).toEqual([null, 2, 1, null])
    qs.undo()
    await ann.flushed()
    expect([qs.shown.length, qs.answered.length, replies().length]).toEqual([3, 0, 0])
  })

  it('对话里答的:看得到答案;页面上改了就写成页面记录,undo 又回到对话里答的', async () => {
    const { ann, qs } = await setup({ chat: [{ pattern: P, question: 'q-pc-2', value: 'choice', option: 'a', note: '甲吧', at: '2026-12-14T10:00:00Z' }] })
    await qs.openAnswered(qs.all[1])
    expect([qs.saved!.via, qs.saved!.said, qs.draft.option]).toEqual(['chat', '甲吧', 'a'])
    qs.chooseOption('b')
    await ann.flushed()
    expect([replies().length, replies()[0].option, qs.saved!.via]).toEqual([1, 'b', 'page'])
    qs.undo()
    await ann.flushed()
    expect([replies().length, qs.saved!.via, qs.draft.option]).toEqual([0, 'chat', 'a'])
  })

  it('没存成:显示退回存着的答案', async () => {
    const { ann, qs } = await setup({ replies: [answer(1, 'a')] })
    await qs.openAnswered(qs.all[0])
    fake.refuse = true
    qs.chooseOption('b')
    await ann.flushed()
    expect([qs.draft.option, ann.saveError === null]).toEqual(['a', false])
  })

  it('已经写进定义的起草题:看得到点的 approve,不让改', async () => {
    const t: DraftQuestion = { schema: 1, id: 'q-pc-9', pattern: P, type: 'draft', created: '', machine: 'pc', rank: 1, topic: 't',
                               parts: [{ target: 'pattern', name: P, base: '', definition: 'x', pieces: [{ new: 'x' }] }] }
    const { ann, qs } = await setup({ questions: [t], replies: [{ id: 'r-pc-9', pattern: P, question: 'q-pc-9', value: 'approve' }],
                                      drafted: [{ question: 'q-pc-9', kind: 'pattern', id: P }] })
    await qs.openAnswered(qs.all[0])
    expect([qs.written, qs.draft.choice]).toEqual([true, 'approve'])
    qs.choose('reject')
    await ann.flushed()
    expect([qs.draft.choice, fake.batches.length]).toEqual(['approve', 0])
  })

  it('「不是」的反馈他在侧栏里一行一行写过:改成 later 不当场存,save 才存;undo 连那几行话一起回来', async () => {
    const fb = { id: 'f-pc-1', pattern: P, app_id: 'a', app_ver: 'v', start: '2025-01-08', end: '2025-01-08', target: 'point',
                 source: 'asked', answer: 'neg', note: '派发了', question: 'q-pc-7', lines: [{ body: ['派发了'] }],
                 reference: { node: 'step', spans: [['2025-01-02', '2025-01-03']] } }
    const buy = { schema: 1, id: 'q-pc-7', pattern: P, type: 'buy', created: '', machine: 'pc', rank: 1, date: '2025-01-08', unannotated: false }
    const { ann, qs } = await setup({ questions: [{ ...buy, symbol: 'AAA' }], charts: [{ symbol: 'AAA', boxes: [], samples: [], feedback: [fb] }] })
    void qs.openAnswered(qs.all[0])                         // 假后端没有图可落:不等它
    qs.choose('later')
    await ann.flushed()
    expect([qs.draft.choice, qs.loses, qs.revised, fake.batches.length]).toEqual(['later', true, true, 0])
    expect(qs.save()).toBe(true)
    await ann.flushed()
    expect([fake.read.state.charts.length, replies()[0].value, qs.loses]).toEqual([0, 'later', false])
    qs.undo()
    await ann.flushed()
    expect([fake.read.state.charts[0].feedback, replies()]).toEqual([[fb], []])
  })

  it('反馈面板上改判的那一天:答案看得到,标成不能改成 drop / later;改成还算原地改那条记录', async () => {
    const day = { schema: 1, id: 'q-pc-8', pattern: P, type: 'day', created: '', machine: 'pc', rank: 1, symbol: 'AAA', date: '2025-05-08',
                  feedback: 'f-pc-92', marked: ['2025-03-18', '2025-03-25'], lines: [{ body: '量不够' }] }
    const verdict = { id: 'r-pc-8', pattern: P, question: null, value: 'cleared', feedback: 'f-pc-92', date: '2025-05-08' }
    const { ann, qs } = await setup({ questions: [day], replies: [verdict] })
    void qs.openAnswered(qs.all[0])
    expect([qs.draft.choice, qs.dayElsewhere]).toEqual(['cleared', true])
    qs.choose('upheld')
    await ann.flushed()
    expect(replies()).toEqual([{ ...verdict, question: 'q-pc-8', value: 'upheld' }])
  })
})

describe('引的标注改过', () => {
  const fb = { id: 'f-pc-1', pattern: P, app_id: 'new_step', app_ver: 'v', start: '2024-01-02', end: '2024-01-02', target: 'point',
               source: 'picked', note: '旧话' }
  const item = { role: 'asked', symbol: 'AAA', start: '2024-01-02', end: '2024-01-02', ref: 'f-pc-1', outdated: true,
                 was: { start: '2024-01-02', end: '2024-01-02', lines: [{ body: '旧话' }] }, now: null }
  const mark = (n: number, gone: boolean) => ({ pattern: P, question: `q-pc-${n}`, gone, items: [item] })
  const withFeedback = () => setup({ charts: [{ symbol: 'AAA', boxes: [], samples: [], feedback: [fb] }],
                                     revs: { feedback: { 'f-pc-1': rev(10) } } as any })
  const ids = (xs: { id: string }[]) => xs.map(q => q.id)

  it('删了反馈、存好 → 重取一次,那道题标得出;别的题没有;选选项(不动标注)不重取', async () => {
    const { ann, qs } = await withFeedback()
    expect(fake.fetched).toBe(1)
    expect(qs.outdatedOf(qs.shown[0])).toBeNull()
    await qs.select(qs.shown[1])
    qs.chooseOption('a')
    qs.save()
    await ann.flushed()
    expect([fake.batches.length, fake.fetched]).toEqual([1, 1])
    fake.outdated = [mark(1, false)]
    ann.deleteFeedback('f-pc-1')
    await ann.flushed()
    await vi.waitFor(() => expect(qs.outdatedOf(qs.shown[0])?.items).toEqual([item]))
    expect(fake.fetched).toBe(2)
    expect(qs.outdatedOf(qs.shown[1])).toBeNull()
    expect(ids(qs.shown)).toEqual(['q-pc-1', 'q-pc-3'])         // 还有有效的,照摆
  })

  it('要他判的全过时:收走、不算还摆着;正开着的那道留着(点的、写的都在),收起才收走;改回来就回来', async () => {
    const { ann, qs } = await withFeedback()
    await qs.select(qs.shown[0])
    qs.chooseOption('b')
    qs.setNote('写了一半')
    fake.outdated = [mark(1, true), mark(2, true)]
    ann.deleteFeedback('f-pc-1')
    await ann.flushed()
    await vi.waitFor(() => expect(ids(qs.withdrawn)).toEqual(['q-pc-2']))
    expect(ids(qs.shown)).toEqual(['q-pc-1', 'q-pc-3'])
    expect(qs.draft).toMatchObject({ choice: 'option', option: 'b', note: '写了一半' })
    await qs.select(qs.shown[0])                                // 收起
    expect([ids(qs.shown), ids(qs.withdrawn)]).toEqual([['q-pc-3'], ['q-pc-1', 'q-pc-2']])
    await qs.select(qs.withdrawn[0])                            // 从收走的那一段里点开,不跳回上面
    await qs.refresh()
    expect(ids(qs.withdrawn)).toEqual(['q-pc-1', 'q-pc-2'])
    expect(qs.withdrawnOpen).toBe(true)
    fake.outdated = []
    await qs.refresh()
    expect([ids(qs.shown), qs.withdrawn]).toEqual([['q-pc-1', 'q-pc-2', 'q-pc-3'], []])
  })

  it('开着时全过时了还照答,再撤回:题到收走的那一段,点它就展开那一段,不会开着却看不见', async () => {
    const { ann, qs } = await withFeedback()
    await qs.select(qs.shown[0])
    fake.outdated = [mark(1, true)]
    await qs.refresh()
    expect(ids(qs.shown)).toContain('q-pc-1')
    qs.chooseOption('a')
    qs.save()
    await ann.flushed()
    qs.undo()
    await ann.flushed()
    expect([ids(qs.shown), ids(qs.withdrawn), qs.withdrawnOpen]).toEqual([['q-pc-2', 'q-pc-3'], ['q-pc-1'], false])
    await qs.select(qs.withdrawn[0])
    expect([qs.current?.id, qs.withdrawnOpen]).toEqual(['q-pc-1', true])
  })
})
