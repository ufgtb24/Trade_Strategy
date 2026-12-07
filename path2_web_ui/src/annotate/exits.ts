/**
 * 退出的存法与读法(页面这一侧;规矩与形状见后端 path2_web/annotation/store.py 模块说明「退出、自动匹配开关、pattern
 * 定义里的引用」,规格 `.scratch/feature-unification/spec.md` 第 3、4 节)。纯函数,不碰网络和界面。
 *
 * 退出有两种存法,读的人要合在一起:
 * - 行里的退出:带 lines 的 picked 反馈、样本,原话 body 里的 {exit}(annotate/model.ts 的 AnnExitPart),随字移动;
 * - 文字之外的退出:盲看标记(创建后不能改)、不带 lines 的旧写法 note,存在记录上的 note_exits(NoteExit,按行认:
 *   那一行的全部字、它在一字不差的几行里排第几、退出的字、在这一行里第几次出现),对的是整段 note(带 lines 的盲看
 *   标记即各行连起来的那段)。对不上的项跳过。
 *
 * 这里的几样:
 * - bodyMarks:一行存下的原话摊开成认引用的输入(后端 store.body_marks 的同一种摊法):只带原子的 body(退出摊回普通的字、
 *   相邻字串并起来)和退出的各处(按字数,即 Unicode 码位,同后端的 Python 下标);
 * - exitSpans:一张文字之外的退出清单对到一段文字上(后端 store.exit_spans),返回 JS 下标(UTF-16)的各处;
 * - noteExitItems:反过来,一段文字上的各处退出(JS 下标)写成清单(存 note_exits 用);
 * - exitsToggled:在只读显示的一段文字上点了一处之后的清单(盲看标记的 note_exits、特征定义的 definition_exits 都用它);
 * - recordMentionLines:一条反馈或样本逐行的认引用输入,行里的和文字之外的退出合在一起(提示处数、对照窗用);
 * - toCodePoints:JS 下标的区间换成按字数的(认引用的规则 annotate/mentions.ts 按字数算)。
 *
 * 出现次数按 JS 下标数和按字数数结果一样:要找的字以一个完整的字开头,落不到一个字的后半截上。
 */
import { copyNoteExits, isAtomPart, isExitPart, partText, type AnnAtomPart, type AnnBodyPart, type AnnLine, type NoteExit,
} from './model'

/** 只带原子的原话(认引用的规则 annotate/mentions.ts 收的写法)。 */
export type AtomBody = (string | AnnAtomPart)[]

/** 一个区间 [起, 止)。 */
export type Span = [number, number]

/** 按字数(码位)的长度。 */
const cpLen = (s: string): number => Array.from(s).length

/**
 * 一行存下的原话摊开:text 是这一行的字;body 是只带原子的写法(行里的退出摊回普通的字、相邻字串并起来);atoms、
 * exits 是 [起, 止),按字数(码位,同后端 store.body_marks 的 Python 下标,不是 JS 的 UTF-16)。
 */
export function bodyMarks(body: readonly AnnBodyPart[]): { text: string; body: AtomBody; atoms: Span[]; exits: Span[] } {
  let text = ''
  let at = 0
  const plain: AtomBody = []
  const atoms: Span[] = []
  const exits: Span[] = []
  const pushStr = (s: string) => {
    if (!s) return
    const last = plain[plain.length - 1]
    if (typeof last === 'string') plain[plain.length - 1] = last + s
    else plain.push(s)
  }
  for (const e of body) {
    const s = partText(e)
    const n = cpLen(s)
    if (isAtomPart(e)) {
      atoms.push([at, at + n])
      plain.push({ atom: s })
    } else {
      if (isExitPart(e)) exits.push([at, at + n])
      pushStr(s)
    }
    text += s
    at += n
  }
  return { text, body: plain, atoms, exits }
}

/** text 在 line 里每一次出现的起点(从左到右,重叠的也算;JS 下标)。 */
function starts(line: string, text: string): number[] {
  const out: number[] = []
  if (!text) return out
  for (let i = 0; i + text.length <= line.length; i++) if (line.startsWith(text, i)) out.push(i)
  return out
}

/**
 * 一张文字之外的退出清单对到 text 上的各处 [起, 止)(JS 下标),按起点排、不重复(后端 store.exit_spans):text 按 \n
 * 拆成行;一项落在和它的 line 一字不差的第 line_nth 行上,取它的 text 在这一行里第 nth 次出现的那一处;对不上的跳过。
 */
export function exitSpans(text: string, items: readonly NoteExit[] | undefined): Span[] {
  if (!items?.length) return []
  const out = new Map<string, Span>()
  const seen = new Map<string, number>()
  let offset = 0
  for (const line of text.split('\n')) {
    const k = (seen.get(line) ?? -1) + 1
    seen.set(line, k)
    for (const x of items) {
      if (x.line !== line || x.line_nth !== k) continue
      const ss = starts(line, x.text)
      if (x.nth < ss.length) {
        const s = offset + ss[x.nth]
        out.set(`${s}:${s + x.text.length}`, [s, s + x.text.length])
      }
    }
    offset += line.length + 1
  }
  return [...out.values()].sort((a, b) => a[0] - b[0] || a[1] - b[1])
}

/**
 * 一段文字上的各处退出(JS 下标的 [起, 止),每处在一行之内、非空)→ 文字之外的退出清单(note_exits 的写法,
 * 见 annotate/model.ts 的 NoteExit),按在文字里的先后;跨行的、空的跳过。exitSpans 的反过来。
 */
export function noteExitItems(text: string, spans: readonly Span[]): NoteExit[] {
  const lines = text.split('\n')
  const out: NoteExit[] = []
  const keys = new Set<string>()
  for (const [s, e] of [...spans].sort((a, b) => a[0] - b[0])) {
    let offset = 0
    for (let i = 0; i < lines.length; i++) {
      const line = lines[i]
      if (s >= offset && e <= offset + line.length) {
        const t = line.slice(s - offset, e - offset)
        if (t) {
          const item: NoteExit = { line, line_nth: lines.slice(0, i).filter(l => l === line).length, text: t,
                                   nth: starts(line, t).filter(p => p < s - offset).length }
          const key = JSON.stringify(item)
          if (!keys.has(key)) { keys.add(key); out.push(item) }
        }
        break
      }
      offset += line.length + 1
    }
  }
  return out
}

/**
 * 只读显示的一段文字上点了一处之后的文字之外的退出清单:点的是退出就恢复(拿掉对到这一处上的各项),点的是一处引用
 * 就退出(清单末尾加一项,写法见 noteExitItems)。别的项原样留着(对不上 text 的也留着,读时照旧跳过);返回新的一份。
 * @param text 清单对的那段文字(盲看标记各行连起来的 note、特征的定义)
 * @param items 现在的清单(note_exits、definition_exits;没有为 undefined)
 * @param seg 点的那一处:kind 为 exit 是退出,atom、auto_matched 是一处引用,text 是普通字(什么都不改);s、e 是它在
 *   text 里的位置(JS 下标)
 */
export function exitsToggled(text: string, items: readonly NoteExit[] | undefined,
                             seg: { kind: 'text' | 'atom' | 'auto_matched' | 'exit'; s: number; e: number }): NoteExit[] {
  const now = copyNoteExits(items ?? [])
  if (seg.kind === 'text') return now
  if (seg.kind === 'exit') {
    const hits = (x: NoteExit) => exitSpans(text, [x]).some(([a, b]) => a < seg.e && seg.s < b)
    return now.filter(x => !hits(x))
  }
  return [...now, ...noteExitItems(text, [[seg.s, seg.e]])]
}

/** JS 下标(UTF-16)的区间 → 按字数(码位)的区间。 */
export function toCodePoints(text: string, spans: readonly Span[]): Span[] {
  const at = (i: number) => Array.from(text.slice(0, i)).length
  return spans.map(([s, e]) => [at(s), at(e)])
}

/** 一条记录逐行认引用的输入:那一行(没带 lines 的旧写法为 null)、只带原子的 body、退出的各处(按字数)。 */
export interface MentionLine { line: AnnLine | null; body: AtomBody; exits: Span[] }

/**
 * 一条反馈或样本逐行认引用的输入(后端 store.text_marks 的同一种摊法,只是按行给):带 lines 的取各行,没带的按 note 的
 * 换行拆;退出是行里的 {exit} 加上 note_exits 对到这一行上的各处(对的是各行连起来的整段字),都换成这一行里按字数
 * 的下标。
 */
export function recordMentionLines(rec: { lines?: readonly AnnLine[]; note?: string; note_exits?: readonly NoteExit[] },
): MentionLine[] {
  const rows: { line: AnnLine | null; body: readonly AnnBodyPart[] }[] = rec.lines
    ? rec.lines.map(l => ({ line: l, body: l.body }))
    : (rec.note ?? '').split('\n').map(t => ({ line: null, body: t ? [t] : [] }))
  const marks = rows.map(r => bodyMarks(r.body))
  const outside = exitSpans(marks.map(m => m.text).join('\n'), rec.note_exits)
  let offset = 0
  return rows.map((r, k) => {
    const m = marks[k]
    const mine = outside.filter(([s, e]) => s >= offset && e <= offset + m.text.length)
      .map(([s, e]) => [s - offset, e - offset] as Span)
    offset += m.text.length + 1
    const exits = [...m.exits, ...toCodePoints(m.text, mine)].sort((a, b) => a[0] - b[0] || a[1] - b[1])
    return { line: r.line, body: m.body, exits }
  })
}
