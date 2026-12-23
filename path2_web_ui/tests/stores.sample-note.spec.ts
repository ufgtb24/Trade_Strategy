// sampleNote store:正样本(负样本同一格)的 note 接新编辑器(原子反馈 spec 第 8 节;D14、D15)。
// 选中哪个样本就对着哪个样本开一份草稿;只有字的存成一段 note,挂了行首、标了原子、整行挑来的存成 lines(note 由它
// 派生);什么都没写存成不带 note;挂了行首却一个字都没写存不了;挂 node、拨行首只在 compare 下、样本的 pattern 是
// 当前 pattern 时,拨的范围不受样本日限;拨出的切法记录和样本同一批写、和反馈里拨的是同一份;整行挑来是复制(只记出处);
// 换了选中丢掉没存的;补认只在正样本的 none 块上新补(有事件的块、负样本、买点 node 没有),新补的记下样本日,已存着的
// 补认块上有事件也照样显示、点得掉;补认按形状或样本日认:同一只股票上两个 app 什么都没认出的正样本各补各的,拿掉重挂后
// 说它的那个样本照样认得回,同一次形状的两个正样本照旧共用一份。
// 后端换成内存里的假实现(同 stores.feedback-cuts.spec.ts)。
import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { nextTick } from 'vue'
import { setActivePinia, createPinia } from 'pinia'
import type { AnnOp, AnnRead, AnnSample, AnnState } from '../src/annotate/model'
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
    getFeedbackStatus: async (): Promise<FeedbackStatusResp> => ({ app: 'app1', app_ver: 'v1', items: [], reason: null }),
    getMappings: async () => [{ app: 'app1', pattern: 'p', problem: null, reference: 'step', features: {}, notes: {} },
                              { app: 'app2', pattern: 'q', problem: null, reference: 'step', features: {}, notes: {} }],
  }
})

import { useAnnotationStore } from '../src/stores/annotation'
import { useViewStore } from '../src/stores/view'
import { useFeedbackStore } from '../src/stores/feedback'
import { useSampleNoteStore } from '../src/stores/sampleNote'
import { mayDropNoteOf, mayLeaveNote } from '../src/stores/leaveDraft'
import { useAppLinkStore } from '../src/stores/appLink'

const DATES = ['2025-01-02', '2025-01-03', '2025-01-06', '2025-01-07', '2025-01-08', '2025-01-09', '2025-01-10']
const ev = (node: string, s: number, e: number, child_refs: Record<string, string[]> = {}): EventDict =>
  ({ instance_id: `${node}_${s}_${e}#0`, node_id: node, instance_idx: 0, start_idx: s, end_idx: e, child_refs })
const S2 = ev('step', 2, 2), T4 = ev('today', 4, 4)
const P4 = ev('plateau', 0, 4, { step: [S2.instance_id], today: [T4.instance_id] })
const run = () => ({
  symbol: 'AAA', app: 'app1',
  analysis: { events: [S2, T4, P4],
              hits: [{ hit_id: 'h4', start_idx: 0, end_idx: 4, node_index: { plateau: P4.instance_id }, children: [] } as HitDict] },
  pattern_spec: { pattern_id: 'app1', event_styles: {}, debug_enabled_nodes: [], topology: { edges: [], nodes: [
    { node_id: 'plateau', where_rules: [] },
    { node_id: 'step', where_rules: [], parent_refs: [['plateau', 'step']] },
    { node_id: 'today', where_rules: [], is_point: true, parent_refs: [['plateau', 'today']] },
  ] } },
  scan: { end_node: 'plateau.today', app_ver: 'v1' } as any,
}) as any
const STEP_BLOCK = { node: 'step', seen: [['2025-01-06', '2025-01-06']], ver: 'v1', ref: ['2025-01-06', '2025-01-06'],
                     seen_from: 'hit' }

const sample = (id: string, date: string, extra: Partial<AnnSample> = {}): AnnSample =>
  ({ id, date, pattern: 'p', judgment: 'pos', members: [], ...extra })

function annRead(samples: AnnSample[], state: Partial<AnnState> = {}): AnnRead {
  return {
    state: { machine: 'pc', data_fingerprint: null, features: [], patterns: [{ name: 'p' }, { name: 'q' }],
             charts: [{ symbol: 'AAA', boxes: [], samples }], ...state },
    conflicts: [], unsynced: [], violations: [],
    fingerprint: { local: 'fp', local_error: null, recorded: [], consistent: true }, merges: [],
    revs: { feature: {}, pattern: {}, box: {}, sample: Object.fromEntries(samples.map(s => [s.id, 'pc-batch-0#0'])),
            feedback: {}, annotated_cut: {} }, next_seq: 10, ignored_files: [],
    membership: { gap: 20, near: 40 }, match: { pos: 3, neg: 1, sub: 2 },
  }
}

async function settle() { for (let i = 0; i < 5; i++) await new Promise(r => setTimeout(r, 0)) }

/** 标注读到、AAA 开着、当前 pattern p;compare 为真时切进 compare、放进 AAA 的现算结果。 */
async function setup(samples: AnnSample[], compare = true, state: Partial<AnnState> = {}) {
  fake.read = annRead(samples, state)
  const ann = useAnnotationStore()
  await ann.load()
  ann.setCurrentPattern('p')
  const view = useViewStore()
  view.symbol = 'AAA'
  view.barDates = DATES
  // 当前 pattern 的 app 与基准 node 照 mapping(切进 compare 时没有 mapping 会退回 annotate);现算结果由下面放进去
  await useAppLinkStore().load()
  const fb = useFeedbackStore()
  const sn = useSampleNoteStore()
  await settle()
  if (compare) {
    view.mode = 'compare'
    await nextTick()
    view.setLinkedRun(run())
    await settle()
  }
  return { ann, view, fb, sn }
}
/** 第 i 行写上这些字(其余照旧) */
function write(sn: ReturnType<typeof useSampleNoteStore>, text: string, i = 0) {
  const d = sn.draft!
  sn.draft = { ...d, lines: d.lines.map((l, k) => (k === i ? { ...l, text } : l)) }
}
const stored = (ann: ReturnType<typeof useAnnotationStore>, id: string) =>
  ann.state!.charts[0].samples.find(s => s.id === id)!

beforeEach(() => {
  setActivePinia(createPinia())
  fake.batches = []
  fake.n = 0
  localStorage.clear()
})
afterEach(() => { useFeedbackStore().$dispose() })

describe('选中哪个样本就对着哪个样本', () => {
  it('旧写法的 note 按换行拆成没有行首的行;带 lines 的原样打开;换了选中,没存的丢掉', async () => {
    const { ann, sn } = await setup([sample('s-pc-1', '2025-01-08', { note: '放量\n不够' }),
                                     sample('s-pc-2', '2025-01-09', { note: '一【二】', lines: [{ body: ['一', { atom: '二' }] }] })])
    expect(sn.draft).toBeNull()
    ann.selectSample('s-pc-1')
    await nextTick()
    expect(sn.draft!.lines.map(l => [l.text, l.nodes])).toEqual([['放量', []], ['不够', []]])
    expect(sn.draft!.cur).toBe(1)
    write(sn, '改了')
    expect(sn.dirty).toBe(true)
    ann.selectSample('s-pc-2')
    await nextTick()
    expect(sn.draft!.storedNew).toBe(true)
    expect(sn.draft!.lines[0]).toMatchObject({ text: '一二', atoms: [{ s: 1, e: 2 }] })
    ann.selectSample('s-pc-1')
    await nextTick()
    expect(sn.draft!.lines.map(l => l.text)).toEqual(['放量', '不够'])           // 没存的「改了」丢掉
    ann.selectSample(null)
    await nextTick()
    expect(sn.draft).toBeNull()
  })
})

describe('存成哪种形状', () => {
  it('只有字:存成一段 note(没有 lines);改成空白:去掉 note;没改不写', async () => {
    const { ann, sn } = await setup([sample('s-pc-1', '2025-01-08')])
    ann.selectSample('s-pc-1')
    await nextTick()
    expect(sn.dirty).toBe(false)
    expect(sn.save()).toBe(true)
    write(sn, '放量不够')
    expect(sn.save()).toBe(true)
    await ann.flushed()
    expect(fake.batches).toEqual([[{ kind: 'sample', id: 's-pc-1', base: 'pc-batch-0#0', value: {
      id: 's-pc-1', symbol: 'AAA', date: '2025-01-08', pattern: 'p', judgment: 'pos', members: [], note: '放量不够' } }]])
    expect(sn.dirty).toBe(false)
    write(sn, '  ')
    expect(sn.save()).toBe(true)
    await ann.flushed()
    expect(stored(ann, 's-pc-1')).not.toHaveProperty('note')
  })

  it('标了原子:存成 lines,note 由它派生;把字全删掉(连原子)也就什么都不存', async () => {
    const { ann, sn } = await setup([sample('s-pc-1', '2025-01-08')])
    ann.selectSample('s-pc-1')
    await nextTick()
    sn.lineOps.setText(0, '持续阴跌了', [{ s: 0, e: 4 }])
    expect(sn.save()).toBe(true)
    await ann.flushed()
    expect(stored(ann, 's-pc-1')).toMatchObject({ note: '持续阴跌了', lines: [{ body: [{ atom: '持续阴跌' }, '了'] }] })
    expect(sn.draft!.storedNew).toBe(true)
    sn.lineOps.setText(0, '', [])
    expect(sn.save()).toBe(true)
    await ann.flushed()
    expect(stored(ann, 's-pc-1')).not.toHaveProperty('note')
    expect(stored(ann, 's-pc-1')).not.toHaveProperty('lines')
  })

  it('整行挑来是复制:只记出处 from,不带共享标识,不问 all / only this', async () => {
    const { ann, sn } = await setup([sample('s-pc-1', '2025-01-08')])
    ann.selectSample('s-pc-1')
    await nextTick()
    expect(sn.hints).toMatchObject({ pattern: 'p', selfId: 's-pc-1', copyOnly: true })
    const pick: LinePick = { issue: 'i-pc-5', from: 'f-pc-3', line: 0, share: false, nodes: [], body: ['阶跃太短，', { atom: '缩量横盘' }] }
    sn.lineOps.pickLine!(0, pick)
    expect(sn.save()).toBe(true)
    await ann.flushed()
    expect(stored(ann, 's-pc-1').lines).toEqual([{ body: ['阶跃太短，', { atom: '缩量横盘' }], from: 'f-pc-3' }])
  })
})

describe('行首:挂 node、拨,和反馈里是同一份切法记录', () => {
  it('compare 下样本的 pattern 是当前 pattern:挂 step,块按样本日那一天取;拨一头,样本与切法记录同一批写', async () => {
    const { ann, sn } = await setup([sample('s-pc-1', '2025-01-08')])
    ann.selectSample('s-pc-1')
    await nextTick()
    expect(sn.canAttach).toBe(true)
    expect(sn.toggleNode('step')).toBe(0)
    expect(sn.draft!.lines[0].nodes).toEqual([STEP_BLOCK])
    sn.headOps.dial(0, 0, 'end', 1)
    expect(sn.draft!.lines[0].stretch).toBeUndefined()                     // 正样本不挂现象时段
    expect(sn.problems).toEqual(['note'])                                  // 挂了行首却一个字都没写
    expect(sn.save()).toBe(false)
    write(sn, '阶跃该多一天')
    expect(sn.problems).toEqual([])
    expect(sn.save()).toBe(true)
    await ann.flushed()
    expect(fake.batches).toHaveLength(1)
    expect(fake.batches[0].map((o: AnnOp) => [o.kind, o.id])).toEqual([['sample', 's-pc-1'], ['annotated_cut', 'c-pc-10']])
    expect(fake.batches[0][1].value).toEqual({ id: 'c-pc-10', symbol: 'AAA', pattern: 'p', app_id: 'app1', app_ver: 'v1',
      node: 'step', seen: STEP_BLOCK.seen, end: '2025-01-07', ref: STEP_BLOCK.ref })
    expect(stored(ann, 's-pc-1')).toMatchObject({ note: '阶跃该多一天', lines: [{ body: ['阶跃该多一天'], nodes: [STEP_BLOCK] }] })
    // 存了按存下的重开:块显示的就是存下的那一份,没有没存的改动
    expect(sn.dirty).toBe(false)
    expect(sn.heads[0][0].end).toEqual({ day: '2025-01-07', state: 'moved', app: '2025-01-06' })
  })

  it('反馈里拨过的那一份:样本上挂同一 node、相交,显示的就是它,再拨改的也是它(编号不变)', async () => {
    const { ann, fb, sn } = await setup([sample('s-pc-1', '2025-01-08')])
    fb.open({ symbol: 'AAA', start: '2025-01-08', end: '2025-01-08', target: 'point' })
    fb.toggleNode('step')
    fb.dialHead(0, 0, 'end', 1)
    fb.panel = { ...fb.panel!, lines: [{ ...fb.panel!.lines[0], text: '一' }] }
    expect(fb.save()).toBe(true)
    await ann.flushed()
    ann.selectSample('s-pc-1')
    await nextTick()
    sn.toggleNode('step')
    expect(sn.heads[0][0].end).toEqual({ day: '2025-01-07', state: 'moved', app: '2025-01-06' })
    sn.headOps.dial(0, 0, 'start', -1)
    write(sn, '起点早一天')
    expect(sn.save()).toBe(true)
    await ann.flushed()
    const cuts = ann.state!.charts[0].annotated_cuts!
    expect(cuts.map(c => [c.id, c.start, c.end])).toEqual([['c-pc-11', '2025-01-03', '2025-01-07']])
  })

  it('annotate 下:挂不上、拨不动;存下的行首照样显示(切法记录按样本的 pattern 的 app 认),只改字照样能存', async () => {
    const lines = [{ body: ['阶跃'], nodes: [STEP_BLOCK] }]
    const cut = { id: 'c-pc-3', pattern: 'p', app_id: 'app1', app_ver: 'v1', node: 'step', seen: STEP_BLOCK.seen as [string, string][],
                  end: '2025-01-07', ref: STEP_BLOCK.ref as [string, string] }
    const { ann, sn, view } = await setup([sample('s-pc-1', '2025-01-08', { note: '阶跃', lines: lines as any })], false,
                                          { charts: [{ symbol: 'AAA', boxes: [], samples: [sample('s-pc-1', '2025-01-08', { note: '阶跃', lines: lines as any })],
                                                       annotated_cuts: [cut] }] })
    expect(view.mode).toBe('annotate')
    ann.selectSample('s-pc-1')
    await nextTick()
    expect(sn.canAttach).toBe(false)
    expect(sn.toggleNode('today')).toBe(-1)
    expect(sn.heads[0][0]).toMatchObject({ dialable: false, editable: false, end: { day: '2025-01-07', state: 'moved' } })
    sn.headOps.dial(0, 0, 'end', 1)
    expect(sn.draft!.cuts).toEqual([])
    write(sn, '阶跃短')
    expect(sn.save()).toBe(true)
    await ann.flushed()
    expect(fake.batches.flat().map((o: AnnOp) => o.kind)).toEqual(['sample'])
    expect(stored(ann, 's-pc-1').lines).toEqual([{ body: ['阶跃短'], nodes: [STEP_BLOCK] }])
  })

  it('拨的范围不受样本日限(D15):终点拨过样本日照样拨得动、存得下', async () => {
    const { ann, sn } = await setup([sample('s-pc-1', '2025-01-08')])
    ann.selectSample('s-pc-1')
    await nextTick()
    sn.toggleNode('step')
    sn.headOps.dial(0, 0, 'end', 4)
    expect(sn.heads[0][0].end).toEqual({ day: '2025-01-10', state: 'moved', app: '2025-01-06' })
    write(sn, '阶跃一直到样本日之后')
    expect(sn.save()).toBe(true)
    await ann.flushed()
    expect(ann.state!.charts[0].annotated_cuts!.map(c => c.end)).toEqual(['2025-01-10'])
  })

  it('样本不在当前 pattern 下:挂不上;存下的行首按它自己 pattern 的 app 的切法记录显示,不认当前 app 的那份', async () => {
    const lines = [{ body: ['阶跃'], nodes: [STEP_BLOCK] }]
    const cut = (id: string, app: string, pattern: string, end: string) => ({ id, pattern, app_id: app, app_ver: 'v1',
      node: 'step', seen: STEP_BLOCK.seen as [string, string][], end, ref: STEP_BLOCK.ref as [string, string] })
    const smp = sample('s-pc-1', '2025-01-08', { pattern: 'q', note: '阶跃', lines: lines as any })
    const { ann, sn } = await setup([smp], true, { charts: [{ symbol: 'AAA', boxes: [], samples: [smp],
      annotated_cuts: [cut('c-pc-3', 'app2', 'q', '2025-01-07'), cut('c-pc-4', 'app1', 'p', '2025-01-09')] }] })
    ann.selectSample('s-pc-1')
    await nextTick()
    expect(sn.canAttach).toBe(false)
    expect(sn.toggleNode('today')).toBe(-1)
    expect(sn.heads[0][0].end).toMatchObject({ day: '2025-01-07', state: 'moved' })
  })

  it('拨了没存、样本换了 pattern:按存下的重开,拨的不写', async () => {
    const { ann, sn } = await setup([sample('s-pc-1', '2025-01-08', { note: '阶跃' })])
    ann.selectSample('s-pc-1')
    await nextTick()
    sn.toggleNode('step')
    sn.headOps.dial(0, 0, 'end', 1)
    expect(sn.dirty).toBe(true)
    const opens = sn.opens
    ann.setSamplePattern('s-pc-1', 'q')
    await nextTick()
    expect(sn.opens).toBe(opens + 1)
    expect(sn.draft!.lines).toEqual([{ text: '阶跃', nodes: [] }])
    expect(sn.dirty).toBe(false)
    await ann.flushed()
    expect(fake.batches.flat().map((o: AnnOp) => o.kind)).toEqual(['sample'])
    expect(stored(ann, 's-pc-1')).toMatchObject({ pattern: 'q', note: '阶跃' })
  })
})

describe('补认:只在正样本的 none 块上新补', () => {
  /** 没买到的那一天(01-10):这一处没有 hit、也没有候选,挂上的块都是 none 块 */
  const MISS = '2025-01-10'

  it('正样本、没买到的那天:none 块有 add,点了等你拖一段,拖完日期写在后面;存成补认;重开认回,再点点掉存时删掉', async () => {
    const { ann, sn } = await setup([sample('s-pc-1', MISS)])
    ann.selectSample('s-pc-1')
    await nextTick()
    sn.toggleNode('step')
    sn.toggleNode('today')
    expect(sn.draft!.lines[0].nodes.map(b => [b.node, b.seen])).toEqual([['step', []], ['today', []]])
    expect(sn.heads[0].map(h => h.add)).toEqual([{ on: false, start: null, end: null, waiting: false }, null])  // 买点 node 没有
    sn.headOps.add(0, 1)
    expect(sn.awaiting).toBeNull()
    sn.headOps.add(0, 0)
    expect(sn.heads[0][0].add).toEqual({ on: true, start: null, end: null, waiting: true })
    expect(sn.takeSpan('2025-01-08', '2025-01-09')).toBe(true)
    expect(sn.heads[0][0].add).toEqual({ on: true, start: '2025-01-08', end: '2025-01-09', waiting: false })
    write(sn, '这里该有阶跃')
    expect(sn.save()).toBe(true)
    await ann.flushed()
    // 这一天这里没有基准 node 的事件:块不带 ref,补认也不带;补认记下样本日,靠它认回
    expect(stored(ann, 's-pc-1').lines![0].nodes).toEqual([{ node: 'step', seen: [], ver: 'v1' }, { node: 'today', seen: [], ver: 'v1' }])
    expect(fake.batches[0].filter((o: AnnOp) => o.kind === 'annotated_cut').map((o: AnnOp) => o.value)).toEqual([{
      id: 'c-pc-10', symbol: 'AAA', pattern: 'p', app_id: 'app1', app_ver: 'v1', node: 'step', seen: [],
      start: '2025-01-08', end: '2025-01-09', add: true, sample_date: MISS }])
    // 存了按存下的重开:块上显示这一份;再点点掉,存时删掉
    expect(sn.heads[0][0].add).toEqual({ on: true, start: '2025-01-08', end: '2025-01-09', waiting: false })
    sn.headOps.add(0, 0)
    expect(sn.heads[0][0].add).toEqual({ on: false, start: null, end: null, waiting: false })
    expect(sn.save()).toBe(true)
    await ann.flushed()
    expect(fake.batches.at(-1)).toEqual([{ kind: 'annotated_cut', id: 'c-pc-10', base: 'pc-batch-1#1', value: null }])
  })

  it('正样本、有见到的段的块:没有 add,点了什么都不做', async () => {
    const { ann, sn } = await setup([sample('s-pc-1', '2025-01-08')])
    ann.selectSample('s-pc-1')
    await nextTick()
    sn.toggleNode('step')
    expect(sn.draft!.lines[0].nodes).toEqual([STEP_BLOCK])
    expect(sn.heads[0][0].add).toBeNull()
    sn.headOps.add(0, 0)
    expect(sn.awaiting).toBeNull()
    expect(sn.draft!.cuts).toEqual([])
  })

  it('负样本的 none 块:没有 add', async () => {
    const { ann, sn } = await setup([sample('s-pc-1', MISS, { judgment: 'neg' })])
    ann.selectSample('s-pc-1')
    await nextTick()
    sn.toggleNode('step')
    expect(sn.draft!.lines[0].nodes[0].seen).toEqual([])
    expect(sn.heads[0][0].add).toBeNull()
    sn.headOps.add(0, 0)
    expect(sn.draft!.cuts).toEqual([])
  })

  it('正样本上已存着补认、块现在有事件(app 后来认出来了):add 亮着、日期在,点得掉,存时删掉', async () => {
    const added = { id: 'c-pc-3', pattern: 'p', app_id: 'app1', app_ver: 'v0', node: 'step', seen: [] as [string, string][],
                    add: true as const, start: '2025-01-06', end: '2025-01-06', ref: STEP_BLOCK.ref as [string, string] }
    const smp = sample('s-pc-1', '2025-01-08')
    const { ann, sn } = await setup([smp], true, { charts: [{ symbol: 'AAA', boxes: [], samples: [smp], annotated_cuts: [added] }] })
    ann.selectSample('s-pc-1')
    await nextTick()
    sn.toggleNode('step')
    expect(sn.draft!.lines[0].nodes).toEqual([STEP_BLOCK])
    expect(sn.heads[0][0].add).toEqual({ on: true, start: '2025-01-06', end: '2025-01-06', waiting: false })
    sn.headOps.add(0, 0)
    expect(sn.heads[0][0].add).toMatchObject({ on: false })
    write(sn, '这次认出来了')
    expect(sn.save()).toBe(true)
    await ann.flushed()
    expect(fake.batches.at(-1)!.filter((o: AnnOp) => o.kind === 'annotated_cut').map((o: AnnOp) => [o.id, o.value]))
      .toEqual([['c-pc-3', null]])
  })
})

describe('补认按形状或样本日认', () => {
  const OFF = { on: false, start: null, end: null, waiting: false }
  const addOp = (n: number) => fake.batches[n].filter((o: AnnOp) => o.kind === 'annotated_cut').map((o: AnnOp) => o.value)

  it('同一只股票两个 app 什么都没认出的正样本:第二个上 add 不亮、不带第一个的日期;各补各的、存得下,各显示在自己的样本上', async () => {
    const { ann, sn } = await setup([sample('s-pc-1', '2025-01-09'), sample('s-pc-2', '2025-01-10')])
    ann.selectSample('s-pc-1')
    await nextTick()
    sn.toggleNode('step')
    sn.headOps.add(0, 0)
    sn.takeSpan('2025-01-02', '2025-01-03')
    write(sn, '这里该有阶跃')
    expect(sn.save()).toBe(true)
    await ann.flushed()
    expect(addOp(0)).toMatchObject([{ add: true, start: '2025-01-02', end: '2025-01-03', sample_date: '2025-01-09' }])

    ann.selectSample('s-pc-2')
    await nextTick()
    sn.toggleNode('step')
    expect(sn.draft!.lines[0].nodes[0]).toEqual({ node: 'step', seen: [], ver: 'v1' })
    expect(sn.heads[0][0].add).toEqual(OFF)
    sn.headOps.add(0, 0)
    sn.takeSpan('2025-01-06', '2025-01-07')
    write(sn, '这里也该有')
    expect(sn.problems).toEqual([])
    expect(sn.save()).toBe(true)
    await ann.flushed()
    expect(addOp(1)).toMatchObject([{ add: true, start: '2025-01-06', end: '2025-01-07', sample_date: '2025-01-10' }])
    expect(ann.state!.charts[0].annotated_cuts!.map(c => [c.id, c.sample_date])).toEqual(
      [['c-pc-10', '2025-01-09'], ['c-pc-11', '2025-01-10']])

    ann.selectSample('s-pc-1')
    await nextTick()
    expect(sn.heads[0][0].add).toEqual({ on: true, start: '2025-01-02', end: '2025-01-03', waiting: false })
    ann.selectSample('s-pc-2')
    await nextTick()
    expect(sn.heads[0][0].add).toEqual({ on: true, start: '2025-01-06', end: '2025-01-07', waiting: false })
  })

  it('拿掉重挂:块按当前版重取(这里认出了形状、带上基准 event 起止),说它的那个样本上补认照样显示、点得掉', async () => {
    // 说的时候 app 在 01-08 什么都没认出:行首存的是 none 块,补认不带 ref、记下样本日
    const smp = sample('s-pc-1', '2025-01-08', { note: '没买到',
                                                lines: [{ body: ['没买到'], nodes: [{ node: 'step', seen: [], ver: 'v0' }] }] })
    const added = { id: 'c-pc-3', pattern: 'p', app_id: 'app1', app_ver: 'v0', node: 'step', seen: [] as [string, string][],
                    add: true as const, start: '2025-01-03', end: '2025-01-03', sample_date: '2025-01-08' }
    const { ann, sn } = await setup([smp], true, { charts: [{ symbol: 'AAA', boxes: [], samples: [smp], annotated_cuts: [added] }] })
    ann.selectSample('s-pc-1')
    await nextTick()
    expect(sn.heads[0][0].add).toEqual({ on: true, start: '2025-01-03', end: '2025-01-03', waiting: false })
    sn.toggleNode('step')                                              // 拿掉
    sn.toggleNode('step')                                              // 重挂:按当前版重取
    const at = sn.draft!.lines.findIndex(l => l.nodes.length)
    expect(sn.draft!.lines[at].nodes).toEqual([STEP_BLOCK])
    expect(sn.heads[at][0].add).toEqual({ on: true, start: '2025-01-03', end: '2025-01-03', waiting: false })
    sn.headOps.add(at, 0)
    expect(sn.heads[at][0].add).toMatchObject({ on: false })
    expect(sn.save()).toBe(true)
    await ann.flushed()
    expect(fake.batches.at(-1)!.filter((o: AnnOp) => o.kind === 'annotated_cut').map((o: AnnOp) => [o.id, o.value]))
      .toEqual([['c-pc-3', null]])
  })

  it('同一次形状(两边都有基准 event 起止且相交)的两个正样本照旧共用一份补认', async () => {
    const block = { node: 'step', seen: [] as [string, string][], ver: 'v0', ref: ['2025-01-06', '2025-01-06'] as [string, string] }
    const s1 = sample('s-pc-1', '2025-01-09', { note: '一', lines: [{ body: ['一'], nodes: [block] }] })
    const s2 = sample('s-pc-2', '2025-01-10', { note: '二', lines: [{ body: ['二'], nodes: [block] }] })
    const added = { id: 'c-pc-3', pattern: 'p', app_id: 'app1', app_ver: 'v0', node: 'step', seen: [] as [string, string][],
                    add: true as const, start: '2025-01-03', end: '2025-01-03', ref: ['2025-01-06', '2025-01-06'] as [string, string],
                    sample_date: '2025-01-09' }
    const { ann, sn } = await setup([s1, s2], true,
                                    { charts: [{ symbol: 'AAA', boxes: [], samples: [s1, s2], annotated_cuts: [added] }] })
    for (const id of ['s-pc-1', 's-pc-2']) {
      ann.selectSample(id)
      await nextTick()
      expect(sn.heads[0][0].add).toEqual({ on: true, start: '2025-01-03', end: '2025-01-03', waiting: false })
    }
  })
})

describe('note 里有没存的:先问再换(stores/leaveDraft.ts)', () => {
  it('选着的就是它、换 pattern 与删的样本里没有它:不问;选别的、换它的 pattern:问一声,不要字还在,要就丢掉', async () => {
    const { ann, sn } = await setup([sample('s-pc-1', '2025-01-08', { note: '放量' }), sample('s-pc-2', '2025-01-09')])
    const ask = vi.spyOn(window, 'confirm').mockReturnValue(false)
    ann.selectSample('s-pc-1')
    await nextTick()
    expect([mayLeaveNote(), mayDropNoteOf(['s-pc-1']), ask.mock.calls.length]).toEqual([true, true, 0])   // 没改什么
    write(sn, '改了')
    expect([mayLeaveNote('s-pc-1'), mayDropNoteOf(['s-pc-2']), ask.mock.calls.length]).toEqual([true, true, 0])
    expect([mayLeaveNote('s-pc-2'), mayLeaveNote(), mayDropNoteOf(['s-pc-2', 's-pc-1']), ask.mock.calls.length]).toEqual([false, false, false, 3])
    expect(sn.draft!.lines[0].text).toBe('改了')
    ask.mockReturnValue(true)
    expect([mayDropNoteOf(['s-pc-1']), sn.dirty, sn.draft!.lines[0].text]).toEqual([true, false, '放量'])
    ask.mockRestore()
  })

  it('反馈面板和 note 同时开着:只等一处拖一段,后点的算数,拖出来的给它', async () => {
    const { ann, fb, sn } = await setup([sample('s-pc-1', '2025-01-10')])
    ann.selectSample('s-pc-1')
    await nextTick()
    fb.open({ symbol: 'AAA', start: '2025-01-08', end: '2025-01-08', target: 'point' })
    fb.toggleStretch()
    expect(fb.awaiting).not.toBeNull()
    sn.toggleNode('step')
    sn.headOps.add(0, 0)
    expect([fb.awaiting, sn.awaiting?.kind]).toEqual([null, 'add'])
    fb.toggleStretch()
    expect([fb.awaiting?.kind, sn.awaiting]).toEqual(['stretch', null])
  })
})

describe('Esc 逐层退', () => {
  it('补认在等你拖一段时,Esc 先退出等待(补认留着);再按返回 false(由界面丢掉没存的改动)', async () => {
    const { ann, sn } = await setup([sample('s-pc-1', '2025-01-10')])
    ann.selectSample('s-pc-1')
    await nextTick()
    sn.toggleNode('step')
    sn.headOps.add(0, 0)
    expect(sn.awaiting).toMatchObject({ kind: 'add', node: 'step' })
    expect(sn.escape()).toBe(true)
    expect(sn.awaiting).toBeNull()
    expect(sn.heads[0][0].add).toMatchObject({ on: true, start: null })
    expect(sn.escape()).toBe(false)
    sn.discard()
    expect(sn.draft!.lines).toEqual([{ text: '', nodes: [] }])
  })
})
