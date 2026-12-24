// bandCut store:从副图 band 上起切法记录(原子反馈 spec 第 3 节入口「副图 band 上选中一个 event 直接拨(从 band 上
// 起的可以写一句)」与「存什么」;第 2 节「图上」「拨」)。选中一个事件才开、买点 node 的不开;块的见到的段、ref 按这个
// 事件取(这里有基准 node 的事件就存它的起止,没有就不存);拨一头、写一句,存出不挂反馈的切法记录;已有那份的那句话
// 预填、只改那句话也存;什么都没说存不了;和反馈面板认的是同一份;横杠、拖端头(拨到某天);补认(原子反馈 spec 第 2 节
// 「认可、否认、补认」:band 上不新补,没存着补认的块上没有 add;同一次形状上已存着的按形状认、打开就显示,点掉删掉、
// 点日期重新在主图上拖一段、Esc 只退出等待;那句话写进存的每一份);显示栏认「等你拖一段」那一层。
// 后端换成内存里的假实现(同 stores.sample-note.spec.ts)。
import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { nextTick } from 'vue'
import { setActivePinia, createPinia } from 'pinia'
import { mount } from '@vue/test-utils'
import { chartOf, type AnnCut, type AnnOp, type AnnRead, type AnnState } from '../src/annotate/model'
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
    getFeedbackStatus: async (): Promise<FeedbackStatusResp> => ({ app: 'app1', app_ver: 'v1', items: [], reason: null }),
    getMappings: async () => [{ app: 'app1', pattern: 'p', problem: null, reference: 'step', features: {}, notes: {} }],
  }
})

import { useAnnotationStore } from '../src/stores/annotation'
import { useViewStore } from '../src/stores/view'
import { useFeedbackStore } from '../src/stores/feedback'
import { useBandCutStore } from '../src/stores/bandCut'
import { useAppLinkStore } from '../src/stores/appLink'
import WalkStatusBar from '../src/components/WalkStatusBar.vue'

const DATES = ['2025-01-02', '2025-01-03', '2025-01-06', '2025-01-07', '2025-01-08', '2025-01-09', '2025-01-10']
const ev = (node: string, s: number, e: number, child_refs: Record<string, string[]> = {}): EventDict =>
  ({ instance_id: `${node}_${s}_${e}#0`, node_id: node, instance_idx: 0, start_idx: s, end_idx: e, child_refs })
// 一个 hit:plateau 0~4,里面 step 1~2、today 4;hit 不绑的:step 5、plateau 6(和 step 5 不相交)
const S1 = ev('step', 1, 2), T4 = ev('today', 4, 4)
const P0 = ev('plateau', 0, 4, { step: [S1.instance_id], today: [T4.instance_id] })
const S5 = ev('step', 5, 5), P6 = ev('plateau', 6, 6)
const run = () => ({
  symbol: 'AAA', app: 'app1',
  analysis: { events: [S1, T4, P0, S5, P6],
              hits: [{ hit_id: 'h4', start_idx: 0, end_idx: 4, node_index: { plateau: P0.instance_id }, children: [] } as HitDict] },
  pattern_spec: { pattern_id: 'app1', event_styles: {}, debug_enabled_nodes: [], topology: { edges: [], nodes: [
    { node_id: 'plateau', where_rules: [] },
    { node_id: 'step', where_rules: [], parent_refs: [['plateau', 'step']] },
    { node_id: 'today', where_rules: [], is_point: true, parent_refs: [['plateau', 'today']] },
  ] } },
  scan: { end_node: 'plateau.today', app_ver: 'v1' } as any,
}) as any

function annRead(cuts: AnnCut[] = []): AnnRead {
  const state: AnnState = { machine: 'pc', data_fingerprint: null, features: [], patterns: [{ name: 'p' }],
                            charts: [{ symbol: 'AAA', boxes: [], samples: [], ...(cuts.length ? { annotated_cuts: cuts } : {}) }] }
  return {
    state, conflicts: [], unsynced: [], violations: [],
    fingerprint: { local: 'fp', local_error: null, recorded: [], consistent: true }, merges: [],
    revs: { feature: {}, pattern: {}, box: {}, sample: {}, feedback: {},
            annotated_cut: Object.fromEntries(cuts.map(c => [c.id, 'pc-batch-0#0'])) },
    next_seq: 10, ignored_files: [], membership: { gap: 20, near: 40 }, match: { pos: 3, neg: 1, sub: 2 },
  }
}

async function settle() { for (let i = 0; i < 5; i++) await new Promise(r => setTimeout(r, 0)) }

async function setup(cuts: AnnCut[] = []) {
  fake.read = annRead(cuts)
  const ann = useAnnotationStore()
  await ann.load()
  ann.setCurrentPattern('p')
  const view = useViewStore()
  view.symbol = 'AAA'
  view.barDates = DATES
  await useAppLinkStore().load()
  const fb = useFeedbackStore()
  const bc = useBandCutStore()
  await settle()
  view.mode = 'compare'
  await nextTick()
  view.setLinkedRun(run())
  await settle()
  return { ann, view, fb, bc }
}
const cutsOf = (ann: ReturnType<typeof useAnnotationStore>) => chartOf(ann.state!, 'AAA')?.annotated_cuts ?? []
/** 那句话写成 text */
function write(bc: ReturnType<typeof useBandCutStore>, text: string) { bc.lineOps.setText(0, text, []) }

beforeEach(() => {
  setActivePinia(createPinia())
  fake.batches = []
  fake.n = 0
  localStorage.clear()
})
afterEach(() => { useFeedbackStore().$dispose() })

describe('选中一个事件才开', () => {
  it('选中 band 上的事件:target 是它;块按它取(hit 里的 step:见到的段是它、ref 是它那一次形状的基准 event 起止)', async () => {
    const { view, bc } = await setup()
    expect(bc.target).toBeNull()
    view.focusMark([S1.instance_id])
    expect(bc.target).toBe(S1.instance_id)
    expect(bc.openSelected()).toBe(true)
    expect(bc.draft!.lines).toEqual([{ text: '', nodes: [
      { node: 'step', seen: [['2025-01-03', '2025-01-06']], ver: 'v1', ref: ['2025-01-03', '2025-01-06'], seen_from: 'hit' }] }])
    // 块上:拨得动、能否认、两头没动;没存着补认,不给 add(新补认只在正样本上补)
    expect(bc.heads[0][0]).toMatchObject({ dialable: true, add: null, deny: false })
    expect(bc.heads[0][0].start?.state).toBe('app')
  })

  it('按键把选中挪离这个事件就关(没存的丢掉);挪了还在它上面不关', async () => {
    const { view, bc } = await setup()
    view.focusMark([S1.instance_id])
    bc.openSelected()
    view.moveSeq++
    await nextTick()
    expect(bc.draft).not.toBeNull()
    view.focusMark([S5.instance_id])
    view.moveSeq++
    await nextTick()
    expect(bc.draft).toBeNull()
  })

  it('写了没存的:挪开也留着;打开另一个事件先问一声,他确认了才换', async () => {
    const { view, bc } = await setup()
    view.focusMark([S1.instance_id])
    bc.openSelected()
    bc.lineOps.setText(0, '写了半句', [])
    view.focusMark([S5.instance_id])
    view.moveSeq++
    await nextTick()
    const ask = vi.spyOn(window, 'confirm').mockReturnValue(false)
    expect([bc.openSelected(), ask.mock.calls.length, bc.draft?.instanceId, bc.draft?.lines[0].text]).toEqual([false, 1, S1.instance_id, '写了半句'])
    ask.mockReturnValue(true)
    expect([bc.openSelected(), bc.draft?.instanceId]).toEqual([true, S5.instance_id])
    ask.mockRestore()
  })

  it('买点 node 的事件不开;不在 compare、app 还没跑完不开', async () => {
    const { view, bc } = await setup()
    view.focusMark([T4.instance_id])
    expect(bc.target).toBeNull()
    expect(bc.open(T4.instance_id)).toBe(false)
    view.mode = 'annotate'
    await nextTick()
    expect(bc.open(S1.instance_id)).toBe(false)
  })
})

describe('拨一头、写一句,存出不挂反馈的切法记录', () => {
  it('hit 里的事件:存下 node、见到的段、ref、动过的那一头、那句话;不碰反馈、样本;存了关面板', async () => {
    const { ann, bc } = await setup()
    bc.open(S1.instance_id)
    expect(bc.problems).toEqual(['end'])
    expect(bc.save()).toBe(false)
    bc.headOps.dial(0, 0, 'end', 1)
    write(bc, '终点该到 01-07')
    expect(bc.problems).toEqual([])
    expect(bc.dirty).toBe(true)
    expect(bc.save()).toBe(true)
    expect(bc.draft).toBeNull()
    await ann.flushed()
    expect(fake.batches).toHaveLength(1)
    expect(fake.batches[0].map((o: AnnOp) => o.kind)).toEqual(['annotated_cut'])
    expect(cutsOf(ann)).toEqual([{ id: 'c-pc-10', pattern: 'p', app_id: 'app1', app_ver: 'v1', node: 'step',
                                   seen: [['2025-01-03', '2025-01-06']], end: '2025-01-07', ref: ['2025-01-03', '2025-01-06'],
                                   note: '终点该到 01-07' }])
  })

  it('hit 不绑的事件:这里有基准 node 的事件就存它的起止(step 自己),没有就不存(plateau 6 不和任何 step 相交)', async () => {
    const { ann, bc } = await setup()
    bc.open(S5.instance_id)
    bc.headOps.agree(0, 0, 'start')
    bc.save()
    bc.open(P6.instance_id)
    bc.headOps.dial(0, 0, 'start', -1)
    bc.save()
    await ann.flushed()
    expect(cutsOf(ann).map(c => [c.node, c.seen, c.start, c.ref ?? null]).sort()).toEqual([
      ['plateau', [['2025-01-10', '2025-01-10']], '2025-01-09', null],
      ['step', [['2025-01-09', '2025-01-09']], '2025-01-09', ['2025-01-09', '2025-01-09']],
    ])
  })

  it('一句话只有一行:带换行的换成空格,不另起行;那句话不写就不带 note', async () => {
    const { ann, bc } = await setup()
    bc.open(S1.instance_id)
    write(bc, '第一句\n第二句')
    expect(bc.draft!.lines.map(l => l.text)).toEqual(['第一句 第二句'])
    write(bc, '   ')
    bc.headOps.deny(0, 0)
    bc.save()
    await ann.flushed()
    expect(cutsOf(ann)[0]).toEqual({ id: 'c-pc-10', pattern: 'p', app_id: 'app1', app_ver: 'v1', node: 'step',
                                     seen: [['2025-01-03', '2025-01-06']], deny: true, ref: ['2025-01-03', '2025-01-06'] })
  })
})

describe('已有的那一份', () => {
  const had: AnnCut = { id: 'c-pc-3', pattern: 'p', app_id: 'app1', app_ver: 'v1', node: 'step',
                        seen: [['2025-01-03', '2025-01-06']], end: '2025-01-07', note: '旧的一句' }
  it('打开时块对着它、那句话预填;只改那句话也存(别的键不变);清空那句话就去掉 note', async () => {
    const { ann, bc } = await setup([had])
    bc.open(S1.instance_id)
    expect(bc.draft!.lines[0].text).toBe('旧的一句')
    expect(bc.heads[0][0].end).toEqual({ day: '2025-01-07', state: 'moved', app: '2025-01-06' })
    expect(bc.heldCuts.has('c-pc-3')).toBe(true)
    expect(bc.problems).toEqual([])
    expect(bc.dirty).toBe(false)
    write(bc, '新的一句')
    expect(bc.save()).toBe(true)
    await ann.flushed()
    expect(cutsOf(ann)).toEqual([{ ...had, note: '新的一句' }])
    bc.open(S1.instance_id)
    write(bc, '')
    bc.save()
    await ann.flushed()
    const { note: _n, ...rest } = had
    expect(cutsOf(ann)).toEqual([rest])
  })

  it('两头都回到没动就删掉它(不算什么都没说)', async () => {
    const { ann, bc } = await setup([had])
    bc.open(S1.instance_id)
    bc.headOps.reset(0, 0, 'end')
    expect(bc.problems).toEqual([])
    bc.save()
    await ann.flushed()
    expect(cutsOf(ann)).toEqual([])
  })

  it('反馈面板里挂同一 node、相交的段,块显示的就是 band 上起的这一份;开了反馈面板,band 上起的面板关掉', async () => {
    const { ann, fb, bc } = await setup()
    bc.open(S1.instance_id)
    bc.headOps.dial(0, 0, 'start', -1)
    bc.save()
    await ann.flushed()
    fb.open({ symbol: 'AAA', start: '2025-01-08', end: '2025-01-08', target: 'point' })
    fb.toggleNode('step')
    expect(fb.panelHeads[0][0].start).toEqual({ day: '2025-01-02', state: 'moved', app: '2025-01-03' })
    expect(fb.panelHeldCuts.has('c-pc-10')).toBe(true)
    fb.close()
    bc.open(S1.instance_id)
    fb.open({ symbol: 'AAA', start: '2025-01-08', end: '2025-01-08', target: 'point' })
    await nextTick()
    expect(bc.draft).toBeNull()
  })
})

describe('横杠与拖端头', () => {
  it('反馈面板里拨过、又把这个 node 从行首拿掉的那份不算正在编辑(存时不写它,副图照画它的虚线)', async () => {
    const { ann, fb, bc } = await setup()
    bc.open(S1.instance_id)
    bc.headOps.dial(0, 0, 'start', -1)
    bc.save()
    await ann.flushed()
    fb.open({ symbol: 'AAA', start: '2025-01-08', end: '2025-01-08', target: 'point' })
    fb.toggleNode('step')
    fb.dialHead(0, 0, 'end', 1)
    expect(fb.panelHeldCuts.has('c-pc-10')).toBe(true)
    fb.toggleNode('step')
    expect(fb.panelHeldCuts.has('c-pc-10')).toBe(false)
  })

  it('块画成一条能拖的横杠;拨到某天(拖端头)改的就是这一块的切法;拨到和另一份相交存不了', async () => {
    const other: AnnCut = { id: 'c-pc-4', pattern: 'p', app_id: 'app1', app_ver: 'v1', node: 'step',
                            seen: [['2025-01-09', '2025-01-09']], start: '2025-01-08' }
    const { bc } = await setup([other])
    bc.open(S1.instance_id)
    expect(bc.bars).toEqual([{ node: 'step', start: '2025-01-03', end: '2025-01-06', startStated: false, endStated: false,
                               mark: null, dashed: false, drag: { line: 0, block: 0, point: false } }])
    bc.dialToHead(0, 0, 'end', '2025-01-07')
    expect(bc.bars[0]).toMatchObject({ end: '2025-01-07', endStated: true })
    expect(bc.heldCuts.has('c-pc-4')).toBe(false)
    bc.dialToHead(0, 0, 'end', '2025-01-08')
    expect(bc.problems).toEqual(['cut'])
    expect(bc.save()).toBe(false)
  })
})

describe('显示栏', () => {
  it('选中 band 上的事件时 feedback 按钮的悬停写开的是 cut 面板;开着时写关它,Esc 一格写关它', async () => {
    const { view, bc } = await setup()
    view.focusMark([S1.instance_id])
    const w = mount(WalkStatusBar, { props: { feedback: 'on' } })
    const btn = () => w.find('[data-testid="sel-feedback"]')
    expect(btn().attributes('title')).toBe('say how to cut the selected 事件 (Enter)')
    bc.openSelected()
    await w.setProps({ feedback: 'open' })
    expect(btn().attributes('title')).toBe('close the cut panel (Esc)')
    expect(w.find('[data-testid="sel-esc"]').attributes('title')).toBe('Esc: close the cut panel')
    w.unmount()
  })
})

describe('补认:band 上不新补,同一次形状上已存着的照样显示', () => {
  const REF: [string, string] = ['2025-01-03', '2025-01-06']
  const dialed: AnnCut = { id: 'c-pc-3', pattern: 'p', app_id: 'app1', app_ver: 'v1', node: 'step',
                           seen: [['2025-01-03', '2025-01-06']], end: '2025-01-07', note: '拨过的那句' }
  const added: AnnCut = { id: 'c-pc-4', pattern: 'p', app_id: 'app1', app_ver: 'v1', node: 'step', seen: [], add: true,
                          start: '2025-01-09', end: '2025-01-09', ref: ['2025-01-06', '2025-01-06'] }

  it('没存着补认:块上没有 add,点 add 什么都不做、不等你拖;什么都没说存不了(need 写 end)', async () => {
    const { bc } = await setup()
    bc.open(S1.instance_id)
    expect(bc.heads[0][0].add).toBeNull()
    bc.headOps.add(0, 0)
    bc.headOps.addDates(0, 0)
    expect(bc.awaiting).toBeNull()
    expect(bc.draft!.cuts).toEqual([])
    expect(bc.problems).toEqual(['end'])
    expect(bc.save()).toBe(false)
  })

  it('按这次形状认:已有的那份补认打开时就显示在块上;点掉存,删掉它、同一块上拨过的那份不动', async () => {
    const { ann, bc } = await setup([dialed, added])
    bc.open(S1.instance_id)
    expect(bc.heads[0][0].add).toEqual({ on: true, start: '2025-01-09', end: '2025-01-09', waiting: false })
    expect(bc.heads[0][0].end?.state).toBe('moved')
    expect(bc.heldCuts).toEqual(new Set(['c-pc-3', 'c-pc-4']))
    expect(bc.dirty).toBe(false)
    bc.headOps.add(0, 0)
    expect(bc.problems).toEqual([])
    expect(bc.save()).toBe(true)
    await ann.flushed()
    expect(cutsOf(ann)).toEqual([dialed])
  })

  it('只有补认、点掉存:删掉它(不算什么都没说);点掉了 add 还在、能再点回来', async () => {
    const { ann, bc } = await setup([added])
    bc.open(S1.instance_id)
    bc.headOps.add(0, 0)
    expect(bc.heads[0][0].add).toEqual({ on: false, start: null, end: null, waiting: false })
    bc.headOps.add(0, 0)                                               // 点回来:重新记下、等你拖一段
    expect(bc.heads[0][0].add).toMatchObject({ on: true, waiting: true })
    bc.escape()
    bc.headOps.add(0, 0)
    expect(bc.problems).toEqual([])
    bc.save()
    await ann.flushed()
    expect(cutsOf(ann)).toEqual([])
  })

  it('点补认的日期重新等你拖一段:Esc 只退出等待(补认留着、面板没关);拖一段换日期、横杠另画一条带 add;存回这一份', async () => {
    const { ann, bc } = await setup([added])
    bc.open(S1.instance_id)
    bc.headOps.addDates(0, 0)
    expect(bc.awaiting).toEqual({ kind: 'add', node: 'step', ref: ['2025-01-06', '2025-01-06'] })   // 等的是这份补认(照它的 ref)
    expect(bc.escTop).toBe('await_drag')
    expect(bc.heads[0][0].add?.waiting).toBe(true)
    bc.escape()
    expect(bc.draft).not.toBeNull()
    expect(bc.awaiting).toBeNull()
    expect(bc.heads[0][0].add).toEqual({ on: true, start: '2025-01-09', end: '2025-01-09', waiting: false })
    bc.headOps.addDates(0, 0)
    expect(bc.takeSpan('2025-01-09', '2025-01-10')).toBe(true)
    expect(bc.awaiting).toBeNull()
    expect(bc.heads[0][0].add).toEqual({ on: true, start: '2025-01-09', end: '2025-01-10', waiting: false })
    expect(bc.bars.filter(b => b.mark === 'add')).toEqual([{ node: 'step', start: '2025-01-09', end: '2025-01-10',
      startStated: false, endStated: false, mark: 'add', dashed: false, drag: null }])
    expect(bc.save()).toBe(true)
    await ann.flushed()
    expect(cutsOf(ann)).toEqual([{ ...added, end: '2025-01-10' }])
  })

  it('关面板时不再等;重开回到没等', async () => {
    const { bc } = await setup([added])
    bc.open(S1.instance_id)
    bc.headOps.addDates(0, 0)
    bc.close()
    expect(bc.awaiting).toBeNull()
    expect(bc.escTop).toBeNull()
    bc.open(S1.instance_id)
    expect(bc.awaiting).toBeNull()
    expect(bc.heads[0][0].add).toMatchObject({ on: true, waiting: false })
  })

  it('已存着补认、拨一头再写一句:存出拨过的一份,两份都带那句话', async () => {
    const { ann, bc } = await setup([added])
    bc.open(S1.instance_id)
    bc.headOps.dial(0, 0, 'end', 1)
    write(bc, '两件事')
    expect(bc.save()).toBe(true)
    await ann.flushed()
    expect(fake.batches).toHaveLength(1)
    expect(cutsOf(ann).map(c => [c.seen.length ? 'dial' : 'add', c.start ?? null, c.end, c.note]).sort()).toEqual([
      ['add', '2025-01-09', '2025-01-09', '两件事'], ['dial', null, '2025-01-07', '两件事']])
  })

  it('那句话:两份的 note 不同时预填拨过的那份的,打开不算改动;只改那句话,只重写原来就是预填那句的那份(另一句不动)', async () => {
    const other = { ...added, note: '补认的那句' }
    const { ann, bc } = await setup([dialed, other])
    bc.open(S1.instance_id)
    expect(bc.draft!.lines[0].text).toBe('拨过的那句')
    expect(bc.dirty).toBe(false)
    write(bc, '新的一句')
    expect(bc.dirty).toBe(true)
    bc.save()
    await ann.flushed()
    expect(cutsOf(ann)).toEqual([{ ...dialed, note: '新的一句' }, other])
  })

  it('那句话:两份都没写过话时,只写那句话,两份都带上', async () => {
    const { note: _n, ...plain } = dialed
    const { ann, bc } = await setup([plain, added])
    bc.open(S1.instance_id)
    expect(bc.draft!.lines[0].text).toBe('')
    write(bc, '补一句')
    bc.save()
    await ann.flushed()
    expect(cutsOf(ann)).toEqual([{ ...plain, note: '补一句' }, { ...added, note: '补一句' }])
  })

  it('那句话:只有补认时预填补认的,打开不算改动', async () => {
    const { bc } = await setup([{ ...added, note: '补认的那句' }])
    bc.open(S1.instance_id)
    expect(bc.draft!.lines[0].text).toBe('补认的那句')
    expect(bc.dirty).toBe(false)
  })

  it('band 上显示的那份补认,反馈行首里挂同一 node、ref 相交,显示的也是这一份', async () => {
    const { fb, bc } = await setup([added])
    bc.open(S1.instance_id)
    expect(bc.heads[0][0].add).toMatchObject({ on: true })
    bc.close()
    fb.open({ symbol: 'AAA', start: '2025-01-08', end: '2025-01-08', target: 'point' })
    fb.toggleNode('step')
    expect(fb.panelHeads[0][0].add).toEqual({ on: true, start: '2025-01-09', end: '2025-01-09', waiting: false })
    expect(fb.panelHeldCuts.has('c-pc-4')).toBe(true)
  })

  it('显示栏:等你拖一段时 Esc 一格写退出等待、feedback 按钮写 Esc 要按两下;退出后回到关面板', async () => {
    const { view, bc } = await setup([added])
    view.focusMark([S1.instance_id])
    bc.openSelected()
    const w = mount(WalkStatusBar, { props: { feedback: 'open' } })
    const btn = () => w.find('[data-testid="sel-feedback"]')
    const esc = () => w.find('[data-testid="sel-esc"]')
    bc.headOps.addDates(0, 0)
    await nextTick()
    expect(esc().attributes('title')).toBe('Esc: stop waiting for a drag on the chart')
    expect(btn().attributes('title')).toBe('close the cut panel (Esc twice: the first only stops waiting for a drag on the chart)')
    bc.escape()
    await nextTick()
    expect(esc().attributes('title')).toBe('Esc: close the cut panel')
    expect(btn().attributes('title')).toBe('close the cut panel (Esc)')
    w.unmount()
  })
})
