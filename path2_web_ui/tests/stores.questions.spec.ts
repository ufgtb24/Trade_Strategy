/**
 * 答题那一块的 store(src/stores/questions.ts)里答过的题:点开就是存着的答案;点别的选项当场原地改那条记录(编号不变、只有
 * 一条);undo 退回改之前;附的话要 save 才存;第一次答的照旧关上那一格、undo 又摆回来;对话里答的在页面上改成页面记录;
 * 没存成的退回存着的答案;写进定义的起草题不让改;改答案不换位置;「不是」的反馈在侧栏里写过的,改成别的要 save 才存;
 * 逐天题的答案是在反馈面板上改判的,只能在还算 / 不算之间改。引的标注改过的:他改了反馈、存好就重取一次题,当场标得出;
 * 只存别的(答题、画框)不重取;同一条反馈的几天逐天题并成一行,一次存几条、一起撤;要他判的全过时的题收走、不算还摆着,正开着的等他收起再收,改回来就回来。后端换成内存里的假实现(同 stores.feedback-deny-add.spec.ts)。
 */
import { describe, it, expect, beforeEach, vi } from 'vitest'
import { setActivePinia, createPinia } from 'pinia'
import type { AnnOp, AnnRead } from '../src/annotate/model'
import type { ChoiceQuestion, DraftQuestion } from '../src/annotate/questions'

const fake = vi.hoisted(() => ({ read: null as any, batches: [] as any[], n: 0, questions: [] as any[], chat: [] as any[], outdated: [] as any[], fetched: 0, refuse: false, ended: [] as any[] }))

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
      return structuredClone({ questions: fake.questions, chat_answers: fake.chat, outdated: fake.outdated, ended: fake.ended, problems: [], problems_bi: [] })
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
  Object.assign(fake, { batches: [], n: 0, outdated: [], ended: [], fetched: 0, refuse: false })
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
    qs.noteOps.setText(0, '补一句', [], [])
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

describe('附的话写在原话编辑器里', () => {
  it('多行照存;标成特征的字还没有特征叫它的,和作答同一批建一个;存下的只有字;换一道题重开', async () => {
    const { ann, qs } = await setup()
    await qs.select(qs.all[0])
    qs.chooseOption('a')
    const opens = qs.noteOpens
    qs.noteOps.setText(0, '高点出货那几天', [{ s: 0, e: 4 }], [])
    qs.noteOps.split(0, 7)
    qs.noteOps.setText(1, '不该买', [], [])
    expect([qs.draft.note, qs.noteOpen, qs.unsaved, qs.noteOpens]).toEqual(['高点出货那几天\n不该买', true, true, opens])
    expect(qs.save()).toBe(true)
    await ann.flushed()
    expect(fake.batches).toHaveLength(1)
    expect(replies()[0]).toMatchObject({ question: 'q-pc-1', option: 'a', note: '高点出货那几天\n不该买' })
    expect(fake.read.state.features.map((f: any) => f.name)).toEqual(['高点出货'])
    await qs.select(qs.all[1])
    expect([qs.draft.note, qs.note.lines.length, qs.noteOpen]).toEqual(['', 1, false])
    // 再标同样的字:已经有这个特征,不另建
    qs.chooseOption('a')
    qs.noteOps.setText(0, '高点出货', [{ s: 0, e: 4 }], [])
    qs.save()
    await ann.flushed()
    expect([fake.read.state.features.length, fake.batches[1].length]).toEqual([1, 1])
    await qs.openAnswered(qs.all[0])
    expect(qs.note.lines.map(l => l.text)).toEqual(['高点出货那几天', '不该买'])
  })

  it('答过的题只标字也存得了(建特征),存好不再算没存;另起一行空的,重取题时还在', async () => {
    const { ann, qs } = await setup({ replies: [answer(1, 'a', { note: '高点出货那几天' })] })
    await qs.openAnswered(qs.all[0])
    expect([qs.revised, qs.noteOpen]).toEqual([false, false])
    qs.noteOps.setText(0, '高点出货那几天', [{ s: 0, e: 4 }], [])
    expect([qs.revised, qs.noteOpen, qs.unsaved]).toEqual([true, true, true])
    expect(qs.save()).toBe(true)
    await ann.flushed()
    expect(fake.read.state.features.map((f: any) => f.name)).toEqual(['高点出货'])
    expect([qs.revised, qs.noteOpen, qs.note.lines[0].atoms ?? null]).toEqual([false, false, null])
    qs.noteOps.split(0, 7)
    await ann.load()
    expect(qs.note.lines).toHaveLength(2)
  })

  it('标着的字的特征改了名:没存的附话跟着换', async () => {
    const { ann, qs } = await setup()
    ann.writeDefinition('高点出货', null, '冲高之后放量下跌')
    await ann.flushed()
    await qs.select(qs.all[0])
    qs.noteOps.setText(0, '这里高点出货', [{ s: 2, e: 6 }], [])
    ann.renameFeature(fake.read.state.features[0].id, '派发')
    await ann.flushed()
    expect(qs.draft.note).toBe('这里派发')
  })
})

describe('同一条反馈的几天逐天题并成一行', () => {
  const day = (n: number, date: string, extra = {}) => ({
    schema: 1, id: `q-pc-${n}`, pattern: P, type: 'day', created: '2026-12-14T10:00:00Z', machine: 'pc', rank: 5, symbol: 'AAA', date,
    feedback: 'f-pc-9', marked: ['2025-03-18', '2025-03-25'], lines: [{ body: '量不够' }], ...extra })
  const DAYS = [day(11, '2025-05-08'), day(12, '2025-05-09'), day(13, '2025-05-12'), day(14, '2025-05-13')]
  const said = () => replies().map((r: any) => [r.question, r.value, r.feedback, r.date, r.note ?? null])

  it('逐天点两天、其余几天一起定:一批四条;undo 一起撤,四天又摆成一行', async () => {
    const { ann, qs } = await setup({ questions: [choice(1), ...DAYS] })
    expect([qs.rows.length, qs.shown.length]).toEqual([2, 5])
    const [a, b] = qs.rows[1].days!
    void qs.select(qs.rows[1].question)
    expect([qs.days.length, qs.isCurrent(b), qs.problems, qs.unsaved]).toEqual([4, true, ['choice'], false])
    qs.markDay(a, 'cleared')
    qs.markDay(b, 'upheld')
    qs.markDay(b, 'upheld')                                 // 再点一次取消
    expect([[...qs.answers], qs.problems, qs.unsaved]).toEqual([[['q-pc-11', 'cleared']], [], true])
    qs.choose('cleared')
    qs.choose('cleared')                                   // rest 那一排再点一次也取消
    expect(qs.answers.size).toBe(1)
    qs.choose('upheld')
    qs.noteOps.setText(0, '看着像', [], [])
    expect(qs.save()).toBe(true)
    await ann.flushed()
    expect(fake.batches).toHaveLength(1)
    expect(said()).toEqual([['q-pc-11', 'cleared', 'f-pc-9', '2025-05-08', '看着像'], ['q-pc-12', 'upheld', 'f-pc-9', '2025-05-09', '看着像'],
                            ['q-pc-13', 'upheld', 'f-pc-9', '2025-05-12', '看着像'], ['q-pc-14', 'upheld', 'f-pc-9', '2025-05-13', '看着像']])
    expect([qs.current, qs.rows.length, qs.answered.length, qs.lastAnswer!.said]).toEqual([null, 1, 4, 'upheld 3 cleared 1'])
    qs.undo()
    await ann.flushed()
    expect([replies(), qs.rows.length, qs.rows[1].days!.length]).toEqual([[], 2, 4])
  })

  it('没点到的几天不存、照旧摆着;答过的一天在 answered 里单独改,撤回第一次的回答时回到并成的那一行', async () => {
    const { ann, qs } = await setup({ questions: DAYS })
    void qs.select(qs.rows[0].question)
    qs.markDay(qs.days[2], 'cleared')
    expect(qs.save()).toBe(true)
    await ann.flushed()
    expect(said()).toEqual([['q-pc-13', 'cleared', 'f-pc-9', '2025-05-12', null]])
    expect(qs.rows.map(r => r.days!.map(d => d.id))).toEqual([['q-pc-11', 'q-pc-12', 'q-pc-14']])
    void qs.openAnswered(qs.answered[0].question)
    expect([qs.days.length, qs.saved?.choice, qs.isCurrent(qs.rows[0].question)]).toEqual([0, 'cleared', false])
    qs.undo()
    await ann.flushed()
    expect([replies(), qs.days.length, qs.isCurrent(qs.rows[0].question)]).toEqual([[], 4, true])
  })
})

describe('逐天题并成一行:点过的不丢、不串', () => {
  const day = (n: number, date: string) => ({
    schema: 1, id: `q-pc-${n}`, pattern: P, type: 'day', created: '2026-12-14T10:00:00Z', machine: 'pc', rank: 5, symbol: 'AAA', date,
    feedback: 'f-pc-9', marked: ['2025-03-18', '2025-03-25'], lines: [{ body: '量不够' }] })
  const DAYS = [day(11, '2025-05-08'), day(12, '2025-05-09'), day(13, '2025-05-12')]
  const gone = (n: number) => ({ pattern: P, question: `q-pc-${n}`, gone: true, items: [] })
  const ids = (xs: { id: string }[]) => xs.map(q => q.id)

  it('同一条反馈,收走的几天和新摆的几天各是一行:点哪行开哪行,重取题也不并到一起', async () => {
    fake.outdated = [gone(11)]
    const { qs } = await setup({ questions: DAYS })
    fake.outdated = [gone(11)]
    await qs.refresh()
    expect([ids(qs.rows[0].days!), ids(qs.withdrawnRows[0].days!)]).toEqual([['q-pc-12', 'q-pc-13'], ['q-pc-11']])
    void qs.select(qs.withdrawnRows[0].question)
    expect([ids(qs.days), qs.isCurrent(qs.rows[0].question), qs.withdrawnOpen]).toEqual([['q-pc-11'], false, true])
    void qs.select(qs.rows[0].question)
    await qs.refresh()
    expect([ids(qs.days), qs.isCurrent(qs.withdrawnRows[0].question)]).toEqual([['q-pc-12', 'q-pc-13'], false])
    fake.outdated = [gone(11), gone(12), gone(13)]                  // 开着的时候整行过时:等他收起
    await qs.refresh()
    expect([ids(qs.days), qs.rows.length]).toEqual([['q-pc-12', 'q-pc-13'], 1])
    void qs.select(qs.rows[0].question)
    expect([qs.current, qs.rows.length, ids(qs.withdrawnRows[0].days!)]).toEqual([null, 0, ['q-pc-11', 'q-pc-12', 'q-pc-13']])
  })

  it('收起、换到别的题,逐天点的还在、算没存的;没存成时点的和附的话都还在', async () => {
    const { ann, qs } = await setup({ questions: [choice(1), ...DAYS] })
    void qs.select(qs.rows[1].question)
    qs.markDay(qs.days[0], 'cleared')
    await qs.select(qs.rows[0].question)
    expect([qs.current!.id, qs.unsaved]).toEqual(['q-pc-1', true])
    void qs.select(qs.rows[1].question)
    expect([...qs.answers]).toEqual([['q-pc-11', 'cleared']])
    qs.noteOps.setText(0, '看着像', [{ s: 2, e: 3 }], [])
    fake.refuse = true
    expect(qs.save()).toBe(true)
    await ann.flushed()
    expect([replies(), qs.rows[1].days!.length]).toEqual([[], 3])
    expect(qs.isCurrent(qs.rows[1].question)).toBe(true)                // 那一行自己又开着
    expect([[...qs.answers], qs.draft.note]).toEqual([[['q-pc-11', 'cleared']], '看着像'])
    expect(qs.note.lines[0].atoms).toEqual([{ s: 2, e: 3 }])
  })

  it('一起答的几天,开着其中哪一天点撤回都回到并成的那一行;答过的那几行里没有单独的撤回', async () => {
    const { ann, qs } = await setup({ questions: DAYS })
    void qs.select(qs.rows[0].question)
    qs.choose('upheld')
    qs.save()
    await ann.flushed()
    void qs.openAnswered(qs.all.find(q => q.id === 'q-pc-12')!)
    qs.undo()
    await ann.flushed()
    expect([ids(qs.days), replies()]).toEqual([['q-pc-11', 'q-pc-12', 'q-pc-13'], []])
  })
})

describe('开着的那道有没存的:收起、换一道之前先问一声(stores/leaveDraft.ts)', () => {
  it('没点没写不问;写了一半:不要就还开着、字还在,要才收起、换过去;存了不问', async () => {
    const { qs, ann } = await setup()
    const ask = vi.spyOn(window, 'confirm').mockReturnValue(false)
    const [a, b] = qs.shown
    await qs.select(a)
    await qs.select(b)
    await qs.select(a)
    expect([ask.mock.calls.length, qs.current?.id, qs.dirty]).toEqual([0, a.id, false])
    qs.noteOps.setText(0, '写了一半', [], [])
    await qs.select(b)
    await qs.select(a)                                          // 再点同一行 = 收起
    expect([ask.mock.calls.length, qs.current?.id, qs.draft.note]).toEqual([2, a.id, '写了一半'])
    ask.mockReturnValue(true)
    await qs.select(b)
    expect([ask.mock.calls.length, qs.current?.id, qs.draft.note]).toEqual([3, b.id, ''])
    qs.chooseOption('a')
    expect(qs.dirty).toBe(true)
    expect(qs.save()).toBe(true)
    await ann.flushed()
    await qs.select(qs.shown[0])
    expect(ask).toHaveBeenCalledTimes(3)
    ask.mockRestore()
  })

  it('收起答过的题那一段:里面开着的那道改了没存,先问;不要就不收', async () => {
    const { qs, ann } = await setup()
    await qs.select(qs.shown[0])
    qs.chooseOption('a')
    qs.save()
    await ann.flushed()
    await qs.openAnswered(qs.all[0])
    qs.noteOps.setText(0, '补一句', [], [])
    const ask = vi.spyOn(window, 'confirm').mockReturnValue(false)
    qs.toggleAnswered()
    expect([ask.mock.calls.length, qs.answeredOpen, qs.draft.note]).toEqual([1, true, '补一句'])
    ask.mockReturnValue(true)
    qs.toggleAnswered()
    expect([ask.mock.calls.length, qs.answeredOpen, qs.current]).toEqual([2, false, null])
    ask.mockRestore()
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
    qs.noteOps.setText(0, '写了一半', [], [])
    fake.outdated = [mark(1, true), mark(2, true)]
    ann.deleteFeedback('f-pc-1')
    await ann.flushed()
    await vi.waitFor(() => expect(ids(qs.withdrawn)).toEqual(['q-pc-2']))
    expect(ids(qs.shown)).toEqual(['q-pc-1', 'q-pc-3'])
    expect(qs.draft).toMatchObject({ choice: 'option', option: 'b', note: '写了一半' })
    const ask = vi.spyOn(window, 'confirm').mockReturnValue(true)
    await qs.select(qs.shown[0])                                // 收起:有没存的,先问一声
    expect(ask).toHaveBeenCalledTimes(1)
    ask.mockRestore()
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

describe('会话撤下的题(换成新题、不用再问):正写着没存的那道留着', () => {
  const ids = (xs: { id: string }[]) => xs.map(q => q.id)
  /** 第 1 道撤下、换成第 9 道,切回页面重取一次。 */
  const swap = async (qs: ReturnType<typeof useQuestionsStore>) => { 
    fake.questions = [choice(2), choice(3), choice(9)]
    fake.ended = [{ pattern: P, question: 'q-pc-1', by: 'q-pc-9' }]
    await qs.refresh()
  }

  it('点的、写的都在,写着换成了哪道,再重取也在;存得进去,存了就撤', async () => {
    const { ann, qs } = await setup()
    await qs.select(qs.shown[0])
    qs.chooseOption('b')
    qs.noteOps.setText(0, '写了一半', [], [])
    await swap(qs)
    await qs.refresh()
    expect([qs.current?.id, qs.endedOf(qs.current!)?.by, qs.draft.note, qs.draft.option]).toEqual(['q-pc-1', 'q-pc-9', '写了一半', 'b'])
    expect(qs.endedOf(qs.shown[1])).toBeNull()
    expect(ids(qs.shown)).toEqual(['q-pc-1', 'q-pc-2', 'q-pc-3', 'q-pc-9'])
    expect(qs.save()).toBe(true)
    await ann.flushed()
    expect(replies()).toEqual([{ id: expect.any(String), pattern: P, question: 'q-pc-1', value: 'choice', option: 'b', note: '写了一半' }])
    expect([qs.current, ids(qs.shown), ids(qs.answered.map(a => a.question))]).toEqual([null, ['q-pc-2', 'q-pc-3', 'q-pc-9'], []])
  })

  it('收起或换一道:照旧先问,答应了才撤,不要就都留着', async () => {
    const { qs } = await setup()
    await qs.select(qs.shown[0])
    qs.noteOps.setText(0, '写了一半', [], [])
    await swap(qs)
    const ask = vi.spyOn(window, 'confirm').mockReturnValue(false)
    await qs.select(qs.shown[1])
    expect([qs.current?.id, qs.draft.note]).toEqual(['q-pc-1', '写了一半'])
    ask.mockReturnValue(true)
    await qs.select(qs.shown[1])
    expect([ask.mock.calls.length, qs.current?.id, qs.draft.note, ids(qs.shown)]).toEqual([2, 'q-pc-2', '', ['q-pc-2', 'q-pc-3', 'q-pc-9']])
    ask.mockRestore()
  })

  it('开着但什么都没点没写的、没开着的:当场就没了', async () => {
    const { qs } = await setup()
    await qs.select(qs.shown[0])
    await swap(qs)
    expect([qs.current, ids(qs.shown)]).toEqual([null, ['q-pc-2', 'q-pc-3', 'q-pc-9']])
  })

  it('没存成:题和点的、写的都放回来;这时已经开着别的题的,字留在页头的通知里', async () => {
    const { ann, qs } = await setup()
    await qs.select(qs.shown[0])
    qs.chooseOption('b')
    qs.noteOps.setText(0, '写了一半', [], [])
    await swap(qs)
    fake.refuse = true
    qs.save()
    await ann.flushed()
    expect(replies()).toEqual([])
    expect([qs.current?.id, qs.endedOf(qs.current!)?.by, qs.draft.option, qs.draft.note]).toEqual(['q-pc-1', 'q-pc-9', 'b', '写了一半'])
    qs.save()
    void qs.select(qs.shown[0])
    await ann.flushed()
    expect([qs.current?.id, ann.lostWords]).toEqual(['q-pc-2', [{ field: 'question', at: 'q-pc-1', text: '写了一半' }]])
  })

  it('存了又撤回:连同写的重新开着,再重取也在;开着的那道有没存的先问;存了以后点顶上那行不动', async () => {
    const { ann, qs } = await setup()
    await qs.select(qs.shown[0])
    qs.chooseOption('b')
    qs.noteOps.setText(0, '写了一半', [], [])
    await swap(qs)
    qs.save()
    await ann.flushed()
    await qs.refresh()
    await qs.select(qs.shown[0])
    await qs.openAnswered(qs.lastAnswer!.question)
    expect([qs.known(qs.lastAnswer!.question), qs.current?.id, qs.answeredOpen]).toEqual([false, 'q-pc-2', false])
    qs.noteOps.setText(0, '另一道', [], [])
    const ask = vi.spyOn(window, 'confirm').mockReturnValue(false)
    qs.undo()
    expect([qs.current?.id, qs.draft.note, replies().length, !!qs.lastAnswer]).toEqual(['q-pc-2', '另一道', 1, true])
    ask.mockReturnValue(true)
    qs.undo()
    ask.mockRestore()
    await ann.flushed()
    await qs.refresh()
    expect(replies()).toEqual([])
    expect([qs.current?.id, qs.endedOf(qs.current!)?.by, qs.draft.option, qs.draft.note]).toEqual(['q-pc-1', 'q-pc-9', 'b', '写了一半'])
  })

  it('留着的不算进题数;新题排到前面时,开着的那行不被折起来', async () => {
    const { qs } = await setup({ questions: [2, 3, 4, 5, 6].map(choice) })
    await qs.select(qs.shown[4])
    qs.noteOps.setText(0, '写了一半', [], [])
    fake.questions = [1, 2, 3, 4, 5, 9].map(choice)
    await qs.refresh()
    expect([ids(qs.visible.map(r => r.question)), qs.folded, qs.waiting.length]).toEqual(
      [['q-pc-1', 'q-pc-2', 'q-pc-3', 'q-pc-4', 'q-pc-5', 'q-pc-6'], 1, 6])
  })

  it('并成一行的几天撤下其中一天:写了附话、或只逐天点过的,整行照旧;收起前先问', async () => {
    const day = (n: number, date: string) => ({
      schema: 1, id: `q-pc-${n}`, pattern: P, type: 'day', created: '2026-12-14T10:00:00Z', machine: 'pc', rank: 5, symbol: 'AAA', date,
      feedback: 'f-pc-9', marked: ['2025-03-18', '2025-03-25'], lines: [{ body: '量不够' }] })
    const both = [day(11, '2025-05-08'), day(12, '2025-05-09')]
    const { qs } = await setup({ questions: both })
    void qs.select(qs.rows[0].question)
    qs.noteOps.setText(0, '看着像', [], [])
    fake.questions = [both[1]]
    await qs.refresh()
    expect([ids(qs.days).sort(), qs.draft.note]).toEqual([['q-pc-11', 'q-pc-12'], '看着像'])
    const ask = vi.spyOn(window, 'confirm').mockReturnValue(true)
    void qs.select(qs.rows[0].question)
    expect([ids(qs.rows[0].days!)]).toEqual([['q-pc-12']])
    fake.questions = both
    await qs.refresh()
    void qs.select(qs.rows[0].question)
    qs.markDay(qs.days.find(d => d.id === 'q-pc-11')!, 'upheld')
    fake.questions = [both[1]]
    await qs.refresh()
    expect([[...qs.answers], qs.days.map(d => !!qs.endedOf(d)).filter(Boolean).length, qs.dirty]).toEqual([[['q-pc-11', 'upheld']], 1, true])
    ask.mockClear()
    void qs.select(qs.rows[0].question)
    expect([ask.mock.calls.length, ids(qs.rows[0].days!)]).toEqual([1, ['q-pc-12']])
    ask.mockRestore()
  })
})
