// 副图 band 上选中一个事件当作「这一处」(annotate/lineHeads.ts 的 eventAt / eventPlace,以及 headBlock 在这一处的取法;
// 原子反馈 spec 第 3 节入口与「存什么」):node 取 hit 里绑它的那个 node;块的见到的段只留含它的那一组(绑着它的 hit,
// 没有就候选,都不绑时就是它自己);ref 取绑着它的 hit 的基准 event 起止,hit、候选都不绑它时取和它共用 K 线的
// 基准 node 事件,没有就不带。
import { describe, it, expect } from 'vitest'
import { eventAt, eventPlace, headBlock, hitShapes, type HitShape } from '../src/annotate/lineHeads'
import type { EventDict, HitDict } from '../src/types'

const D = ['2025-01-02', '2025-01-03', '2025-01-06', '2025-01-07', '2025-01-08', '2025-01-09', '2025-01-10', '2025-01-13']
const ev = (node: string, s: number, e: number, child_refs: Record<string, string[]> = {}): EventDict =>
  ({ instance_id: `${node}_${s}_${e}#0`, node_id: node, instance_idx: 0, start_idx: s, end_idx: e, child_refs })
const shape = (start: string, buys: string[], refs: [string, string][], nodes: Record<string, [string, string][]>): HitShape =>
  ({ start, buys, refs, nodes })

describe('eventAt', () => {
  it('node 取 hit 里绑它的那个键(共用一条流时 node_id 是声明在前的兄弟);子段、没被直接绑着的取自己的 node_id', () => {
    const shared = ev('bo', 2, 2)
    const child = ev('step', 3, 4)
    const top = ev('plateau', 0, 5, { step: [child.instance_id] })
    const loose = ev('step', 6, 7)
    const hits: HitDict[] = [{ hit_id: 'h', start_idx: 0, end_idx: 5, children: [],
                               node_index: { plateau: top.instance_id, bo2: shared.instance_id } } as HitDict]
    const events = [shared, child, top, loose]
    expect(eventAt(hits, events, D, shared.instance_id, 'step'))
      .toEqual({ node: 'bo2', span: ['2025-01-06', '2025-01-06'], refs: [] })
    expect(eventAt(hits, events, D, child.instance_id, 'step')?.node).toBe('step')
    // refs:和它共用 K 线的基准 node 事件(这里基准 node 就是 step,它自己也算)
    expect(eventAt(hits, events, D, loose.instance_id, 'step'))
      .toEqual({ node: 'step', span: ['2025-01-10', '2025-01-13'], refs: [['2025-01-10', '2025-01-13']] })
    expect(eventAt(hits, events, D, top.instance_id, 'step')?.refs).toEqual([['2025-01-07', '2025-01-08']])
    expect(eventAt(hits, events, D, top.instance_id, null)?.refs).toEqual([])
    expect(eventAt(hits, events, D, 'nope', 'step')).toBeNull()
  })
})

describe('选中的事件当作这一处时的块', () => {
  // 一个 hit 里有三个 bo(点事件)、一段 step;另一个 hit 也有第二个 bo
  const h1 = shape('2025-01-02', ['2025-01-09'], [['2025-01-07', '2025-01-08']], {
    bo: [['2025-01-02', '2025-01-02'], ['2025-01-03', '2025-01-03'], ['2025-01-06', '2025-01-06']],
    step: [['2025-01-07', '2025-01-08']],
  })
  const h2 = shape('2025-01-03', ['2025-01-10'], [['2025-01-07', '2025-01-08']], {
    bo: [['2025-01-03', '2025-01-03']], step: [['2025-01-07', '2025-01-09']],
  })
  const shapes = [h1, h2]

  it('只留含它的那一组;绑着它的 hit 里同一个 node 的别的事件不算;ref 取那一组的 hit 的基准 event 起止', () => {
    const place = eventPlace(shapes, [], { node: 'bo', span: ['2025-01-03', '2025-01-03'], refs: [] })
    expect(place).toMatchObject({ start: '2025-01-09', end: '2025-01-10' })
    expect(headBlock(shapes, place, 'bo', null, 'v2')).toEqual(
      { node: 'bo', seen: [['2025-01-03', '2025-01-03']], ver: 'v2', ref: ['2025-01-07', '2025-01-08'], seen_from: 'hit' })
  })

  it('见到的段只从绑着它的 hit 取:只绑在一个 hit 里的段,别的 hit 里和它相交的段不算进来', () => {
    const both = eventPlace(shapes, [], { node: 'step', span: ['2025-01-07', '2025-01-08'], refs: [] })
    expect(headBlock(shapes, both, 'step', null, 'v2').seen).toEqual([['2025-01-07', '2025-01-08']])
    const one = eventPlace(shapes, [], { node: 'step', span: ['2025-01-07', '2025-01-09'], refs: [] })
    expect(headBlock(shapes, one, 'step', null, 'v2').seen).toEqual([['2025-01-07', '2025-01-09']])
  })

  it('hit 不绑它时退到绑着它的候选;都不绑时组是它自己,ref 取和它共用 K 线的基准 node 事件,没有就不带', () => {
    const cand = shape('2025-01-02', ['2025-01-13'], [['2025-01-10', '2025-01-10']], { plat: [['2025-01-09', '2025-01-13']] })
    const ev1 = { node: 'plat', span: ['2025-01-09', '2025-01-13'] as [string, string], refs: [] }
    expect(headBlock(shapes, eventPlace(shapes, [cand], ev1), 'plat', null, 'v2', 0, { candidates: [cand] })).toEqual(
      { node: 'plat', seen: [['2025-01-09', '2025-01-13']], ver: 'v2', ref: ['2025-01-10', '2025-01-10'], seen_from: 'candidate' })
    const lone = { node: 'plat', span: ['2025-01-02', '2025-01-03'] as [string, string], refs: [['2025-01-03', '2025-01-06']] as [string, string][] }
    expect(headBlock(shapes, eventPlace(shapes, [], lone), 'plat', null, 'v2')).toEqual(
      { node: 'plat', seen: [['2025-01-02', '2025-01-03']], ver: 'v2', ref: ['2025-01-03', '2025-01-06'] })
    expect(headBlock(shapes, eventPlace(shapes, [], { ...lone, refs: [] }), 'plat', null, 'v2')).toEqual(
      { node: 'plat', seen: [['2025-01-02', '2025-01-03']], ver: 'v2' })
  })

  it('从单股预览的结果走一遍:绑着它的 hit 照 hitShapes 取', () => {
    const s = ev('step', 3, 4), b = ev('bo', 1, 1)
    const p = ev('plateau', 0, 5, { step: [s.instance_id], bo: [b.instance_id] })
    const hits: HitDict[] = [{ hit_id: 'h', start_idx: 0, end_idx: 5, children: [], node_index: { plateau: p.instance_id } } as HitDict]
    const sh = hitShapes(hits, [s, b, p], 'plateau', D, 'step')
    const at = eventAt(hits, [s, b, p], D, b.instance_id, 'step')!
    expect(headBlock(sh, eventPlace(sh, [], at), at.node, null, 'v1')).toEqual(
      { node: 'bo', seen: [['2025-01-03', '2025-01-03']], ver: 'v1', ref: ['2025-01-07', '2025-01-08'], seen_from: 'hit' })
  })
})
