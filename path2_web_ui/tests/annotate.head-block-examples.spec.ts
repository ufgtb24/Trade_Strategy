// 行首挂的 node 的块字段取法:前端 annotate/lineHeads.ts(hitShapes、candidateShapes 把单股预览结果换成每个 hit、
// 每个没成买点的候选的四样,headBlock / blockGroups 取块,含见到的段的三级退路)逐例通过共用的带答案例子文件
// tests/path2_web/fixtures/head_block_examples.json(唯一的事实来源,不另抄答案;后端那一半——同一份例子经
// app_buys(nodes=True)、candidate_buys 换出的四样——见 tests/path2_web/test_head_block_examples.py)。
// 另测块上显示的日期(blockDates)、买点 node 的名字(buyNodeOf)。
import { describe, it, expect } from 'vitest'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import {
  blockDates, blockGroups, buyNodeOf, candidateShapes, headBlock, hitShapes, placeShapes,
} from '../src/annotate/lineHeads'
import type { EventDict, HitDict } from '../src/types'

const FILE = resolve(__dirname, '../../tests/path2_web/fixtures/head_block_examples.json')
const doc = JSON.parse(readFileSync(FILE, 'utf8'))
const days: string[] = doc.days
const events = doc.analysis.events as EventDict[]
const hits = doc.analysis.hits as HitDict[]

describe('head_block_examples.json:每个 hit 的四样(适配层,同后端 app_buys(nodes=True))', () => {
  const shapes = hitShapes(hits, events, doc.end_node, days, doc.reference)
  for (const [hid, want] of Object.entries(doc.hit_shapes as Record<string, unknown>)) {
    it(hid, () => {
      const i = hits.findIndex(h => h.hit_id === hid)
      expect(i).toBeGreaterThanOrEqual(0)
      expect(shapes[i]).toEqual(want)
    })
  }
})

describe('head_block_examples.json:每个候选的四样(适配层,同后端 candidate_buys)', () => {
  const cands = candidateShapes(hits, events, doc.end_node, days, doc.reference)
  it('候选是没被 hit 绑着的复合事件,按事件的先后', () => {
    expect(cands).toEqual(Object.values(doc.cand_shapes))
  })
})

describe('head_block_examples.json:块字段', () => {
  for (const c of doc.cases as any[]) {
    it(c.name, () => {
      const ref = 'declared' in c ? c.declared : doc.reference
      const shapes = hitShapes(hits, events, doc.end_node, days, ref)
      const fallback = { candidates: candidateShapes(hits, events, doc.end_node, days, ref), old: c.old ?? null }
      expect(headBlock(shapes, c.place, c.node, c.stored, 'v1', 0, fallback)).toEqual({ ver: 'v1', ...c.expect })
      expect(blockGroups(shapes, c.place, c.node, c.stored, fallback).groups).toHaveLength(c.groups)
    })
  }
  it('没给退路时只看当前版的 hit:这一处不买就是空白', () => {
    const shapes = hitShapes(hits, events, doc.end_node, days, doc.reference)
    const c = (doc.cases as any[]).find(x => x.expect.seen_from === 'candidate')
    expect(headBlock(shapes, c.place, c.node, c.stored, 'v1')).toEqual({ node: c.node, seen: [], ver: 'v1', ref: c.stored[0] })
  })
  it('一段基准 event 起止都没存时:候选只照 hit 的先后排(不先排退出来带 ref 的);写反馈那一版存下的基准 event 起止不退 ref', () => {
    const cand = (buy: string, x: [string, string], refs: [string, string][]) =>
      ({ start: '2025-03-03', buys: [buy], refs, nodes: { x: [x] } })
    const a = cand('2025-03-10', ['2025-03-04', '2025-03-05'], [])                         // 买点日早、没有基准 node 的事件
    const b = cand('2025-03-11', ['2025-03-07', '2025-03-07'], [['2025-03-06', '2025-03-06']])
    const place = { target: 'range' as const, start: '2025-03-10', end: '2025-03-11' }
    expect(headBlock([], place, 'x', null, 'v1', 0, { candidates: [a, b] }))
      .toEqual({ node: 'x', seen: [['2025-03-04', '2025-03-05']], ver: 'v1', seen_from: 'candidate' })
    expect(headBlock([], place, 'x', [['2025-03-06', '2025-03-06']], 'v1', 0, { candidates: [a, b] }))
      .toEqual({ node: 'x', seen: [['2025-03-07', '2025-03-07']], ver: 'v1', ref: ['2025-03-06', '2025-03-06'], seen_from: 'candidate' })
    const old = { ver: 'v0', reference: { node: 'x', spans: [['2025-03-04', '2025-03-05']] as [string, string][] } }
    expect(headBlock([], { target: 'point', start: '2025-03-12', end: '2025-03-12' }, 'x', null, 'v1', 0, { old }))
      .toEqual({ node: 'x', seen: [['2025-03-04', '2025-03-05']], ver: 'v0', seen_from: 'old' })
  })
  it('键序同存储(node、seen、ver、ref、seen_from)', () => {
    const shapes = hitShapes(hits, events, doc.end_node, days, doc.reference)
    const c = (doc.cases as any[]).find(x => x.expect.ref)
    expect(Object.keys(headBlock(shapes, c.place, c.node, c.stored, 'v1'))).toEqual(['node', 'seen', 'ver', 'ref', 'seen_from'])
  })
  it('这一处:整族取起点等于族起点的 hit;一天、一段取买点日落在范围里的', () => {
    const shapes = hitShapes(hits, events, doc.end_node, days, doc.reference)
    const ids = (xs: typeof shapes) => xs.map(s => hits[shapes.indexOf(s)].hit_id)
    expect(ids(placeShapes(shapes, { target: 'family', start: '2025-01-28', end: '2025-01-29', family_start: '2025-01-17' })))
      .toEqual(['B18', 'B19'])
    expect(ids(placeShapes(shapes, { target: 'range', start: '2025-01-28', end: '2025-01-29' }))).toEqual(['B18', 'B19', 'C19'])
    expect(placeShapes(shapes, { target: 'family', start: '2025-01-28', end: '2025-01-29' })).toEqual([])
  })
})

describe('买点 node 的名字', () => {
  const topo = (nodes: any[]) => ({ nodes, edges: [] }) as any
  it('不带槽:就是它;带槽:拓扑里被这个父的这个槽引用的 node(槽名可以不同于 node 名)', () => {
    expect(buyNodeOf(null, 'tb')).toBe('tb')
    const t = topo([{ node_id: 'tb', where_rules: [] },
                    { node_id: 'tb_seg', where_rules: [], parent_refs: [['tb', 'segments']] }])
    expect(buyNodeOf(t, 'tb.segments')).toBe('tb_seg')
    expect(buyNodeOf(topo([{ node_id: 'seg', where_rules: [], produced_by: 'tb', child_slot: 'segments' }]), 'tb.segments'))
      .toBe('seg')
  })
  it('拓扑里找不到时取槽名;没有 end_node 为 null', () => {
    expect(buyNodeOf(topo([]), 'plateau.today')).toBe('today')
    expect(buyNodeOf(null, null)).toBeNull()
  })
})

describe('块上显示的日期', () => {
  it('一段:起→止(MM-DD);同一天写一个日期;没有段为 null', () => {
    expect(blockDates([['2025-01-08', '2025-01-10']])).toBe('01-08→01-10')
    expect(blockDates([['2025-01-29', '2025-01-29']])).toBe('01-29')
    expect(blockDates([])).toBeNull()
  })
  it('各段一头不同(开口)写 …;两头都不同两头都写 …', () => {
    expect(blockDates([['2025-01-13', '2025-01-13'], ['2025-01-13', '2025-01-14']])).toBe('01-13→…')
    expect(blockDates([['2025-01-08', '2025-01-13'], ['2025-01-10', '2025-01-13']])).toBe('…→01-13')
    expect(blockDates([['2025-01-13', '2025-01-13'], ['2025-01-14', '2025-01-15']])).toBe('…→…')
  })
  it('同一个 MM-DD 跨了年不算同一天', () => {
    expect(blockDates([['2024-03-04', '2025-03-04']])).toBe('03-04→03-04')
  })
})
