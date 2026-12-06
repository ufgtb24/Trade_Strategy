/**
 * 原话一行里的原子(原子反馈 spec 第 1 节「原话编辑器的做法」「标原子」、第 4 节「原子」、第 5 节原话的存法):
 * 纯函数,不碰界面;编辑器在 components/LinesEditor.vue,草稿行在 annotate/draftLines.ts。
 *
 * 编辑时一行原话是一段纯文字 text 加它里面的原子区间 atoms(AtomSpan,按 UTF-16 下标,只在页面里用、不存);
 * 存进记录时换成字串与原子交替的 body(bodyOf;打开时 fromBody 换回),不存字符偏移。原子的身份就是它的字:
 * 原子里的字不能改,只能整个删,所以 text.slice(s, e) 一直是标它时的那几个字。
 *
 * 原子区间的规矩:按起点排好、互不重叠(相邻可以,两个原子挨着是两件事)、非空、不含换行(换行就是另起一行)。
 *
 * 改动与原子(textarea 做法:原生 textarea 收字,原子画在字底下的灰底高亮层上):
 * - findEdit:一次 input 前后的两段字,认出改了哪一段(从哪起、删到哪、插了什么);同样说得通的几种认法里,
 *   先挑不碰坏原子的,再挑和改动前的选区最对得上的(见 EditHint)。做法照 react-mentions 的 applyChangeToValue;
 * - applyEdit:按这次改动挪原子。整个落在删掉那段里的原子随字一起没了;只被碰到一部分的(从中间删、在中间插字)
 *   是「碰到原子的改动」,这个原子整个删掉——它剩下的字在新字里的位置作为 cuts 交回,由调用方再删
 *   (removeRanges;输入法组字中不能改输入框的值,留到组字结束再删,见 LinesEditor.vue);
 * - snapCaret / snapSelection:光标、选区落进原子就吸到边上;
 * - markAtom:选中的一段字标成原子(去掉首尾空白;碰到已有原子的不标);
 * - atomAt / unmarkAtom:光标挨着、落在的那个原子,去掉它的标记、字不动(`to text`,spec 第 1 节「原子退回普通文字」);
 * - bodyWithoutAtom:存下的原话里某个原子都退回普通文字(侧栏的 `all to text`,见 annotate/atomToText.ts);
 * - atomEndingAt / atomStartingAt:光标紧贴原子的哪一边(Backspace / Delete 整个删、←/→ 一下跨过原子)。
 *
 * 退出(这一处引用退回普通的字、不算,`.scratch/feature-unification/spec.md` 第 4 节;存法见 annotate/model.ts 的
 * AnnExitPart):编辑时和原子一样是这一行字里的区间(ExitSpan,UTF-16 下标,只在页面里用),存成 body 里的 {exit}。
 * 规矩:按起点排好、互不重叠、也不和原子重叠、非空、不含换行。和原子不同,退出的字是普通的字:
 * - 光标、选区不吸边,字照样能改;
 * - 随字移动(moveExits):改动之前的不动、之后的平移,改了它旁边的字仍然退着;改到它里面的字(在中间插字、删掉
 *   一部分)或整个删掉,只去掉这一处退出的标记,字照这次改动改(不像原子那样把剩下的字也删掉);
 * - exitAtom / exitAuto:`to text` 把一处主动引用(原子,记下 prior: 'atom')或一处自动匹配上的字变成退出;
 *   restoreExit:恢复成退出前的状态(原来是原子的变回原子,不是的去掉标记、照认);
 * - spanAt:光标、选区挨着或落在哪一个区间上(atomAt 的同一种认法,`to text` 认原子、自动匹配、退出都用它)。
 */
import { isAtomPart, isExitPart, partText, type AnnBodyPart } from './model'

/** 原子在这一行字里的起止(UTF-16 下标,[s, e))。 */
export interface AtomSpan { s: number; e: number }

/** 退出在这一行字里的起止(UTF-16 下标,[s, e));prior 为 'atom' 是原来是原子(恢复时变回原子),不带的原来是
 *  自动匹配上的字(恢复时去掉标记、照认)。 */
export interface ExitSpan { s: number; e: number; prior?: 'atom' }

/** 一次改动:从 start 起删到 remEnd(不含),插进 ins。 */
export interface Edit { start: number; remEnd: number; ins: string }

/**
 * 认改动时参照的改动前选区 [s, e)(组字时是组字的起点,s = e):选中了字时,删掉的应正好是选中的那段;
 * 光标往回删(Backspace、Ctrl+Backspace)时,删掉的那段应收在光标处;别的(打字、往前删)应从光标处起。
 * 只给一个数等于光标在那里、不是往回删。
 */
export type EditHint = number | { s: number; e: number; backward?: boolean }

/** 一种认法和改动前选区差多少(越小越像) */
function hintCost(c: Edit, hint: EditHint): number {
  const h = typeof hint === 'number' ? { s: hint, e: hint, backward: false } : hint
  if (h.s < h.e) return Math.abs(c.start - h.s) + Math.abs(c.remEnd - h.e)
  return h.backward ? Math.abs(c.remEnd - h.s) : Math.abs(c.start - h.s)
}

/** 一份原子区间的拷贝(不和草稿共用对象)。 */
export const copyAtoms = (atoms: readonly AtomSpan[]): AtomSpan[] => atoms.map(a => ({ s: a.s, e: a.e }))

/** 两份原子区间一样不一样。 */
export function sameAtoms(a: readonly AtomSpan[] | undefined, b: readonly AtomSpan[] | undefined): boolean {
  const x = a ?? [], y = b ?? []
  return x.length === y.length && x.every((p, i) => p.s === y[i].s && p.e === y[i].e)
}

/** 一份退出区间的拷贝(不和草稿共用对象;prior 有才带)。 */
export const copyExits = (exits: readonly ExitSpan[]): ExitSpan[] =>
  exits.map(x => (x.prior ? { s: x.s, e: x.e, prior: x.prior } : { s: x.s, e: x.e }))

/** 两份退出区间一样不一样(连 prior)。 */
export function sameExits(a: readonly ExitSpan[] | undefined, b: readonly ExitSpan[] | undefined): boolean {
  const x = a ?? [], y = b ?? []
  return x.length === y.length && x.every((p, i) => p.s === y[i].s && p.e === y[i].e && p.prior === y[i].prior)
}

/** 一行字加原子、退出区间 → 存进记录的 body:字串、原子与退出交替,相邻字串并成一个,空串去掉。 */
export function bodyOf(text: string, atoms: readonly AtomSpan[] = [], exits: readonly ExitSpan[] = []): AnnBodyPart[] {
  const out: AnnBodyPart[] = []
  const pushText = (t: string) => {
    if (!t) return
    const last = out[out.length - 1]
    if (typeof last === 'string') out[out.length - 1] = last + t
    else out.push(t)
  }
  const marks = [...atoms.map(a => ({ s: a.s, e: a.e, exit: false, prior: undefined as 'atom' | undefined })),
                 ...exits.map(x => ({ s: x.s, e: x.e, exit: true, prior: x.prior }))].sort((a, b) => a.s - b.s)
  let i = 0
  for (const m of marks) {
    pushText(text.slice(i, m.s))
    const t = text.slice(m.s, m.e)
    out.push(!m.exit ? { atom: t } : m.prior ? { exit: t, prior: m.prior } : { exit: t })
    i = m.e
  }
  pushText(text.slice(i))
  return out
}

/** 存下的 body → 一行字加原子、退出区间(bodyOf 的反过来)。 */
export function fromBody(body: readonly AnnBodyPart[]): { text: string; atoms: AtomSpan[]; exits: ExitSpan[] } {
  let text = ''
  const atoms: AtomSpan[] = []
  const exits: ExitSpan[] = []
  for (const e of body) {
    const t = partText(e)
    if (isAtomPart(e)) atoms.push({ s: text.length, e: text.length + t.length })
    else if (isExitPart(e)) exits.push(e.prior ? { s: text.length, e: text.length + t.length, prior: e.prior }
      : { s: text.length, e: text.length + t.length })
    text += t
  }
  return { text, atoms, exits }
}

/** 两段 body 一样不一样(逐元素比字与种类;退出连 prior 也比)。 */
export function sameBody(a: readonly AnnBodyPart[], b: readonly AnnBodyPart[]): boolean {
  return a.length === b.length && a.every((x, i) => {
    const y = b[i]
    if (typeof x === 'string' || typeof y === 'string') return x === y
    if (isAtomPart(x)) return isAtomPart(y) && x.atom === y.atom
    return isExitPart(y) && x.exit === y.exit && x.prior === y.prior
  })
}

/** 这次改动碰坏了哪个原子:删的那段只盖住它一部分,或者在它中间插字。 */
function breaks(a: AtomSpan, ed: Edit): boolean {
  if (ed.remEnd > ed.start) return a.s < ed.remEnd && a.e > ed.start && !(a.s >= ed.start && a.e <= ed.remEnd)
  return a.s < ed.start && ed.start < a.e
}

/**
 * 一次 input 前后的两段字 → 这次改了哪一段。前后各取最长的相同部分,剩下的就是改动;同一种结果的改法可能有几种
 * (在「阴跌阴跌」后面再打「阴跌」插在哪都说得通;普通字「跌」紧跟原子「跌」时往回删一个字,删哪个都说得通),
 * 依次往前试,先挑不碰坏原子的、再挑和改动前选区最对得上的(hintCost)。
 * @param old 改之前的字
 * @param nv 改之后的字(textarea 现在的值)
 * @param hint 改动前的选区与删的方向(见 EditHint)
 * @param atoms 改之前的原子区间
 */
export function findEdit(old: string, nv: string, hint: EditHint, atoms: readonly AtomSpan[]): Edit {
  let p = 0
  const m = Math.min(old.length, nv.length)
  while (p < m && old[p] === nv[p]) p++
  let q = 0
  while (q < m - p && old[old.length - 1 - q] === nv[nv.length - 1 - q]) q++
  const cands: Edit[] = []
  for (let s = p; s >= Math.max(0, p - 64); s--) {
    const shift = p - s, remEnd = old.length - q - shift, insEnd = nv.length - q - shift
    if (remEnd < s || insEnd < s) break
    const ins = nv.slice(s, insEnd)
    if (old.slice(0, s) + ins + old.slice(remEnd) !== nv) break
    cands.push({ start: s, remEnd, ins })
  }
  if (!cands.length) return { start: p, remEnd: old.length - q, ins: nv.slice(p, nv.length - q) }
  const bad = (c: Edit) => (atoms.some(a => breaks(a, c)) ? 1 : 0)
  cands.sort((x, y) => (bad(x) - bad(y)) || (hintCost(x, hint) - hintCost(y, hint)))
  return cands[0]
}

/**
 * 按一次改动挪原子:改动之前的原子不动,之后的平移,整个落在删掉那段里的随字没了;被碰坏的原子整个删掉,
 * 它剩下的字在改后的字里占的区间放进 cuts(由调用方 removeRanges 删掉,按起点从后往前排)。
 */
export function applyEdit(atoms: readonly AtomSpan[], ed: Edit): { atoms: AtomSpan[]; cuts: AtomSpan[] } {
  const d = ed.ins.length - (ed.remEnd - ed.start)
  const keep: AtomSpan[] = []
  const cuts: AtomSpan[] = []
  for (const a of atoms) {
    if (a.e <= ed.start) keep.push({ s: a.s, e: a.e })                         // 在改动之前(紧贴着打字也算)
    else if (a.s >= ed.remEnd) keep.push({ s: a.s + d, e: a.e + d })           // 在改动之后
    else if (ed.remEnd > ed.start && a.s >= ed.start && a.e <= ed.remEnd) { /* 整个落在删掉的那段里,随字没了 */ }
    else {
      // 碰坏了:删掉它剩下的字(在中间插字时前后两截都剩着)
      if (a.s < ed.start) cuts.push({ s: a.s, e: ed.start })
      if (a.e > ed.remEnd) cuts.push({ s: ed.remEnd + d, e: a.e + d })
    }
  }
  cuts.sort((x, y) => y.s - x.s)
  return { atoms: keep, cuts }
}

/**
 * 按一次改动挪退出(规矩见模块说明):改动之前的不动(紧贴着打字也算),之后的平移;整个落在删掉那段里的、被改到
 * 里面的字的,只去掉标记(字照这次改动改,不另删)。
 */
export function moveExits(exits: readonly ExitSpan[], ed: Edit): ExitSpan[] {
  const d = ed.ins.length - (ed.remEnd - ed.start)
  const out: ExitSpan[] = []
  for (const x of exits) {
    if (x.e <= ed.start) out.push({ ...x })
    else if (x.s >= ed.remEnd) out.push({ ...x, s: x.s + d, e: x.e + d })
  }
  return out
}

/**
 * 从字里删掉几段(cuts 互不重叠、任意顺序),原子、退出跟着平移,碰到被删段的原子、退出一并去掉;caret 跟着挪。
 * 返回新字、新原子、新退出、新光标。
 */
export function removeRanges(text: string, atoms: readonly AtomSpan[], cuts: readonly AtomSpan[], caret: number,
                             exits: readonly ExitSpan[] = [],
): { text: string; atoms: AtomSpan[]; exits: ExitSpan[]; caret: number } {
  let t = text
  let kept = copyAtoms(atoms)
  let xs = copyExits(exits)
  let c = caret
  for (const r of [...cuts].sort((x, y) => y.s - x.s)) {
    const n = r.e - r.s
    if (n <= 0) continue
    t = t.slice(0, r.s) + t.slice(r.e)
    kept = kept.filter(a => a.e <= r.s || a.s >= r.e).map(a => (a.s >= r.e ? { s: a.s - n, e: a.e - n } : a))
    xs = xs.filter(a => a.e <= r.s || a.s >= r.e).map(a => (a.s >= r.e ? { ...a, s: a.s - n, e: a.e - n } : a))
    c = c >= r.e ? c - n : c > r.s ? r.s : c
  }
  return { text: t, atoms: kept, exits: xs, caret: c }
}

/** 光标在不在某个原子里面(不算两边);在的话是哪个。 */
export function atomInside(atoms: readonly AtomSpan[], pos: number): AtomSpan | null {
  return atoms.find(a => a.s < pos && pos < a.e) ?? null
}
/** 结束在 pos 的原子(光标紧贴它右边)。 */
export function atomEndingAt(atoms: readonly AtomSpan[], pos: number): AtomSpan | null {
  return atoms.find(a => a.e === pos) ?? null
}
/** 从 pos 开始的原子(光标紧贴它左边)。 */
export function atomStartingAt(atoms: readonly AtomSpan[], pos: number): AtomSpan | null {
  return atoms.find(a => a.s === pos) ?? null
}

/**
 * 光标落进原子就吸到边上:dir 是刚才按方向键的方向(1 往右、-1 往左),按方向吸到那一边;没有方向(点进去的)
 * 吸到近的那一边,一样近吸到前面。不在原子里原样返回。
 */
export function snapCaret(atoms: readonly AtomSpan[], pos: number, dir: -1 | 0 | 1 = 0): number {
  const a = atomInside(atoms, pos)
  if (!a) return pos
  if (dir > 0) return a.e
  if (dir < 0) return a.s
  return pos - a.s <= a.e - pos ? a.s : a.e
}

/**
 * 选区落进原子就吸到边上(s < e;光标见 snapCaret)。prev 是吸附之前上一次的选区:
 * - 没有 prev(鼠标新拖出来的选区):两头都往外扩,包住整个原子;
 * - 有 prev:动了的那一头按它挪的方向吸(Shift+← 往回缩时越过原子,不会被弹回去),没动的那头往外扩。
 * 两头吸完重合了,选区缩成一个光标(落在动了的那一头)。返回 [s, e]。
 */
export function snapSelection(atoms: readonly AtomSpan[], s: number, e: number,
                              prev: { s: number; e: number } | null): [number, number] {
  const a1 = atomInside(atoms, s), a2 = atomInside(atoms, e)
  let ns = s, ne = e
  if (a1) ns = prev && s > prev.s && s !== prev.e ? a1.e : a1.s
  if (a2) ne = prev && e < prev.e && e !== prev.s ? a2.s : a2.e
  if (ns >= ne) {
    const at = prev && e !== prev.e ? ne : ns
    return [at, at]
  }
  return [ns, ne]
}

/** markAtom 标不了的原因:选中的只有空白(或没选中)、碰到已有的原子。 */
export type MarkRefusal = 'empty' | 'overlap'

/**
 * 选中的 [s, e) 标成原子:先去掉首尾空白;剩下为空、或和已有原子重叠的标不了(原子里不套原子)。
 * 返回新的原子区间(按起点排好)与标成的那一段;标不了返回原因。
 */
export function markAtom(text: string, atoms: readonly AtomSpan[], s: number, e: number,
): { atoms: AtomSpan[]; span: AtomSpan } | MarkRefusal {
  let a = Math.max(0, Math.min(s, e)), b = Math.min(text.length, Math.max(s, e))
  while (a < b && /\s/.test(text[a])) a++
  while (b > a && /\s/.test(text[b - 1])) b--
  if (a === b) return 'empty'
  if (atoms.some(x => x.s < b && x.e > a)) return 'overlap'
  const span = { s: a, e: b }
  return { atoms: [...copyAtoms(atoms), span].sort((x, y) => x.s - y.s), span }
}

/** 选中的 [s, e) 能不能标成原子(markAtom 标得成)。 */
export function canMark(text: string, atoms: readonly AtomSpan[], s: number, e: number): boolean {
  return typeof markAtom(text, atoms, s, e) !== 'string'
}

/**
 * 光标、选区挨着或落在哪一个原子上(`to text` 把它变成退出):选中了字时,选区整个落在一个原子里(含正好是它);
 * 光标在原子里面时是那一个;光标紧贴原子时先取结束在这里的(光标在它后面,同 Backspace 整个删的那个),再取从这里
 * 开始的(两个原子挨着、光标在中间时取前面那个)。都没有为 null。
 */
export function atomAt(atoms: readonly AtomSpan[], s: number, e: number): AtomSpan | null {
  return spanAt(atoms, s, e)
}

/** 光标、选区挨着或落在一组互不重叠的区间里的哪一个(认法同 atomAt);都没有为 null。 */
export function spanAt<T extends AtomSpan>(spans: readonly T[], s: number, e: number): T | null {
  const a = Math.min(s, e), b = Math.max(s, e)
  if (a < b) return spans.find(x => x.s <= a && b <= x.e) ?? null
  return spans.find(x => x.s < a && a < x.e) ?? spans.find(x => x.e === a) ?? spans.find(x => x.s === a) ?? null
}

/** 去掉一个原子的标记(字不动):原子区间里拿掉起止和 span 一样的那个。 */
export function unmarkAtom(atoms: readonly AtomSpan[], span: AtomSpan): AtomSpan[] {
  return atoms.filter(x => x.s !== span.s || x.e !== span.e).map(x => ({ s: x.s, e: x.e }))
}

/** 按起点排好的一份退出区间(拷贝)。 */
const sortedExits = (exits: readonly ExitSpan[]): ExitSpan[] => copyExits(exits).sort((a, b) => a.s - b.s)

/** 和 span 重叠的退出去掉(标原子时:新原子盖住的退出标记作废)。 */
export function dropExits(exits: readonly ExitSpan[], span: AtomSpan): ExitSpan[] {
  return copyExits(exits.filter(x => x.e <= span.s || x.s >= span.e))
}

/** `to text` 对一个原子:它从原子里拿掉、变成一处退出(prior: 'atom',恢复时变回原子);字不动。 */
export function exitAtom(atoms: readonly AtomSpan[], exits: readonly ExitSpan[], span: AtomSpan,
): { atoms: AtomSpan[]; exits: ExitSpan[] } {
  return { atoms: unmarkAtom(atoms, span), exits: sortedExits([...exits, { s: span.s, e: span.e, prior: 'atom' }]) }
}

/** `to text` 对一处自动匹配上的字:这几个字变成一处退出(不带 prior,恢复时照认);字不动。 */
export function exitAuto(exits: readonly ExitSpan[], span: AtomSpan): ExitSpan[] {
  return sortedExits([...exits, { s: span.s, e: span.e }])
}

/** 恢复一处退出:原来是原子的(prior: 'atom')变回原子,不是的去掉标记(照认);字不动。 */
export function restoreExit(atoms: readonly AtomSpan[], exits: readonly ExitSpan[], x: ExitSpan,
): { atoms: AtomSpan[]; exits: ExitSpan[] } {
  const rest = copyExits(exits.filter(y => y.s !== x.s || y.e !== x.e))
  if (x.prior !== 'atom') return { atoms: copyAtoms(atoms), exits: rest }
  return { atoms: [...copyAtoms(atoms), { s: x.s, e: x.e }].sort((a, b) => a.s - b.s), exits: rest }
}

/** 存下的原话里有没有字为 atom 的原子(退出不算)。 */
export function bodyHasAtom(body: readonly AnnBodyPart[], atom: string): boolean {
  return body.some(x => isAtomPart(x) && x.atom === atom)
}

/**
 * 存下的原话里字为 atom 的原子都退回普通文字:换成同样的字,和前后的字串并成一个;别的原子、退出照旧。字一个不动,
 * 所以连出的字(lineText)不变。返回新的一份,不改入参。
 */
export function bodyWithoutAtom(body: readonly AnnBodyPart[], atom: string): AnnBodyPart[] {
  const out: AnnBodyPart[] = []
  for (const x of body) {
    if (isAtomPart(x) && x.atom !== atom) { out.push({ atom: x.atom }); continue }
    if (isExitPart(x)) { out.push(x.prior ? { exit: x.exit, prior: x.prior } : { exit: x.exit }); continue }
    const t = partText(x)
    if (!t) continue
    const last = out[out.length - 1]
    if (typeof last === 'string') out[out.length - 1] = last + t
    else out.push(t)
  }
  return out
}

/**
 * 存下的原话里字为 atom 的原子都换成字为 to 的原子(改原子的字):别的原子、退出、普通的字照旧。返回新的一份,
 * 不改入参。to 已经是另一个原子的字时,两个原子从此是同一个。
 */
export function bodyRenamed(body: readonly AnnBodyPart[], atom: string, to: string): AnnBodyPart[] {
  return body.map(x => (typeof x === 'string' ? x : isAtomPart(x) ? { atom: x.atom === atom ? to : x.atom }
    : x.prior ? { exit: x.exit, prior: x.prior } : { exit: x.exit }))
}

/** 原子区间整体平移 d(并行、拆行时用)。 */
export const shiftAtoms = (atoms: readonly AtomSpan[], d: number): AtomSpan[] => atoms.map(a => ({ s: a.s + d, e: a.e + d }))
/** 退出区间整体平移 d(并行、拆行时用)。 */
export const shiftExits = (exits: readonly ExitSpan[], d: number): ExitSpan[] => exits.map(x => ({ ...x, s: x.s + d, e: x.e + d }))

/**
 * 一段可能带换行的字(粘贴进来的)连同原子、退出,按换行拆成几行;每行的原子、退出换成这一行里的下标。原子、退出
 * 不跨换行(它们里面没有换行,粘进来的字不是原子),跨的(不该有)丢掉标记、字留着。
 */
export function splitByNewlines(text: string, atoms: readonly AtomSpan[], exits: readonly ExitSpan[] = [],
): { text: string; atoms: AtomSpan[]; exits: ExitSpan[] }[] {
  const out: { text: string; atoms: AtomSpan[]; exits: ExitSpan[] }[] = []
  const re = /\r?\n/g
  let from = 0
  let m: RegExpExecArray | null
  const take = (to: number) => {
    out.push({ text: text.slice(from, to),
               atoms: atoms.filter(a => a.s >= from && a.e <= to).map(a => ({ s: a.s - from, e: a.e - from })),
               exits: exits.filter(a => a.s >= from && a.e <= to).map(a => ({ ...a, s: a.s - from, e: a.e - from })) })
  }
  while ((m = re.exec(text))) { take(m.index); from = m.index + m[0].length }
  take(text.length)
  return out
}
