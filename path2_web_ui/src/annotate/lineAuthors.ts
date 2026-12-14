/**
 * 定义上看得出出处(spec §7.1):pattern 定义、特征定义的每一行是他写的,还是会话照他的原话起草、他在答题那一块点了
 * approve 的。哪一行是谁写的由后端算好(GET /annotations 的 drafted_lines,后端 path2_web/annotation/authorship.py),
 * 这里只把它对到页面上显示的定义上:会话起草的那几行带一个 `drafted` 标记,悬停说是哪道起草题;他写的不标。
 * 读结果里的行数和眼下显示的定义对不上(页面上刚改了、还没重读)时不标,免得标错行。
 */
import { bi, type Bi } from '../i18n/tipText'
import type { AnnRead, LineAuthor } from './model'

/** 这个定义每一行是谁写的,和 text 逐行对齐;没被会话代写过、或行数对不上(读结果不是这一版)为 null。 */
export function lineAuthors(server: AnnRead | null | undefined, kind: 'pattern' | 'feature', id: string,
                            text: string | undefined): LineAuthor[] | null {
  const tags = server?.drafted_lines?.[kind]?.[id]
  if (!tags || !text) return null
  return text.split('\n').length === tags.length && tags.some(t => t !== null) ? tags : null
}

/** 一段文字的各段按换行切成行(段里的换行切掉,别的不动):给逐行显示用。 */
export function segLines<T extends { text: string }>(segs: readonly T[]): T[][] {
  const out: T[][] = [[]]
  for (const g of segs) {
    const parts = g.text.split('\n')
    parts.forEach((t, i) => {
      if (i) out.push([])
      if (t) out[out.length - 1].push({ ...g, text: t })
    })
  }
  return out
}

/** 只读显示的定义怎么分块:有会话起草的行时一行一块(authors 与 rows 逐行对齐),否则整段一块、authors 为 null。 */
export function definitionRows<T extends { text: string }>(segs: readonly T[], authors: LineAuthor[] | null):
    { rows: T[][]; authors: LineAuthor[] | null } {
  if (!authors) return { rows: [segs.slice()], authors: null }
  const rows = segLines(segs)
  return rows.length === authors.length ? { rows, authors } : { rows: [segs.slice()], authors: null }
}

/** 会话起草的那一行的悬停:是哪道起草题;标记出现之前认出的旧批次没有题号,那时他是在对话里同意的。 */
export function draftedTip(a: LineAuthor): Bi | null {
  if (!a) return null
  return a.question
    ? bi(`drafted: annotation-round drafted this line from your words and you approved (question ${a.question})`,
         `drafted：annotation-round 照你的原话起草、你点了 approve 的（题 ${a.question}）`)
    : bi('drafted: annotation-round drafted this line from your words and you agreed to it in the conversation '
         + '(written before draft questions existed)',
         'drafted：annotation-round 照你的原话起草、你在对话里同意的（起草题出现之前写的）')
}
