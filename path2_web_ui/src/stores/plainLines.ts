/**
 * 不挂行首的原话草稿交给原话编辑器(components/LinesEditor.vue)的那几样改动:换字、另起一行、并回上一行、撤销、另起新特征的
 * 名字。装它的有 pattern 定义(stores/patternDefinition.ts)与题的附话(stores/questions.ts);挂行首的是 stores/lineDraft.ts。
 */
import { mergeUp, setText, splitLine, type DraftLine } from '../annotate/draftLines'
import type { AtomSpan, ExitSpan } from '../annotate/atomText'
import type { LinesOps } from '../components/LinesEditor.vue'

/** 一份不挂行首的草稿:各行、当前行、亲手标旧名时选了另起新特征的名字。 */
export interface PlainDraft { lines: DraftLine[]; cur: number; fresh?: string[] }

/** get 取现在的草稿(没有为 null),set 换上改好的(别的键照旧带着)。 */
export function plainLineOps<D extends PlainDraft>(get: () => D | null, set: (d: D) => void): LinesOps {
  function setLines(lines: DraftLine[], cur: number): void {
    const d = get()
    if (d) set({ ...d, lines, cur: Math.min(Math.max(cur, 0), lines.length - 1) })
  }
  return {
    focus(i) {
      const d = get()
      if (d && i >= 0 && i < d.lines.length && d.cur !== i) set({ ...d, cur: i })
    },
    setText(i: number, text: string, atoms: readonly AtomSpan[] = [], exits: readonly ExitSpan[] = []) {
      const d = get()
      if (!d) return -1
      const lines = setText(d.lines, i, text, atoms, exits)
      setLines(lines, i + lines.length - d.lines.length)
      return get()!.cur
    },
    split(i, at) {
      const d = get()
      if (d && d.lines[i]) setLines(splitLine(d.lines, i, at), i + 1)
    },
    mergeUp(i) {
      const d = get()
      const r = d ? mergeUp(d.lines, i) : null
      if (!r) return null
      setLines(r.lines, i - 1)
      return r.caret
    },
    restore(lines, cur) { setLines(lines, cur) },
    fresh(name) {
      const d = get()
      if (d && !(d.fresh ?? []).includes(name)) set({ ...d, fresh: [...(d.fresh ?? []), name] })
    },
  }
}
