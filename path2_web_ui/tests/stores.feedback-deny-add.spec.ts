// feedback store:否认、补认、买点 node 只挂不拨、见到的段的退路(原子反馈 spec 第 2 节「认可、否认、补认」「几种 node」
// 「买点 node 只能挂、不能拨」「这一处当前版已不买时」;第 3 节「存什么」里否认标记与补认;第 5 节块的 seen_from)。
// 否认存成带 deny、不带起止的那一份(对着拨过的那份时改的是它),再点就点掉;补认在反馈面板上不新补(有事件的块、none
// 块都没有 add,只在正样本行首的 none 块上补,见 stores.sample-note.spec.ts),已经存着的补认按形状认、照样显示:点掉存时
// 删掉,点日期重新在主图上拖一段(Esc 只退出等待、补认留着;不越过训练段末日);买点 node 拨、认可、否认、补认都不做;当前版这一处已不买时块的见到的段依次退到候选、写反馈那一版存下的段、空白,存下的
// seen_from 与重开后显示的来源一致。后端换成内存里的假实现(同 stores.feedback-cuts.spec.ts)。
import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { nextTick } from 'vue'
import { setActivePinia, createPinia } from 'pinia'
import type { AnnOp, AnnRead, AnnState } from '../src/annotate/model'
import type { EventDict, FeedbackStatusResp, HitDict } from '../src/types'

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

const DATES = ['2025-01-02', '2025-01-03', '2025-01-06', '2025-01-07', '2025-01-08', '2025-01-09', '2025-01-10',
               '2025-01-13', '2025-01-14', '2025-01-15']

// plateau 容器引用 step(01-06)、today(点事件,买点)、mark(点事件,不是买点);h4 在 01-08 买。
// C8 是没成买点的候选(today 在 01-14,step 同 h4);neg 是拓扑里有、没有事件的 node。
const ev = (node: string, s: number, e: number, child_refs: Record<string, string[]> = {}): EventDict =>
  ({ instance_id: `${node}_${s}_${e}#0`, node_id: node, instance_idx: 0, start_idx: s, end_idx: e, child_refs })
const S2 = ev('step', 2, 2), T4 = ev('today', 4, 4), M4 = ev('mark', 4, 4), T8 = ev('today', 8, 8)
const P4 = ev('plateau', 0, 4, { step: [S2.instance_id], today: [T4.instance_id], mark: [M4.instance_id] })
const C8 = ev('plateau', 0, 8, { step: [S2.instance_id], today: [T8.instance_id] })
const hit = (id: string, p: EventDict): HitDict =>
  ({ hit_id: id, start_idx: p.start_idx, end_idx: p.end_idx, node_index: { plateau: p.instance_id }, children: [] })

const run = () => ({
  symbol: 'AAA', app: 'app1',
  analysis: { events: [S2, T4, M4, T8, P4, C8], hits: [hit('h4', P4)] },
  pattern_spec: { pattern_id: 'app1', event_styles: {}, debug_enabled_nodes: [], topology: { edges: [], nodes: [
    { node_id: 'plateau', where_rules: [] },
    { node_id: 'step', where_rules: [], parent_refs: [['plateau', 'step']] },
    { node_id: 'today', where_rules: [], is_point: true, parent_refs: [['plateau', 'today']] },
    { node_id: 'mark', where_rules: [], is_point: true, parent_refs: [['plateau', 'mark']] },
    { node_id: 'neg', where_rules: [] },
  ] } },
  scan: { end_node: 'plateau.today', app_ver: 'v1' } as any,
}) as any

const STEP_SEEN: [string, string][] = [['2025-01-06', '2025-01-06']]
const REF: [string, string] = ['2025-01-06', '2025-01-06']

/** 一条以前存下的反馈(写它那一版是 v0;当前版在这一天已不买)。 */
const oldFeedback = (id: string, day: string, extra: Record<string, unknown> = {}) => ({
  id, pattern: 'p', app_id: 'app1', app_ver: 'v0', start: day, end: day, target: 'point', source: 'picked',
  note: '以前写的', reference: { node: 'step', spans: [REF] }, ...extra })

function annRead(state: Partial<AnnState> = {}): AnnRead {
  return {
    state: { machine: 'pc', data_fingerprint: null, features: [], patterns: [{ name: 'p' }], charts: [], ...state },
    conflicts: [], unsynced: [], violations: [],
    fingerprint: { local: 'fp', local_error: null, recorded: [], consistent: true }, merges: [],
    revs: { feature: {}, pattern: {}, box: {}, sample: {}, feedback: {}, annotated_cut: {} }, next_seq: 10, ignored_files: [],
    membership: { gap: 20, near: 40 }, match: { pos: 3, neg: 1, sub: 2 },
  }
}
const withCharts = (feedback: unknown[] = [], cuts: unknown[] = []) =>
  annRead({ charts: [{ symbol: 'AAA', boxes: [], samples: [], feedback, ...(cuts.length ? { annotated_cuts: cuts } : {}) }] as any })

async function settle() { for (let i = 0; i < 5; i++) await new Promise(r => setTimeout(r, 0)) }

async function setup(read: AnnRead = annRead()) {
  fake.read = read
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

function write(fb: ReturnType<typeof useFeedbackStore>, text: string, i = 0) {
  const p = fb.panel!
  fb.panel = { ...p, lines: p.lines.map((l, k) => (k === i ? { ...l, text } : l)) }
}
const cutOps = () => fake.batches.flat().filter((o: AnnOp) => o.kind === 'annotated_cut')
const openDay = (fb: ReturnType<typeof useFeedbackStore>, day = '2025-01-08') =>
  fb.open({ symbol: 'AAA', start: day, end: day, target: 'point' })

beforeEach(() => {
  setActivePinia(createPinia())
  fake.batches = []
  fake.n = 0
  localStorage.clear()
})
afterEach(() => { useFeedbackStore().$dispose() })

describe('否认', () => {
  it('否认一块:存成带 deny、不带起止的切法记录;否认时拨不动、不挂 ≠app;重开显示否认,再点就点掉(存时删掉)', async () => {
    const { ann, fb } = await setup()
    openDay(fb)
    fb.toggleNode('step')
    expect(fb.panelHeads[0][0]).toMatchObject({ deny: false, dialable: true, buy: false, from: 'hit', editable: true })
    fb.denyHead(0, 0)
    expect(fb.panelHeads[0][0]).toMatchObject({ deny: true, dialable: false, tag: null,
                                                 end: { day: '2025-01-06', state: 'app' } })
    fb.dialHead(0, 0, 'end', 1)                                       // 否认时拨不动
    expect(fb.panelHeads[0][0].end?.state).toBe('app')
    write(fb, '这里根本不该有阶跃')
    expect(fb.save()).toBe(true)
    await ann.flushed()
    expect(cutOps().map((o: AnnOp) => o.value)).toEqual([{ id: 'c-pc-11', symbol: 'AAA', pattern: 'p', app_id: 'app1',
      app_ver: 'v1', node: 'step', seen: STEP_SEEN, deny: true, ref: REF }])
    fb.open({ id: 'f-pc-10' })
    expect(fb.panelHeads[0][0]).toMatchObject({ deny: true, dialable: false })
    fb.denyHead(0, 0)
    expect(fb.panelHeads[0][0]).toMatchObject({ deny: false, dialable: true })
    expect(fb.save()).toBe(true)
    await ann.flushed()
    expect(fake.batches.at(-1)).toEqual([{ kind: 'annotated_cut', id: 'c-pc-11', base: 'pc-batch-1#1', value: null }])
  })

  it('对着已拨过的那份否认:改的是同一份(去掉动过的头),不另存', async () => {
    const dialed = { id: 'c-pc-1', pattern: 'p', app_id: 'app1', app_ver: 'v1', node: 'step', seen: STEP_SEEN,
                     end: '2025-01-07', ref: REF }
    const { ann, fb } = await setup(withCharts([], [dialed]))
    openDay(fb)
    fb.toggleNode('step')
    expect(fb.panelHeads[0][0].end).toMatchObject({ day: '2025-01-07', state: 'moved' })
    fb.denyHead(0, 0)
    write(fb, '不该有')
    expect(fb.save()).toBe(true)
    await ann.flushed()
    expect(cutOps().map((o: AnnOp) => [o.id, o.value])).toEqual([['c-pc-1', { id: 'c-pc-1', symbol: 'AAA', pattern: 'p',
      app_id: 'app1', app_ver: 'v1', node: 'step', seen: STEP_SEEN, deny: true, ref: REF }]])
  })

  it('没有事件的块(none)不能否认', async () => {
    const { fb } = await setup()
    openDay(fb)
    fb.toggleNode('neg')
    expect(fb.panelHeads[0][0]).toMatchObject({ deny: null, start: null, add: null })
    fb.denyHead(0, 0)
    expect(fb.panel!.cuts).toEqual([])
  })
})

describe('买点 node 只能挂、不能拨', () => {
  it('挂得上;拨、认可、否认、补认都不做,存的时候没有切法记录', async () => {
    const { ann, fb } = await setup()
    openDay(fb)
    fb.toggleNode('today')
    expect(fb.buyNode).toBe('today')
    expect(fb.panel!.lines[0].nodes[0]).toMatchObject({ node: 'today', seen: [['2025-01-08', '2025-01-08']], seen_from: 'hit' })
    expect(fb.panelHeads[0][0]).toMatchObject({ buy: true, dialable: false, deny: null, add: null, editable: false,
                                                 start: { day: '2025-01-08', state: 'app' } })
    fb.dialHead(0, 0, 'start', 1)
    fb.agreeHead(0, 0, 'start')
    fb.denyHead(0, 0)
    fb.addHead(0, 0)
    expect(fb.panel!.cuts).toEqual([])
    expect(fb.awaiting).toBeNull()
    write(fb, '这天不该买')
    expect(fb.save()).toBe(true)
    await ann.flushed()
    expect(cutOps()).toEqual([])
  })
})

describe('补认:反馈面板上不新补,已存着的照样显示、能点掉、能重拖日期', () => {
  /** 一份已存着的补认(按形状认:ref 和块的 ref 相交就是它) */
  const added = (id: string, node: string, extra: Record<string, unknown> = {}) => ({
    id, pattern: 'p', app_id: 'app1', app_ver: 'v1', node, seen: [], add: true, ref: REF, ...extra })

  it('没存着补认:有事件的块、none 块上都没有 add;点 add、点日期什么都不做', async () => {
    const { fb } = await setup()
    openDay(fb)
    fb.toggleNode('step')
    fb.toggleNode('neg')
    expect(fb.panel!.lines[0].nodes.map(b => [b.node, b.seen.length])).toEqual([['step', 1], ['neg', 0]])
    expect(fb.panelHeads[0].map(h => h.add)).toEqual([null, null])
    for (const j of [0, 1]) { fb.addHead(0, j); fb.addDatesHead(0, j) }
    expect(fb.panel!.cuts).toEqual([])
    expect(fb.awaiting).toBeNull()
  })

  it('none 块上已存着的:重开显示、日期在;点日期重新等,Esc 只退出等待(补认留着、面板开着);日期不越过训练段末日;拖一段换日期存回这一份', async () => {
    const { ann, fb } = await setup(withCharts([], [added('c-pc-1', 'neg', { start: '2025-01-09', end: '2025-01-09' })]))
    openDay(fb)
    fb.toggleNode('neg')
    expect(fb.panel!.lines[0].nodes[0]).toEqual({ node: 'neg', seen: [], ver: 'v1', ref: REF })
    expect(fb.panelHeads[0][0].add).toEqual({ on: true, start: '2025-01-09', end: '2025-01-09', waiting: false })
    expect(fb.panelHeldCuts.has('c-pc-1')).toBe(true)
    fb.addDatesHead(0, 0)
    expect(fb.panelHeads[0][0].add?.waiting).toBe(true)
    expect(fb.escTop).toBe('await_drag')
    fb.escape()
    expect(fb.panel).not.toBeNull()
    expect(fb.panelHeads[0][0].add).toEqual({ on: true, start: '2025-01-09', end: '2025-01-09', waiting: false })
    expect(fb.takeSpan('2025-01-13', '2025-01-14')).toBe(false)       // 不在等了:主图上拖的不归它
    fb.addDatesHead(0, 0)
    expect(fb.takeSpan('2026-01-05', '2026-01-06')).toBe(true)        // 起点在训练段末日之后:不收、接着等
    expect(fb.panelHeads[0][0].add).toMatchObject({ start: '2025-01-09', waiting: true })
    fb.takeSpan('2025-12-30', '2026-01-02')                            // 终点截到末日
    expect(fb.panelHeads[0][0].add).toMatchObject({ start: '2025-12-30', end: '2025-12-31', waiting: false })
    fb.addDatesHead(0, 0)
    fb.takeSpan('2025-01-13', '2025-01-14')
    expect(fb.escTop).toBeNull()
    write(fb, '这里该有一个')
    expect(fb.save()).toBe(true)
    await ann.flushed()
    expect(cutOps().map((o: AnnOp) => [o.id, o.value])).toEqual([['c-pc-1', { id: 'c-pc-1', symbol: 'AAA', pattern: 'p',
      app_id: 'app1', app_ver: 'v1', node: 'neg', seen: [], start: '2025-01-13', end: '2025-01-14', add: true, ref: REF }]])
  })

  it('有事件的块上已存着的(以前补的):照样显示;拨过的那一头照旧;点掉了 add 还在、能点回来;点掉存时只删它', async () => {
    const { ann, fb } = await setup(withCharts([], [added('c-pc-1', 'step', { start: '2025-01-13', end: '2025-01-14' })]))
    openDay(fb)
    fb.toggleNode('step')
    expect(fb.panelHeads[0][0].add).toEqual({ on: true, start: '2025-01-13', end: '2025-01-14', waiting: false })
    fb.dialHead(0, 0, 'end', 1)
    fb.addHead(0, 0)                                                   // 点掉
    expect(fb.panelHeads[0][0]).toMatchObject({ add: { on: false, start: null, end: null, waiting: false },
                                                 end: { day: '2025-01-07', state: 'moved' } })
    fb.addHead(0, 0)                                                   // 点回来:重新记下、等你拖一段
    expect(fb.panelHeads[0][0].add).toMatchObject({ on: true, waiting: true })
    fb.escape()
    fb.addHead(0, 0)                                                   // 再点掉
    write(fb, '阶跃长一天')
    expect(fb.save()).toBe(true)
    await ann.flushed()
    expect(fake.batches.at(-1)!.filter((o: AnnOp) => o.kind === 'annotated_cut').map((o: AnnOp) => [o.id, o.value]))
      .toEqual([['c-pc-11', { id: 'c-pc-11', symbol: 'AAA', pattern: 'p', app_id: 'app1', app_ver: 'v1', node: 'step',
                              seen: STEP_SEEN, end: '2025-01-07', ref: REF }],
                ['c-pc-1', null]])
  })

  it('等着的时候关面板:不再等', async () => {
    const { fb } = await setup(withCharts([], [added('c-pc-1', 'step', { start: '2025-01-13', end: '2025-01-13' })]))
    openDay(fb)
    fb.toggleNode('step')
    fb.addDatesHead(0, 0)
    expect(fb.awaiting).not.toBeNull()
    fb.close()
    expect(fb.awaiting).toBeNull()
  })

  it('补认的日期和同一 node 上拨过的那份相交:need 里有 cut、存不了', async () => {
    const { fb } = await setup(withCharts([], [added('c-pc-1', 'step')]))
    openDay(fb)
    fb.toggleNode('step')
    fb.dialHead(0, 0, 'end', 1)
    fb.addDatesHead(0, 0)
    fb.takeSpan('2025-01-07', '2025-01-08')
    write(fb, '冲突')
    expect(fb.panelClash).toEqual(['step'])
    expect(fb.save()).toBe(false)
  })

  it('删反馈:挂在它行首上的、已存着的补认也算「留着的切法记录」', async () => {
    const { ann, fb } = await setup(withCharts([], [added('c-pc-1', 'neg')]))
    openDay(fb)
    fb.toggleNode('neg')
    expect(fb.panelHeads[0][0].add).toMatchObject({ on: true })
    write(fb, '这里该有')
    fb.save()
    await ann.flushed()
    fb.remove('f-pc-10')
    expect(ann.lastDeletion?.cutsKept).toBe(1)
  })
})

describe('这一处当前版已不买时:见到的段的退路', () => {
  it('① 有候选:取候选里这个 node 的事件(来源 candidate、版本取当前版);候选里没有的 node 退到 ③ 空白', async () => {
    const { fb } = await setup(withCharts([oldFeedback('f-pc-1', '2025-01-14')]))
    fb.open({ id: 'f-pc-1' })
    fb.toggleNode('step')
    fb.toggleNode('today')
    fb.toggleNode('mark')
    expect(fb.panel!.lines[0].nodes).toEqual([
      { node: 'step', seen: STEP_SEEN, ver: 'v1', ref: REF, seen_from: 'candidate' },
      { node: 'today', seen: [['2025-01-14', '2025-01-14']], ver: 'v1', ref: REF, seen_from: 'candidate' },
      { node: 'mark', seen: [], ver: 'v1', ref: REF }])
    expect(fb.panelHeads[0].map(h => [h.from, h.dialable, h.groups])).toEqual([['candidate', true, 1],
                                                                             ['candidate', false, 1], [null, false, 0]])
  })

  it('② 没有候选:基准 node 退到存下的基准 event 起止(old,版本取那条存下的);新写法的退到它存下的块', async () => {
    const lined = oldFeedback('f-pc-2', '2025-01-15', {
      note: '一\n二', nodes: ['step', 'mark'], reference: { node: 'step', spans: [REF] },
      lines: [{ body: ['一'], nodes: [{ node: 'mark', seen: [['2025-01-08', '2025-01-08']], ver: 'v-1', ref: REF,
                                         seen_from: 'hit' }] }, { body: ['二'], nodes: [{ node: 'step', seen: STEP_SEEN, ver: 'v0' }] }] })
    const { fb } = await setup(withCharts([oldFeedback('f-pc-1', '2025-01-15'), lined]))
    fb.open({ id: 'f-pc-1' })
    fb.toggleNode('step')
    expect(fb.panel!.lines[0].nodes).toEqual([{ node: 'step', seen: STEP_SEEN, ver: 'v0', ref: REF, seen_from: 'old' }])
    expect(fb.panelHeads[0][0]).toMatchObject({ from: 'old', dialable: true, groups: 1, group: 0 })
    fb.close()
    fb.open({ id: 'f-pc-2' })
    expect(fb.panelHeads.map(l => l[0].from)).toEqual(['hit', null])   // 存下的块原样显示
    fb.toggleNode('mark')                                              // 当前行(第二行)写了字:照样挂在这一行
    expect(fb.panel!.lines).toHaveLength(2)
    expect(fb.panel!.lines[1].nodes.at(-1)).toEqual({ node: 'mark', seen: [['2025-01-08', '2025-01-08']], ver: 'v-1', ref: REF,
                                                      seen_from: 'old' })
  })

  it('拨 old 块:不换成当前版的段(那是写反馈那一版的),切法记录照它的版本与见到的段', async () => {
    const { ann, fb } = await setup(withCharts([oldFeedback('f-pc-1', '2025-01-15')]))
    fb.open({ id: 'f-pc-1' })
    fb.toggleNode('step')
    fb.dialHead(0, 0, 'end', 1)
    expect(fb.save()).toBe(true)
    await ann.flushed()
    expect(cutOps().map((o: AnnOp) => o.value)).toEqual([{ id: 'c-pc-10', symbol: 'AAA', pattern: 'p', app_id: 'app1',
      app_ver: 'v0', node: 'step', seen: STEP_SEEN, end: '2025-01-07', ref: REF }])
  })

  it('① 两组候选:×n 换到第二组仍来自候选(不变成空白)', async () => {
    const { fb, view } = await setup(withCharts([oldFeedback('f-pc-1', '2025-01-14')]))
    // 另一次形状的候选:阶跃在 01-09,当天同是 01-14
    const S5 = ev('step', 5, 5)
    const C8b = { ...ev('plateau', 3, 8, { step: [S5.instance_id], today: [T8.instance_id] }), instance_id: 'plateau_3_8#0' }
    const r = run()
    r.analysis = { ...r.analysis, events: [...r.analysis.events, S5, C8b] }
    view.setLinkedRun(r)
    await settle()
    fb.open({ id: 'f-pc-1' })
    fb.toggleNode('step')
    expect(fb.panelHeads[0][0]).toMatchObject({ from: 'candidate', groups: 2, group: 0 })
    fb.cycleGroup(0, 0)
    expect(fb.panel!.lines[0].nodes[0]).toEqual({ node: 'step', seen: [['2025-01-09', '2025-01-09']], ver: 'v1',
                                                 seen_from: 'candidate' })
    expect(fb.panelHeads[0][0]).toMatchObject({ from: 'candidate', groups: 2, group: 1, dialable: true })
  })

  it('recut:换了版、存下的段当前 app 切不出来才算;段还切得出、版本没换(只是改了起止,对不上组)、没有当前版可比都不算', async () => {
    const at = async (nodes: unknown[], extra: Record<string, unknown> = {}) => {
      setActivePinia(createPinia())
      const s = await setup(withCharts([oldFeedback('f-pc-1', '2025-01-08', { note: '一', lines: [{ body: ['一'], nodes }], ...extra })]))
      s.fb.open({ id: 'f-pc-1' })
      return s
    }
    const step = (seen: [string, string][], ver: string) => ({ node: 'step', seen, ver, ref: REF, seen_from: 'hit' })
    const gone: [string, string][] = [['2025-01-03', '2025-01-06']]
    const { fb, view } = await at([step(gone, 'v0'), step(STEP_SEEN, 'v0')])
    expect(fb.panelHeads[0].map(h => h.recut)).toEqual([true, false])
    view.setLinkedRun({ ...run(), scan: { end_node: 'plateau.today', app_ver: null } })   // 现算结果没带版本:没得比
    await settle()
    if (!fb.panel) fb.open({ id: 'f-pc-1' })                                          // 换了现算结果面板会关:重开
    expect(fb.panelHeads[0].map(h => h.recut)).toEqual([false, false])
    // 起止改到只剩一个买点日以外的一段:块里两段照旧,组按新范围重连、对不上;app 没换版,不算
    const both: [string, string][] = [['2025-01-02', '2025-01-08'], ['2025-01-02', '2025-01-14']]
    const r = await at([{ node: 'plateau', seen: both, ver: 'v1', seen_from: 'hit' }], { target: 'range' })
    expect(r.fb.panelHeads[0][0]).toMatchObject({ group: -1, recut: false })
    expect(r.fb.panelHeads[0][0].groups).toBeGreaterThan(0)
  })

  it('以前那一版取的块,当前版这一处只剩候选:拨的那一下换成相交的候选组(版本、来源跟着换)', async () => {
    const lined = oldFeedback('f-pc-1', '2025-01-14', { note: '一', lines: [{ body: ['一'], nodes: [
      { node: 'step', seen: STEP_SEEN, ver: 'v0', ref: REF, seen_from: 'hit' }] }] })
    const { ann, fb } = await setup(withCharts([lined]))
    fb.open({ id: 'f-pc-1' })
    expect(fb.panelHeads[0][0]).toMatchObject({ from: 'hit', dialable: true })
    fb.dialHead(0, 0, 'end', 1)
    expect(fb.panel!.lines[0].nodes[0]).toEqual({ node: 'step', seen: STEP_SEEN, ver: 'v1', ref: REF, seen_from: 'candidate' })
    expect(fb.panelHeads[0][0].end).toMatchObject({ day: '2025-01-07', state: 'moved' })
    expect(fb.save()).toBe(true)
    await ann.flushed()
    expect(cutOps().map((o: AnnOp) => o.value)).toEqual([{ id: 'c-pc-10', symbol: 'AAA', pattern: 'p', app_id: 'app1',
      app_ver: 'v1', node: 'step', seen: STEP_SEEN, end: '2025-01-07', ref: REF }])
  })

  it('存下的来源与重开后显示的一致(candidate、old、空白各一)', async () => {
    const { ann, fb } = await setup(withCharts([oldFeedback('f-pc-1', '2025-01-14'), oldFeedback('f-pc-2', '2025-01-15')]))
    fb.open({ id: 'f-pc-1' })
    fb.toggleNode('step')
    fb.toggleNode('mark')
    expect(fb.save()).toBe(true)
    fb.open({ id: 'f-pc-2' })
    fb.toggleNode('step')
    expect(fb.save()).toBe(true)
    await ann.flushed()
    const stored = (id: string) => ann.state!.charts[0].feedback!.find(f => f.id === id)!.lines![0].nodes!
    expect(stored('f-pc-1').map(b => b.seen_from ?? null)).toEqual(['candidate', null])
    expect(stored('f-pc-2').map(b => b.seen_from ?? null)).toEqual(['old'])
    fb.open({ id: 'f-pc-1' })
    expect(fb.panelHeads[0].map(h => h.from)).toEqual(['candidate', null])
    fb.open({ id: 'f-pc-2' })
    expect(fb.panelHeads[0].map(h => h.from)).toEqual(['old'])
  })
})
