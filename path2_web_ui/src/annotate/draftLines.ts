/**
 * 面板里一行一行写的草稿(原子反馈 spec 第 1 节「面板的一行」、第 5 节 lines):纯函数,不碰网络和界面;
 * 反馈面板的状态在 stores/feedback.ts,存储格式见 annotate/model.ts 的 AnnLine。
 *
 * 一行 = 行首(挂的 node,AnnLineNode)+ 原话。草稿里的原话是每行一段纯文字(text,不含换行:换行就是另起一行)
 * 加它里面的原子区间(atoms,见 annotate/atomText.ts;没有原子时不带这个键)。存的时候换成字串与原子交替的 body。
 * 打开一条已存的新形状反馈时,每行记着它原来的样子(base):挑来的 from 照带;共享标识 issue 带不带由
 * 保存时的安排给(annotate/sharedLines.ts:别处还共享着、原话又改了要先问 all / only this);不给安排时(只为
 * 查保存条件)原话没改过的才带。行首挂的 node 每块原样带着(见到的段、版本等只在加进来时取,不按当前版重取)。
 * 行首的另一种槽是现象时段(stretch,DraftStretch,每行 0～1 段;原子反馈 spec 第 2 节「两种槽」):它是这一行
 * 自己的、能加能改能拿掉,所以放在行上,不在 base 里;打开已存的时从存下的那一行取出来。
 * 这一次从提示里整行挑来的行记着挑来时的那一条(pick:共享标识、挑来的那一处、原话;annotate/hints.ts 的
 * LinePick),它不放进 base:这一行的现象时段是这一处自己的,挑来的那一处的不跟过来。
 *
 * 四条不变量照守:各行原话按顺序连起来(行与行之间一个换行)就是 note,一字不动;去掉行首和原子的标记后剩下的字
 * 仍是用户写的那段话(原子的字就在 text 里);整条至少一行有字才存得了(saveable)。只有末尾既没字、也没行首的
 * 空行不存(多按了一下 Shift+Enter)。存成哪种形状:有一行挂了行首、标了原子或是整行挑来的就存成新形状(needsLines)。
 *
 * - 挂 node(toggleNode):点一个 node 按钮,当前行行首已有它就拿掉,没有就加到当前行的行首——写没写字都是当前行,
 *   点 node 从不另起一行(另起只有 Shift+Enter 和 `+line`:一个点击只有一个意思)。返回新的各行与当前行;
 * - 另起一行(splitLine):在光标处把一行拆成两行,行首留在前一行,后一行没有行首;原子按位置分到两行
 *   (光标吸在原子边上,拆不到原子中间;真拆到了,拆点挪到这个原子末尾,原子不被切开);
 * - 并回上一行(mergeUp):没有行首的一行接到上一行末尾(在行首按 Backspace);有行首的不并(先拿掉行首);
 *   原子跟着接过去;
 * - 改字(setText):给的是这一行改后的字与原子(编辑器按改动挪好的);粘贴进来带换行的字按换行拆成几行,
 *   拆出来的行没有行首,原子分到各自那一行;
 * - 挂现象时段(placeStretch):点 `+stretch`、在主图上拖出一段后,落到当前行(还没写字、也还没有现象时段时)或在它
 *   下面另起的一行;setStretch 改、拿掉一行的现象时段;
 * - 旧形状(note + 点出的 node)打开时按换行拆成没有行首的行(fromNote,严格按 '\n' 拆,空行留着);
 * - toStoredLines:各行 → 存进记录的 lines;
 * - 行号(pageLineNo):页面在原话框外写第几行,只是显示。用户自己在这一行开头打了同一个序号(「1. …」)时页面不再写:
 *   两个序号叠在一起,他分不清哪个是自己写的。他写的字不动。
 *
 * 退出(exits,见 annotate/atomText.ts 的 ExitSpan;没有退出时不带这个键)和原子一样跟着行走:另起、并回、粘贴拆行、
 * 撤销都带着它。存法按记录分(后端 store.py 模块说明「退出、自动匹配开关、pattern 定义里的引用」):
 * - 存成新形状(lines)的:退出存在行里({exit},toStoredLines);
 * - 还是旧形状(一段 note)的:只多了退出不翻成新形状(退出不算进 needsLines:旧记录上点一下 `to text` 不该丢掉它
 *   没挂上的旧 node、离开它的旧 issue),退出写成文字之外的清单 note_exits(noteExitsOf;旧形状打开时 fromNote 按它
 *   还原);原来是原子的退出这时记不下 prior,恢复时照认;
 * - 盲看作答(blindNoteContent,盲看标记的存法):行里不放退出,原来是原子的照原子存,退出一律进 note_exits,
 *   原话一个字不动。
 */
import { copyAnnLine, type AnnLine, type AnnLineNode, type AnnStretch, type NoteContent, type NoteExit } from './model'
import {
  bodyOf, copyAtoms, copyExits, fromBody, sameBody, shiftAtoms, shiftExits, splitByNewlines, type AtomSpan, type ExitSpan,
} from './atomText'
import { exitSpans, noteExitItems, type Span } from './exits'
import type { LinePick } from './hints'

/** 一行开头用户自己打的序号(「1.」「2、」「3)」);小数(「1.5 倍」)不算。 */
const OWN_NO = /^\s*(\d{1,2})\s*[.．、)）](?!\d)/
/** 第 i 行(从 0 起)框外写的行号;这一行自己开头就打着同一个序号时为空串(模块说明「行号」)。 */
export function pageLineNo(text: string, i: number): string {
  return Number(OWN_NO.exec(text)?.[1]) === i + 1 ? '' : String(i + 1)
}

/**
 * 草稿里一行的现象时段:起点 start;toDay 为真时终点「到当天」(存成 {start, to_day: true}),否则终点是 end
 * (存成 {start, end})。toDay 为真时 end 只是记着的、上一次拖出的终点(关掉「到当天」时回到它;打开已存的
 * 「到当天」时没有),不存。
 */
export interface DraftStretch { start: string; end?: string; toDay?: true }

/** 草稿里的一行:原话的字、行首挂的 node;atoms 是字里的原子区间(没有原子时不带);exits 是字里的退出区间(没有
 *  退出时不带);stretch 是这一行的现象时段(没有不带);base 是打开已存的新形状反馈时这一行原来的样子(新加的行没有);
 *  pick 是这一次从提示里整行挑来的那一条(没挑过不带)。 */
export interface DraftLine {
  text: string
  nodes: AnnLineNode[]
  atoms?: AtomSpan[]
  exits?: ExitSpan[]
  stretch?: DraftStretch
  base?: AnnLine
  pick?: LinePick
}

/** 终点「到当天」的现象时段落到一处时的终点:这一处范围的末日 last;早于起点时取起点。 */
export function toDayEnd(start: string, last: string): string {
  return last < start ? start : last
}

/** 存下的现象时段 → 草稿里的(「到当天」的没有终点)。 */
export function draftStretch(st: AnnStretch): DraftStretch {
  return 'to_day' in st ? { start: st.start, toDay: true } : { start: st.start, end: st.end }
}
/** 草稿里的现象时段 → 存进记录的:「到当天」存 {start, to_day: true},否则 {start, end}(没有终点时按单日)。 */
export function storedStretch(st: DraftStretch): AnnStretch {
  return st.toDay ? { start: st.start, to_day: true } : { start: st.start, end: st.end ?? st.start }
}

/** 一行换上新的字与原子、退出(没有原子、退出就去掉 atoms、exits 键),其余照旧。 */
export function withText(line: DraftLine, text: string, atoms: readonly AtomSpan[] = [],
                         exits: readonly ExitSpan[] = []): DraftLine {
  const { atoms: _old, exits: _oldExits, ...rest } = line
  const out: DraftLine = { ...rest, text }
  if (atoms.length) out.atoms = copyAtoms(atoms)
  if (exits.length) out.exits = copyExits(exits)
  return out
}

/** 一行空白的草稿行。 */
export const blankLine = (): DraftLine => ({ text: '', nodes: [] })

/** 旧形状的 note 按换行拆成没有行首的行(严格按 '\n',空行留着;往回连出的 note 与原来一字不差);记录上的
 *  note_exits 对得上的各处成为各行的退出(恢复时照认),对不上的跳过。 */
export function fromNote(note: string, noteExits?: readonly NoteExit[]): DraftLine[] {
  const spans = exitSpans(note, noteExits)
  let offset = 0
  return note.split('\n').map((text) => {
    const exits = spans.filter(([s, e]) => s >= offset && e <= offset + text.length)
      .map(([s, e]) => ({ s: s - offset, e: e - offset }))
    offset += text.length + 1
    return withText({ text: '', nodes: [] }, text, [], exits)
  })
}

/** 已存的新形状 lines → 草稿行(原话换成字与原子、退出区间,行首挂的 node 拷一份、现象时段取出来,原来的样子记在
 *  base)。 */
export function fromStored(lines: readonly AnnLine[]): DraftLine[] {
  return lines.map((l) => {
    const { text, atoms, exits } = fromBody(l.body)
    const line = withText({ text: '', nodes: copyAnnLine(l).nodes ?? [] }, text, atoms, exits)
    if (l.stretch) line.stretch = draftStretch(l.stretch)
    return { ...line, base: copyAnnLine(l) }
  })
}

/** 各行连起来的字(行与行之间一个换行,不 trim):新形状存下的 note 就是它。 */
export function draftText(lines: readonly DraftLine[]): string {
  return lines.map(l => l.text).join('\n')
}

/** 有没有哪一行挂了行首(挂了就存成新形状)。 */
export function hasHeads(lines: readonly DraftLine[]): boolean {
  return lines.some(headed)
}

/** 这一行有没有行首(挂了 node,或挂了现象时段)。 */
export function headed(l: DraftLine): boolean {
  return l.nodes.length > 0 || !!l.stretch
}

/** 有没有哪一行标了原子。 */
export function hasAtoms(lines: readonly DraftLine[]): boolean {
  return lines.some(l => !!l.atoms?.length)
}

/**
 * 各行的退出写成文字之外的清单(note_exits 的写法,annotate/exits.ts 的 noteExitItems),对的是各行连起来的字
 * (draftText)去掉首尾 trim 个字后的那段:trim 给了时按 JS 的 trim 去掉首尾空白(反馈的旧形状 note 存的是去掉首尾
 * 空白的);落进去掉的那一截的退出不要。没有退出为 []。
 */
export function noteExitsOf(lines: readonly DraftLine[], trim = false): NoteExit[] {
  const whole = draftText(lines)
  const note = trim ? whole.trim() : whole
  const lead = trim ? whole.length - whole.trimStart().length : 0
  const spans: Span[] = []
  let offset = 0
  for (const l of lines) {
    for (const x of l.exits ?? []) {
      const s = offset + x.s - lead, e = offset + x.e - lead
      if (s >= 0 && e <= note.length) spans.push([s, e])
    }
    offset += l.text.length + 1
  }
  return noteExitItems(note, spans)
}

/** 要不要存成新形状(lines):有一行挂了行首、标了原子或是整行挑来的(共享标识和 from 只存得在行上;D11:只改字、
 *  不挂行首、不标原子的旧反馈存回仍是旧形状;只多了退出也仍是旧形状,退出存成 note_exits,见 noteExitsOf)。 */
export function needsLines(lines: readonly DraftLine[]): boolean {
  return hasHeads(lines) || hasAtoms(lines) || lines.some(l => !!l.pick)
}

/** 整条至少一行有字(去首尾空白后非空)才存得了。 */
export function saveable(lines: readonly DraftLine[]): boolean {
  return lines.some(l => l.text.trim() !== '')
}

/** 各行行首挂的 node 名,按第一次出现的先后去重(同 model.linesNodes)。 */
export function draftNodes(lines: readonly DraftLine[]): string[] {
  const out: string[] = []
  for (const l of lines) for (const b of l.nodes) if (!out.includes(b.node)) out.push(b.node)
  return out
}

/**
 * 点一个 node 按钮(规则见模块说明):返回新的各行与当前行(加到的或拿掉的那一行,总是当前行)。block 现取要加的
 * 那一块。cur 越界时按最后一行算。
 */
export function toggleNode(lines: readonly DraftLine[], cur: number, node: string,
                           block: () => AnnLineNode): { lines: DraftLine[]; cur: number } {
  const all = lines.length ? lines.map(l => ({ ...l, nodes: [...l.nodes] })) : [blankLine()]
  const i = Math.min(Math.max(cur, 0), all.length - 1)
  const line = all[i]
  if (line.nodes.some(b => b.node === node)) {
    line.nodes = line.nodes.filter(b => b.node !== node)
    return { lines: all, cur: i }
  }
  line.nodes.push(block())
  return { lines: all, cur: i }
}

/**
 * 现象时段落到哪一行(点 `+stretch` 后在主图上拖出了一段;同 toggleNode):总是当前行,写没写字都一样,不另起一行;
 * 当前行已有现象时段时换成这一段(界面上当前行挂着时 `+stretch` 是拿掉,走不到这里)。返回新的各行与挂上的那一行。
 * cur 越界时按最后一行算。
 */
export function placeStretch(lines: readonly DraftLine[], cur: number, st: DraftStretch): { lines: DraftLine[]; cur: number } {
  const all = lines.length ? [...lines] : [blankLine()]
  const i = Math.min(Math.max(cur, 0), all.length - 1)
  const line = all[i]
  all[i] = { ...line, stretch: { ...st } }
  return { lines: all, cur: i }
}

/** 第 i 行的现象时段换成 st(不给 = 拿掉);返回新的各行。 */
export function setStretch(lines: readonly DraftLine[], i: number, st?: DraftStretch): DraftLine[] {
  return lines.map((l, k) => {
    if (k !== i) return l
    const { stretch: _old, ...rest } = l
    return st ? { ...rest, stretch: { ...st } } : rest
  })
}

/**
 * 在第 i 行第 at 个字处另起一行:行首和原来的样子留在前一行,后一行没有行首;原子、退出按位置分到两行(at 落在原子
 * 中间时挪到这个原子末尾,原子不被切开;落在退出中间时这一处退出不要了,字照拆)。返回新的各行。
 */
export function splitLine(lines: readonly DraftLine[], i: number, at: number): DraftLine[] {
  const out = [...lines]
  const line = out[i]
  if (!line) return out
  const atoms = line.atoms ?? []
  const exits = line.exits ?? []
  const cut = atoms.find(a => a.s < at && at < a.e)?.e ?? at
  out.splice(i, 1, withText(line, line.text.slice(0, cut), atoms.filter(a => a.e <= cut), exits.filter(x => x.e <= cut)),
             withText({ text: '', nodes: [] }, line.text.slice(cut), shiftAtoms(atoms.filter(a => a.s >= cut), -cut),
                      shiftExits(exits.filter(x => x.s >= cut), -cut)))
  return out
}

/** 第 i 行(没有行首)接到上一行末尾(原子、退出跟着接过去);返回新的各行与接缝处的光标位置。第 0 行、有行首的行
 *  不并,返回 null。 */
export function mergeUp(lines: readonly DraftLine[], i: number): { lines: DraftLine[]; caret: number } | null {
  if (i <= 0 || i >= lines.length || headed(lines[i])) return null
  const prev = lines[i - 1]
  const out = [...lines]
  const atoms = [...(prev.atoms ?? []), ...shiftAtoms(lines[i].atoms ?? [], prev.text.length)]
  const exits = [...(prev.exits ?? []), ...shiftExits(lines[i].exits ?? [], prev.text.length)]
  out.splice(i - 1, 2, withText(prev, prev.text + lines[i].text, atoms, exits))
  return { lines: out, caret: prev.text.length }
}

/**
 * 第 i 行的字与原子、退出改成 text、atoms、exits(都是 text 里的区间,编辑器按改动挪好的;不给为没有);
 * text 带换行时按换行拆成几行(拆出来的行没有行首,原子、退出分到各自那一行)。返回新的各行。
 */
export function setText(lines: readonly DraftLine[], i: number, text: string,
                        atoms: readonly AtomSpan[] = [], exits: readonly ExitSpan[] = []): DraftLine[] {
  const out = [...lines]
  const line = out[i]
  if (!line) return out
  const [head, ...rest] = splitByNewlines(text, atoms, exits)
  out.splice(i, 1, withText(line, head.text, head.atoms, head.exits),
             ...rest.map(r => withText({ text: '', nodes: [] }, r.text, r.atoms, r.exits)))
  return out
}

/** 一行要带的共享标识与挑来的那一处(保存时的安排,annotate/sharedLines.ts 的 planLineShares)。 */
export interface LineShare { issue?: string; from?: string }

/** 一行存进记录的样子(规则见模块说明);share 不给时 issue 只在原话没改过时照原来的带、from 照挑来的或原来的带。 */
function storedLine(l: DraftLine, share?: LineShare): AnnLine {
  const body = bodyOf(l.text, l.atoms, l.exits)
  const out: AnnLine = { body }
  if (l.nodes.length) out.nodes = l.nodes
  if (l.stretch) out.stretch = storedStretch(l.stretch)
  const issue = share ? share.issue : !l.pick && l.base && sameBody(l.base.body, body) ? l.base.issue : undefined
  if (issue) out.issue = issue
  const from = share ? share.from : l.pick?.from ?? l.base?.from
  if (from) out.from = from
  return copyAnnLine(out)
}

/** 要存的各行:末尾既没字、也没行首的空行不存(多按了一下 Shift+Enter)。 */
export function linesToStore(lines: readonly DraftLine[]): DraftLine[] {
  let n = lines.length
  while (n > 1 && !lines[n - 1].text && !headed(lines[n - 1])) n--
  return lines.slice(0, n)
}

/** 各行 → 存进记录的 lines:要存的各行(linesToStore)照 storedLine;shares 是保存时的安排,和要存的各行一一对应。 */
export function toStoredLines(lines: readonly DraftLine[], shares?: readonly LineShare[]): AnnLine[] {
  return linesToStore(lines).map((l, k) => storedLine(l, shares?.[k]))
}

/**
 * note 可以不写的记录(正样本、负样本的 note)要存的内容:草稿里什么都没有(没有一行有字、挂了行首或是整行挑来的)
 * 时什么都不存(note、lines 都不带);要存成新形状(storedNew:改的这条原来就带 lines;或 needsLines)时存 lines
 * (note 由存储照它派生;挑来的整行只记出处、不带共享标识:正样本、盲看里挑整行是复制,D14;退出在行里);其余存一段
 * note(去首尾空白后为空就不存),各行的退出写成 note_exits 一起给(有才给)。存成新形状时整条至少一行有字才存得了
 * (saveable),由调用方另查。
 */
export function optionalNoteContent(lines: readonly DraftLine[], storedNew: boolean): NoteContent {
  if (!lines.some(l => l.text.trim() !== '' || headed(l) || !!l.pick)) return {}
  if (storedNew || needsLines(lines)) return { lines: toStoredLines(lines) }
  const note = draftText(lines)
  if (!note.trim()) return {}
  const exits = noteExitsOf(lines)
  return exits.length ? { note, note_exits: exits } : { note }
}

/**
 * 盲看作答的原话要存的样子(作答时点的退出在创建那一刻就照它存进 note_exits;规格 `.scratch/feature-unification/spec.md`
 * 第 3 节、后端 store.py「退出……」一节):盲看标记的行里不能有退出,退出一律存进 note_exits、原话一个字不动——原来是原子的
 * 退出照原子存在行里(note_exits 盖住它,恢复就是从清单里拿掉),别的退出只是普通的字。lines 是要存的各行
 * (toStoredLines 的规矩:挑来的整行只记出处),note_exits 有才给。
 */
export function blindNoteContent(lines: readonly DraftLine[]): { lines: AnnLine[]; note_exits?: NoteExit[] } {
  const kept = linesToStore(lines)
  const flat = kept.map((l) => {
    const back = (l.exits ?? []).filter(x => x.prior === 'atom').map(x => ({ s: x.s, e: x.e }))
    return withText(l, l.text, [...(l.atoms ?? []), ...back].sort((a, b) => a.s - b.s))
  })
  const stored = flat.map(l => storedLine(l))
  const exits = noteExitsOf(kept)
  return exits.length ? { lines: stored, note_exits: exits } : { lines: stored }
}
