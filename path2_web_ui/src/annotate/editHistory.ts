/**
 * 原话编辑器自己的撤销栈(原子反馈 spec 第 1 节「原话编辑器的做法」:程序改输入框的值会打乱浏览器原生的撤销记录,
 * 所以用快照栈,截下 Ctrl+Z / Ctrl+Y 与右键菜单的撤销)。纯函数,不碰界面;编辑器在 components/LinesEditor.vue。
 *
 * 快照只装原话:每行的字、原子与退出区间、原来的样子(base)和整行挑来的那一条(pick),外加光标;不装行首。撤销 /
 * 重做把各行的字与原子、退出换回去(挑来的那一条跟着换:撤掉一次整行挑选,这一行就不再连着挑来的那一条),行首照现在的带上——行首挂的 node、拨过的头、`×n` 绑的那一组都由装编辑器的一方另管(反馈面板的切法草稿按
 * node 与绑的那组认),整份连行首一起回滚会让两边对不上。
 *
 * 行的身份:编辑器给每行一个编号(ids,和各行一一对应,只在编辑器里用、不存),快照按编号认行:
 * - 快照里有、现在也有的行:换回快照里的字与原子,行首照现在的;
 * - 快照里有、现在没有的行(之后被并回上一行的,它当时没有行首):照快照重建,不带行首;
 * - 现在有、快照里没有的行:没有行首的(之后另起、粘贴拆出来的)去掉,它的字在快照里本来就在别的行里;
 *   有行首的(另起之后又挂上了 node)留下、跟在它前面那一行后面,但字清空:它的字在快照里同样在别的行里,
 *   照现在的留着就重复了(点 node 按钮另起的空行不受影响,编辑器认得出它,见下一条)。
 * 编辑器之外改了各行(点 node 按钮挂上、拿掉、另起一行):只是行首变了、或多了一行空着的(followExternal 认得出)
 * 时,把栈顶的快照换成现在的样子(rebaseTop),这一下不算一步撤销;认不出的(挑了一条旧形状的 issue 把各行整个换掉)
 * 清空重来。从提示里挑的(原子、特征名、整行)由编辑器自己改,算一步。面板关旧开新时也清空重来。
 *
 * 连着打字并成一步:同一行上、间隔不到 COALESCE_MS 的打字快照并成一个。
 */
import { headed, withText, type DraftLine } from './draftLines'
import { copyAtoms, copyExits, sameAtoms, sameExits, type AtomSpan, type ExitSpan } from './atomText'
import type { AnnLine } from './model'
import type { LinePick } from './hints'

/** 快照里的一行:编号、字、原子区间、退出区间、原来的样子、整行挑来的那一条。 */
export interface RowSnap { id: number; text: string; atoms: AtomSpan[]; exits: ExitSpan[]; base?: AnnLine; pick?: LinePick }
/** 光标:第几行、选区起止。 */
export interface Caret { line: number; s: number; e: number }
/** 一份快照。kind 为 type(打字,连着的并成一步)或 edit(自成一步的改动:整删原子、标原子、另起一行、并行、
 *  粘贴、输入法一次上屏……)。 */
export interface Snapshot { rows: RowSnap[]; caret: Caret; kind: 'type' | 'edit'; t: number }
/** 撤销栈:stack[i] 是现在的样子,之前的可撤销、之后的可重做。 */
export interface History { stack: Snapshot[]; i: number }

/** 连着打字并成一步的间隔(毫秒,待验证)。 */
export const COALESCE_MS = 800
/** 栈里最多留几步(待验证)。 */
export const HISTORY_MAX = 200

/** 各行现在的样子 → 快照里的各行。 */
export function captureRows(lines: readonly DraftLine[], ids: readonly number[]): RowSnap[] {
  return lines.map((l, k) => {
    const r: RowSnap = { id: ids[k], text: l.text, atoms: copyAtoms(l.atoms ?? []), exits: copyExits(l.exits ?? []) }
    if (l.base) r.base = l.base
    if (l.pick) r.pick = l.pick
    return r
  })
}

/** 一个新的撤销栈,现在的样子是 first。 */
export function createHistory(first: Snapshot): History {
  return { stack: [first], i: 0 }
}

/** 两份快照里的原话一样不一样(行的编号、字、原子、退出、挑来的那一条)。 */
function sameRows(a: readonly RowSnap[], b: readonly RowSnap[]): boolean {
  return a.length === b.length && a.every((r, k) => r.id === b[k].id && r.text === b[k].text
    && sameAtoms(r.atoms, b[k].atoms) && sameExits(r.exits, b[k].exits) && r.pick === b[k].pick)
}

/**
 * 记下改完的样子:和栈顶的原话一样时不算一步(只换光标);丢掉可重做的那几步;打字且和栈顶是同一行上不久前的
 * 打字时并成一步(换掉栈顶);超过 HISTORY_MAX 步时丢最早的。
 */
export function pushSnap(h: History, snap: Snapshot): void {
  const top = h.stack[h.i]
  if (top && sameRows(top.rows, snap.rows)) {
    h.stack[h.i] = { ...top, caret: snap.caret }
    return
  }
  h.stack.length = h.i + 1
  if (top && snap.kind === 'type' && top.kind === 'type' && top.caret.line === snap.caret.line
      && snap.t - top.t < COALESCE_MS && h.i > 0) {
    h.stack[h.i] = snap
    return
  }
  h.stack.push(snap)
  h.i++
  if (h.stack.length > HISTORY_MAX) {
    h.stack.shift()
    h.i--
  }
}

/** 栈顶换成现在的样子(编辑器之外改了各行;不算一步),光标照旧。 */
export function rebaseTop(h: History, rows: RowSnap[]): void {
  const top = h.stack[h.i]
  h.stack[h.i] = { ...top, rows }
}

/** 撤销一步:返回要换回的那份快照;没有可撤销的返回 null。 */
export function undo(h: History): Snapshot | null {
  if (h.i <= 0) return null
  h.i--
  return h.stack[h.i]
}

/** 重做一步:返回要换回的那份快照;没有可重做的返回 null。 */
export function redo(h: History): Snapshot | null {
  if (h.i >= h.stack.length - 1) return null
  h.i++
  return h.stack[h.i]
}

/**
 * 把快照里的原话换回各行,行首照现在的(规则见模块说明)。
 * @param rows 快照里的各行
 * @param current 现在的各行
 * @param ids 现在各行的编号
 * @returns 换回之后的各行与它们的编号
 */
export function restoreRows(rows: readonly RowSnap[], current: readonly DraftLine[], ids: readonly number[],
): { lines: DraftLine[]; ids: number[] } {
  const now = new Map<number, DraftLine>()
  ids.forEach((id, k) => { if (current[k]) now.set(id, current[k]) })
  const inSnap = new Set(rows.map(r => r.id))
  // 现在有、快照里没有、带行首的行:跟在它前面那一行(快照里也有的)后面;前面没有的放在最前
  const extras = new Map<number | null, { id: number; line: DraftLine }[]>()
  let anchor: number | null = null
  current.forEach((line, k) => {
    const id = ids[k]
    if (inSnap.has(id)) { anchor = id; return }
    if (!headed(line)) return
    const list = extras.get(anchor) ?? []
    const { pick: _p, ...rest } = line
    list.push({ id, line: withText(rest, '') })
    extras.set(anchor, list)
  })
  const out: DraftLine[] = []
  const outIds: number[] = []
  const pushExtras = (key: number | null) => {
    for (const x of extras.get(key) ?? []) { out.push(x.line); outIds.push(x.id) }
  }
  pushExtras(null)
  for (const r of rows) {
    const cur = now.get(r.id)
    const { pick: _p, ...kept }: DraftLine = cur ?? (r.base ? { text: '', nodes: [], base: r.base } : { text: '', nodes: [] })
    const line = withText(kept, r.text, r.atoms, r.exits)
    if (r.pick) line.pick = r.pick
    out.push(line)
    outIds.push(r.id)
    pushExtras(r.id)
  }
  return { lines: out, ids: outIds }
}

/**
 * 编辑器之外改了各行之后,各行的编号还认不认得出:各行的字与原子、退出都没变(只是行首变了)时照旧;多了一行空着、
 * 别的都没变(点 node 按钮另起的一行)时给它一个新编号;别的情形返回 null(清空撤销栈重来)。
 * @param prev 改之前的各行
 * @param prevIds 改之前各行的编号
 * @param next 改之后的各行
 * @param newId 取一个新编号
 */
export function followExternal(prev: readonly DraftLine[], prevIds: readonly number[], next: readonly DraftLine[],
                               newId: () => number): number[] | null {
  const same = (a: DraftLine, b: DraftLine) => a.text === b.text && sameAtoms(a.atoms, b.atoms) && sameExits(a.exits, b.exits)
  if (next.length === prev.length) return next.every((l, k) => same(l, prev[k])) ? [...prevIds] : null
  if (next.length !== prev.length + 1) return null
  for (let k = 0; k < next.length; k++) {
    if (next[k].text !== '' || next[k].atoms?.length || next[k].exits?.length) continue
    const rest = [...next.slice(0, k), ...next.slice(k + 1)]
    if (rest.every((l, j) => same(l, prev[j]))) return [...prevIds.slice(0, k), newId(), ...prevIds.slice(k)]
  }
  return null
}

/** 光标收进各行的范围里(换回快照后行数、字数可能变了)。 */
export function clampCaret(c: Caret, lines: readonly DraftLine[]): Caret {
  const line = Math.min(Math.max(c.line, 0), Math.max(lines.length - 1, 0))
  const n = lines[line]?.text.length ?? 0
  return { line, s: Math.min(Math.max(c.s, 0), n), e: Math.min(Math.max(c.e, 0), n) }
}
