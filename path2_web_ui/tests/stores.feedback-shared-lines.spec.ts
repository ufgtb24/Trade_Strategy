// feedback store:整行挑选与共享的一行(原子反馈 spec 第 4 节「整行挑选在反馈之间是共享」「挑来时」、第 5 节、D10、
// D17)。挑来的一行:字与原子换成那一行的,行首照这一处当前版现取(当前拓扑里没有的 node 不挂、已挂的留着)、现象时段
// 不跟过来;存的时候还没共享过的取新值(避开行上已有的值),同一批给挑来的那一行也带上;改了字先问 all / only this,
// all 各处一批改(只换那一行的原话,note 照 lines 重新派生、行首不动)、only this 只记 from;内容没变不问;
// 打开的共享行没改直接存;挑来的那一处在别的股票上时给出那只股票与原话(标日期用);撤销删除时共享行照别处现在的原话。
// 后端换成内存里的假实现(同 stores.feedback.spec.ts)。
import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { nextTick } from 'vue'
import { setActivePinia, createPinia } from 'pinia'
import { linesNote, type AnnLine, type AnnOp, type AnnRead, type AnnState } from '../src/annotate/model'
import type { EventDict, FeedbackStatusResp, HitDict } from '../src/types'
import type { LinePick } from '../src/annotate/hints'

const fake = vi.hoisted(() => ({ read: null as any, batches: [] as any[], n: 0 }))

vi.mock('../src/api', async (orig) => {
  const m: Record<string, any> = await orig()
  const model = await vi.importActual<typeof import('../src/annotate/model')>('../src/annotate/model')
  const out: Record<string, any> = Object.fromEntries(Object.entries(m).map(([k, v]) =>
    [k, typeof v === 'function' && /^[a-z]/.test(k) ? vi.fn(() => new Promise(() => {})) : v]))
  return {
    ...out,
    getAnnotations: async () => structuredClone(fake.read),
    postAnnotationBatch: async (ops: AnnOp[]) => {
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
  }
})

import { useAnnotationStore } from '../src/stores/annotation'
import { useViewStore } from '../src/stores/view'
import { useFeedbackStore } from '../src/stores/feedback'

const DATES = ['2025-01-02', '2025-01-03', '2025-01-06', '2025-01-07', '2025-01-08', '2025-01-09', '2025-01-10']
const ev = (node: string, s: number, e: number, idx = 0, child_refs: Record<string, string[]> = {}): EventDict =>
  ({ instance_id: `${node}_${s}_${e}#${idx}`, node_id: node, instance_idx: idx, start_idx: s, end_idx: e, child_refs })
const S2 = ev('step', 2, 2), T4 = ev('today', 4, 4), T6 = ev('today', 5, 6)
const P4 = ev('plateau', 0, 4, 0, { step: [S2.instance_id], today: [T4.instance_id] })
const P6 = ev('plateau', 0, 6, 0, { step: [S2.instance_id], today: [T6.instance_id] })
const hit = (id: string, p: EventDict): HitDict =>
  ({ hit_id: id, start_idx: p.start_idx, end_idx: p.end_idx, node_index: { plateau: p.instance_id }, children: [] })
const run = () => ({
  symbol: 'AAA', app: 'app1',
  analysis: { events: [S2, T4, T6, P4, P6], hits: [hit('h4', P4), hit('h6', P6)] },
  pattern_spec: { pattern_id: 'app1', event_styles: {}, debug_enabled_nodes: [], topology: { edges: [], nodes: [
    { node_id: 'plateau', where_rules: [] },
    { node_id: 'step', where_rules: [], parent_refs: [['plateau', 'step']] },
    { node_id: 'today', where_rules: [], parent_refs: [['plateau', 'today']] },
  ] } },
  scan: { end_node: 'plateau.today', app_ver: 'v1' } as any,
}) as any
const REF06 = { node: 'step', spans: [['2025-01-06', '2025-01-06']] as [string, string][] }
/** AAA 上挂 step 时现取的块(两个在买的 hit 的阶跃都是 S2 那一根) */
const STEP = { node: 'step', seen: [['2025-01-06', '2025-01-06']], ver: 'v1', ref: ['2025-01-06', '2025-01-06'], seen_from: 'hit' }
const OLD_BLOCK = { node: 'step', seen: [['2024-03-01', '2024-03-04']], ver: 'v0' }

const rec = (id: string, lines: AnnLine[], extra: Record<string, unknown> = {}) => ({
  id, pattern: 'p', app_id: 'app1', app_ver: 'v0', start: '2025-01-06', end: '2025-01-06', target: 'point',
  source: 'picked', reference: REF06, lines, note: linesNote(lines), ...extra }) as any

// BBB:f-pc-1 一行没共享过的「量不够」(挂 step、带现象时段、里面写着 BBB 的日期);f-pc-2、f-pc-3 共享 i-pc-5
// 「追高」(各自的行首不同);CCC 上别的 pattern 的 f-pc-4 的行带 i-pc-9。主动引用的「量不够」已有特征记录(补建过的
// 状态,保存时不再补建,批次里只有这里要测的那几条)
function read(): AnnRead {
  const r: AnnRead = {
    state: { machine: 'pc', data_fingerprint: null, features: [{ id: 'w-pc-8', name: '量不够' }], patterns: [{ name: 'p' }, { name: 'q' }], charts: [
      { symbol: 'BBB', boxes: [], samples: [], feedback: [
        rec('f-pc-1', [{ body: ['03-01 起', { atom: '量不够' }], nodes: [OLD_BLOCK as any],
                         stretch: { start: '2024-03-01', end: '2024-03-04' } }]),
        rec('f-pc-2', [{ body: ['追高'], nodes: [OLD_BLOCK as any], issue: 'i-pc-5' }]),
        rec('f-pc-3', [{ body: ['别的'] }, { body: ['追高'], issue: 'i-pc-5' }], { start: '2025-01-07', end: '2025-01-07' }),
      ] as any },
      { symbol: 'CCC', boxes: [], samples: [], feedback: [
        rec('f-pc-4', [{ body: ['x'], issue: 'i-pc-9' }], { pattern: 'q' }),
      ] as any },
    ] as AnnState['charts'] },
    conflicts: [], unsynced: [], violations: [],
    fingerprint: { local: 'fp', local_error: null, recorded: [], consistent: true }, merges: [],
    revs: { feature: {}, pattern: {}, box: {}, sample: {}, feedback: { 'f-pc-1': 'r1', 'f-pc-2': 'r2', 'f-pc-3': 'r3', 'f-pc-4': 'r4' } },
    next_seq: 10, ignored_files: [], membership: { gap: 20, near: 40 }, match: { pos: 3, neg: 1, sub: 2 },
  }
  return r
}

async function settle() {
  for (let i = 0; i < 5; i++) await new Promise(r => setTimeout(r, 0))
}
/** 标注读好、当前 pattern 为 p、AAA 在 compare 里、app 跑完。 */
async function setup() {
  fake.read = read()
  const ann = useAnnotationStore()
  await ann.load()
  ann.setCurrentPattern('p')
  const view = useViewStore()
  view.symbol = 'AAA'
  view.barDates = DATES
  view.setSelSources({ referenceNode: () => 'step' })
  const fb = useFeedbackStore()
  await settle()
  view.mode = 'compare'
  await nextTick()
  view.setLinkedRun(run())
  await settle()
  return { ann, view, fb }
}
const POINT = { symbol: 'AAA', start: '2025-01-08', end: '2025-01-08', target: 'point' as const }
const pickOf = (from: string, line: number, body: AnnLine['body'], issue: string | null, nodes: string[] = []): LinePick =>
  ({ issue, from, line, share: true, nodes, body })
const ops = () => fake.batches.at(-1)!.map((o: any) => [o.id, o.base, o.value?.lines?.map((l: any) => [l.body, l.issue ?? null])])

beforeEach(() => {
  setActivePinia(createPinia())
  fake.batches = []
  fake.n = 0
  localStorage.clear()
})
afterEach(() => { useFeedbackStore().$dispose() })

describe('挑来一行', () => {
  it('字与原子换成那一行的;行首照这一处现取(当前拓扑没有的不挂、已挂的留着);现象时段不跟过来;存成新形状', async () => {
    const { fb } = await setup()
    fb.open(POINT)
    fb.toggleNode('today')
    const i = fb.pickLine(0, pickOf('f-pc-1', 0, ['03-01 起', { atom: '量不够' }], null, ['step', 'gone']))
    expect(i).toBe(0)
    const l = fb.panel!.lines[0]
    expect([l.text, l.atoms, l.nodes.map(b => b.node)]).toEqual(['03-01 起量不够', [{ s: 7, e: 10 }], ['today', 'step']])
    expect(l.nodes[1]).toEqual(STEP)                                       // 不是挑来那一处的块:按这一处当前版现取
    expect(l.pick?.from).toBe('f-pc-1')
    expect(fb.panelNew).toBe(true)
    expect(fb.panelNeedsChoice).toBe(false)
  })

  it('还没共享过的:存的时候取新值(避开行上已有的 i-pc-5、i-pc-9),同一批给挑来的那一行也带上;from 记下', async () => {
    const { ann, fb } = await setup()
    fb.open(POINT)
    fb.pickLine(0, pickOf('f-pc-1', 0, ['03-01 起', { atom: '量不够' }], null))
    expect(fb.save()).toBe(true)
    await ann.flushed()
    expect(ops()).toEqual([
      ['f-pc-10', null, [[['03-01 起', { atom: '量不够' }], 'i-pc-10']]],
      ['f-pc-1', 'r1', [[['03-01 起', { atom: '量不够' }], 'i-pc-10']]]])
    expect(fake.batches[0][0].value.lines[0]).toMatchObject({ from: 'f-pc-1' })
    expect('stretch' in fake.batches[0][0].value.lines[0]).toBe(false)
    // 挑来的那一处:只多了 issue,行首、现象时段、其余键不动
    const src = fake.batches[0][1].value
    expect(src.lines[0]).toEqual({ body: ['03-01 起', { atom: '量不够' }], nodes: [OLD_BLOCK],
                                   stretch: { start: '2024-03-01', end: '2024-03-04' }, issue: 'i-pc-10' })
    expect(src).toMatchObject({ symbol: 'BBB', app_ver: 'v0', start: '2025-01-06', note: '03-01 起量不够' })
  })

  it('挑来的那一处在别的股票上:给出那只股票与挑来那一行的原话(编辑器据此标日期)', async () => {
    const { fb } = await setup()
    fb.open(POINT)
    fb.setLineText(0, '自己写的')
    fb.splitLine(0, 4)
    fb.pickLine(1, pickOf('f-pc-1', 0, ['03-01 起', { atom: '量不够' }], null))
    expect(fb.panelForeign).toEqual([null, { symbol: 'BBB', source: '03-01 起量不够' }])
  })
})

describe('共享的一行:改了字问 all / only this', () => {
  const pickShared = (fb: ReturnType<typeof useFeedbackStore>) => fb.pickLine(0, pickOf('f-pc-2', 0, ['追高'], 'i-pc-5'))

  it('内容没变:带上 issue、别处不动、不问', async () => {
    const { ann, fb } = await setup()
    fb.open(POINT)
    pickShared(fb)
    expect(fb.panelNeedsChoice).toBe(false)
    expect(fb.save()).toBe(true)
    await ann.flushed()
    expect(ops()).toEqual([['f-pc-10', null, [[['追高'], 'i-pc-5']]]])
  })

  it('改了字:先问(shared by 3 places);没选不存;all 各处一批改(只换那一行,note 重新派生、行首不动)', async () => {
    const { ann, fb } = await setup()
    fb.open(POINT)
    pickShared(fb)
    fb.setLineText(0, '追得太高')
    expect([fb.panelNeedsChoice, fb.panelPlaces, fb.panelShareLines]).toEqual([true, 3, [{ line: 0, places: 3 }]])
    expect(fb.save()).toBe(false)
    expect(fake.batches).toEqual([])
    expect(fb.save('all')).toBe(true)
    await ann.flushed()
    expect(ops()).toEqual([
      ['f-pc-10', null, [[['追得太高'], 'i-pc-5']]],
      ['f-pc-2', 'r2', [[['追得太高'], 'i-pc-5']]],
      ['f-pc-3', 'r3', [[['别的'], null], [['追得太高'], 'i-pc-5']]]])
    expect(fake.batches[0][1].value.lines[0].nodes).toEqual([OLD_BLOCK])
    expect(fake.batches[0][2].value.note).toBe('别的\n追得太高')
  })

  it('only this:这一行不带 issue、只记 from,别处不动', async () => {
    const { ann, fb } = await setup()
    fb.open(POINT)
    pickShared(fb)
    fb.setLineText(0, '追得太高')
    expect(fb.save('only_this')).toBe(true)
    await ann.flushed()
    expect(ops()).toEqual([['f-pc-10', null, [[['追得太高'], null]]]])
    expect(fake.batches[0][0].value.lines[0].from).toBe('f-pc-2')
  })

  it('打开已存的共享行:没改直接存;改了问,别处只算别的记录', async () => {
    const { ann, fb } = await setup()
    fb.open(POINT)
    pickShared(fb)
    expect(fb.save()).toBe(true)
    await ann.flushed()
    fb.open({ id: 'f-pc-10' })
    expect(fb.panelNeedsChoice).toBe(false)
    fb.setLineText(0, '追高了')
    expect([fb.panelNeedsChoice, fb.panelPlaces]).toEqual([true, 3])
  })
})

describe('撤销删除', () => {
  it('删掉共享的一处后别处 all 改过:写回的那一行照别处现在的原话(行首不动),不被整批拒收', async () => {
    const { ann, fb } = await setup()
    ann.deleteFeedback('f-pc-2')
    await ann.flushed()
    // 别处改了共享的一行(模拟另一处的 all)
    fb.open(POINT)
    fb.pickLine(0, pickOf('f-pc-3', 1, ['追高'], 'i-pc-5'))
    fb.setLineText(0, '追得太高')
    expect(fb.save('all')).toBe(true)
    await ann.flushed()
    ann.undoDeletion()
    await ann.flushed()
    const back = fake.batches.at(-1)!.find((o: any) => o.id === 'f-pc-2').value
    expect(back.lines).toEqual([{ body: ['追得太高'], nodes: [OLD_BLOCK], issue: 'i-pc-5' }])
    expect(back.note).toBe('追得太高')
  })
})
