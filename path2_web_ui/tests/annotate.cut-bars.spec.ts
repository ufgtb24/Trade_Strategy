// 副图 band 上的横杠(annotate/cutBars.ts、render/cutBars.ts;原子反馈 spec 第 2 节「图上」):正在编辑的草稿各行
// 行首的块 → 实线横杠(说过的那一头加粗、没动的那一头取见到的段的外包络、否认带 deny、补认的日期另画一条、日期收起的
// 不画、当前行拨得动的块能拖、几处一模一样的只画一条);存下的、不在编辑的切法记录 → 虚线;排到各自 node 的 band 上、
// 同一条 band 上交叠的错行、落不到 band 上的丢掉。
import { describe, it, expect } from 'vitest'
import { headBars, storedBars, type CutBar } from '../src/annotate/cutBars'
import type { EndView, HeadView } from '../src/annotate/headCuts'
import type { AnnCut, AnnLineNode } from '../src/annotate/model'
import {
  CUT_BAR_ROW_H, CUT_BAR_SERIES, CUT_BAR_TOP, CUT_GRAB_PX, cutBarEnds, cutBarY, cutBarsSeries, cutEndHit, cutEndIndex,
  placeCutBars,
} from '../src/render/cutBars'
import { MARK_HALF_W } from '../src/render/subGeometry'

const DATES = ['2025-01-02', '2025-01-03', '2025-01-06', '2025-01-07', '2025-01-08', '2025-01-09', '2025-01-10']
const blk = (node: string, seen: [string, string][], extra: Partial<AnnLineNode> = {}): AnnLineNode =>
  ({ node, seen, ver: 'v1', ...extra })
const end = (day: string | null, state: EndView['state'], app: string): EndView => ({ day, state, app })
const view = (start: EndView | null, e: EndView | null, extra: Partial<HeadView> = {}): HeadView => ({
  dialable: true, point: false, start, end: e, groups: 1, group: 0, tag: null, buy: false, from: 'hit', deny: false,
  add: { on: false, start: null, end: null, waiting: false }, editable: true, toStretch: null, ...extra,
})
const bar = (b: Partial<CutBar>): CutBar =>
  ({ node: 'step', start: '', end: '', startStated: false, endStated: false, mark: null, dashed: false, drag: null, ...b })

describe('headBars:正在编辑的草稿', () => {
  it('没动的两头取见到的段(开口那一头取外包络);说过的那一头(拨过、认可)取说过的日子、加粗;当前行拨得动的能拖', () => {
    const lines = [
      { nodes: [blk('step', [['2025-01-06', '2025-01-08']])] },
      { nodes: [blk('new_plat', [['2025-01-08', '2025-01-09'], ['2025-01-08', '2025-01-10']])] },
    ]
    const heads = [
      [view(end('2025-01-03', 'moved', '2025-01-06'), end('2025-01-08', 'agree', '2025-01-08'))],
      [view(end('2025-01-08', 'app', '2025-01-08'), end(null, 'app', '2025-01-09'))],
    ]
    expect(headBars(lines, heads, 1)).toEqual([
      bar({ start: '2025-01-03', end: '2025-01-08', startStated: true, endStated: true }),
      bar({ node: 'new_plat', start: '2025-01-08', end: '2025-01-10', drag: { line: 1, block: 0, point: false } }),
    ])
  })

  it('点事件只有一个日子;否认着的照见到的段、带 deny、端头不加粗;补认带了日期的另画一条带 add;没有事件的不画;收起日期(dates)的照画', () => {
    const lines = [{ nodes: [
      blk('bo', [['2025-01-07', '2025-01-07']]),
      blk('step', [['2025-01-06', '2025-01-08']]),
      blk('plat', [['2025-01-02', '2025-01-03']], { show: false }),
      blk('none_node', []),
    ] }]
    const heads = [[
      view(end('2025-01-09', 'moved', '2025-01-07'), end('2025-01-09', 'moved', '2025-01-07'), { point: true }),
      view(end('2025-01-06', 'app', '2025-01-06'), end('2025-01-08', 'app', '2025-01-08'),
           { deny: true, dialable: false, add: { on: true, start: '2025-01-09', end: '2025-01-10', waiting: false } }),
      view(end('2025-01-02', 'app', '2025-01-02'), end('2025-01-03', 'app', '2025-01-03')),
      view(null, null, { deny: null }),
    ]]
    expect(headBars(lines, heads, 0)).toEqual([
      bar({ node: 'bo', start: '2025-01-09', end: '2025-01-09', startStated: true, endStated: true,
            drag: { line: 0, block: 0, point: true } }),
      bar({ start: '2025-01-06', end: '2025-01-08', mark: 'deny' }),
      bar({ start: '2025-01-09', end: '2025-01-10', mark: 'add' }),
      bar({ node: 'plat', start: '2025-01-02', end: '2025-01-03', drag: { line: 0, block: 2, point: false } }),
    ])
  })

  it('几行里画出来一模一样的(同一份切法显示在几行)只画一条,拖得动的那条留下', () => {
    const b = blk('step', [['2025-01-06', '2025-01-08']])
    const h = view(end('2025-01-07', 'moved', '2025-01-06'), end('2025-01-08', 'app', '2025-01-08'))
    expect(headBars([{ nodes: [b] }, { nodes: [b] }], [[h], [h]], 1)).toEqual([
      bar({ start: '2025-01-07', end: '2025-01-08', startStated: true, drag: { line: 1, block: 0, point: false } }),
    ])
  })
})

describe('storedBars:存下的、不在编辑的切法记录', () => {
  const cut = (id: string, c: Partial<AnnCut>): AnnCut =>
    ({ id, pattern: 'p', app_id: 'a', app_ver: 'v1', node: 'step', seen: [['2025-01-06', '2025-01-08']], ...c })
  it('虚线;起止照用户那段,说过的那一头加粗;否认照见到的段带 deny;补认照日期带 add,不带日期的不画;held 里的不画', () => {
    const cuts = [
      cut('c1', { end: '2025-01-09' }),
      cut('c2', { node: 'plat', deny: true }),
      cut('c3', { seen: [], add: true, start: '2025-01-02', end: '2025-01-03' }),
      cut('c4', { seen: [], add: true }),
      cut('c5', { node: 'x', start: '2025-01-07' }),
    ]
    expect(storedBars(cuts, new Set(['c5']))).toEqual([
      bar({ start: '2025-01-06', end: '2025-01-09', endStated: true, dashed: true }),
      bar({ node: 'plat', start: '2025-01-06', end: '2025-01-08', mark: 'deny', dashed: true }),
      bar({ start: '2025-01-02', end: '2025-01-03', mark: 'add', dashed: true }),
    ])
  })
})

describe('排到 band 上', () => {
  const bandOf = (n: string) => ({ step: 0, plat: 1 } as Record<string, number>)[n] ?? -1
  it('落不到 band 上的、整条在图外、起点晚于终点的丢掉;同一条 band 上交叠的错行,不同 band 各排各的', () => {
    const placed = placeCutBars(DATES, [
      bar({ start: '2025-01-03', end: '2025-01-07' }),
      bar({ start: '2025-01-06', end: '2025-01-09', dashed: true }),
      bar({ start: '2025-01-09', end: '2025-01-10' }),
      bar({ node: 'plat', start: '2025-01-03', end: '2025-01-07' }),
      bar({ node: 'nowhere', start: '2025-01-03', end: '2025-01-07' }),
      bar({ start: '2025-02-03', end: '2025-02-05' }),
      bar({ start: '2025-01-08', end: '2025-01-06' }),
    ], bandOf)
    expect(placed.map(p => [p.bar.node, p.s, p.e, p.band, p.row])).toEqual([
      ['step', 1, 3, 0, 0], ['step', 2, 5, 0, 1], ['step', 5, 6, 0, 0], ['plat', 1, 3, 1, 0],
    ])
  })
  it('横杠中线在 band 顶往下 CUT_BAR_TOP,错一行再往下 CUT_BAR_ROW_H;两头和事件记号一样宽', () => {
    const geom = [{ top: 100, h: 20, laneCount: 1 }, { top: 120, h: 20, laneCount: 1 }]
    expect(cutBarY(geom, { band: 1, row: 1 })).toBe(120 + CUT_BAR_TOP + CUT_BAR_ROW_H)
    expect(cutBarY(geom, { band: 2, row: 0 })).toBeNull()
    expect(cutBarEnds({ s: 2, e: 4 }, i => i * 10, 10)).toEqual({ x0: 20 - MARK_HALF_W * 10, x1: 40 + MARK_HALF_W * 10 })
    const s: any = cutBarsSeries(placeCutBars(DATES, [bar({ start: '2025-01-03', end: '2025-01-07' })], bandOf), geom)
    expect(s.name).toBe(CUT_BAR_SERIES)
    expect(s.data).toEqual([[1, 3]])
    expect(s.silent).toBe(true)
  })
})

describe('按住哪个端头、拖到哪根 K 线', () => {
  const geom = [{ top: 100, h: 20, laneCount: 1 }]
  const toPx = (i: number) => 100 + i * 10
  const y = 100 + CUT_BAR_TOP
  const placed = placeCutBars(DATES, [
    bar({ start: '2025-01-03', end: '2025-01-07', drag: { line: 0, block: 1, point: false } }),
    bar({ start: '2025-01-09', end: '2025-01-09', drag: { line: 0, block: 2, point: true } }),
    bar({ start: '2025-01-02', end: '2025-01-02', dashed: true }),
  ], () => 0)
  it('端头左右 CUT_GRAB_PX 以内、上下在端头高度里才算;拖不动的(虚线)不算;点事件按的是哪一头照实记', () => {
    // 第一条:起点下标 1,左端头在 110 - 4 = 106;终点下标 3,右端头在 130 + 4 = 134
    expect(cutEndHit(placed, geom, toPx, 10, 106 + CUT_GRAB_PX, y)).toEqual({ line: 0, block: 1, which: 'start' })
    expect(cutEndHit(placed, geom, toPx, 10, 106 + CUT_GRAB_PX + 1, y)).toBeNull()
    expect(cutEndHit(placed, geom, toPx, 10, 134, y + 20)).toBeNull()
    expect(cutEndHit(placed, geom, toPx, 10, 135, y)).toEqual({ line: 0, block: 1, which: 'end' })
    // 点事件:下标 5,两头 146、154;按右边那头记 end(换算日子按右端头算,不会跳一天)
    expect(cutEndHit(placed, geom, toPx, 10, 153, y)).toEqual({ line: 0, block: 2, which: 'end' })
    expect(cutEndHit(placed, geom, toPx, 10, 147, y)).toEqual({ line: 0, block: 2, which: 'start' })
    // 虚线那条(下标 0,两头 96、104)拖不动
    expect(cutEndHit(placed, geom, toPx, 10, 96, y)).toBeNull()
  })
  it('起点端头在 K 线左边、终点端头在右边:按住端头没挪时落回原来那根;夹在图的首尾里', () => {
    // 端头在下标 5 的左边(5 - 0.4)与右边(5 + 0.4)
    expect(cutEndIndex(5 - 0.4, 'start', 7)).toBe(5)
    expect(cutEndIndex(5 + 0.4, 'end', 7)).toBe(5)
    expect(cutEndIndex(5 + 0.4 + 0.6, 'end', 7)).toBe(6)
    expect(cutEndIndex(-3, 'start', 7)).toBe(0)
    expect(cutEndIndex(20, 'end', 7)).toBe(6)
  })
})
