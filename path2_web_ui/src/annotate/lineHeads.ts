/**
 * 行首挂的 node 的块字段怎么取(原子反馈 spec 第 2 节「起一行」、第 5 节反馈 lines 里行首挂的 node):
 * 用户在面板里点一个 node 按钮,这个 node 加到一行的行首时,块里存四样——见到的段 seen、取它时的 app 版本 ver、
 * 这一组对应这一处存下的哪段基准 event 起止 ref、见到的段从哪来 seen_from。纯函数,不碰网络和界面;
 * 面板(stores/feedback.ts)在加进来的那一下调它。取法的答案写在前后端共用的例子文件
 * tests/path2_web/fixtures/head_block_examples.json 里:前端单测逐例核这里,后端测试核后端取到的四样与它的一致。
 *
 * 分两层,下层只用后端也给得出的东西:
 * - hitShapes / candidateShapes(适配层,只在前端;候选见下「退路」):把单股预览的结果(hit、事件、交易日)换成每个 hit
 *   的四样——起点日期、买点日、
 *   基准 event 起止、各 node 的事件起止。口径同后端 path2_web/app_run.py 的 app_buys(nodes=True):
 *   · 买点日:render/fold.ts 的 buyDaysOf(同后端 _resolve_end_events,买点事件跨度里的每一根);
 *   · 基准 event 起止:hit 绑定的事件和它们的直接子段里 node_id 是基准 node 的(同后端 reference_events,
 *     也同 annotate/feedback.ts 存进反馈 reference 的取法);
 *   · 各 node 的事件:hit 绑定的事件按 node_index 的键归(几个 node 共用一条流时,事件的 node_id 记的是声明在前
 *     的兄弟,键才是它绑的 node),它们的直接子段(只下一级)按子段自己的 node_id 归(同后端 _by_node);
 *   · 起止都换成日期,升序去重;下标超出交易日的丢掉。
 * - placeShapes / eventGroups / blockGroups / headBlock(取法本身,只读上面四样):
 *   · 这一处的 hit:整族的反馈是起点等于族起点的那些 hit(同存 reference 时取的那一族),一天、一段的是买点日
 *     落在 [start, end] 里的那些;
 *   · 事件组:这一处同一个 node 的事件,同一次形状里互相共用 K 线的连成一组。同一次形状 = 两个 hit 的基准
 *     event 起止共用至少一根 K 线(同一个 hit 自然算;哪一边没有基准 event 时不拦,只看共用 K 线)。
 *     所以一族里各段起点相同、终点不同的(开口)是一组;同一天被两次形状买时各是各的组;点事件各天各是一组;
 *   · 每组的 ref:这一处存下的基准 event 起止(反馈的 reference.spans,按存下的先后)里,第一段与这一组的 hit
 *     的基准 event 共用 K 线的(按共用认、不按相等认:存下的是写反馈那一版的起止);存了而对不上任何一段时不带。
 *     这一处一段都没存时(正样本、盲看标记不存,早先的旧反馈可能没存;存了空的同没存)退到这一组的 hit 的基准
 *     event 起止,有几段取第一段,没有就不带(spec 第 5 节、agent 默认 D18,同第 3 节「从 band 上起的」);
 *   · 组的先后:组里的 hit 在这一处范围 [start, end] 里最早的买点日先(没有的排最后),同一天按见到的段的
 *     起止;默认绑第一组(agent 默认 D4:几个事件组默认绑第一个买点日那次的);
 *   · 块:有组时 {node, seen: 第一组的各段, ver, ref?, seen_from}(行首上用 `×n` 换到第 k 组时取第 k 组);
 *     没有组时 {node, seen: [], ver, ref?}:见到的段为空(块上写 none,自己在图上拖一段设日期),ref 取这一处存下的
 *     第一段基准 event 起止;一段都没存时退到这一处的基准 event 起止(这一处的 hit 的,没有 hit 时这一处的候选的),
 *     有几段取第一段,没有就不带——块虽没有事件组,仍属于这一处这次形状,补认靠它(或这一处是样本时靠样本日)对回
 *     这一块(./headCuts.ts 的 sameAdd)。
 * - 见到的段的退路(spec 第 2 节「这一处当前版已不买时」;blockGroups):这一处当前版的 hit 一个都没有时,依次退到
 *   ① 没成买点的候选(candidateShapes 换出的四样:买点 node 的事件日期落在这一处范围 [start, end] 里的复合事件,
 *     连同它里面这个 node 的事件;带边的 app 里这个 node 不在那个复合事件里时取不到,跳过),组的连法、ref 同 hit,
 *     组的先后先排 ref 取得到的(和这一处存下的基准 event 起止同一次形状的),再照 hit 的先后——候选没成买点,
 *     「第一个买点日」认不出这一处是哪次形状,存下的基准 event 起止才认得出;一段都没存时(ref 是退出来的,
 *     认不出哪次形状)只照 hit 的先后;seen_from 'candidate';
 *   ② 写反馈那一版存下的段(OldSegments):这条反馈存下的行首里这个 node 的块(各块的见到的段各是一组,版本、ref
 *     照那一块),没有就取存下的基准 event 起止(只有基准 node 有,共用 K 线的连成一组,ref 同 hit 的取法,但一段
 *     都没存时不退——这几段不是这里当前版的事件;版本取这条反馈存下的 app 版本);seen_from 'old';
 *   ③ 都没有:空白(同上「没有组时」),自己在图上拖一段设日期。
 *   这一处有 hit、只是 hit 里没有这个 node 的事件时不退,就是空白(none)。
 * - 副图 band 上选中一个事件起切法记录(原子反馈 spec 第 3 节入口「副图 band 上选中一个 event 直接拨」,
 *   components/CutPanel.vue):这一处就是这个事件(HeadPlace 的 event,eventAt / eventPlace 取):
 *   · 这一处的 hit:绑着它的那些(它在 hit 的这个 node 的事件里);一个都没有时退到绑着它的候选;
 *   · 事件组照上面连,只留含这个事件的那一组(一个 hit 里同一个 node 有几个事件时,别的那几个不算进来);
 *   · hit、候选都不绑它(只检出、没成任何一次形状)时,组就是它自己,ref 取和它共用 K 线的基准 node 事件,
 *     有几段取第一段,没有就不带(spec 第 3 节「存什么」:从 band 上起的,这里有基准 node 的事件就存它的起止,
 *     没有就不存);
 *   · 组的先后、开口那一头从哪一段起照上面,范围取绑着它的 hit(或候选)的买点日的首尾。
 * 只比日期、只读 node 名,不认任何具体事件类型。
 */
import type { EventDict, HitDict, Topology } from '../types'
import { buyDaysOf } from '../render/fold'
import type { AnnLineNode, FeedbackReference, FeedbackTarget, SeenFrom } from './model'
import { bi, biJoin, type Bi } from '../i18n/tipText'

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

/** 一处:反馈的 target、起止、族起点(整族才有);event 给了时这一处是副图 band 上选中的那个事件(eventPlace 造)。 */
export interface HeadPlace { target: FeedbackTarget; start: string; end: string; family_start?: string; event?: EventAt }

/**
 * 副图 band 上选中的一个事件:node 是 hit 里它挂在哪个 node 上(eventAt),span 是它的起止,refs 是和它共用 K 线的
 * 基准 node 事件起止(hit、候选都不绑它时 ref 从这里取)。
 */
export interface EventAt { node: string; span: Span; refs: Span[] }

/** 一个 hit(或候选)绑没绑着这个事件:它这个 node 的事件里有起止和它一样的那一段。 */
const bindsEvent = (h: HitShape, ev: EventAt): boolean =>
  (h.nodes[ev.node] ?? []).some(s => s[0] === ev.span[0] && s[1] === ev.span[1])
/** 一组事件组里含这个事件的那一组(只留它)。 */
const withEvent = <G extends EventGroup>(groups: G[], ev: EventAt): G[] =>
  groups.filter(g => g.seen.some(s => s[0] === ev.span[0] && s[1] === ev.span[1]))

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

/** 这一处的 hit(按 shapes 的先后):整族是起点等于族起点的,一天、一段是买点日落在 [start, end] 里的;
 *  这一处是副图上选中的一个事件时,是绑着它的那些。 */
export function placeShapes(shapes: readonly HitShape[], place: HeadPlace): HitShape[] {
  if (place.event) { const ev = place.event; return shapes.filter(h => bindsEvent(h, ev)) }
  if (place.target === 'family') return shapes.filter(h => !!place.family_start && h.start === place.family_start)
  return shapes.filter(h => h.buys.some(d => place.start <= d && d <= place.end))
}

/** 两个 hit 是不是同一次形状:同一个 hit,或基准 event 起止共用 K 线;哪一边没有基准 event 时不拦。 */
function sameShape(a: HitShape, b: HitShape): boolean {
  if (a === b || !a.refs.length || !b.refs.length) return true
  return a.refs.some(x => b.refs.some(y => overlaps(x, y)))
}

/** 一组 hit(或候选)里 node 的事件连成的组,带 ref、组里在这一处范围里最早的买点日;不排序。 */
function connect(hits: readonly HitShape[], place: HeadPlace, node: string,
                 stored: readonly (readonly [string, string])[] | null): EventGroup[] {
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
  return [...comps.values()].map(({ hits: gh, spans }) => {
    const inPlace = [...gh].flatMap(h => h.buys.filter(d => place.start <= d && d <= place.end))
    const first = inPlace.length ? inPlace.reduce((m, d) => (d < m ? d : m)) : null
    return withRef({ seen: sortedSpans(spans), first }, [...gh].flatMap(h => h.refs), stored)
  })
}

/** 这一处有没有存下基准 event 起止(没存、存了空的都算没存)。 */
const hasStored = (stored: readonly (readonly [string, string])[] | null): stored is readonly (readonly [string, string])[] =>
  !!stored && stored.length > 0

/** 一段都没存时 ref 退到的那段:refs(这里基准 node 的事件起止)升序的第一段;没有为 undefined。 */
const firstRef = (refs: readonly Span[]): Span | undefined => sortedSpans(refs)[0]

/**
 * 组的 ref:存下的基准 event 起止里,第一段与 refs(这一组的基准 event)共用 K 线的,存了而对不上时不带;
 * 一段都没存时退到 firstRef(refs)。
 */
function withRef(g: EventGroup, refs: readonly Span[], stored: readonly (readonly [string, string])[] | null): EventGroup {
  const ref = hasStored(stored) ? stored.find(s => refs.some(r => overlaps(s, r))) : firstRef(refs)
  if (ref) g.ref = [ref[0], ref[1]]
  return g
}

/** 组的先后(agent 默认 D4):组里在这一处范围里最早的买点日先(没有的排最后),同一天按见到的段的起止。 */
const byFirstBuy = (a: EventGroup, b: EventGroup): number => {
  if (a.first !== b.first) return a.first === null ? 1 : b.first === null ? -1 : a.first < b.first ? -1 : 1
  return cmpSpan(a.seen[0], b.seen[0])
}

/**
 * 这一处 node 的事件组(只看当前版的 hit;规则见模块说明),按组的先后排;这一处当前版没有这个 node 的事件时为空数组。
 * @param stored 这一处存下的基准 event 起止(反馈的 reference.spans);没存为 null,存了空的同没存
 */
export function eventGroups(shapes: readonly HitShape[], place: HeadPlace, node: string,
                            stored: readonly (readonly [string, string])[] | null): EventGroup[] {
  return connect(placeShapes(shapes, place), place, node, stored).sort(byFirstBuy)
}

/**
 * 买点 node 的名字(eval_meta 的 end_node 是 'node' 或 '父.槽'):带槽的取拓扑里被这个父的这个槽引用的 node
 * (parent_refs,或 produced_by + child_slot);拓扑里找不到时取槽名。没有 end_node 为 null。
 */
export function buyNodeOf(topology: Topology | null | undefined, endNode: string | null | undefined): string | null {
  if (!endNode) return null
  const [parent, slot] = endNode.split('.')
  if (!slot) return parent
  const hit = (topology?.nodes ?? []).find(n => (n.parent_refs ?? []).some(([p, s]) => p === parent && s === slot)
    || (n.produced_by === parent && n.child_slot === slot))
  return hit?.node_id ?? slot
}

/**
 * 没成买点的候选的四样(适配层,只在前端;后端同一口径见 path2_web/app_run.py 的 candidate_buys):单股预览的事件里
 * 买点 node 所属的复合事件(end_node 的第一段那个 node 的事件)、没被任何 hit 绑着的,每个当成只绑它自己的 hit
 * 换出四样(同 hitShapes:买点日是它的买点事件跨度里的每一根,基准 event 起止、各 node 的事件取它自己和它的直接子段),
 * 按事件的先后;一个买点日都没有的(买点那个槽是空的)不算候选。带边的 app 里别的 node 不在这个复合事件里,候选里自然没有它们的事件。
 */
export function candidateShapes(hits: readonly HitDict[], events: readonly EventDict[], endNode: string | null | undefined,
                                dates: readonly string[], refNode: string | null): HitShape[] {
  if (!endNode) return []
  const top = endNode.split('.')[0]
  const bound = new Set(hits.flatMap(h => Object.values(h.node_index ?? {})))
  const fake = events.filter(e => e.node_id === top && !bound.has(e.instance_id))
    .map((e): HitDict => ({ hit_id: e.instance_id, start_idx: e.start_idx, end_idx: e.end_idx,
                            node_index: { [top]: e.instance_id }, children: [] }) as HitDict)
  return hitShapes(fake, events, endNode, dates, refNode).filter(h => h.buys.length)
}

/**
 * 副图 band 上选中的一个事件(适配层,只在前端):node 取 hit 里绑它的那个 node(hit 的 node_index 键;几个 node 共用
 * 一条流时事件的 node_id 记的是声明在前的兄弟,键才是它绑的 node,同 hitShapes),几个键都绑着它时取和 node_id 相同
 * 的那个、没有就取第一个;没被 hit 直接绑着(子段、只检出的)取它自己的 node_id。refs 是和它共用 K 线的基准 node
 * 事件起止(升序去重;没声明基准 node 时为空)。找不到这个事件、起止不在交易日里时为 null。
 */
export function eventAt(hits: readonly HitDict[], events: readonly EventDict[], dates: readonly string[],
                        instanceId: string, refNode: string | null): EventAt | null {
  const e = events.find(x => x.instance_id === instanceId)
  const a = e ? dates[e.start_idx] : undefined, b = e ? dates[e.end_idx] : undefined
  if (!e || a === undefined || b === undefined) return null
  const keys = hits.flatMap(h => Object.entries(h.node_index ?? {}).filter(([, iid]) => iid === instanceId).map(([k]) => k))
  const node = !keys.length || keys.includes(e.node_id) ? e.node_id : keys[0]
  const span: Span = [a, b]
  const refs = refNode === null ? [] : sortedSpans(events.filter(x => x.node_id === refNode).flatMap((x): Span[] => {
    const s = dates[x.start_idx], t = dates[x.end_idx]
    return s !== undefined && t !== undefined && overlaps([s, t], span) ? [[s, t]] : []
  }))
  return { node, span, refs }
}

/**
 * 副图上选中的一个事件当作「这一处」(规则见模块说明):范围取绑着它的 hit 的买点日的首尾,没有 hit 绑它时取绑着它的
 * 候选的,都没有时取它自己的起止(只管组的先后、开口那一头从哪一段起)。target 只是占位(这一处不是反馈)。
 */
export function eventPlace(shapes: readonly HitShape[], cands: readonly HitShape[], ev: EventAt): HeadPlace {
  const bound = shapes.filter(h => bindsEvent(h, ev))
  const buys = (bound.length ? bound : cands.filter(h => bindsEvent(h, ev))).flatMap(h => h.buys).sort()
  return { target: 'range', start: buys[0] ?? ev.span[0], end: buys[buys.length - 1] ?? ev.span[1], event: ev }
}

/** 这一处的候选:买点日落在这一处范围 [start, end] 里的(不论哪种反馈,整族也按范围认;按 cands 的先后);
 *  这一处是副图上选中的一个事件时,是绑着它的那些。 */
export function placeCandidates(cands: readonly HitShape[], place: HeadPlace): HitShape[] {
  if (place.event) { const ev = place.event; return cands.filter(h => bindsEvent(h, ev)) }
  return cands.filter(h => h.buys.some(d => place.start <= d && d <= place.end))
}

/**
 * 写反馈那一版存下的段(退路的第 ② 档):ver 是这条反馈存下的 app 版本;blocks 是它存下的行首里的块(新写法才有);
 * reference 是它存下的基准 event 起止。
 */
export interface OldSegments { ver: string; blocks?: readonly AnnLineNode[]; reference?: FeedbackReference | null }

/** 退路要用的两样:这只股票当前版没成买点的候选(candidateShapes)、写反馈那一版存下的段。 */
export interface Fallback { candidates?: readonly HitShape[]; old?: OldSegments | null }

/** 一处一个 node 的事件组连同它们从哪来;old 的组各带自己的版本。 */
export interface BlockGroups { from: SeenFrom | null; groups: (EventGroup & { ver?: string })[] }

/** 写反馈那一版存下的这个 node 的组:存下的块(各块的见到的段一组,去重,照先后),没有就取存下的基准 event 起止。 */
function oldGroups(old: OldSegments, node: string,
                   stored: readonly (readonly [string, string])[] | null): (EventGroup & { ver?: string })[] {
  const out: (EventGroup & { ver?: string })[] = []
  for (const b of old.blocks ?? []) {
    if (b.node !== node || !b.seen.length) continue
    const seen = sortedSpans(b.seen)
    if (out.some(g => JSON.stringify(g.seen) === JSON.stringify(seen))) continue
    const g: EventGroup & { ver?: string } = { seen, first: null, ver: b.ver }
    if (b.ref) g.ref = [b.ref[0], b.ref[1]]
    out.push(g)
  }
  if (out.length) return out
  const ref = old.reference
  if (!ref || ref.node !== node || !ref.spans.length) return []
  // 共用 K 线的连成一组(同一段基准 event 在几版里起止略有不同时是一组)
  const shape = (s: Span): HitShape => ({ start: s[0], buys: [], refs: [s], nodes: { [node]: [s] } })
  const storedHere = hasStored(stored)
  return connect(ref.spans.map(s => shape([s[0], s[1]])), { target: 'range', start: '', end: '' }, node, stored)
    .sort((a, b) => cmpSpan(a.seen[0], b.seen[0]))
    // 这几段是写反馈那一版的、不是这里当前版的事件:一段都没存时 ref 不退
    .map(({ ref: r, ...g }) => (storedHere && r ? { ...g, ref: r, ver: old.ver } : { ...g, ver: old.ver }))
}

/**
 * 一处一个 node 的事件组与来源(规则见模块说明):当前版这一处有 hit 时只看 hit(from 'hit',hit 里没有这个 node 的
 * 事件时组为空、from 为 null);一个 hit 都没有时依次退到候选('candidate')、写反馈那一版存下的段('old')、
 * 空白(from 为 null、组为空)。这一处是副图上选中的一个事件时只留含它的那一组;hit、候选都不绑它时组是它自己、
 * from 为 null。
 */
export function blockGroups(shapes: readonly HitShape[], place: HeadPlace, node: string,
                            stored: readonly (readonly [string, string])[] | null, fallback: Fallback = {}): BlockGroups {
  const ev = place.event?.node === node ? place.event : null
  const only = <G extends EventGroup>(gs: G[]): G[] => (ev ? withEvent(gs, ev) : gs)
  const here = placeShapes(shapes, place)
  if (here.length) {
    const groups = only(connect(here, place, node, stored).sort(byFirstBuy))
    return { from: groups.length ? 'hit' : null, groups }
  }
  const storedHere = hasStored(stored)
  const cands = only(connect(placeCandidates(fallback.candidates ?? [], place), place, node, stored)
    .sort((a, b) => (!storedHere || !a.ref === !b.ref ? byFirstBuy(a, b) : a.ref ? -1 : 1)))
  if (cands.length) return { from: 'candidate', groups: cands }
  const old = fallback.old ? oldGroups(fallback.old, node, stored) : []
  if (old.length) return { from: 'old', groups: old }
  // 副图上选中的事件,hit、候选都不绑它:组就是它自己(没有来源),ref 取和它共用 K 线的基准 node 事件
  if (ev) return { from: null, groups: [withRef({ seen: [[ev.span[0], ev.span[1]]], first: null }, ev.refs, stored)] }
  return { from: null, groups: [] }
}

/**
 * 没有事件组的块的 ref:这一处存下的第一段基准 event 起止;一段都没存时退到 firstRef(这一处的基准 event 起止:
 * 这一处的 hit 的,没有 hit 时这一处的候选的)。
 */
function blankRef(shapes: readonly HitShape[], place: HeadPlace, stored: readonly (readonly [string, string])[] | null,
                  fallback: Fallback): readonly [string, string] | undefined {
  if (hasStored(stored)) return stored[0]
  const here = placeShapes(shapes, place)
  return firstRef((here.length ? here : placeCandidates(fallback.candidates ?? [], place)).flatMap(h => h.refs))
}

/**
 * 一个 node 加到行首时块里存的样子(键序同存储:node、seen、ver、ref、seen_from):绑这一处的第 k 组(缺省第一组;
 * 用 `×n` 换组时给 k),组与来源照 blockGroups(没给 fallback 时只看当前版的 hit);没有组(或没有第 k 组)时是
 * 空白块(见到的段为空,ref 取存下的第一段、没存时退到这一处的基准 event 起止,不带 seen_from)。版本:hit 与候选取
 * ver,写反馈那一版存下的段取它自己的。
 * @param ver 取见到的段时的 app 版本(这只股票这一次现算结果的版本)
 */
export function headBlock(shapes: readonly HitShape[], place: HeadPlace, node: string,
                          stored: readonly (readonly [string, string])[] | null, ver: string, k = 0,
                          fallback: Fallback = {}): AnnLineNode {
  const { from, groups } = blockGroups(shapes, place, node, stored, fallback)
  const g = groups[k]
  if (!g) {
    const ref = blankRef(shapes, place, stored, fallback)
    return ref ? { node, seen: [], ver, ref: [ref[0], ref[1]] } : { node, seen: [], ver }
  }
  const out: AnnLineNode = { node, seen: g.seen.map(([a, b]) => [a, b]), ver: g.ver ?? ver }
  if (g.ref) out.ref = [g.ref[0], g.ref[1]]
  if (from) out.seen_from = from
  return out
}

/**
 * 现象时段的起止简写(MM-DD,年份不写):单日写一个日子;终点到当天(end 为 null)写成 `MM-DD→`;否则 `MM-DD→MM-DD`。
 * 编辑器的行首(components/LinesEditor.vue)与对照窗的原话(components/AtomPeek.vue)共用。
 */
export function stretchDates(start: string, end: string | null): string {
  if (end === null) return `${start.slice(5)}→`
  return start === end ? start.slice(5) : `${start.slice(5)}→${end.slice(5)}`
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

/**
 * 块的悬停:node 名、见到的段从哪来,和见到的各段写全的起止(一行一段);没有段写这一处当前版没有它的事件,块上有 `add`
 * (withAdd)时再写补认怎么补。from 是块存下的 seen_from(缺省按当前版的 hit 写)。
 */
export function blockTitle(node: string, seen: readonly (readonly [string, string])[], from?: SeenFrom,
                           withAdd = false): Bi {
  if (!seen.length) {
    return withAdd
      ? bi(`${node}: no 事件 of it here in the current app; to say one should be here, click add, then drag a span on the 主图`,
           `${node}：当前 app 在这里没有它的事件；要说这里该有一个，点 add，再在主图上拖一段`)
      : bi(`${node}: no 事件 of it here in the current app`, `${node}：当前 app 在这里没有它的事件`)
  }
  const head = from === 'candidate'
    ? bi(`${node}: the current app does not buy here; segments of a candidate here that did not become a buy point`,
         `${node}：当前 app 在这里不买；下面是这里一个没成为 buy point 的候选的各段`)
    : from === 'old'
      ? bi(`${node}: the current app does not buy here and has no candidate with it; segments saved with this feedback`,
           `${node}：当前 app 在这里不买，也没有带它的候选；下面是这条 feedback 存下的各段`)
      : bi(`${node}: the app's segments here`, `${node}：app 在这里的各段`)
  return biJoin([head, ...seen.map(([a, b]) => (a === b ? a : `${a} – ${b}`))], '\n')
}
