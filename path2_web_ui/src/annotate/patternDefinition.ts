/**
 * pattern 定义的编辑器的草稿(规格 `.scratch/feature-unification/spec.md` 第 2 节:pattern 定义能主动引用特征,不挂行首、
 * 没有现象时段;第 3 节:纯文字那一份照旧,带引用的各行另存):纯函数,不碰网络和界面。状态在 stores/patternDefinition.ts,
 * 编辑器是原话编辑器(components/LinesEditor.vue,不给行首),装它的是 components/PatternPanel.vue;存进 pattern 的样子
 * 见 annotate/model.ts 的 withDefinitionLines(纯文字由各行连出,一处原子、退出都没有就不带 definition_lines)。
 *
 * - 打开(definitionDraft):存下的各行(patternLines,没存带引用的就由纯文字按换行拆)换成草稿行(字、原子、退出区间);
 *   没写定义时一行空的。
 * - 要存的各行(definitionToSave):各行的字连起来和存下的纯文字一字不差时(只标了字、退出或恢复了几处),各行原样存,
 *   一个字不动(存下的纯文字带首尾空白、空行的也照留);字改过时照这一格原来的规矩去掉首尾空白:开头、末尾只有空白的行
 *   不要,第一行开头、最后一行末尾的空白去掉(落在去掉那一截里的原子、退出跟着不要,第一行的往前挪)。去掉之后一个字都
 *   没有就是拿掉定义(存成空的各行)。
 * - 没改(sameDefinition):要存的各行换进 pattern 后和存下的逐键一样,这时不用写。
 */
import { bodyOf, copyAtoms, copyExits, fromBody, shiftAtoms, shiftExits } from './atomText'
import { blankLine, draftText, withText, type DraftLine } from './draftLines'
import { patternLines, patternValue, withDefinitionLines, type AnnBodyPart, type AnnPattern } from './model'

/** pattern 定义的一行(存进 definition_lines 的样子):只有 body。 */
export interface DefinitionLine { body: AnnBodyPart[] }

/** 打开 pattern p 的定义:存下的各行 → 草稿行;没写定义时一行空的。 */
export function definitionDraft(p: AnnPattern | null | undefined): DraftLine[] {
  const lines = p ? patternLines(p) : []
  if (!lines.length) return [blankLine()]
  return lines.map((l) => {
    const { text, atoms, exits } = fromBody(l.body)
    return withText(blankLine(), text, atoms, exits)
  })
}

/** 一行留下 [from, to) 这一截的字,原子、退出整个落在里面的留着(挪成这一截里的下标),别的不要。 */
function slice(l: DraftLine, from: number, to: number): DraftLine {
  const inside = (x: { s: number; e: number }) => x.s >= from && x.e <= to
  return withText(l, l.text.slice(from, to), shiftAtoms(copyAtoms((l.atoms ?? []).filter(inside)), -from),
                  shiftExits(copyExits((l.exits ?? []).filter(inside)), -from))
}

/** 各行去掉首尾空白(规则见模块说明);一个字都没有时为空数组。 */
function trimmed(lines: readonly DraftLine[]): DraftLine[] {
  let a = 0, b = lines.length
  while (a < b && !lines[a].text.trim()) a++
  while (b > a && !lines[b - 1].text.trim()) b--
  const out = lines.slice(a, b)
  if (!out.length) return []
  const first = out[0]
  out[0] = slice(first, first.text.length - first.text.trimStart().length, first.text.length)
  const last = out[out.length - 1]
  out[out.length - 1] = slice(last, 0, last.text.trimEnd().length)
  return out
}

/**
 * 要存的各行(规则见模块说明)。
 * @param lines 草稿各行
 * @param stored 存下的纯文字(没写定义为空串)
 */
export function definitionToSave(lines: readonly DraftLine[], stored: string): DefinitionLine[] {
  const kept = draftText(lines) === stored ? [...lines] : trimmed(lines)
  return kept.map(l => ({ body: bodyOf(l.text, l.atoms, l.exits) }))
}

/** 把 lines 存进 pattern p 之后和现在存下的一样(存进操作的值逐键相同):这时不用写。 */
export function sameDefinition(p: AnnPattern, lines: readonly { body: readonly AnnBodyPart[] }[]): boolean {
  return JSON.stringify(patternValue(p)) === JSON.stringify(patternValue(withDefinitionLines(p, lines)))
}
