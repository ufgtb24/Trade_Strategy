/**
 * 行首挂的 node 的块字段怎么取(原子反馈 spec 第 2 节「起一行」、第 5 节反馈 lines 里行首挂的 node):
 * 用户在面板里点一个 node 按钮,这个 node 加到一行的行首时,块里存四样——见到的段 seen、取它时的 app 版本 ver、
 * 这一组对应这一处存下的哪段基准 event 起止 ref、见到的段从哪来 seen_from。纯函数,不碰网络和界面;
 * 面板(stores/feedback.ts)在加进来的那一下调它。取法的答案写在前后端共用的例子文件
 * tests/path2_web/fixtures/head_block_examples.json 里:前端单测逐例核这里,后端测试核后端取到的四样与它的一致。
 *
 * 分两层,下层只用后端也给得出的东西:
 * - hitShapes(适配层,只在前端):把单股预览的结果(hit、事件、交易日)换成每个 hit 的四样——起点日期、买点日、
 *   基准 event 起止、各 node 的事件起止。口径同后端 path2_web/app_run.py 的 app_buys(nodes=True):
 *   · 买点日:render/fold.ts 的 buyDaysOf(同后端 _resolve_end_events,买点事件跨度里的每一根);
 *   · 基准 event 起止:hit 绑定的事件和它们的直接子段里 node_id 是基准 node 的(同后端 reference_events,
 *     也同 annotate/feedback.ts 存进反馈 reference 的取法);
 *   · 各 node 的事件:hit 绑定的事件按 node_index 的键归(几个 node 共用一条流时,事件的 node_id 记的是声明在前
 *     的兄弟,键才是它绑的 node),它们的直接子段(只下一级)按子段自己的 node_id 归(同后端 _by_node);
 *   · 起止都换成日期,升序去重;下标超出交易日的丢掉。
 * - placeShapes / eventGroups / headBlock(取法本身,只读上面四样):
 *   · 这一处的 hit:整族的反馈是起点等于族起点的那些 hit(同存 reference 时取的那一族),一天、一段的是买点日
 *     落在 [start, end] 里的那些;
 *   · 事件组:这一处同一个 node 的事件,同一次形状里互相共用 K 线的连成一组。同一次形状 = 两个 hit 的基准
 *     event 起止共用至少一根 K 线(同一个 hit 自然算;哪一边没有基准 event 时不拦,只看共用 K 线)。
 *     所以一族里各段起点相同、终点不同的(开口)是一组;同一天被两次形状买时各是各的组;点事件各天各是一组;
 *   · 每组的 ref:这一处存下的基准 event 起止(反馈的 reference.spans,按存下的先后)里,第一段与这一组的 hit
 *     的基准 event 共用 K 线的(按共用认、不按相等认:存下的是写反馈那一版的起止);没有就不带;
 *   · 组的先后:组里的 hit 在这一处范围 [start, end] 里最早的买点日先(没有的排最后),同一天按见到的段的
 *     起止;默认绑第一组(agent 默认 D4:几个事件组默认绑第一个买点日那次的);
 *   · 块:有组时 {node, seen: 第一组的各段, ver, ref?, seen_from: 'hit'}(行首上用 `×n` 换到第 k 组时取第 k 组);
 *     这一处当前版没有这个 node 的事件时 {node, seen: [], ver}。
 * 只比日期、只读 node 名,不认任何具体事件类型。
 */
import type { EventDict, HitDict } from '../types'
import { buyDaysOf } from '../render/fold'
import type { AnnLineNode, FeedbackTarget } from './model'

/** 一段日期 [起, 止](YYYY-MM-DD,两端都含)。 */
export type Span = [string, string]

/** 取块字段要用的一个 hit 的四样(后端 app_buys(nodes=True) 给得出的:HitBuys 的 buy_days、spans、nodes,加 hit 起点)。 */
export interface HitShape {
  /** hit 的起点日期(认族用) */
  start: string
  /** 买点日,升序去重 */
  buys: string[]
  /** 基准 event 起止,升序去重;没声明基准 node 时为空 */
  refs: Span[]
  /** 各 node 的事件起止 {node: 升序去重的段} */
  nodes: Record<string, Span[]>
}

/** 一处:反馈的 target、起止、族起点(整族才有)。 */
export interface HeadPlace { target: FeedbackTarget; start: string; end: string; family_start?: string }

/** 一个事件组:见到的段(升序去重)、对应的那段存下的基准 event 起止(没有为 undefined)、组里最早的买点日。 */
export interface EventGroup { seen: Span[]; ref?: Span; first: string | null }

const cmpSpan = (a: Span, b: Span): number => (a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : a[1] < b[1] ? -1 : a[1] > b[1] ? 1 : 0)
/** 两段日期有没有共用的 K 线(两端都含) */
export const overlaps = (a: readonly [string, string], b: readonly [string, string]): boolean => a[0] <= b[1] && b[0] <= a[1]

/** 一组段升序去重(拷一份) */
function sortedSpans(spans: Iterable<readonly [string, string]>): Span[] {
  const seen = new Map<string, Span>()
  for (const [a, b] of spans) seen.set(`${a}|${b}`, [a, b])
  return [...seen.values()].sort(cmpSpan)
}

/**
 * 单股预览结果 → 每个 hit 的四样(按 hits 的先后),口径见模块说明。
 * @param refNode mapping 声明的基准 node;没声明为 null(各 hit 的 refs 为空)
 */
export function hitShapes(hits: readonly HitDict[], events: readonly EventDict[], endNode: string | null | undefined,
                          dates: readonly string[], refNode: string | null): HitShape[] {
  const byId = new Map(events.map(e => [e.instance_id, e]))
  const span = (e: EventDict): Span | null => {
    const a = dates[e.start_idx], b = dates[e.end_idx]
    return a !== undefined && b !== undefined ? [a, b] : null
  }
  const childrenOf = (e: EventDict): EventDict[] =>
    Object.values(e.child_refs ?? {}).flatMap(ids => ids.map(id => byId.get(id)).filter((c): c is EventDict => !!c))
  return hits.map((h) => {
    const bound = Object.entries(h.node_index ?? {})
      .map(([key, iid]) => [key, byId.get(iid)] as const).filter((x): x is readonly [string, EventDict] => !!x[1])
    const byNode = new Map<string, Span[]>()
    const put = (node: string, e: EventDict) => {
      const s = span(e)
      if (!s) return
      const list = byNode.get(node)
      if (list) list.push(s)
      else byNode.set(node, [s])
    }
    const refs: Span[] = []
    for (const [key, e] of bound) {
      put(key, e)
      if (refNode !== null && e.node_id === refNode) { const s = span(e); if (s) refs.push(s) }
      for (const c of childrenOf(e)) {
        put(c.node_id, c)
        if (refNode !== null && c.node_id === refNode) { const s = span(c); if (s) refs.push(s) }
      }
    }
    const nodes: Record<string, Span[]> = {}
    for (const [node, spans] of byNode) nodes[node] = sortedSpans(spans)
    const buys = buyDaysOf(h, byId, endNode).map(i => dates[i]).filter((d): d is string => d !== undefined)
    return { start: dates[h.start_idx] ?? '', buys, refs: sortedSpans(refs), nodes }
  })
}

/** 这一处的 hit(按 shapes 的先后):整族是起点等于族起点的,一天、一段是买点日落在 [start, end] 里的。 */
export function placeShapes(shapes: readonly HitShape[], place: HeadPlace): HitShape[] {
  if (place.target === 'family') return shapes.filter(h => !!place.family_start && h.start === place.family_start)
  return shapes.filter(h => h.buys.some(d => place.start <= d && d <= place.end))
}

/** 两个 hit 是不是同一次形状:同一个 hit,或基准 event 起止共用 K 线;哪一边没有基准 event 时不拦。 */
function sameShape(a: HitShape, b: HitShape): boolean {
  if (a === b || !a.refs.length || !b.refs.length) return true
  return a.refs.some(x => b.refs.some(y => overlaps(x, y)))
}

/**
 * 这一处 node 的事件组(规则见模块说明),按组的先后排;这一处当前版没有这个 node 的事件时为空数组。
 * @param stored 这一处存下的基准 event 起止(反馈的 reference.spans);没存为 null
 */
export function eventGroups(shapes: readonly HitShape[], place: HeadPlace, node: string,
                            stored: readonly (readonly [string, string])[] | null): EventGroup[] {
  const hits = placeShapes(shapes, place)
  const items: { hit: HitShape; span: Span }[] = []
  for (const hit of hits) for (const span of hit.nodes[node] ?? []) items.push({ hit, span })
  // 并查集:同一次形状里共用 K 线的连起来
  const root = items.map((_, i) => i)
  const find = (i: number): number => { while (root[i] !== i) { root[i] = root[root[i]]; i = root[i] } return i }
  for (let i = 0; i < items.length; i++) for (let j = i + 1; j < items.length; j++) {
    if (overlaps(items[i].span, items[j].span) && sameShape(items[i].hit, items[j].hit)) root[find(i)] = find(j)
  }
  const comps = new Map<number, { hits: Set<HitShape>; spans: Span[] }>()
  items.forEach((it, i) => {
    const k = find(i)
    const c = comps.get(k) ?? { hits: new Set<HitShape>(), spans: [] }
    c.hits.add(it.hit)
    c.spans.push(it.span)
    comps.set(k, c)
  })
  const groups: EventGroup[] = [...comps.values()].map(({ hits: gh, spans }) => {
    const inPlace = [...gh].flatMap(h => h.buys.filter(d => place.start <= d && d <= place.end))
    const first = inPlace.length ? inPlace.reduce((m, d) => (d < m ? d : m)) : null
    const refs = [...gh].flatMap(h => h.refs)
    const ref = (stored ?? []).find(s => refs.some(r => overlaps(s, r)))
    const g: EventGroup = { seen: sortedSpans(spans), first }
    if (ref) g.ref = [ref[0], ref[1]]
    return g
  })
  return groups.sort((a, b) => {
    if (a.first !== b.first) return a.first === null ? 1 : b.first === null ? -1 : a.first < b.first ? -1 : 1
    return cmpSpan(a.seen[0], b.seen[0])
  })
}

/**
 * 一个 node 加到行首时块里存的样子(键序同存储:node、seen、ver、ref、seen_from):绑这一处的第 k 组(缺省第一组;
 * 用 `×n` 换组时给 k);没有事件(或没有第 k 组)时见到的段为空、不带 ref 与 seen_from。
 * @param ver 取见到的段时的 app 版本(这只股票这一次现算结果的版本)
 */
export function headBlock(shapes: readonly HitShape[], place: HeadPlace, node: string,
                          stored: readonly (readonly [string, string])[] | null, ver: string, k = 0): AnnLineNode {
  const g = eventGroups(shapes, place, node, stored)[k]
  if (!g) return { node, seen: [], ver }
  const out: AnnLineNode = { node, seen: g.seen.map(([a, b]) => [a, b]), ver }
  if (g.ref) out.ref = [g.ref[0], g.ref[1]]
  out.seen_from = 'hit'
  return out
}

/**
 * 块上日期的简写(MM-DD;装编辑器的一方没给各块的样子时显示它,给了时两头各自显示,见 components/LinesEditor.vue):
 * 各段起点都相同写这一天、不同写 `…`(开口),终点同理;起止是同一天只写一个日期;
 * 没有段为 null(块上写 none)。年份不写,悬停里写全(blockTitle)。
 */
export function blockDates(seen: readonly (readonly [string, string])[]): string | null {
  if (!seen.length) return null
  const one = (xs: string[]): string | null => (new Set(xs).size === 1 ? xs[0] : null)
  const s = one(seen.map(x => x[0])), e = one(seen.map(x => x[1]))
  if (s !== null && s === e) return s.slice(5)
  return `${s?.slice(5) ?? '…'}→${e?.slice(5) ?? '…'}`
}

/** 块的悬停:node 名,和见到的各段写全的起止(一行一段);没有段写这一处当前版没有它的事件。 */
export function blockTitle(node: string, seen: readonly (readonly [string, string])[]): string {
  if (!seen.length) return `${node}: no event of it here in the current app`
  return [`${node}: the app's segments here`, ...seen.map(([a, b]) => (a === b ? a : `${a} – ${b}`))].join('\n')
}
