/**
 * 行首里拨一个 node 的两头(原子反馈 spec 第 2 节「拨」「任何 node 的两头都能拨，不联动」「几种 node」、「认可」、
 * 「`≠app` 小标签」;第 3 节「同一次形状同一 node 只存一份」):纯函数,不碰网络和界面。面板状态在
 * stores/feedback.ts,块字段的取法在 ./lineHeads.ts,切法记录的存储形状在 ./model.ts 的 AnnCut。
 *
 * 一块的一头有三种样子:
 * - 没动(app):跟着 app 走,不存;块上写 app 那天,开口的那一头写 `…`;
 * - 认可(agree):这一头 app 切对了;存成等于「app 那天」的日期。认可与否由日期推出(存储不另加字段):等于这份
 *   记录见到的段的这一头就是认可。拨的时候记录的见到的段跟着被拨的那一块走(spec 第 3 节「见到的段」),所以一份
 *   记录从见到的段不同的另一块上拨过以后,另一头的日期不变、标签可能跟着变。开口的那一头没有认可:各次买入的日子
 *   不同,没有哪一天可认,存下的日期一律是拨过;
 * - 拨过(moved):存成用户拨到的那天。
 * 「app 那天」:这一块见到的段在这一头只有一个日子时就是它;各段不同(开口)时取第一个买点日那一段的这一头
 * (agent 默认 D4,pivotSpan)——开口那一头第一次拨从它起。
 * 只有一个日子的那一头,拨回 app 那天等于没动、不存。开口的那一头拨到哪天都存:「到第一个买点日的前一天为止」正是
 * 最常要说的那天,当成没动就永远拨不到它;回到没动只有 Backspace(reset)。
 * 两头都没动的记录不存(已有的那份就删掉)。
 * 点事件 node(拓扑声明 is_point)只有一个日子,起止一起挪、一起认可、一起回到没动。
 *
 * 挪动一格一根 K 线(交易日,不是日历日),按住 Shift 一格 SHIFT_STEP 根(agent 默认 D3);不越过这张图的首尾、
 * 不越过训练段末日;起点不越过终点(没动的那一头按见到的段的外包络算,同存储的 cut_span)。
 *
 * 块和切法记录怎么对上(同一只股票、同一个 app 下;后端 path2_web/annotation/heads.py 的 block_hits_cut 是同一条):
 * - 拨过、认可过的,和否认(见到的段非空的那几种):node 相同,且记录的用户那段(./model.ts 的 cutSpan)或它的
 *   见到的段的外包络,和这一块见到的段的外包络共用至少一根 K 线(sameCut)。只按日期认,不看 pattern、不看 app
 *   版本(同存储的身份规矩);不用 ref 认:同一次形状里几组点事件(各个 bo)共用同一段基准 event 起止,按 ref 认会
 *   把几组认成一份;
 * - 补认(见到的段为空,isAdd):它说的是「这里该有一个」,不绑事件组,不按日期认(sameAdd):node 相同,且下面
 *   两条满足一条——按形状认:它的 ref 和这一块的 ref 都有、共用 K 线(同一次形状;没有事件的块 ref 取这一处存下的
 *   第一段基准 event 起止,这一处没存时退到这里基准 node 的事件起止,./lineHeads.ts);按样本日认:块所在的这一处是
 *   样本、样本日就是补认记下的 sample_date(说它的那一处;新补的补认都在正样本上,记下它的样本日)。只有一边有
 *   ref、或两边都没有,又不是说它的那一处时不算:同一只股票上几个 app 什么都没认出的正样本各说各的;app 后来认出了
 *   形状、块重取后带上 ref,说它的那个样本照样认得回、点得掉。不带日期的补认也认得回来。一块所以至少能同时对着
 *   两份:拨过 / 认可 / 否认的那一份,和一份补认。
 * 存储只按用户那段相交拦第二份;拨到和另一份相交时由 clashingNodes 先在面板里拦下。
 *
 * 否认、补认(spec 第 2 节「认可、否认、补认」):否认只有「这里根本不该有」一种意思,存成带 deny、不带起止的那一份
 * (对着已拨过的那份时改的就是它:去掉动过的头);补认存成 seen 为空、带 add 的一份,起止都带(在图上拖了一段)或
 * 都不带。
 *
 * `≠app`:动过(含认可)的那一头和 app 当前的切法不同时挂在行首,悬停写差几根。cutEnds 照后端
 * path2_web/annotation/cut_check.py 的 ends 算(按 ref 认同一次形状,认不出、或切的就是基准 node 时加上这个 node
 * 绑的事件与用户那段共用 K 线的 hit;每个 hit 里 app 这一头取这个 hit 里这个 node 的事件的外包络那一头;差几根 =
 * app 那天的下标减用户那天的),只算 hit、不算候选(没有 hit 绑着这个 node 时写前不挂);存后以状态接口给的 check.ends
 * 为准,两边用同一个 tagTitle 写悬停,所以存前存后写的一样。只陈述「和 app 这里现在的切法不一样」,不判 app 对错。
 */
import type { CutCheckEnd } from '../types'
import { cutSpan, type AnnCut, type AnnLineNode, type SeenFrom } from './model'
import { overlaps, type HitShape, type Span } from './lineHeads'
import { bi, biJoin, type Bi } from '../i18n/tipText'

export type HeadEnd = 'start' | 'end'

/** Shift 加速时一格挪几根(agent 默认 D3,待验证)。 */
export const SHIFT_STEP = 5

/**
 * 面板里的一份切法草稿:对着一份已有的切法记录(id、base 是打开面板后第一次动它时的那份)或新的一份
 * (id、base 为 null)。node、seen、ver、ref 取自最后一次拨它的那一块;start、end 是动过的头(认可的那一头也在这里)。
 */
export interface CutDraft {
  id: string | null
  base: AnnCut | null
  node: string
  seen: Span[]
  ver: string
  ref?: Span
  start?: string
  end?: string
  /** 否认:这里根本不该有(不带起止) */
  deny?: true
  /** 补认:这里该有一个(seen 为空;起止都带或都不带) */
  add?: true
  /** 补认记下的样本日:说它的那个正样本的样本日(新补时记下;不带的是旧形状) */
  sample_date?: string
}

/** 一头动过的值(没动的不带)。 */
export interface HeadMoves { start?: string; end?: string }

/** 拨一头要用到的这一块的情况。 */
export interface HeadCtx {
  /** 这一块见到的段(非空) */
  seen: readonly (readonly [string, string])[]
  /** 开口那一头从哪一段起(pivotSpan) */
  pivot: readonly [string, string]
  /** 点事件 node:起止一起挪 */
  point: boolean
}

/** 块上一头的样子:day 是块上写的日子(开口又没动为 null,写 `…`);app 是这一头「app 那天」。 */
export interface EndView { day: string | null; state: 'app' | 'agree' | 'moved'; app: string }

/** 一块上补认的样子:on 记着一份补认;start、end 是它的日期(不带日期为 null);waiting 正等你在主图上拖一段给它日期。 */
export interface AddView { on: boolean; start: string | null; end: string | null; waiting: boolean }

/**
 * 行首上一块的样子(面板给编辑器的,components/LinesEditor.vue 照它画):
 * - dialable:拨不拨得动(有这只股票这一次的现算结果、块有见到的段、不是买点 node、对着的不是否认);
 * - point:点事件 node,只有一个日子;start、end:两头的样子(见到的段为空时为 null;否认时照 app 那天写);
 * - groups:这一处这个 node 有几组事件(取不到为 0),group:这一块绑的是第几组(从 0 起;对不上为 -1);
 * - tag:`≠app` 的悬停两版(tagTitle),不挂为 null;
 * - buy:买点 node(只能挂、不能拨,悬停指向正样本);from:见到的段从哪来(块存下的 seen_from,空白为 null);
 * - deny:对着的是不是否认(没有事件的块、买点 node 不能否认,为 null);add:补认的样子(只给装编辑器的一方能补认的
 *   none 块和已经对着一份补认的块,别的块、买点 node 为 null;stores/lineDraft.ts 的 showsAdd);
 * - editable:否认、补认点不点得了(有这只股票这一次的现算结果、不是买点 node);
 * - recut:块存下的段是以前那一版 app 切的,当前 app 在这只股票上已经切不出其中某一段(stores/lineDraft.ts 的 recutOf);
 *   没有当前结果可比为 false。和 group 为 -1 不同:他改了反馈的起止,组按新范围重连,app 没换也会对不上组。
 */
export interface HeadView {
  dialable: boolean
  point: boolean
  start: EndView | null
  end: EndView | null
  groups: number
  group: number
  tag: Bi | null
  buy: boolean
  from: SeenFrom | null
  deny: boolean | null
  add: AddView | null
  editable: boolean
  recut: boolean
}

/** 几段日期的外包络;没有段为 null。 */
export function hullOf(spans: readonly (readonly [string, string])[]): [string, string] | null {
  if (!spans.length) return null
  let a = spans[0][0], b = spans[0][1]
  for (const [s, e] of spans) { if (s < a) a = s; if (e > b) b = e }
  return [a, b]
}

/** 一头在一段 [起, 止] 里的下标 */
const endIndex = (which: HeadEnd): 0 | 1 => (which === 'start' ? 0 : 1)
/** 这一头的值存在哪个键:点事件只看起点那一个日子 */
const ownEnd = (ctx: HeadCtx, which: HeadEnd): HeadEnd => (ctx.point ? 'start' : which)
/** 改这一头要改哪几个键:点事件起止一起改 */
const touched = (ctx: HeadCtx, which: HeadEnd): HeadEnd[] => (ctx.point ? ['start', 'end'] : [which])

/** 这一头开不开口:见到的各段在这一头不止一个日子。 */
export function isOpen(seen: readonly (readonly [string, string])[], which: HeadEnd): boolean {
  const i = endIndex(which)
  return new Set(seen.map(s => s[i])).size > 1
}

/** 这一头「app 那天」:只有一个日子时是它,开口时取 pivot 那一段的这一头。 */
export function appDay(ctx: HeadCtx, which: HeadEnd): string {
  const own = ownEnd(ctx, which)
  return isOpen(ctx.seen, own) ? ctx.pivot[endIndex(own)] : ctx.seen[0][endIndex(own)]
}

/**
 * 开口那一头从哪一段起(agent 默认 D4):这一处(places 是 placeShapes 选出的 hit)里,这个 node 绑着见到的段之一的
 * hit 中、这一处范围 [start, end] 里买点日最早的那个 hit 的那一段;找不到(块是以前那一版取的)取见到的段的第一段。
 */
export function pivotSpan(places: readonly HitShape[], range: { start: string; end: string }, node: string,
                          seen: readonly (readonly [string, string])[]): [string, string] {
  const key = (s: readonly [string, string]) => `${s[0]}|${s[1]}`
  const inSeen = new Set(seen.map(key))
  let best: { day: string; span: readonly [string, string] } | null = null
  for (const h of places) {
    const span = (h.nodes[node] ?? []).find(s => inSeen.has(key(s)))
    const day = h.buys.find(d => range.start <= d && d <= range.end)
    if (span && day && (!best || day < best.day)) best = { day, span }
  }
  const s = best?.span ?? seen[0]
  return [s[0], s[1]]
}

/**
 * 块上一头的样子(规则见模块说明):没动的那一头写这一块自己的 app 那天(ctx);动过的那一头是认可还是拨过,按它对着的
 * 那份记录自己的见到的段判(anchor,缺省同 ctx;app 也取它的):一份记录显示在见到的段不同的另一块上时(一句切法
 * 盖住几组),那一块没碰过的头不会被说成认可。那份记录见到的段在这一头开口时一律是拨过。
 */
export function endView(moves: HeadMoves | null, ctx: HeadCtx, which: HeadEnd, anchor: HeadCtx = ctx): EndView {
  const v = moves?.[ownEnd(ctx, which)]
  if (v === undefined) {
    const app = appDay(ctx, which)
    return { day: isOpen(ctx.seen, ownEnd(ctx, which)) ? null : app, state: 'app', app }
  }
  const app = appDay(anchor, which)
  return { day: v, state: v === app && canAgree(anchor, which) ? 'agree' : 'moved', app }
}

/** 第一个不早于 day 的交易日下标(都早于它时为最后一根之后)。 */
function lowerBound(dates: readonly string[], day: string): number {
  let lo = 0, hi = dates.length
  while (lo < hi) { const m = (lo + hi) >> 1; if (dates[m] < day) lo = m + 1; else hi = m }
  return lo
}

/** 不晚于 day 的最后一个交易日下标(都晚于它时为 -1)。 */
function upperIndex(dates: readonly string[], day: string): number {
  const i = lowerBound(dates, day)
  return i < dates.length && dates[i] === day ? i : i - 1
}

/**
 * 拨一头 steps 根(正数往后、负数往前):返回动过的头的新值。拨回 app 那天的那一头拿掉(等于没动;开口的那一头不拿)。
 * dates 是这张图的交易日(升序),lastDay 是能拨到的最后一天(训练段末日);到边就停在边上。
 */
export function dial(moves: HeadMoves | null, ctx: HeadCtx, which: HeadEnd, steps: number,
                     dates: readonly string[], lastDay: string): HeadMoves {
  const out: HeadMoves = { ...(moves ?? {}) }
  const r = dialRange(out, ctx, which, dates, lastDay)
  if (!r) return out
  const from = out[ownEnd(ctx, which)] ?? appDay(ctx, which)
  // 从一个不是交易日的日子起拨(以前那一版存下的、图上没有的日子):往后一格是它后面第一根,往前一格是它前面那一根
  const lb = lowerBound(dates, from)
  const raw = dates[lb] === from || steps < 0 ? lb + steps : lb + steps - 1
  return setEnd(out, ctx, which, dates[Math.min(Math.max(raw, r[0]), r[1])])
}

/**
 * 把一头直接拨到 day(副图 band 上拖横杠的端头,松手那根 K 线;不是交易日时取它后面第一根):返回动过的头的新值。
 * 拦法同 dial——不越过这张图的首尾、不越过训练段末日、起点不越过终点,到边就停在边上;拨到 app 那天也同 dial。
 */
export function dialTo(moves: HeadMoves | null, ctx: HeadCtx, which: HeadEnd, day: string,
                       dates: readonly string[], lastDay: string): HeadMoves {
  const out: HeadMoves = { ...(moves ?? {}) }
  const r = dialRange(out, ctx, which, dates, lastDay)
  if (!r) return out
  return setEnd(out, ctx, which, dates[Math.min(Math.max(lowerBound(dates, day), r[0]), r[1])])
}

/** 这一头能拨到的交易日下标范围 [lo, hi](拦法见 dial);拨不了(没有交易日、范围是空的)为 null。 */
function dialRange(out: HeadMoves, ctx: HeadCtx, which: HeadEnd, dates: readonly string[],
                   lastDay: string): [number, number] | null {
  if (!dates.length) return null
  let lo = 0, hi = upperIndex(dates, lastDay)
  if (!ctx.point) {
    const hull = hullOf(ctx.seen)!
    if (which === 'start') hi = Math.min(hi, upperIndex(dates, out.end ?? hull[1]))
    else lo = Math.max(lo, lowerBound(dates, out.start ?? hull[0]))
  }
  return hi < lo ? null : [lo, hi]
}

/** 把这一头设成 day(只有一个日子的那一头拨回 app 那天就拿掉,开口的照存);点事件起止一起设。 */
function setEnd(moves: HeadMoves, ctx: HeadCtx, which: HeadEnd, day: string): HeadMoves {
  const out = { ...moves }
  const back = canAgree(ctx, which) && day === appDay(ctx, which)
  for (const k of touched(ctx, which)) { if (back) delete out[k]; else out[k] = day }
  return out
}

/** 这一头认可得了:见到的各段在这一头是同一天。 */
export const canAgree = (ctx: HeadCtx, which: HeadEnd): boolean => !isOpen(ctx.seen, ownEnd(ctx, which))

/** 空格:认可这一头(存成 app 那天);点事件起止一起认可。开口的那一头认可不了,原样返回。 */
export function agree(moves: HeadMoves | null, ctx: HeadCtx, which: HeadEnd): HeadMoves {
  const out: HeadMoves = { ...(moves ?? {}) }
  if (!canAgree(ctx, which)) return out
  for (const k of touched(ctx, which)) out[k] = appDay(ctx, k)
  return out
}

/** Backspace:这一头回到没动;点事件起止一起回。 */
export function reset(moves: HeadMoves | null, ctx: HeadCtx, which: HeadEnd): HeadMoves {
  const out: HeadMoves = { ...(moves ?? {}) }
  for (const k of touched(ctx, which)) delete out[k]
  return out
}

/** 一份记录(或草稿)是不是补认:见到的段为空(存储只许补认的 seen 为空)。 */
export const isAdd = (c: { seen: readonly unknown[] }): boolean => c.seen.length === 0

/** 一份记录(或草稿)和一块对不对得上(拨过、认可过、否认的那几种;补认一律 false,见 sameAdd):node 相同,
 *  用户那段或见到的段的外包络和这一块见到的段的外包络相交。 */
export function sameCut(c: Pick<AnnCut, 'node' | 'seen' | 'start' | 'end' | 'deny' | 'add'>, node: string,
                        seen: readonly (readonly [string, string])[]): boolean {
  const h = hullOf(seen)
  if (isAdd(c) || c.node !== node || !h) return false
  const user = cutSpan(c)
  const was = hullOf(c.seen)
  return (!!user && overlaps(user, h)) || (!!was && overlaps(was, h))
}

/** 两份 ref(这次形状的基准 event 起止)算不算同一次形状:两边都有、共用 K 线。 */
export const sameRef = (a: readonly [string, string] | undefined, b: readonly [string, string] | undefined): boolean =>
  !!a && !!b && overlaps(a, b)

/**
 * 一份补认(或补认的草稿)和一块对不对得上:node 相同,且 ref 是同一次形状(sameRef),或块所在的这一处就是补认记下的
 * 样本日。day 是这一处是哪一天:样本是样本日;反馈、副图 band 上起的不是一天,为 null(后端 heads.record_day)。
 */
export function sameAdd(c: Pick<AnnCut, 'node' | 'seen' | 'ref' | 'sample_date'>, node: string,
                        ref: readonly [string, string] | undefined, day: string | null): boolean {
  return isAdd(c) && c.node === node && (sameRef(c.ref, ref) || (day !== null && c.sample_date === day))
}

/** 一块对着这份记录没有(哪一种都算:补认按 sameAdd,其余按 sameCut);day 是块所在的这一处是哪一天(同 sameAdd)。 */
export function blockHasCut(c: Pick<AnnCut, 'node' | 'seen' | 'start' | 'end' | 'deny' | 'add' | 'ref' | 'sample_date'>,
                            b: { node: string; seen: readonly (readonly [string, string])[]; ref?: readonly [string, string] },
                            day: string | null): boolean {
  return isAdd(c) ? sameAdd(c, b.node, b.ref, day) : sameCut(c, b.node, b.seen)
}

/** 一条记录的行首挂着的 node 对得上的切法记录(删反馈时提示「切法记录留着」用)。cuts 已按股票、app 筛好;day 是
 *  这条记录这一处是哪一天(同 sameAdd;反馈为 null)。 */
export function cutsOfLines(cuts: readonly AnnCut[], lines: readonly { nodes?: readonly AnnLineNode[] }[],
                            day: string | null): AnnCut[] {
  return cuts.filter(c => lines.some(l => (l.nodes ?? []).some(b => blockHasCut(c, b, day))))
}

/** 草稿两头都没动(拨过、认可过的那种;存的时候已有的那份就删掉)。 */
export const isBlank = (d: HeadMoves): boolean => d.start === undefined && d.end === undefined
/** 草稿什么都没说:两头都没动、不是否认、也不是补认(存的时候已有的那份就删掉)。 */
export const isEmptyCut = (d: HeadMoves & { deny?: true; add?: true }): boolean => isBlank(d) && !d.deny && !d.add

/**
 * 要存的草稿里,用户那段和同一个 node 上另一份(别的草稿,或没被草稿顶替、也不会被删的已有记录)相交的 node 名
 * (按第一次出现去重):存储会整批拒收,面板先拦下。stored 已按股票、app 筛好。
 */
export function clashingNodes(drafts: readonly CutDraft[], stored: readonly AnnCut[]): string[] {
  const live = drafts.filter(d => !isEmptyCut(d))
  const others = stored.filter(c => !drafts.some(d => d.id === c.id))
  const out: string[] = []
  live.forEach((d, i) => {
    const mine = cutSpan(d)
    if (!mine) return
    const hit = (c: Pick<AnnCut, 'node' | 'seen' | 'start' | 'end' | 'deny' | 'add'>) => {
      const sp = c.node === d.node ? cutSpan(c) : null
      return !!sp && overlaps(sp, mine)
    }
    if ((others.some(hit) || live.some((x, j) => j !== i && hit(x))) && !out.includes(d.node)) out.push(d.node)
  })
  return out
}

/**
 * 前端照眼前这一版算的 ends(同后端 check_cut 的 ends,只算 hit):shapes 是这只股票当前版每个 hit 的四样
 * (按 hits 的先后),dates 是交易日,refNode 是 mapping 声明的基准 node。动过的头才有项;一个都没认出时 app 为空。
 */
export function cutEnds(cut: Pick<AnnCut, 'node' | 'seen' | 'start' | 'end' | 'ref'>, shapes: readonly HitShape[],
                        dates: readonly string[], refNode: string | null): { start?: CutCheckEnd; end?: CutCheckEnd } {
  const user = cutSpan(cut)
  const ref = cut.ref
  const byRef = new Set<number>()
  if (ref && refNode !== null) shapes.forEach((h, i) => { if (h.refs.some(s => overlaps(s, ref))) byRef.add(i) })
  const byUser = new Set<number>()
  if (user && (!byRef.size || cut.node === refNode)) {
    shapes.forEach((h, i) => { if ((h.nodes[cut.node] ?? []).some(s => overlaps(s, user))) byUser.add(i) })
  }
  const hits = [...new Set([...byRef, ...byUser])].sort((a, b) => a - b)
  // 各 hit 绑的这个 node 的事件:相同的并成一组(按第一次出现的先后)
  const groups = new Map<string, { spans: Span[]; hits: number[] }>()
  for (const i of hits) {
    const g = shapes[i].nodes[cut.node] ?? []
    if (!g.length) continue
    const k = JSON.stringify(g)
    const cur = groups.get(k)
    if (cur) cur.hits.push(i)
    else groups.set(k, { spans: g, hits: [i] })
  }
  const index = new Map(dates.map((d, i) => [d, i] as const))
  const out: { start?: CutCheckEnd; end?: CutCheckEnd } = {}
  for (const which of ['start', 'end'] as const) {
    const mine = cut[which]
    if (mine === undefined) continue
    const rows: CutCheckEnd['app'] = []
    for (const g of groups.values()) {
      const day = hullOf(g.spans)![endIndex(which)]
      const a = index.get(day), b = index.get(mine)
      const diff = a !== undefined && b !== undefined ? a - b : null
      for (const hit of g.hits) rows.push({ hit, day, diff })
    }
    out[which] = { user: mine, app: rows, varied: new Set(rows.map(r => r.day)).size > 1 }
  }
  return out
}

/** 差几根的说法:app 比你的早 / 晚几根;不在图上的交易日里为 null。 */
function barsText(diff: number | null): Bi {
  if (diff === null) return bi('not on the chart', '不在图上')
  const n = Math.abs(diff)
  return diff < 0 ? bi(`${n} bar${n === 1 ? '' : 's'} earlier`, `早 ${n} 根`)
    : bi(`${n} bar${n === 1 ? '' : 's'} later`, `晚 ${n} 根`)
}

/**
 * `≠app` 的悬停:动过(含认可)的那一头里,有和 app 那天不同的就写出来(每头一行:你的那天、app 的各个日子与差几根;
 * 同一个日子只写一次);都相同、或 app 这里认不出这一组(没有项)时为 null,不挂。ends 是 cutEnds 或状态接口的
 * check.ends。
 */
export function tagTitle(ends: { start?: CutCheckEnd; end?: CutCheckEnd } | null | undefined): Bi | null {
  if (!ends) return null
  const rows: Bi[] = []
  for (const which of ['start', 'end'] as const) {
    const e = ends[which]
    if (!e || e.app.every(r => r.day === e.user)) continue
    const seen = new Set<string>()
    const parts = e.app.filter(r => r.day !== e.user && !seen.has(r.day) && seen.add(r.day))
      .map(r => biJoin([bi(`${r.day} (`, `${r.day}（`), barsText(r.diff), bi(')', '）')]))
    rows.push(biJoin([bi(`${which}: yours ${e.user}; app `, `${which}：你的 ${e.user}；app `), biJoin(parts, bi(', ', '，'))]))
  }
  if (!rows.length) return null
  return biJoin([bi('differs from how the app cuts it here now (only a fact, not a verdict on the app)',
                    '和 app 这里现在的切法不同（只陈述事实，不评判 app 对错）'), ...rows], '\n')
}
