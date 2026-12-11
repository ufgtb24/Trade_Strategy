// 副图族行:computeEventData 产的族底线 / 记号 / 高亮 / 当前日,以及族底线与当前日竖线的渲染。
import { describe, it, expect } from 'vitest'
import {
  buildMainOption, buildSubOption, computeEventData, makeRenderBracketLine, makeRenderFamilyLine, renderCursor, SELECTION_SERIES,
} from '../src/render/chart'
import { NO_HIGHLIGHT, type Highlight } from '../src/render/selHighlight'
import { computeSubGeometry, TIER_H } from '../src/render/subGeometry'
import type { EventDict, HitDict, Tier } from '../src/types'

const ev = (node: string, s: number, e: number, k = 0): EventDict =>
  ({ instance_id: `${node}@${s}-${e}#${k}`, node_id: node, instance_idx: k, start_idx: s, end_idx: e })
const bars = Array.from({ length: 12 }, (_, i) =>
  ({ date: `2025-01-${String(i + 2).padStart(2, '0')}`, o: 1, h: 1, l: 1, c: 1, v: 1, rv: 1 }))

function input(tiers: Record<string, Tier>, extra: any = {}): any {
  return {
    topology: { nodes: [{ node_id: 'p', where_rules: [] }], edges: [] },
    isolatedNodeIds: new Set(), tagList: ['p'], level: 'detected', nodeColors: { p: '#1a80ba' },
    eventTier: (e: EventDict) => tiers[e.instance_id] ?? 'detected', nodeOfEventByBand: (e: EventDict) => e.node_id,
    bandKeyOf: (e: EventDict) => e.node_id, tagToNodes: { p: ['p'] }, ...extra,
  }
}

const fam = [ev('p', 0, 3), ev('p', 0, 4), ev('p', 0, 4, 1), ev('p', 0, 7)]
const single = ev('p', 5, 6)
const TIERS: Record<string, Tier> = { 'p@0-4#1': 'in_hit', 'p@0-7#0': 'qualified' }

describe('computeEventData · 族行', () => {
  it('多成员族:一条底线 + 每个不同终点一格(高度按档位);单成员族:一根整条、底线不画', () => {
    const b = computeEventData(bars, [...fam, single], [], input(TIERS))
    const lines = b.familyLineData.map((d: any) => [d.family_key, d.value[0], d.value[1], d.multi])
    expect(lines).toEqual([['p@0', 0, 7, true], ['p@5', 5, 6, false]])
    const marks = b.intervalData.map((d: any) => [d.mark_kind, d.value[0], d.value[1], d.value[5], d.member_ids.length])
    expect(marks).toEqual([
      ['cell', 3, 3, TIER_H.detected, 1],
      ['cell', 4, 4, TIER_H.in_hit, 2],        // 同一格两个成员,取深的档
      ['cell', 7, 7, TIER_H.qualified, 1],
      ['bar', 5, 6, TIER_H.detected, 1],
    ])
    // 两个族起点不同、跨度重叠 → 不同 lane
    expect(b.familyLineData[0].value[2]).not.toBe(b.familyLineData[1].value[2])
    // 悬停:两个成员的格逐行 events j/m;一个成员的格不写
    expect(b.intervalData[1].stack).toHaveLength(2)
    expect(b.intervalData[1].stack[0]).toMatch(/^events 1\/2\b/)
    expect(b.intervalData[1].stack[1]).toMatch(/^events 2\/2\b/)
    expect(b.intervalData[0].stack).toBeUndefined()
  })

  it('档位开到 in_hit:族只剩一个成员,画成整条 [族起点, 它的终点],被筛掉的成员不留空格', () => {
    const b = computeEventData(bars, fam, [], input(TIERS, { level: 'in_hit' }))
    expect(b.familyLineData.map((d: any) => [d.value[0], d.value[1], d.multi])).toEqual([[0, 4, false]])
    expect(b.intervalData.map((d: any) => [d.mark_kind, d.value[0], d.value[1]])).toEqual([['bar', 0, 4]])
  })

  it('扫描窗末拆段:底线拆成窗内 / 窗后两段;格整格判,窗后的格画成 detected 灰', () => {
    const b = computeEventData(bars, fam, [], input(TIERS, { strictWindow: { startIdx: 0, endIdx: 5 } }))
    expect(b.familyLineData.map((d: any) => [d.value[0], d.value[1], d.afterWindow])).toEqual([[0, 5, false], [6, 7, true]])
    const last = b.intervalData.find((d: any) => d.value[0] === 7)
    expect(last.itemStyle.color).toBe('#b4bac2')
  })

  it('画淡:族行里一个照常的成员都没有时族底线淡;当前日在 K 线范围内才出竖线', () => {
    const highlight: Highlight = { ...NO_HIGHLIGHT, dimApp: true, appEvents: new Set(['p@5-6#0']) }
    const b = computeEventData(bars, [...fam, single], [], input(TIERS, { highlight, currentDay: 6 }))
    expect(b.familyLineData.map((d: any) => d.dim)).toEqual([true, false])
    expect(b.cursorData).toEqual([{ value: [6] }])
    expect(computeEventData(bars, fam, [], input(TIERS, { currentDay: 99 })).cursorData).toEqual([])
    expect(computeEventData(bars, fam, [], input(TIERS)).cursorData).toEqual([])
  })

  it('选中一个成员:只框它那一格(粗框;不再画跨度空心框);外层的成员只在它自己那一格底下画底线(不横跨起止)', () => {
    const focus: Highlight = { ...NO_HIGHLIGHT, focus: { kind: 'event', instanceId: 'p@0-4#1' } }
    const b = computeEventData(bars, fam, [], input(TIERS, { highlight: focus }))
    expect(b.frameData.map((d: any) => [d.kind, d.shape, d.value[0], d.value[1]])).toEqual([['frame', 'mark', 4, 4]])
    const outer: Highlight = { ...NO_HIGHLIGHT, under: { ...NO_HIGHLIGHT.under, events: new Set(['p@0-7#0']) } }
    const c = computeEventData(bars, fam, [], input(TIERS, { highlight: outer }))
    // 格只画在终点那天:底线和粗框同一个范围,不伸到同一行别的格下面
    expect(c.frameData.map((d: any) => [d.kind, d.value[0], d.value[1]])).toEqual([['under', 7, 7]])
  })

  it('bracket:同起点的 hit 折成一族,每个终点一格;外层的一族在 selection 数据里出整行底线', () => {
    const hits: HitDict[] = [
      { hit_id: 'h0', start_idx: 0, end_idx: 4, node_index: { p: 'p@0-4#1' }, children: ['p@0-4#1'] },
      { hit_id: 'h1', start_idx: 0, end_idx: 7, node_index: { p: 'p@0-7#0' }, children: ['p@0-7#0'] },
    ]
    const highlight: Highlight = { ...NO_HIGHLIGHT, under: { ...NO_HIGHLIGHT.under, families: new Set(['hits@0']) } }
    const b = computeEventData(bars, fam, hits, input(TIERS, { highlight, endNode: 'p' }))
    expect(b.bracketLineData.map((d: any) => [d.family_key, d.multi, d.dim])).toEqual([['hits@0', true, false]])
    expect(b.frameData.filter((d: any) => d.kind === 'under').map((d: any) => [d.target, d.value]))
      .toEqual([['hits', [0, 7, 0]]])
    expect(b.bracketData.filter((d: any) => d.kind === 'mark').map((d: any) => [d.value[0], d.hit_ids]))
      .toEqual([[4, ['h0']], [7, ['h1']]])
    // 买点 node 是 p 本身:它跨度里的每一根都是买入日,每个 ▼ 带买在这天的 hit
    const buys = b.bracketData.filter((d: any) => d.kind === 'buy')
    expect(buys.map((d: any) => d.buy_day)).toEqual([0, 1, 2, 3, 4, 5, 6, 7])
    expect(buys[4].hit_ids).toEqual(['h0', 'h1'])
    expect(buys[7].hit_ids).toEqual(['h1'])
  })

  it('副图不再有 tier-tags 系列;族底线、当前日竖线挂上;当前日竖线画在最上层', () => {
    const inp = input(TIERS, { currentDay: 4 })
    const b = computeEventData(bars, [...fam, single], [], inp)
    const geom = computeSubGeometry({ bracketLaneCount: 0, bandLaneCounts: [2] })
    const sub: any = buildSubOption(bars, b, geom, inp, 800)
    const names = sub.series.map((s: any) => s.name)
    expect(names).not.toContain('tier-tags')
    expect(names).toEqual(expect.arrayContaining(['family-lines', 'intervals', 'current-day']))
    const zOf = (n: string) => sub.series.find((s: any) => s.name === n).z
    expect(zOf(SELECTION_SERIES)).toBeGreaterThan(zOf('current-day'))   // 粗框、底线、个数压在竖线上面
    expect(zOf('family-lines')).toBeLessThan(zOf('intervals'))
    // 当前日竖线在最下层:任何一个记号系列都压在它上面,它只在行底色(graphic z:1)上面
    expect(sub.series.filter((s: any) => s.name !== 'current-day').every((s: any) => (s.z ?? 2) > zOf('current-day'))).toBe(true)
    expect(zOf('current-day')).toBeGreaterThan(1)
    // 界面固定文字一律黑色:band 表头
    const texts = (sub.graphic?.[0]?.elements ?? sub.graphic ?? []).filter((e: any) => e.type === 'text')
    expect(texts.length).toBeGreaterThan(0)
    expect(texts.every((e: any) => e.style.fill === '#000000')).toBe(true)
    const main: any = buildMainOption(bars, b, inp)
    expect(main.series.filter((s: any) => String(s.name).startsWith('current-day')).map((s: any) => s.data))
      .toEqual([[{ value: [4] }], [{ value: [4] }]])
    // 主图的竖线也在最下层:K 线、成交量柱、价格标记都压在它上面
    const mainZ = (n: string) => main.series.find((s: any) => s.name === n)?.z ?? 2
    for (const n of ['kline', 'price-points']) expect(mainZ(n)).toBeGreaterThan(mainZ('current-day'))
    expect(mainZ('current-day')).toBe(0)
  })

  it('族底线的摘要框按屏幕位置翻转:靠近屏幕底边时翻到鼠标上方,和记号的提示框同一套定位', () => {
    const inp = input(TIERS, { hitLabel: () => null })
    const b = computeEventData(bars, [...fam, single], [], inp)
    const geom = computeSubGeometry({ bracketLaneCount: 0, bandLaneCounts: [2] })
    // 副图画布顶边离屏幕底(window.innerHeight)100 像素:鼠标停在画布内 y=60 处,摘要框高 148,照默认放在鼠标下方会出屏
    const chartTop = window.innerHeight - 100
    const el = { getBoundingClientRect: () => ({ left: 0, top: chartTop }) } as unknown as HTMLElement
    const sub: any = buildSubOption(bars, b, geom, inp, 800, { getChartEl: () => el })
    const tipOf = (n: string) => sub.series.find((s: any) => s.name === n).tooltip
    const family = tipOf('family-lines')
    // confine 开着 ECharts 会把定位结果再钳回副图画布,翻转就白做了
    expect(family.confine).toBe(false)
    expect(family.position).toBe(tipOf('intervals').position)
    const [, y] = family.position([100, 60], null, null, null, { contentSize: [200, 148], viewSize: [800, 200] })
    expect(chartTop + y + 148).toBeLessThanOrEqual(window.innerHeight)
    expect(chartTop + y + 148).toBeLessThanOrEqual(chartTop + 60)   // 整个在鼠标上方
  })
})

describe('族底线与当前日竖线的渲染', () => {
  const api = {
    value: (i: number) => [2, 6, 0, 0][i] ?? 0,
    coord: ([x]: number[]) => [x * 10, 0],
    size: () => [10, 0],
  }
  const geom = [{ top: 20, h: 40, laneCount: 1 }]

  it('多成员族画中性底线;画淡时只降不透明度;单成员只有透明的悬停区(外层底线在 selection 系列)', () => {
    const one = makeRenderFamilyLine([{ multi: true }], geom as any)({ dataIndex: 0 }, api) as any
    expect(one.children).toHaveLength(2)
    expect(one.children[1].style.fill).toBe('#6b7280')
    expect(one.children[1].style.opacity).toBeUndefined()
    const dim = makeRenderFamilyLine([{ multi: true, dim: true }], geom as any)({ dataIndex: 0 }, api) as any
    expect(dim.children[1].style).toMatchObject({ fill: '#6b7280', opacity: 0.5 })
    expect(dim.children[0].style.opacity).toBeUndefined()   // 悬停区不淡
    const lone = makeRenderFamilyLine([{ multi: false }], geom as any)({ dataIndex: 0 }, api) as any
    expect(lone.children).toHaveLength(1)
  })

  it('族底线含族起点的那一段在起点画竖头(和底线同色、比底线高);跨过扫描末日的后一段不画', () => {
    const head = makeRenderFamilyLine([{ multi: true, head: true }], geom as any)({ dataIndex: 0 }, api) as any
    const [, line, tick] = head.children
    expect(tick.style.fill).toBe(line.style.fill)
    expect(tick.shape.x).toBe(line.shape.x)
    expect(tick.shape.height).toBeGreaterThan(line.shape.height)
    expect(tick.shape.y + tick.shape.height).toBe(line.shape.y + line.shape.height)
    const tail = makeRenderFamilyLine([{ multi: true, head: false }], geom as any)({ dataIndex: 0 }, api) as any
    expect(tail.children).toHaveLength(2)
  })

  it('bracket 族底线:每一族都画中性底线(只有一次 hit 也画,bracket 一律梳子);画淡只降不透明度;行尾不写族序号', () => {
    const api = { value: (i: number) => [2, 6, 0, 2][i] ?? 0, coord: ([x]: number[]) => [x * 10, 0], size: () => [10, 0] }
    const g = makeRenderBracketLine([{ multi: true }])({ dataIndex: 0 }, api) as any
    expect(g.children.filter((c: any) => c.type === 'rect')).toHaveLength(2)   // 底线 + 起点竖头
    expect(g.children.some((c: any) => c.type === 'text')).toBe(false)
    const dim = makeRenderBracketLine([{ multi: true, dim: true }])({ dataIndex: 0 }, api) as any
    expect(dim.children.every((c: any) => c.style.opacity === 0.5)).toBe(true)
    const lone = makeRenderBracketLine([{ multi: false }])({ dataIndex: 0 }, api) as any
    expect(lone.children).toHaveLength(2)
    expect(lone.children.every((c: any) => c.style.fill === '#6b7280')).toBe(true)
  })

  it('当前日竖线:白边在下、深色细线在上,贯穿 grid 全高', () => {
    const cur = renderCursor({ coordSys: { x: 0, y: 5, width: 200, height: 90 } },
                             { value: () => 4, coord: ([x]: number[]) => [x * 10, 0] }) as any
    const [halo, core] = cur.children
    expect(halo.style.stroke).toBe('#ffffff')
    expect(core.style.stroke).toBe('#1e293b')
    expect(core.shape.y1).toBe(5)
    expect(core.shape.y2).toBe(95)
  })
})
