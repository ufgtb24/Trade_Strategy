// 行首挂的 node 的块字段取法:前端 annotate/lineHeads.ts(hitShapes 把单股预览结果换成每个 hit 的四样,
// headBlock / eventGroups 取块)逐例通过共用的带答案例子文件 tests/path2_web/fixtures/head_block_examples.json
// (唯一的事实来源,不另抄答案;后端那一半——同一份例子经 app_buys(nodes=True) 换出的四样——见
// tests/path2_web/test_head_block_examples.py)。另测块上显示的日期(blockDates)。
import { describe, it, expect } from 'vitest'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { blockDates, eventGroups, headBlock, hitShapes, placeShapes } from '../src/annotate/lineHeads'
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

describe('head_block_examples.json:块字段', () => {
  for (const c of doc.cases as any[]) {
    it(c.name, () => {
      const ref = 'declared' in c ? c.declared : doc.reference
      const shapes = hitShapes(hits, events, doc.end_node, days, ref)
      expect(headBlock(shapes, c.place, c.node, c.stored, 'v1')).toEqual({ ...c.expect, ver: 'v1' })
      expect(eventGroups(shapes, c.place, c.node, c.stored)).toHaveLength(c.groups)
    })
  }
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
