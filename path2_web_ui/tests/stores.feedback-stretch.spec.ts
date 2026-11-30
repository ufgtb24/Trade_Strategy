// feedback store:现象时段与 `dates` / `to stretch`(原子反馈 spec 第 2 节「两种槽」「起一行」「两个控件」;第 1 节「按键」
// Esc 第二档;第 5 节现象时段的存法)。
// `+stretch` 等你在主图上拖一段(点一根 = 一天),拖完落到当前行(还没写字、也没有现象时段时)或另起一行;Esc 只退出等待、
// 什么都不留,再按才关面板;再点拿掉当前行的;重拖、`to_day`(终点到当天,存成起点加 to_day);`to stretch` 把拨出的段
// 搬成这一行的现象时段并撤回那份切法(已有的存时删掉);`dates` 只翻块上的 show,别的逐键不变、不写切法记录。
// 后端换成内存里的假实现(同 stores.feedback-deny-add.spec.ts)。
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

// plateau 容器引用 step(01-06)与 today(点事件,买点);h4 在 01-08 买
const ev = (node: string, s: number, e: number, child_refs: Record<string, string[]> = {}): EventDict =>
  ({ instance_id: `${node}_${s}_${e}#0`, node_id: node, instance_idx: 0, start_idx: s, end_idx: e, child_refs })
const S2 = ev('step', 2, 2), T4 = ev('today', 4, 4)
const P4 = ev('plateau', 0, 4, { step: [S2.instance_id], today: [T4.instance_id] })
const hit = (id: string, p: EventDict): HitDict =>
  ({ hit_id: id, start_idx: p.start_idx, end_idx: p.end_idx, node_index: { plateau: p.instance_id }, children: [] })

const run = () => ({
  symbol: 'AAA', app: 'app1',
  analysis: { events: [S2, T4, P4], hits: [hit('h4', P4)] },
  pattern_spec: { pattern_id: 'app1', event_styles: {}, debug_enabled_nodes: [], topology: { edges: [], nodes: [
    { node_id: 'plateau', where_rules: [] },
    { node_id: 'step', where_rules: [], parent_refs: [['plateau', 'step']] },
    { node_id: 'today', where_rules: [], is_point: true, parent_refs: [['plateau', 'today']] },
  ] } },
  scan: { end_node: 'plateau.today', app_ver: 'v1' } as any,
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
const fbOps = () => fake.batches.flat().filter((o: AnnOp) => o.kind === 'feedback')
const cutOps = () => fake.batches.flat().filter((o: AnnOp) => o.kind === 'annotated_cut')
/** 对一个日子打开面板(01-08 是买点日;01-13 那天不买,只拿来放现象时段用的不挂 node 的反馈) */
const openRange = (fb: ReturnType<typeof useFeedbackStore>, start = '2025-01-08', end = start) =>
  fb.open({ symbol: 'AAA', start, end, target: start === end ? 'point' : 'range' })

beforeEach(() => {
  setActivePinia(createPinia())
  fake.batches = []
  fake.n = 0
  localStorage.clear()
})
afterEach(() => { useFeedbackStore().$dispose() })

describe('+stretch:等你在主图上拖一段,挂到哪一行', () => {
  it('当前行还空着:拖一段挂在这一行;存成 {start, end};重开原样', async () => {
    const { ann, fb } = await setup()
    openRange(fb)
    expect(fb.toggleStretch()).toBe(-1)
    expect(fb.awaiting).toEqual({ kind: 'stretch', line: null })
    expect(fb.stretchWaiting).toBe(true)
    expect(fb.escTop).toBe('await_drag')
    expect(fb.takeSpan('2025-01-03', '2025-01-07')).toBe(true)
    expect(fb.awaiting).toBeNull()
    expect(fb.escTop).toBeNull()
    expect(fb.panel!.lines).toEqual([{ text: '', nodes: [], stretch: { start: '2025-01-03', end: '2025-01-07' } }])
    expect(fb.panelCurStretch).toBe(true)
    write(fb, '这几天在派发')
    expect(fb.save()).toBe(true)
    await ann.flushed()
    expect(fbOps()[0].value.lines).toEqual([{ body: ['这几天在派发'], stretch: { start: '2025-01-03', end: '2025-01-07' } }])
    expect(cutOps()).toEqual([])
    fb.open({ id: 'f-pc-10' })
    expect(fb.panel!.lines[0].stretch).toEqual({ start: '2025-01-03', end: '2025-01-07' })
  })

  it('点一根 = 一天:起止同一天', async () => {
    const { ann, fb } = await setup()
    openRange(fb)
    fb.toggleStretch()
    fb.takeSpan('2025-01-07', '2025-01-07')
    write(fb, '这天大阴线')
    fb.save()
    await ann.flushed()
    expect(fbOps()[0].value.lines[0].stretch).toEqual({ start: '2025-01-07', end: '2025-01-07' })
  })

  it('当前行已写了字:拖完在它下面另起一行挂上,当前行落到新的那一行;拖完的那一下记一次(宿主把光标放进去)', async () => {
    const { fb } = await setup()
    openRange(fb)
    fb.toggleNode('step')
    write(fb, '阶跃太短')
    fb.toggleStretch()
    const was = fb.stretchLanded
    fb.takeSpan('2025-01-06', '2025-01-08')
    expect(fb.panel!.lines.map(l => [l.text, l.nodes.map(b => b.node), l.stretch ?? null])).toEqual([
      ['阶跃太短', ['step'], null], ['', [], { start: '2025-01-06', end: '2025-01-08' }]])
    expect(fb.panel!.cur).toBe(1)
    expect(fb.stretchLanded).toBe(was + 1)
  })

  it('当前行只挂了 node、还没写字:挂在这一行(一行既挂 node 又挂现象时段)', async () => {
    const { fb } = await setup()
    openRange(fb)
    fb.toggleNode('step')
    fb.toggleStretch()
    fb.takeSpan('2025-01-06', '2025-01-08')
    expect(fb.panel!.lines).toHaveLength(1)
    expect(fb.panel!.lines[0].nodes.map(b => b.node)).toEqual(['step'])
    expect(fb.panel!.lines[0].stretch).toEqual({ start: '2025-01-06', end: '2025-01-08' })
  })

  it('等的时候再点 +stretch:不再等;当前行已挂着时再点拿掉', async () => {
    const { fb } = await setup()
    openRange(fb)
    fb.toggleStretch()
    fb.toggleStretch()
    expect(fb.awaiting).toBeNull()
    expect(fb.escTop).toBeNull()
    fb.toggleStretch()
    fb.takeSpan('2025-01-06', '2025-01-08')
    expect(fb.toggleStretch()).toBe(0)
    expect(fb.panel!.lines[0].stretch).toBeUndefined()
    expect(fb.panelCurStretch).toBe(false)
  })

  it('越过训练段末日:起点在末日之后的那一下不收、接着等;终点截到末日', async () => {
    const { fb } = await setup()
    openRange(fb)
    fb.toggleStretch()
    expect(fb.takeSpan('2026-01-05', '2026-01-06')).toBe(true)
    expect(fb.stretchWaiting).toBe(true)
    fb.takeSpan('2025-12-30', '2026-01-06')
    expect(fb.panel!.lines[0].stretch).toEqual({ start: '2025-12-30', end: '2025-12-31' })
  })
})

describe('Esc 逐层退', () => {
  it('等你拖一段时按 Esc 只退出等待、什么都不留、面板还开着;再按才关面板', async () => {
    const { fb } = await setup()
    openRange(fb)
    fb.toggleStretch()
    fb.escape()
    expect(fb.panel).not.toBeNull()
    expect(fb.awaiting).toBeNull()
    expect(fb.panel!.lines).toEqual([{ text: '', nodes: [] }])
    expect(fb.takeSpan('2025-01-03', '2025-01-07')).toBe(false)          // 不再等:拖一段不归它
    fb.escape()
    expect(fb.panel).toBeNull()
  })

  it('三档:提示列表、等你拖一段、面板同时在时,Esc 先收提示,再退出等待,最后关面板', async () => {
    const { fb } = await setup()
    openRange(fb)
    fb.toggleStretch()
    let hintsOpen = true
    fb.holdEsc('hints', () => { hintsOpen = false })                      // 原话编辑器弹出提示列表时叠的那一层
    fb.escape()
    expect([hintsOpen, fb.stretchWaiting, fb.panel !== null]).toEqual([false, true, true])
    fb.escape()
    expect([fb.stretchWaiting, fb.panel !== null]).toEqual([false, true])
    fb.escape()
    expect(fb.panel).toBeNull()
  })

  it('重拖时按 Esc:已有的现象时段照旧', async () => {
    const { fb } = await setup()
    openRange(fb)
    fb.toggleStretch()
    fb.takeSpan('2025-01-03', '2025-01-07')
    fb.stretchDates(0)
    expect(fb.stretchRedrag).toBe(0)
    fb.escape()
    expect(fb.stretchRedrag).toBeNull()
    expect(fb.panel!.lines[0].stretch).toEqual({ start: '2025-01-03', end: '2025-01-07' })
  })
})

describe('重拖与到当天', () => {
  it('点起止重拖:换成新拖的;到当天照旧', async () => {
    const { fb } = await setup()
    openRange(fb)
    fb.toggleStretch()
    fb.takeSpan('2025-01-03', '2025-01-07')
    fb.stretchToDay(0)
    fb.stretchDates(0)
    fb.takeSpan('2025-01-02', '2025-01-06')
    expect(fb.panel!.lines[0].stretch).toEqual({ start: '2025-01-02', end: '2025-01-06', toDay: true })
  })

  it('重拖时行数变了(另起了一行):不再等,行号对不上了', async () => {
    const { fb } = await setup()
    openRange(fb)
    fb.toggleStretch()
    fb.takeSpan('2025-01-03', '2025-01-07')
    write(fb, '派发')
    fb.stretchDates(0)
    fb.splitLine(0, 1)
    await nextTick()
    expect(fb.awaiting).toBeNull()
    expect(fb.escTop).toBeNull()
  })

  it('to_day:存成起点加 to_day;关掉回到拖出的终点;打开已存的到当天再关掉,终点取这一处范围的末日', async () => {
    const { ann, fb } = await setup()
    openRange(fb)
    fb.toggleStretch()
    fb.takeSpan('2025-01-03', '2025-01-06')
    fb.stretchToDay(0)
    fb.stretchToDay(0)
    expect(fb.panel!.lines[0].stretch).toEqual({ start: '2025-01-03', end: '2025-01-06' })
    fb.stretchToDay(0)
    write(fb, '01-03 起持续阴跌')
    fb.save()
    await ann.flushed()
    expect(fbOps()[0].value.lines[0].stretch).toEqual({ start: '2025-01-03', to_day: true })
    fb.open({ id: 'f-pc-10' })
    expect(fb.panel!.lines[0].stretch).toEqual({ start: '2025-01-03', toDay: true })
    fb.stretchToDay(0)
    expect(fb.panel!.lines[0].stretch).toEqual({ start: '2025-01-03', end: '2025-01-08' })
  })
})

describe('to stretch:拨出的段搬成现象时段,撤回那份切法', () => {
  it('拨过的块有 to stretch;搬过去后这一行的现象时段 = 用户那段,已有的那份切法存时删掉,块留着', async () => {
    const { ann, fb } = await setup()
    openRange(fb)
    fb.toggleNode('step')
    expect(fb.panelHeads[0][0].toStretch).toBeNull()                    // 没拨过:没有这个控件
    fb.dialHead(0, 0, 'end', 1)
    expect(fb.panelHeads[0][0].toStretch).toBe(true)
    write(fb, '阶跃拉得久')
    fb.save()
    await ann.flushed()
    expect(cutOps().map((o: AnnOp) => [o.id, o.value.end])).toEqual([['c-pc-11', '2025-01-07']])
    fb.open({ id: 'f-pc-10' })
    expect(fb.panelHeads[0][0].toStretch).toBe(true)
    fb.toStretchHead(0, 0)
    expect(fb.panel!.lines[0].stretch).toEqual({ start: '2025-01-06', end: '2025-01-07' })
    expect(fb.panel!.lines[0].nodes.map(b => b.node)).toEqual(['step'])
    expect(fb.panelHeads[0][0].end).toMatchObject({ day: '2025-01-06', state: 'app' })
    expect(fb.panelHeads[0][0].toStretch).toBeNull()
    fb.save()
    await ann.flushed()
    expect(fake.batches.at(-1)!.map((o: AnnOp) => [o.kind, o.id, o.value === null])).toEqual([
      ['feedback', 'f-pc-10', false], ['annotated_cut', 'c-pc-11', true]])
    expect(fake.batches.at(-1)![0].value.lines[0].stretch).toEqual({ start: '2025-01-06', end: '2025-01-07' })
    expect(ann.state!.charts[0].annotated_cuts).toBeUndefined()
  })

  it('搬过去以后又把那个 node 从行首拿掉:撤回照旧算数,存时照样删掉那份切法', async () => {
    const { ann, fb } = await setup()
    openRange(fb)
    fb.toggleNode('step')
    fb.dialHead(0, 0, 'end', 1)
    write(fb, '这几天在派发')
    fb.save()
    await ann.flushed()
    fb.open({ id: 'f-pc-10' })
    fb.toStretchHead(0, 0)
    fb.toggleNode('step')                                                 // 不想绑 node 了
    expect(fb.panel!.lines[0].nodes).toEqual([])
    expect(fb.panel!.lines[0].stretch).toEqual({ start: '2025-01-06', end: '2025-01-07' })
    fb.save()
    await ann.flushed()
    expect(fake.batches.at(-1)!.map((o: AnnOp) => [o.kind, o.id, o.value === null])).toEqual([
      ['feedback', 'f-pc-10', false], ['annotated_cut', 'c-pc-11', true]])
    expect(ann.state!.charts[0].annotated_cuts).toBeUndefined()
  })

  it('搬过去以后在同一块上又拨:照常是拨过的那一份(不再算撤回)', async () => {
    const { ann, fb } = await setup()
    openRange(fb)
    fb.toggleNode('step')
    fb.dialHead(0, 0, 'end', 1)
    write(fb, '阶跃')
    fb.save()
    await ann.flushed()
    fb.open({ id: 'f-pc-10' })
    fb.toStretchHead(0, 0)
    fb.dialHead(0, 0, 'end', 2)
    fb.save()
    await ann.flushed()
    expect(cutOps().at(-1)).toMatchObject({ id: 'c-pc-11', value: { end: '2025-01-08' } })
  })

  it('认可过的也能搬;这一行已有现象时段时是灰的、点了不动', async () => {
    const { fb } = await setup()
    openRange(fb)
    fb.toggleNode('step')
    fb.agreeHead(0, 0, 'start')
    expect(fb.panelHeads[0][0].toStretch).toBe(true)
    fb.toggleStretch()
    fb.takeSpan('2025-01-02', '2025-01-03')
    expect(fb.panelHeads[0][0].toStretch).toBe(false)
    fb.toStretchHead(0, 0)
    expect(fb.panel!.lines[0].stretch).toEqual({ start: '2025-01-02', end: '2025-01-03' })
    expect(fb.panelHeads[0][0].start).toMatchObject({ state: 'agree' })
  })

  it('否认、买点 node 没有 to stretch', async () => {
    const { fb } = await setup()
    openRange(fb)
    fb.toggleNode('step')
    fb.denyHead(0, 0)
    fb.toggleNode('today')
    expect(fb.panelHeads[0].map(h => h.toStretch)).toEqual([null, null])
  })
})

describe('dates:只管显示', () => {
  it('收起日期:块上只多 show: false,别的逐键不变,不写切法记录;再打开回到和原来一样', async () => {
    const { ann, fb } = await setup()
    openRange(fb)
    fb.toggleNode('step')
    fb.dialHead(0, 0, 'end', 1)
    write(fb, '阶跃')
    fb.save()
    await ann.flushed()
    const first = structuredClone(fbOps()[0].value)
    const cut = structuredClone(ann.state!.charts[0].annotated_cuts)
    fb.open({ id: 'f-pc-10' })
    const heads = structuredClone(fb.panelHeads)
    fb.toggleShow(0, 0)
    expect(fb.panel!.lines[0].nodes[0].show).toBe(false)
    expect(fb.panelHeads).toEqual(heads)                                // 块的样子(拨到哪、≠app)不变,只是界面不画日期
    fb.save()
    await ann.flushed()
    const hidden = fake.batches.at(-1)!
    expect(hidden.map((o: AnnOp) => o.kind)).toEqual(['feedback'])       // 不写切法记录
    const { lines: l1, ...rest1 } = hidden[0].value
    const { lines: l0, ...rest0 } = first
    expect(rest1).toEqual(rest0)
    expect(l1).toEqual([{ ...l0[0], nodes: [{ ...l0[0].nodes[0], show: false }] }])
    expect(ann.state!.charts[0].annotated_cuts).toEqual(cut)
    fb.open({ id: 'f-pc-10' })
    fb.toggleShow(0, 0)
    fb.save()
    await ann.flushed()
    expect(fake.batches.at(-1)!.map((o: AnnOp) => o.kind)).toEqual(['feedback'])
    expect(fake.batches.at(-1)![0].value).toEqual(first)
    expect(ann.state!.charts[0].annotated_cuts).toEqual(cut)
  })
})
