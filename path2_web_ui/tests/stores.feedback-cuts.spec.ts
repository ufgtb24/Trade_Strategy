// feedback store:行首上拨两头(原子反馈 spec 第 2 节「拨」、第 3 节「同一次形状同一 node 只存一份」)。
// 拨、认可、回到没动、拨回 app 那天;存反馈时切法记录同一批写(新的一份取编号、已有的改那一份、都回到没动的删掉);
// 两条反馈相交的块是同一份;和同一 node 上另一份相交先拦;点事件起止一起挪;×n 换组后拨的是那一组;
// ≠app 写前按眼前这一版算、存后照状态接口;以前那一版取的块拨时换成当前版相交的那一组;删反馈记下留着几份。
// 后端换成内存里的假实现(同 stores.feedback.spec.ts)。
import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { nextTick } from 'vue'
import { setActivePinia, createPinia } from 'pinia'
import type { AnnOp, AnnRead, AnnState } from '../src/annotate/model'
import type { EventDict, FeedbackStatusResp, HitDict } from '../src/types'

const fake = vi.hoisted(() => ({ read: null as any, batches: [] as any[], n: 0, answer: null as any }))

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
      structuredClone(fake.answer ?? { app: 'app1', app_ver: 'v1', items: [], reason: null }),
  }
})

import { useAnnotationStore } from '../src/stores/annotation'
import { useViewStore } from '../src/stores/view'
import { useFeedbackStore } from '../src/stores/feedback'

const DATES = ['2025-01-02', '2025-01-03', '2025-01-06', '2025-01-07', '2025-01-08', '2025-01-09', '2025-01-10']

// plateau 容器引用 step(第 2 根,01-06)、today(点事件,买点)与 mark(点事件,不是买点,和 today 同起止;买点 node
// 只能挂、不能拨,拨点事件用它);h4 在 01-08 买,h6 的 today 占 01-09～01-10
const ev = (node: string, s: number, e: number, child_refs: Record<string, string[]> = {}): EventDict =>
  ({ instance_id: `${node}_${s}_${e}#0`, node_id: node, instance_idx: 0, start_idx: s, end_idx: e, child_refs })
const S2 = ev('step', 2, 2), T4 = ev('today', 4, 4), T6 = ev('today', 5, 6), M4 = ev('mark', 4, 4), M6 = ev('mark', 5, 6)
const P4 = ev('plateau', 0, 4, { step: [S2.instance_id], today: [T4.instance_id], mark: [M4.instance_id] })
const P6 = ev('plateau', 0, 6, { step: [S2.instance_id], today: [T6.instance_id], mark: [M6.instance_id] })
const hit = (id: string, p: EventDict): HitDict =>
  ({ hit_id: id, start_idx: p.start_idx, end_idx: p.end_idx, node_index: { plateau: p.instance_id }, children: [] })

const run = (ver = 'v1') => ({
  symbol: 'AAA', app: 'app1',
  analysis: { events: [S2, T4, T6, M4, M6, P4, P6], hits: [hit('h4', P4), hit('h6', P6)] },
  pattern_spec: { pattern_id: 'app1', event_styles: {}, debug_enabled_nodes: [], topology: { edges: [], nodes: [
    { node_id: 'plateau', where_rules: [] },
    { node_id: 'step', where_rules: [], parent_refs: [['plateau', 'step']] },
    { node_id: 'today', where_rules: [], is_point: true, parent_refs: [['plateau', 'today']] },
    { node_id: 'mark', where_rules: [], is_point: true, parent_refs: [['plateau', 'mark']] },
  ] } },
  scan: { end_node: 'plateau.today', app_ver: ver } as any,
}) as any

function annRead(state: Partial<AnnState> = {}): AnnRead {
  return {
    state: { machine: 'pc', data_fingerprint: null, features: [], patterns: [{ name: 'p' }], charts: [], ...state },
    conflicts: [], unsynced: [], violations: [],
    fingerprint: { local: 'fp', local_error: null, recorded: [], consistent: true }, merges: [],
    revs: { feature: {}, pattern: {}, box: {}, sample: {}, feedback: {}, annotated_cut: {} }, next_seq: 10, ignored_files: [],
    membership: { gap: 20, near: 40 }, match: { pos: 3, neg: 1, sub: 2 },
  }
}

async function settle() { for (let i = 0; i < 5; i++) await new Promise(r => setTimeout(r, 0)) }

async function setup(read: AnnRead = annRead(), ver = 'v1') {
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
  view.setLinkedRun(run(ver))
  await settle()
  return { ann, view, fb }
}

/** 第 i 行写上这些字(其余照旧) */
function write(fb: ReturnType<typeof useFeedbackStore>, text: string, i = 0) {
  const p = fb.panel!
  fb.panel = { ...p, lines: p.lines.map((l, k) => (k === i ? { ...l, text } : l)) }
}
const cutOps = () => fake.batches.flat().filter((o: AnnOp) => o.kind === 'annotated_cut')

beforeEach(() => {
  setActivePinia(createPinia())
  fake.batches = []
  fake.n = 0
  fake.answer = null
  localStorage.clear()
})
afterEach(() => { useFeedbackStore().$dispose() })

const STEP_SEEN: [string, string][] = [['2025-01-06', '2025-01-06']]
const REF: [string, string] = ['2025-01-06', '2025-01-06']

describe('拨一头、认可、回到没动', () => {
  it('拨终点一根:块上那一头拨过、挂 ≠app;存反馈时同一批写一份新的切法记录(只带动过的那一头)', async () => {
    const { ann, fb } = await setup()
    fb.open({ symbol: 'AAA', start: '2025-01-08', end: '2025-01-08', target: 'point' })
    fb.toggleNode('step')
    expect(fb.panelHeads[0][0]).toMatchObject({
      dialable: true, point: false, groups: 1, group: 0, tag: null,
      start: { day: '2025-01-06', state: 'app' }, end: { day: '2025-01-06', state: 'app' } })
    fb.dialHead(0, 0, 'end', 1)
    expect(fb.panelHeads[0][0].end).toEqual({ day: '2025-01-07', state: 'moved', app: '2025-01-06' })
    expect(fb.panelHeads[0][0].tag?.en).toBe('differs from how the app cuts it here now (only a fact, not a verdict on the app)\n'
      + 'end: yours 2025-01-07; app 2025-01-06 (1 bar earlier)')
    write(fb, '阶跃该多一天')
    expect(fb.save()).toBe(true)
    await ann.flushed()
    expect(fake.batches).toHaveLength(1)
    expect(fake.batches[0].map((o: AnnOp) => [o.kind, o.id])).toEqual([['feedback', 'f-pc-10'], ['annotated_cut', 'c-pc-11']])
    expect(fake.batches[0][1]).toEqual({ kind: 'annotated_cut', id: 'c-pc-11', base: null, value: {
      id: 'c-pc-11', symbol: 'AAA', pattern: 'p', app_id: 'app1', app_ver: 'v1', node: 'step', seen: STEP_SEEN,
      end: '2025-01-07', ref: REF } })
  })

  it('拨回 app 那天等于没动、不存;空格认可存成 app 那天;Backspace 回到没动', async () => {
    const { ann, fb } = await setup()
    fb.open({ symbol: 'AAA', start: '2025-01-08', end: '2025-01-08', target: 'point' })
    fb.toggleNode('step')
    fb.dialHead(0, 0, 'start', -2)
    fb.dialHead(0, 0, 'start', 2)
    expect(fb.panelHeads[0][0].start?.state).toBe('app')
    fb.agreeHead(0, 0, 'end')
    expect(fb.panelHeads[0][0].end).toEqual({ day: '2025-01-06', state: 'agree', app: '2025-01-06' })
    expect(fb.panelHeads[0][0].tag).toBeNull()                        // 认可的那一头等于 app 那天,不挂
    fb.dialHead(0, 0, 'start', -1)
    fb.resetHead(0, 0, 'start')
    write(fb, '阶跃切对了')
    expect(fb.save()).toBe(true)
    await ann.flushed()
    expect(cutOps().map((o: AnnOp) => o.value)).toEqual([{ id: 'c-pc-11', symbol: 'AAA', pattern: 'p', app_id: 'app1',
      app_ver: 'v1', node: 'step', seen: STEP_SEEN, end: '2025-01-06', ref: REF }])
  })

  it('只拨回 app 那天:不写切法记录;拨了又把那个 node 拿掉:也不写', async () => {
    const { ann, fb } = await setup()
    fb.open({ symbol: 'AAA', start: '2025-01-08', end: '2025-01-08', target: 'point' })
    fb.toggleNode('step')
    fb.dialHead(0, 0, 'end', 1)
    fb.dialHead(0, 0, 'end', -1)
    write(fb, '一')
    expect(fb.save()).toBe(true)
    fb.open({ symbol: 'AAA', start: '2025-01-09', end: '2025-01-09', target: 'point' })
    fb.toggleNode('step')
    fb.dialHead(0, 0, 'end', 1)
    fb.toggleNode('step')
    write(fb, '二')
    expect(fb.save()).toBe(true)
    await ann.flushed()
    expect(cutOps()).toEqual([])
  })
})

describe('同一次形状同一 node 只一份', () => {
  it('另一条反馈里相交的块显示的就是它,再拨改的是这一份;两头都回到没动时删掉它', async () => {
    const { ann, fb } = await setup()
    fb.open({ symbol: 'AAA', start: '2025-01-08', end: '2025-01-08', target: 'point' })
    fb.toggleNode('step')
    fb.dialHead(0, 0, 'end', 1)
    write(fb, '一')
    fb.save()
    await ann.flushed()
    fb.open({ symbol: 'AAA', start: '2025-01-09', end: '2025-01-10', target: 'range' })
    fb.toggleNode('step')
    expect(fb.panelHeads[0][0].end).toEqual({ day: '2025-01-07', state: 'moved', app: '2025-01-06' })
    fb.dialHead(0, 0, 'start', -1)
    write(fb, '二')
    fb.save()
    await ann.flushed()
    expect(cutOps().map((o: AnnOp) => [o.id, o.base, o.value.start ?? null, o.value.end])).toEqual([
      ['c-pc-11', null, null, '2025-01-07'], ['c-pc-11', 'pc-batch-1#1', '2025-01-03', '2025-01-07']])
    expect(ann.state!.charts[0].annotated_cuts).toHaveLength(1)
    // 重开第一条:显示的是改过的那一份;两头都回到没动,存时删掉它
    fb.open({ id: 'f-pc-10' })
    expect(fb.panelHeads[0][0].start).toMatchObject({ day: '2025-01-03', state: 'moved' })
    fb.resetHead(0, 0, 'start')
    fb.resetHead(0, 0, 'end')
    expect(fb.save()).toBe(true)
    await ann.flushed()
    expect(fake.batches.at(-1)).toEqual([{ kind: 'annotated_cut', id: 'c-pc-11', base: 'pc-batch-2#1', value: null }])
    expect(ann.state!.charts[0].annotated_cuts).toBeUndefined()
  })

  it('同一条里两行挂同一组:是同一份,两块显示一样,只存一份', async () => {
    const { ann, fb } = await setup()
    fb.open({ symbol: 'AAA', start: '2025-01-08', end: '2025-01-08', target: 'point' })
    fb.toggleNode('step')
    write(fb, '一')
    fb.splitLine(0, 1)                                                 // Shift+Enter 另起一行,再挂同一个 node
    fb.toggleNode('step')
    expect(fb.panel!.lines.map(l => l.nodes.map(b => b.node))).toEqual([['step'], ['step']])
    fb.dialHead(1, 0, 'end', 1)
    expect(fb.panelHeads.map(l => l[0].end?.day)).toEqual(['2025-01-07', '2025-01-07'])
    write(fb, '二', 1)
    fb.save()
    await ann.flushed()
    expect(cutOps()).toHaveLength(1)
  })

  it('拨到和同一 node 上另一份相交:need 里有 cut、存不了;拨回来就能存', async () => {
    const other = { id: 'c-pc-1', pattern: 'p', app_id: 'app1', app_ver: 'v1', node: 'step',
                    seen: [['2025-01-09', '2025-01-09']], start: '2025-01-09' }
    const { fb } = await setup(annRead({ charts: [{ symbol: 'AAA', boxes: [], samples: [], annotated_cuts: [other] }] as any }))
    fb.open({ symbol: 'AAA', start: '2025-01-08', end: '2025-01-08', target: 'point' })
    fb.toggleNode('step')
    write(fb, '阶跃太长')
    fb.dialHead(0, 0, 'end', 3)
    expect(fb.panelClash).toEqual(['step'])
    expect(fb.problems).toEqual(['cut'])
    expect(fb.save()).toBe(false)
    fb.dialHead(0, 0, 'end', -1)
    expect(fb.problems).toEqual([])
    expect(fb.save()).toBe(true)
  })

  it('别的 app 的切法记录不算这一份', async () => {
    const other = { id: 'c-pc-1', pattern: 'p', app_id: 'app0', app_ver: 'v0', node: 'step',
                    seen: STEP_SEEN, end: '2025-01-08' }
    const { fb } = await setup(annRead({ charts: [{ symbol: 'AAA', boxes: [], samples: [], annotated_cuts: [other] }] as any }))
    fb.open({ symbol: 'AAA', start: '2025-01-08', end: '2025-01-08', target: 'point' })
    fb.toggleNode('step')
    expect(fb.panelHeads[0][0].end?.state).toBe('app')
  })
})

describe('几种 node', () => {
  it('点事件 node:一个日子,起止一起挪', async () => {
    const { ann, fb } = await setup()
    fb.open({ symbol: 'AAA', start: '2025-01-08', end: '2025-01-08', target: 'point' })
    fb.toggleNode('mark')
    expect(fb.panelHeads[0][0]).toMatchObject({ point: true, start: { day: '2025-01-08', state: 'app' } })
    fb.dialHead(0, 0, 'start', 1)
    expect(fb.panelHeads[0][0].start).toEqual({ day: '2025-01-09', state: 'moved', app: '2025-01-08' })
    write(fb, '该晚一天')
    fb.save()
    await ann.flushed()
    expect(cutOps()[0].value).toMatchObject({ node: 'mark', start: '2025-01-09', end: '2025-01-09' })
  })

  it('×n:这一处有两组 mark,默认绑第一个买点日那组;换到第二组后拨的是第二组(块的见到的段跟着换)', async () => {
    const { ann, fb } = await setup()
    fb.open({ symbol: 'AAA', start: '2025-01-08', end: '2025-01-09', target: 'range' })
    fb.toggleNode('mark')
    expect(fb.panelHeads[0][0]).toMatchObject({ groups: 2, group: 0, start: { day: '2025-01-08' } })
    fb.cycleGroup(0, 0)
    expect(fb.panel!.lines[0].nodes[0]).toEqual({ node: 'mark', seen: [['2025-01-09', '2025-01-10']], ver: 'v1', ref: REF,
                                                 seen_from: 'hit' })
    expect(fb.panelHeads[0][0]).toMatchObject({ groups: 2, group: 1 })
    fb.dialHead(0, 0, 'start', -1)
    write(fb, '第二次')
    fb.save()
    await ann.flushed()
    expect(cutOps()[0].value).toMatchObject({ node: 'mark', seen: [['2025-01-09', '2025-01-10']], start: '2025-01-08',
                                              end: '2025-01-08' })
    fb.cycleGroup(0, 0)                                                // 面板已关:什么都不做
  })

  it('开口那一头:写 …,第一次拨从第一个买点日那段起(D4);拨到那天也存得下、是拨过;空格不起作用', async () => {
    // 一族:两个 hit 的 mark 起点都在 01-08,终点不同 → 终点开口
    const M48 = ev('mark', 4, 4), M49 = { ...ev('mark', 4, 5), instance_id: 'mark_4_5#0' }
    const Q4 = ev('plateau', 0, 4, { step: [S2.instance_id], today: [T4.instance_id], mark: [M48.instance_id] })
    const Q5 = ev('plateau', 0, 5, { step: [S2.instance_id], today: [T6.instance_id], mark: [M49.instance_id] })
    const { ann, fb, view } = await setup()
    const r = run()
    r.analysis = { events: [S2, T4, T6, M48, M49, Q4, Q5], hits: [hit('q4', Q4), hit('q5', Q5)] }
    r.pattern_spec.topology.nodes[3].is_point = false
    view.setLinkedRun(r)
    await settle()
    fb.open({ symbol: 'AAA', start: '2025-01-08', end: '2025-01-09', target: 'range' })
    fb.toggleNode('mark')
    expect(fb.panel!.lines[0].nodes[0].seen).toEqual([['2025-01-08', '2025-01-08'], ['2025-01-08', '2025-01-09']])
    expect(fb.panelHeads[0][0].end).toEqual({ day: null, state: 'app', app: '2025-01-08' })
    fb.dialHead(0, 0, 'end', 1)
    expect(fb.panelHeads[0][0].end).toEqual({ day: '2025-01-09', state: 'moved', app: '2025-01-08' })
    fb.dialHead(0, 0, 'end', -1)
    expect(fb.panelHeads[0][0].end).toEqual({ day: '2025-01-08', state: 'moved', app: '2025-01-08' })
    fb.resetHead(0, 0, 'end')
    expect(fb.panelHeads[0][0].end).toEqual({ day: null, state: 'app', app: '2025-01-08' })
    fb.agreeHead(0, 0, 'end')
    expect(fb.panelHeads[0][0].end).toEqual({ day: null, state: 'app', app: '2025-01-08' })
    fb.dialHead(0, 0, 'end', 1)
    fb.dialHead(0, 0, 'end', -1)
    write(fb, '到这天为止')
    fb.save()
    await ann.flushed()
    expect(cutOps().map((o: AnnOp) => o.value?.end)).toEqual(['2025-01-08'])
    // 重新打开:还是拨到的那天,没有没存的改动
    fb.open({ symbol: 'AAA', start: '2025-01-08', end: '2025-01-09', target: 'range' })
    expect(fb.panelHeads[0][0].end).toEqual({ day: '2025-01-08', state: 'moved', app: '2025-01-08' })
    expect(fb.dirty).toBe(false)
    fb.dialHead(0, 0, 'end', 1)
    expect(fb.dirty).toBe(true)
    fb.dialHead(0, 0, 'end', -1)
    expect(fb.dirty).toBe(false)
  })
})

describe('一份记录盖住几组', () => {
  it('从几次买入不同天的地方拨到第一次买的那天,再从只有那一次买入的块上动它:还是拨过,不变成认可,拨开再拨回也不删', async () => {
    const { ann, fb } = await setup()
    fb.open({ symbol: 'AAA', start: '2025-01-08', end: '2025-01-10', target: 'range' })
    fb.toggleNode('plateau')                                           // 见到的段是 h4、h6 两段,终点开口
    fb.dialHead(0, 0, 'end', 1)
    fb.dialHead(0, 0, 'end', -1)
    write(fb, '到 01-08 就结束了')
    fb.save()
    await ann.flushed()
    fb.open({ symbol: 'AAA', start: '2025-01-08', end: '2025-01-08', target: 'point' })
    fb.toggleNode('plateau')                                           // 只有 h4 一段,终点正是 01-08
    expect(fb.panel!.lines[0].nodes[0].seen).toEqual([['2025-01-02', '2025-01-08']])
    fb.dialHead(0, 0, 'end', -1)
    fb.dialHead(0, 0, 'end', 1)
    expect(fb.panelHeads[0][0].end).toMatchObject({ day: '2025-01-08', state: 'moved' })
    fb.dialHead(0, 0, 'start', 1)
    expect(fb.panelHeads[0][0].end).toMatchObject({ day: '2025-01-08', state: 'moved' })
    write(fb, '起点晚一天')
    fb.save()
    await ann.flushed()
    expect(cutOps().at(-1)!.value).toMatchObject({ start: '2025-01-03', end: '2025-01-08',
      seen: [['2025-01-02', '2025-01-08'], ['2025-01-02', '2025-01-10']] })
  })
  it('第一组拨到第二组那天:换到第二组后显示的是同一份、按记录自己的见到的段判,是拨过不是认可', async () => {
    const { fb } = await setup()
    fb.open({ symbol: 'AAA', start: '2025-01-08', end: '2025-01-09', target: 'range' })
    fb.toggleNode('mark')
    fb.dialHead(0, 0, 'start', 1)                                      // 01-08 → 01-09,落进第二组
    fb.cycleGroup(0, 0)
    expect(fb.panelHeads[0][0]).toMatchObject({ group: 1, start: { day: '2025-01-09', state: 'moved', app: '2025-01-08' } })
  })
  it('甲块拨起点,再从见到的段不同的乙块拨终点:起点日期不变,记录的见到的段换成乙块的', async () => {
    const { ann, fb } = await setup()
    // 甲:一天(01-08)挂 plateau,见到的段只有 h4 的 01-02～01-08;乙:一段(01-08～01-10),见到的段是 h4、h6 两段
    fb.open({ symbol: 'AAA', start: '2025-01-08', end: '2025-01-08', target: 'point' })
    fb.toggleNode('plateau')
    fb.dialHead(0, 0, 'start', 1)
    write(fb, '甲')
    fb.save()
    await ann.flushed()
    fb.open({ symbol: 'AAA', start: '2025-01-08', end: '2025-01-10', target: 'range' })
    fb.toggleNode('plateau')
    expect(fb.panel!.lines[0].nodes[0].seen).toEqual([['2025-01-02', '2025-01-08'], ['2025-01-02', '2025-01-10']])
    expect(fb.panelHeads[0][0].start).toMatchObject({ day: '2025-01-03', state: 'moved' })
    fb.dialHead(0, 0, 'end', -1)                                       // 终点开口:从第一个买点日那段(01-08)起
    write(fb, '乙')
    fb.save()
    await ann.flushed()
    expect(cutOps().map((o: AnnOp) => o.value && [o.value.seen, o.value.start, o.value.end ?? null])).toEqual([
      [[['2025-01-02', '2025-01-08']], '2025-01-03', null],
      [[['2025-01-02', '2025-01-08'], ['2025-01-02', '2025-01-10']], '2025-01-03', '2025-01-07']])
  })
})

describe('≠app 存后照状态接口;以前那一版的块', () => {
  it('存后:没改过的那一份照状态接口给的核对事实写悬停;接口说跟上了就不挂', async () => {
    const stored = { id: 'c-pc-1', pattern: 'p', app_id: 'app1', app_ver: 'v1', node: 'step', seen: STEP_SEEN,
                     end: '2025-01-07', ref: REF }
    fake.answer = { app: 'app1', app_ver: 'v1', items: [], reason: null, cuts: [{ id: 'c-pc-1', symbol: 'AAA', reason: null,
      check: { ends: { end: { user: '2025-01-07', varied: false, app: [{ hit: 0, day: '2025-01-03', diff: -2 }] } } } }] }
    const { fb } = await setup(annRead({ charts: [{ symbol: 'AAA', boxes: [], samples: [], annotated_cuts: [stored] }] as any }))
    await settle()
    fb.open({ symbol: 'AAA', start: '2025-01-08', end: '2025-01-08', target: 'point' })
    fb.toggleNode('step')
    expect(fb.panelHeads[0][0].tag?.en).toContain('end: yours 2025-01-07; app 2025-01-03 (2 bars earlier)')
    fb.dialHead(0, 0, 'end', 1)                                        // 改过:按眼前这一版算
    expect(fb.panelHeads[0][0].tag?.en).toContain('end: yours 2025-01-08; app 2025-01-06 (2 bars earlier)')
    fake.answer.cuts[0].check.ends.end.app[0] = { hit: 0, day: '2025-01-07', diff: 0 }
    await fb.refresh()
    fb.close()
    fb.open({ symbol: 'AAA', start: '2025-01-08', end: '2025-01-08', target: 'point' })
    fb.toggleNode('step')
    expect(fb.panelHeads[0][0].tag).toBeNull()
  })

  it('块是以前那一版取的:拨的那一下换成当前版里和它相交的那一组,切法记录带当前版的段与版本', async () => {
    const old = {
      id: 'f-pc-1', pattern: 'p', app_id: 'app1', app_ver: 'v0', start: '2025-01-08', end: '2025-01-08', target: 'point',
      source: 'picked', note: '阶跃', nodes: ['step'], reference: { node: 'step', spans: [REF] },
      lines: [{ body: ['阶跃'], nodes: [{ node: 'step', seen: [['2025-01-03', '2025-01-06']], ver: 'v0', seen_from: 'hit' }] }],
    }
    const { ann, fb } = await setup(annRead({ charts: [{ symbol: 'AAA', boxes: [], samples: [], feedback: [old] }] as any }))
    fb.open({ id: 'f-pc-1' })
    expect(fb.panelHeads[0][0].start?.day).toBe('2025-01-03')         // 原样显示,不按当前版重取
    fb.resetHead(0, 0, 'end')                                         // 回到没动不算拨:块不换
    expect(fb.panel!.lines[0].nodes[0].ver).toBe('v0')
    fb.dialHead(0, 0, 'end', 1)
    expect(fb.panel!.lines[0].nodes[0]).toEqual({ node: 'step', seen: STEP_SEEN, ver: 'v1', ref: REF, seen_from: 'hit' })
    fb.save()
    await ann.flushed()
    expect(cutOps()[0].value).toMatchObject({ app_ver: 'v1', seen: STEP_SEEN, end: '2025-01-07' })
  })
})

describe('删反馈', () => {
  it('切法记录留着;提示里记下几份', async () => {
    const { ann, fb } = await setup()
    fb.open({ symbol: 'AAA', start: '2025-01-08', end: '2025-01-08', target: 'point' })
    fb.toggleNode('step')
    fb.dialHead(0, 0, 'end', 1)
    write(fb, '一')
    fb.save()
    await ann.flushed()
    fb.remove('f-pc-10')
    await ann.flushed()
    expect(ann.lastDeletion?.cutsKept).toBe(1)
    expect(ann.state!.charts[0].feedback).toBeUndefined()
    expect(ann.state!.charts[0].annotated_cuts?.map(c => c.id)).toEqual(['c-pc-11'])
  })
  it('没拨过的反馈删了不提示', async () => {
    const { ann, fb } = await setup()
    fb.open({ symbol: 'AAA', start: '2025-01-08', end: '2025-01-08', target: 'point' })
    fb.toggleNode('step')
    write(fb, '一')
    fb.save()
    await ann.flushed()
    fb.remove('f-pc-10')
    expect(ann.lastDeletion?.cutsKept).toBeUndefined()
  })
})
