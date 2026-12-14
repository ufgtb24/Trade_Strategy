// 改名时开着的草稿跟着换(stores/annotation.ts 的「开着的草稿跟着改名」;规格 `.scratch/feature-edit-complete/spec.md`
// 第一节,R1、R2、D1～D6;换哪几处见 annotate/draftRename.ts):
// - 反馈面板开着:改名后草稿里主动引用它的字换成新名字(用户自己新标的也换),存反馈后标注里只有新名字;共享的一行不问
//   all / only this,别处那一行和这一行仍一样;不多建特征;
// - 撤销改名:存下的与开着的草稿都换回;撤销前用户改过的(打的字、删掉的原子)不动;之后存下的只有原来的名字;
// - 改名后取消这条反馈:特征仍是新名字(R2);
// - 样本 note、pattern 定义有没存的改动:跟着换、改动不丢,存后只有新名字;没有没存的改动:按存下的重开(样本 note)、
//   存下的一变就重开(pattern 定义);正写着 pattern 定义时先存再改名,两批不打架;
// - 几样同时开着:都换(浏览器里摆不出的组合在这里证明:pattern 定义焦点一离开就存);
// - 改名这一批没保存成:草稿换回;
// - 还没有特征记录的说法:只换草稿里的字,不发任何一批;存了之后建出的是新名字的特征;早先存下却没建上记录的、已有特征的、
//   空的不改;
// - 改名前报的数:草稿算进对应那一项,对着存下记录的那条按草稿里的数。
// 后端换成内存里的假实现(同 stores.feedback-shared-lines.spec.ts);fake.reject 为真时下一批被拒。
import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { nextTick } from 'vue'
import { setActivePinia, createPinia } from 'pinia'
import { bodyOf } from '../src/annotate/atomText'
import { linesNote, type AnnLine, type AnnOp, type AnnRead, type AnnState } from '../src/annotate/model'
import type { DraftLine } from '../src/annotate/draftLines'
import type { EventDict, FeedbackStatusResp, HitDict } from '../src/types'

const fake = vi.hoisted(() => ({ read: null as any, batches: [] as any[], n: 0, reject: false }))

vi.mock('../src/api', async (orig) => {
  const m: Record<string, any> = await orig()
  const model = await vi.importActual<typeof import('../src/annotate/model')>('../src/annotate/model')
  const out: Record<string, any> = Object.fromEntries(Object.entries(m).map(([k, v]) =>
    [k, typeof v === 'function' && /^[a-z]/.test(k) ? vi.fn(() => new Promise(() => {})) : v]))
  return {
    ...out,
    getAnnotations: async () => structuredClone(fake.read),
    postAnnotationBatch: async (ops: AnnOp[]) => {
      if (fake.reject) {
        fake.reject = false
        throw new m.AnnotationSaveError('rejected', 400, [{ code: 'stale_base', message: 'x' }])
      }
      fake.batches.push(structuredClone(ops))
      const stem = `pc-batch-${++fake.n}`
      const next = model.applyOps(fake.read, ops)
      const revs = structuredClone(fake.read.revs)
      ops.forEach((op, i) => { (revs[op.kind] ??= {})[op.id] = `${stem}#${i}` })
      fake.read = { ...next, revs }
      return { file: `${stem}.json`, ...structuredClone(fake.read) }
    },
    getFeedbackStatus: async (): Promise<FeedbackStatusResp> =>
      structuredClone({ app: 'app1', app_ver: 'v1', items: [], reason: null }),
    getMappings: async () => [{ app: 'app1', pattern: 'p', problem: null, reference: 'plateau', features: {}, notes: {} }],
  }
})

import { useAnnotationStore } from '../src/stores/annotation'
import { useViewStore } from '../src/stores/view'
import { useFeedbackStore } from '../src/stores/feedback'
import { useSampleNoteStore } from '../src/stores/sampleNote'
import { usePatternDefinitionStore } from '../src/stores/patternDefinition'
import { useAppLinkStore } from '../src/stores/appLink'

const X = '派发', X2 = '派发2', FID = 'w-pc-8'
const DATES = ['2025-01-02', '2025-01-03', '2025-01-06', '2025-01-07', '2025-01-08', '2025-01-09', '2025-01-10']
const ev = (node: string, s: number, e: number): EventDict =>
  ({ instance_id: `${node}_${s}_${e}#0`, node_id: node, instance_idx: 0, start_idx: s, end_idx: e, child_refs: {} })
const P = ev('plateau', 0, 6)
const hit = (id: string, p: EventDict): HitDict =>
  ({ hit_id: id, start_idx: p.start_idx, end_idx: p.end_idx, node_index: { plateau: p.instance_id }, children: [] })
const run = () => ({
  symbol: 'AAA', app: 'app1', analysis: { events: [P], hits: [hit('h6', P)] },
  pattern_spec: { pattern_id: 'app1', event_styles: {}, debug_enabled_nodes: [],
                  topology: { edges: [], nodes: [{ node_id: 'plateau', where_rules: [] }] } },
  scan: { end_node: 'plateau', app_ver: 'v1' } as any,
}) as any

const rec = (id: string, lines: AnnLine[], extra: Record<string, unknown> = {}) => ({
  id, pattern: 'p', app_id: 'app1', app_ver: 'v0', start: '2025-01-06', end: '2025-01-06', target: 'point',
  source: 'picked', lines, note: linesNote(lines), ...extra }) as any

/**
 * 特征「派发」;AAA 上 f-pc-1 两行:「先{派发}」(和 BBB 上 f-pc-2 共享 i-pc-5)、没标的「价格派发了」;样本 s-pc-6
 * 「回踩{派发}」;pattern p 的定义「先{派发}再突破」。
 */
function read(): AnnRead {
  return {
    state: { machine: 'pc', data_fingerprint: null, features: [{ id: FID, name: X }],
      patterns: [{ name: 'p', definition: `先${X}再突破`, definition_lines: [{ body: ['先', { atom: X }, '再突破'] }] }],
      charts: [
        { symbol: 'AAA', boxes: [], feedback: [
          rec('f-pc-1', [{ body: ['先', { atom: X }], issue: 'i-pc-5' }, { body: [`价格${X}了`] }]),
        ], samples: [{ id: 's-pc-6', date: '2025-01-03', pattern: 'p', judgment: 'pos', members: [],
                       lines: [{ body: ['回踩', { atom: X }] }], note: `回踩${X}` }] },
        { symbol: 'BBB', boxes: [], samples: [], feedback: [rec('f-pc-2', [{ body: ['先', { atom: X }], issue: 'i-pc-5' }])] },
      ] as AnnState['charts'] },
    conflicts: [], unsynced: [], violations: [],
    fingerprint: { local: 'fp', local_error: null, recorded: [], consistent: true }, merges: [],
    revs: { feature: { [FID]: 'r0' }, pattern: { p: 'rp' }, box: {}, sample: { 's-pc-6': 'rs' },
            feedback: { 'f-pc-1': 'r1', 'f-pc-2': 'r2' } },
    next_seq: 10, ignored_files: [], membership: { gap: 20, near: 40 }, match: { pos: 3, neg: 1, sub: 2 },
  } as any
}

async function settle() {
  for (let i = 0; i < 5; i++) await new Promise(r => setTimeout(r, 0))
}
/** 标注读好、当前 pattern 为 p、AAA 在 compare 里、app 跑完;三个草稿宿主都建好。tweak 改一改读结果再读。 */
async function setup(tweak?: (r: AnnRead) => void) {
  fake.read = read()
  tweak?.(fake.read)
  const ann = useAnnotationStore()
  await ann.load()
  ann.setCurrentPattern('p')
  const view = useViewStore()
  view.symbol = 'AAA'
  view.barDates = DATES
  await useAppLinkStore().load()                     // 切进 compare 时没有 mapping 会退回 annotate
  const fb = useFeedbackStore()
  const note = useSampleNoteStore()
  const def = usePatternDefinitionStore()
  await settle()
  view.mode = 'compare'
  await nextTick()
  view.setLinkedRun(run())
  await settle()
  return { ann, view, fb, note, def }
}
/** 一行草稿:字与原子(按字给出,依次在 text 里找第一个没用过的位置) */
function line(text: string, atoms: string[] = [], extra: Partial<DraftLine> = {}): DraftLine {
  let from = 0
  const spans = atoms.map((a) => { const s = text.indexOf(a, from); from = s + a.length; return { s, e: s + a.length } })
  return { text, nodes: [], ...(spans.length ? { atoms: spans } : {}), ...extra }
}
const bodies = (ls: readonly DraftLine[] | undefined) => (ls ?? []).map(l => bodyOf(l.text, l.atoms, l.exits))
const stored = (id: string) => fake.read.state.charts.flatMap((c: any) => [...(c.feedback ?? []), ...c.samples])
  .find((x: any) => x.id === id)
const storedBodies = (id: string) => stored(id).lines.map((l: any) => l.body)
const names = () => fake.read.state.features.map((f: any) => f.name)
/** 存下的各处(反馈、样本、pattern 定义)里还写着 word 的主动引用有几处 */
const atomsOf = (word: string) => JSON.stringify(fake.read.state).split(`{"atom":"${word}"}`).length - 1

beforeEach(() => {
  setActivePinia(createPinia())
  fake.batches = []
  fake.n = 0
  fake.reject = false
  localStorage.clear()
})
afterEach(() => { useFeedbackStore().$dispose() })

describe('反馈面板开着时改名', () => {
  it('草稿里主动引用它的字换成新名字(新标的也换),共享行不问 all / only this;存后标注里只有新名字、不多建特征', async () => {
    const { ann, fb } = await setup()
    expect(fb.open({ id: 'f-pc-1' })).toBe(true)
    // 用户在第二行另标了一处「派发」、打了字(没标的「派发」照旧不标)
    fb.panel = { ...fb.panel!, lines: [fb.panel!.lines[0], { ...fb.panel!.lines[1], ...line(`价格${X}了,又${X}`, [X]) }] }
    fb.panel!.lines[1].atoms = [{ s: 7, e: 9 }]
    expect(ann.renameFeature(FID, X2)).toBe('ok')
    expect(bodies(fb.panel!.lines)).toEqual([['先', { atom: X2 }], [`价格${X}了,又`, { atom: X2 }]])
    expect(fb.panel!.lines[0].base?.body).toEqual(['先', { atom: X2 }])            // 来处跟上存下的那一行
    expect(fb.panelNeedsChoice).toBe(false)                                          // 共享的一行不因改名问 all / only this
    await ann.flushed()
    expect(fb.save(null)).toBe(true)
    await ann.flushed()
    expect(storedBodies('f-pc-1')).toEqual([['先', { atom: X2 }], [`价格${X}了,又`, { atom: X2 }]])
    expect(stored('f-pc-1').lines[0].issue).toBe('i-pc-5')
    expect(storedBodies('f-pc-2')).toEqual([['先', { atom: X2 }]])                   // 别处那一行和这一行仍一样
    expect(atomsOf(X)).toBe(0)
    expect(names()).toEqual([X2])                                                     // 没有多出特征
  })

  it('撤销改名:存下的与草稿都换回;撤销前用户改过的(打的字、删掉的原子)不动;存后只有原来的名字', async () => {
    const { ann, fb } = await setup()
    fb.open({ id: 'f-pc-1' })
    fb.panel = { ...fb.panel!, lines: [...fb.panel!.lines, line(`又${X}`, [X]), line(`再${X}`, [X])] }
    ann.renameFeature(FID, X2)
    await ann.flushed()
    expect(bodies(fb.panel!.lines).slice(2)).toEqual([['又', { atom: X2 }], ['再', { atom: X2 }]])
    // 改名后:第三行接着打了字;第四行的原子删掉了
    const ls = fb.panel!.lines
    fb.panel = { ...fb.panel!, lines: [ls[0], ls[1], { ...ls[2], ...line(`又${X2}吧`, [X2]) }, { ...ls[3], text: '再', atoms: undefined }] }
    ann.undoToText()
    expect(bodies(fb.panel!.lines)).toEqual([['先', { atom: X }], [`价格${X}了`], ['又', { atom: X }, '吧'], ['再']])
    expect(fb.panel!.lines[0].base?.body).toEqual(['先', { atom: X }])
    await ann.flushed()
    expect(names()).toEqual([X])
    expect(storedBodies('f-pc-1')).toEqual([['先', { atom: X }], [`价格${X}了`]])
    expect(fb.panelNeedsChoice).toBe(false)
    expect(fb.save(null)).toBe(true)
    await ann.flushed()
    expect(storedBodies('f-pc-1')).toEqual([['先', { atom: X }], [`价格${X}了`], ['又', { atom: X }, '吧'], ['再']])
    expect(atomsOf(X2)).toBe(0)
    expect(names()).toEqual([X])
  })

  it('先把能标的标上(mark_first):草稿里没改过的共享行照存下那一行一起标上、存时不问;改过的行里没标的字不动', async () => {
    // f-pc-1、f-pc-2 共享的那一行里另有一处没标的「派发」
    const { ann, fb } = await setup((r) => {
      for (const c of r.state.charts) {
        for (const f of c.feedback ?? []) {
          const l = (f.lines ?? []).find(x => x.issue === 'i-pc-5')
          if (l) { l.body = ['先', { atom: X }, `又${X}`]; f.note = linesNote(f.lines!) }
        }
      }
    })
    fb.open({ id: 'f-pc-1' })
    fb.panel = { ...fb.panel!, lines: [fb.panel!.lines[0], { ...fb.panel!.lines[1], text: `价格${X}了吗` }] }
    expect(ann.renameCountsOf(FID, true)).toMatchObject({ feedback: 4, unmarked: 1, markable: 2 })   // f-pc-1 按草稿数
    ann.renameFeature(FID, X2, true)
    expect(bodies(fb.panel!.lines)).toEqual([['先', { atom: X2 }, '又', { atom: X2 }], [`价格${X}了吗`]])
    expect(fb.panelNeedsChoice).toBe(false)
    await ann.flushed()
    expect(fb.save(null)).toBe(true)
    await ann.flushed()
    expect(storedBodies('f-pc-1')).toEqual([['先', { atom: X2 }, '又', { atom: X2 }], [`价格${X}了吗`]])
    expect(storedBodies('f-pc-2')).toEqual([['先', { atom: X2 }, '又', { atom: X2 }]])
    expect(names()).toEqual([X2])
  })

  it('改名后取消这条反馈:特征仍是新名字(R2)', async () => {
    const { ann, fb } = await setup()
    fb.open({ id: 'f-pc-1' })
    ann.renameFeature(FID, X2)
    fb.close()
    await ann.flushed()
    expect(names()).toEqual([X2])
    expect(storedBodies('f-pc-1')[0]).toEqual(['先', { atom: X2 }])
  })

  it('改名这一批没保存成:草稿换回,存草稿不会按新名字另建特征', async () => {
    const { ann, fb } = await setup()
    fb.open({ id: 'f-pc-1' })
    fake.reject = true
    ann.renameFeature(FID, X2)
    expect(bodies(fb.panel!.lines)[0]).toEqual(['先', { atom: X2 }])
    await ann.flushed()
    await settle()
    expect(ann.saveError?.[0].code).toBe('stale_base')
    expect(ann.lastToText).toBeNull()
    expect(bodies(fb.panel!.lines)).toEqual([['先', { atom: X }], [`价格${X}了`]])
    expect(fb.panel!.lines[0].base?.body).toEqual(['先', { atom: X }])
    expect(names()).toEqual([X])
  })

  it('整行挑来的共享行(还没存):改名后照挑来的那一条改后的样子换,存时不问 all / only this,各处仍一样', async () => {
    const { ann, fb } = await setup()
    fb.open({ symbol: 'AAA', start: '2025-01-08', end: '2025-01-08', target: 'point' })
    fb.pickLine(0, { issue: 'i-pc-5', from: 'f-pc-2', line: 0, share: true, nodes: [], body: ['先', { atom: X }] })
    expect(bodies(fb.panel!.lines)).toEqual([['先', { atom: X }]])
    ann.renameFeature(FID, X2)
    expect(bodies(fb.panel!.lines)).toEqual([['先', { atom: X2 }]])
    expect(fb.panel!.lines[0].pick?.body).toEqual(['先', { atom: X2 }])
    expect(fb.panelNeedsChoice).toBe(false)
    await ann.flushed()
    expect(fb.save(null)).toBe(true)
    await ann.flushed()
    const mine = fake.read.state.charts[0].feedback.find((f: any) => !['f-pc-1'].includes(f.id))
    expect(mine.lines.map((l: any) => [l.body, l.issue])).toEqual([[['先', { atom: X2 }], 'i-pc-5']])
    expect(storedBodies('f-pc-2')).toEqual([['先', { atom: X2 }]])
    expect(names()).toEqual([X2])
  })
})

describe('样本 note、pattern 定义', () => {
  it('样本 note 有没存的改动:跟着换、改动不丢,存后只有新名字', async () => {
    const { ann, note } = await setup()
    ann.selectSample('s-pc-6', { keepTab: true })
    await settle()
    note.draft!.lines = [line(`回踩${X}了`, [X])]
    await settle()
    expect(note.dirty).toBe(true)
    ann.renameFeature(FID, X2)
    expect(bodies(note.draft!.lines)).toEqual([['回踩', { atom: X2 }, '了']])
    expect(note.dirty).toBe(true)
    expect(note.save()).toBe(true)
    await ann.flushed()
    expect(storedBodies('s-pc-6')).toEqual([['回踩', { atom: X2 }, '了']])
  })

  it('样本 note 没有没存的改动:改名、撤销改名后都按存下的重开', async () => {
    const { ann, note } = await setup()
    ann.selectSample('s-pc-6', { keepTab: true })
    await settle()
    const opens = note.opens
    ann.renameFeature(FID, X2)
    expect(note.opens).toBe(opens + 1)
    expect(bodies(note.draft!.lines)).toEqual([['回踩', { atom: X2 }]])
    ann.undoToText()
    expect(note.opens).toBe(opens + 2)
    expect(bodies(note.draft!.lines)).toEqual([['回踩', { atom: X }]])
    expect(note.dirty).toBe(false)
  })

  it('改名被拒:没有改动的样本 note 按真正存下的重开,仍是旧名、没有没存的改动', async () => {
    const { ann, note } = await setup()
    ann.selectSample('s-pc-6', { keepTab: true })
    await settle()
    fake.reject = true
    ann.renameFeature(FID, X2)
    expect(bodies(note.draft!.lines)).toEqual([['回踩', { atom: X2 }]])
    await ann.flushed()
    await settle()
    expect(ann.saveError?.[0].code).toBe('stale_base')
    expect(bodies(note.draft!.lines)).toEqual([['回踩', { atom: X }]])
    expect(note.dirty).toBe(false)
  })

  it('pattern 定义有没存的改动:跟着换,存后只有新名字;正写着时先存再改名,两批不打架', async () => {
    const { ann, def } = await setup()
    expect(bodies(def.draft!.lines)).toEqual([['先', { atom: X }, '再突破']])
    def.lineOps.setText(0, `先${X}再突破吧`, [{ s: 1, e: 3 }])
    expect(def.dirty).toBe(true)
    ann.renameFeature(FID, X2)
    expect(bodies(def.draft!.lines)).toEqual([['先', { atom: X2 }, '再突破吧']])
    expect(def.save()).toBe(true)
    await ann.flushed()
    await settle()
    const p = () => fake.read.state.patterns[0]
    expect([p().definition, p().definition_lines]).toEqual([`先${X2}再突破吧`, [{ body: ['先', { atom: X2 }, '再突破吧'] }]])
    // 焦点离开就存(没 flush 就点了改名):存的那一批写的是旧名,改名那一批按它存下后的读结果换,最后只有新名字
    def.lineOps.setText(0, `先${X2}再突破了`, [{ s: 1, e: 4 }])
    def.save()
    ann.renameFeature(FID, '派发3')
    await ann.flushed()
    await settle()
    expect([p().definition, p().definition_lines]).toEqual(['先派发3再突破了', [{ body: ['先', { atom: '派发3' }, '再突破了'] }]])
    expect(bodies(def.draft!.lines)).toEqual([['先', { atom: '派发3' }, '再突破了']])
    expect(def.dirty).toBe(false)
  })

  it('反馈面板、样本 note、pattern 定义同时开着:三样都换', async () => {
    const { ann, fb, note, def } = await setup()
    fb.open({ id: 'f-pc-1' })
    ann.selectSample('s-pc-6', { keepTab: true })
    await settle()
    note.draft!.lines = [line(`回踩${X}吧`, [X])]
    def.lineOps.setText(0, `先${X}再说`, [{ s: 1, e: 3 }])
    await settle()
    expect([!!fb.panel, note.dirty, def.dirty]).toEqual([true, true, true])
    ann.renameFeature(FID, X2)
    expect(bodies(fb.panel!.lines)[0]).toEqual(['先', { atom: X2 }])
    expect(bodies(note.draft!.lines)).toEqual([['回踩', { atom: X2 }, '吧']])
    expect(bodies(def.draft!.lines)).toEqual([['先', { atom: X2 }, '再说']])
  })
})

describe('报的数', () => {
  it('草稿里主动引用它的算进对应那一项;对着存下记录的那条按草稿里的数', async () => {
    const { ann, fb, note } = await setup()
    expect(ann.renameCountsOf(FID, false)).toMatchObject({ feedback: 2, samples: 1, pattern_definition: 1 })
    fb.open({ id: 'f-pc-1' })
    fb.panel = { ...fb.panel!, lines: [...fb.panel!.lines, line(`${X}和${X}`, [X, X])] }   // f-pc-1 的草稿里 3 处
    ann.selectSample('s-pc-6', { keepTab: true })
    await settle()
    note.draft!.lines = [line('回踩')]                                                         // 样本里删掉了
    await settle()
    expect(ann.renameCountsOf(FID, false)).toMatchObject({ feedback: 4, samples: 0, pattern_definition: 1 })
  })
})

describe('还没有特征记录的说法', () => {
  it('只换草稿里的字,不发任何一批;存了之后建出的是新名字的特征', async () => {
    const { ann, fb } = await setup()
    fb.open({ symbol: 'AAA', start: '2025-01-08', end: '2025-01-08', target: 'point' })
    fb.panel = { ...fb.panel!, lines: [line('新说法和新说法', ['新说法', '新说法'])] }
    const before = fake.batches.length
    expect(ann.unrecordedRenameProblem('新说法', '新说法2')).toBeNull()
    expect(ann.renameUnrecorded('新说法', '新说法2')).toBe('ok')
    expect(bodies(fb.panel!.lines)).toEqual([[{ atom: '新说法2' }, '和', { atom: '新说法2' }]])
    await ann.flushed()
    expect(fake.batches.length).toBe(before)
    expect(ann.state!.features.map(f => f.name)).toEqual([X])
    expect(fb.save(null)).toBe(true)
    await ann.flushed()
    expect(names()).toEqual([X, '新说法2'])
  })

  it('改不了的:早先存下却没建上记录的(stored)、已有特征的(recorded)、空的、和原来一样的、草稿里没有的', async () => {
    // f-pc-7 里写着还没建上记录的 {W旧}(早先存下的,还没再存过一次)
    const { ann, fb } = await setup(r => r.state.charts[0].feedback!.push(
      rec('f-pc-7', [{ body: [{ atom: 'W旧' }] }], { start: '2025-01-09', end: '2025-01-09' })))
    fb.open({ symbol: 'AAA', start: '2025-01-08', end: '2025-01-08', target: 'point' })
    fb.panel = { ...fb.panel!, lines: [line('W旧和新说法', ['W旧', '新说法'])] }
    expect(ann.renameUnrecorded('W旧', 'W新')).toBe('stored')
    expect(ann.unrecordedRenameProblem(X, '派发9')).toBe('recorded')
    expect(ann.unrecordedRenameProblem('新说法', ' ')).toBe('empty')
    expect(ann.unrecordedRenameProblem('新说法', '新说法')).toBe('same')
    expect(ann.unrecordedRenameProblem('没写过', '新的')).toBe('absent')
    expect(bodies(fb.panel!.lines)).toEqual([[{ atom: 'W旧' }, '和', { atom: '新说法' }]])
    // 新名字是已有特征的名字:这几处就算到它上面,存时不另建
    expect(ann.renameUnrecorded('新说法', X)).toBe('ok')
    expect(bodies(fb.panel!.lines)).toEqual([[{ atom: 'W旧' }, '和', { atom: X }]])
  })
})
