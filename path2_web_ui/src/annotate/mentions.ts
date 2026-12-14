/**
 * 认引用:用户写的一段文字里,哪几处写到了哪个特征、各是三种状态里的哪一种。原话编辑器画线、提示列表的处数都照它;
 * 会话那边是后端 path2_web/annotation/mentions.py 的同一条规则(规格 .scratch/feature-unification/spec.md 第 2 节
 * 「认的规则」)。纯函数,不碰网络和界面。两份实现都要逐例通过共用例句表
 * tests/path2_web/fixtures/mention_examples.json(唯一的事实来源;前端的测试是 tests/annotate.mention-examples.spec.ts),
 * 改认法时两边和例句表一起改。
 *
 * 输入(和存储、改名记录两边的接口,改形状要一起改):
 * - body:一段文字连同里面的主动引用,只带原子的写法(字串与 {atom: 字} 交替);没有主动引用的给一个字串。存储里的
 *   原话还可能带着行里的退出 {exit: 字}、记录上还可能带着 note_exits,要先摊成只带原子的 body 和 exits(annotate/exits.ts
 *   的 bodyMarks、recordMentionLines,即后端 store.body_marks、text_marks 的同一种摊法)再传进来;
 * - kind:记录种类,feedback(含盲看标记)/ sample / pattern_definition / feature_definition / box_note;
 * - features:特征清单 {id, name, auto_match?};auto_match 为 false 是自动匹配关着,缺这个键或 true 都是开着;
 *   名字去掉首尾空白(BLANK 里的字,同后端)后比,空名字不参与;
 * - owner:kind 为 feature_definition 时定义的主人(特征编号);
 * - history:名字历史 {旧名: [这个旧名现在指向的特征编号…]};
 * - exits:退出的各处 [[起, 止), …]。
 * 今天页面上的调用方不给 history;exits 由调用方摊开存储时给(annotate/hints.ts 的 featureMarks、buildHintPool)。
 *
 * 位置(exits 的输入、输出的 s / e)一律按字数算——一个 Unicode 字符算一个,和 Python 的 str 下标一样,不按 JS 字串的
 * UTF-16 单位;原话编辑器要在文本区里画线时用 utf16Offsets 换算。
 *
 * 规则(同后端模块说明):
 * - 主动引用(marked):每个 {atom}。字是某个特征现在的名字就是它(current);不是时查名字历史,恰好指向特征清单里的一个
 *   特征就认成它(former),指向不止一个或查不到(含清单里没有的编号)就没接上(unlinked,fids 为空)。现在的名字优先。
 *   自动匹配开关不管主动引用。
 * - 自动匹配(auto_matched):主动引用之外、退出之外的字里从左往右,每处取能对上的最长名字(全部特征现在的名字一起比
 *   长短),对上了就跳过。只认现在的名字。同名的几条当一个特征:其中有一条是特征定义的主人自己、或有一条自动匹配关着,
 *   这个名字就不算,但照样盖住里面的短名字。
 * - 主动引用是边界,不跨着它认名字,它里面的短名字也不另算(没接上的同样)。
 * - 退出(exited):重叠的区间先并起来;压着主动引用的,那个主动引用整处退出;主动引用之外的那一截自成一处退出,不再往里
 *   认名字,也是边界(特征按现在的名字认,对不上为 unlinked)。退出的各处照样输出;算数的只有 marked、auto_matched。
 * - 同名的几个特征一起列在 fids 里,按特征清单的次序;输出按起点排。
 */
import type { AnnAtomPart } from './model'

/** 记录种类(这段文字是哪一种)。 */
export type MentionKind = 'feedback' | 'sample' | 'pattern_definition' | 'feature_definition' | 'box_note'
/** 三种状态:主动引用、自动匹配、退出。 */
export type MentionState = 'marked' | 'auto_matched' | 'exited'
/** 指的特征怎么认出来的:现在的名字、照名字历史认的旧名、没接上。 */
export type MentionLink = 'current' | 'former' | 'unlinked'

/** 认引用要的特征的样子(多带的键不管)。 */
export interface MentionFeature { id: string; name: string; auto_match?: boolean }
/** 一处引用:[s, e) 按字数,text 是那几个字,fids 是它指的特征(没接上为空)。 */
export interface Mention {
  s: number
  e: number
  text: string
  fids: string[]
  state: MentionState
  link: MentionLink
  kind: MentionKind
}
/** 定义的主人、名字历史、退出的各处(都可不给)。 */
export interface MentionOpts {
  owner?: string | null
  history?: Readonly<Record<string, readonly string[]>>
  exits?: readonly (readonly [number, number])[]
}

/** 名字首尾去掉的字(后端 mentions.py 的 BLANK 同一组;不用 trim,两种语言 trim 掉的字不一样)。 */
const BLANK = '[ \\t\\n\\r\\f\\v\\u00a0\\u3000\\ufeff]'
const EDGES = new RegExp(`^${BLANK}+|${BLANK}+$`, 'g')
/** 特征名去掉首尾空白(认引用比名字时就按它)。 */
export const trimName = (name: string): string => name.replace(EDGES, '')

/** 这一处算引用了 fids 里的特征:没退出、接上了特征。 */
export const counted = (m: Mention): boolean => m.state !== 'exited' && m.fids.length > 0

/** body → 按字切开的全文与主动引用的 [起, 止)(按字数)。 */
function split(body: readonly (string | AnnAtomPart)[] | string): { chars: string[]; marks: [number, number][] } {
  if (typeof body === 'string') return { chars: Array.from(body), marks: [] }
  const chars: string[] = []
  const marks: [number, number][] = []
  for (const part of body) {
    const cs = Array.from(typeof part === 'string' ? part : part.atom)
    if (typeof part !== 'string') marks.push([chars.length, chars.length + cs.length])
    chars.push(...cs)
  }
  return { chars, marks }
}

/** 退出的各处截到 [0, n) 里、重叠的并起来(只挨着的不并),按起点排。 */
function merged(exits: readonly (readonly [number, number])[], n: number): [number, number][] {
  const spans = exits.map(([a, b]) => [Math.max(0, a), Math.min(n, b)] as [number, number])
    .sort((x, y) => x[0] - y[0] || x[1] - y[1])
  const out: [number, number][] = []
  for (const [a, b] of spans) {
    if (a >= b) continue
    const last = out[out.length - 1]
    if (last && a < last[1]) last[1] = Math.max(last[1], b)
    else out.push([a, b])
  }
  return out
}

/**
 * 一段文字里的各处引用(规则与参数见模块说明),按起点排。
 * @param body 一段文字连同里面的主动引用(存储里一行原话的 body),或一个字串
 * @param kind 记录种类
 * @param features 特征清单
 */
export function mentions(body: readonly (string | AnnAtomPart)[] | string, kind: MentionKind, features: readonly MentionFeature[],
                         opts: MentionOpts = {}): Mention[] {
  const { chars, marks } = split(body)
  const cuts = merged(opts.exits ?? [], chars.length)
  const byName = new Map<string, MentionFeature[]>()
  for (const f of features) {
    const name = trimName(f.name ?? '')
    if (name) (byName.get(name) ?? byName.set(name, []).get(name)!).push(f)
  }
  const known = new Set(features.map(f => f.id))
  const names = [...byName.keys()].map(n => ({ n, cs: Array.from(n) })).sort((a, b) => b.cs.length - a.cs.length)
  const slice = (s: number, e: number) => chars.slice(s, e).join('')
  const current = (word: string) => (byName.get(word) ?? []).map(f => f.id)
  const out: Mention[] = []
  const place = (s: number, e: number, fids: string[], state: MentionState, link: MentionLink) =>
    out.push({ s, e, text: slice(s, e), fids, state, link, kind })

  for (const [s, e] of marks) {
    const word = slice(s, e)
    let fids = current(word)
    let link: MentionLink = 'current'
    if (!fids.length) {
      const old = [...new Set(opts.history?.[word] ?? [])].filter(id => known.has(id))
      ;[fids, link] = old.length === 1 ? [old, 'former'] : [[], 'unlinked']
    }
    place(s, e, fids, cuts.some(([a, b]) => a < e && s < b) ? 'exited' : 'marked', link)
  }

  const startsAt = (cs: string[], i: number) => cs.every((c, k) => chars[i + k] === c)
  const scan = (s: number, e: number) => {
    let i = s
    while (i < e) {
      const hit = names.find(x => i + x.cs.length <= e && startsAt(x.cs, i))
      if (!hit) { i += 1; continue }
      const same = byName.get(hit.n)!
      if (!same.some(f => f.id === opts.owner || f.auto_match === false)) {
        place(i, i + hit.cs.length, same.map(f => f.id), 'auto_matched', 'current')
      }
      i += hit.cs.length
    }
  }

  const edges = [0, ...marks.flat(), chars.length]
  for (let k = 0; k + 1 < edges.length; k += 2) {          // 主动引用之间的各段普通字
    const s = edges[k], e = edges[k + 1]
    let at = s
    for (const [a0, b0] of cuts) {
      const a = Math.max(a0, s), b = Math.min(b0, e)
      if (a >= b) continue
      scan(at, a)
      const fids = current(slice(a, b))
      place(a, b, fids, 'exited', fids.length ? 'current' : 'unlinked')
      at = b
    }
    scan(at, e)
  }
  return out.sort((x, y) => x.s - y.s)
}

/**
 * 按字数的位置 → 这段字在 JS 字串里的位置(UTF-16 单位):返回的数组第 k 项是第 k 个字的起点,最后一项是全长。
 * 原话编辑器拿它把 mentions 的 s / e 换成文本区里的位置。
 */
export function utf16Offsets(text: string): number[] {
  const out = [0]
  for (const c of text) out.push(out[out.length - 1] + c.length)
  return out
}
