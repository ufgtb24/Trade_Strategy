// 原话编辑器自己的撤销栈(src/annotate/editHistory.ts;原子反馈 spec 第 1 节「原话编辑器的做法」):快照只装原话,
// 撤销换回字与原子、行首照现在的(拨过、挂上的都留着);整个删掉的原子撤销后整个回来;另起一行、并回上一行撤得回;
// 点 node 按钮另起的一行(带行首)撤销时留下;连着打字并成一步;编辑器之外只改了行首、或多了一行空的认得出,
// 别的认不出(清空重来)。
import { describe, it, expect } from 'vitest'
import {
  COALESCE_MS, HISTORY_MAX, captureRows, clampCaret, createHistory, followExternal, pushSnap, rebaseTop, redo,
  restoreRows, undo, type Snapshot,
} from '../src/annotate/editHistory'
import type { DraftLine } from '../src/annotate/draftLines'
import type { AnnLineNode } from '../src/annotate/model'

const block = (node: string, seen: [string, string][] = [['2025-01-06', '2025-01-06']]): AnnLineNode =>
  ({ node, seen, ver: 'v1' })
const line = (text: string, nodes: AnnLineNode[] = [], atoms?: { s: number; e: number }[]): DraftLine =>
  (atoms?.length ? { text, nodes, atoms } : { text, nodes })
const snap = (lines: DraftLine[], ids: number[], kind: Snapshot['kind'] = 'edit', t = 0, cl = 0): Snapshot =>
  ({ rows: captureRows(lines, ids), caret: { line: cl, s: 0, e: 0 }, kind, t })

describe('撤销只换回原话,行首照现在的', () => {
  it('整个删掉的原子撤销后整个回来;重做又删掉', () => {
    const before = [line('突破后持续阴跌', [], [{ s: 3, e: 7 }])]
    const after = [line('突破后')]
    const h = createHistory(snap(before, [1]))
    pushSnap(h, snap(after, [1]))
    const back = restoreRows(undo(h)!.rows, after, [1])
    expect(back.lines).toEqual(before)
    expect(restoreRows(redo(h)!.rows, back.lines, back.ids).lines).toEqual(after)
    expect(undo(h)).not.toBeNull()
    expect(undo(h)).toBeNull()                            // 到底了
  })
  it('拨过一头、换绑了一组(行首的块变了)再打字:撤销打字,行首的块是现在的', () => {
    const h = createHistory(snap([line('阶跃', [block('step')])], [1]))
    const dialed = block('step', [['2025-01-07', '2025-01-07']])      // 之后在面板里换绑成另一组
    const now = [line('阶跃太短', [dialed])]
    pushSnap(h, snap(now, [1]))
    expect(restoreRows(undo(h)!.rows, now, [1]).lines).toEqual([line('阶跃', [dialed])])
  })
  it('另起一行撤得回(两行并回一行);并回上一行撤得回(拆回两行,原来的样子 base 带着)', () => {
    const h = createHistory(snap([line('ab', [block('step')])], [1]))
    const split = [line('a', [block('step')]), line('b')]
    pushSnap(h, snap(split, [1, 2]))
    const r = restoreRows(undo(h)!.rows, split, [1, 2])
    expect(r).toEqual({ lines: [line('ab', [block('step')])], ids: [1] })
    const base = { body: ['y'], issue: 'i-pc-1' }
    const two: DraftLine[] = [line('x'), { text: 'y', nodes: [], base }]
    const h2 = createHistory(snap(two, [5, 6]))
    const merged = [line('xy')]
    pushSnap(h2, snap(merged, [5]))
    expect(restoreRows(undo(h2)!.rows, merged, [5]).lines).toEqual(two)
  })
  it('另起一行后又在新行挂上 node,再撤销另起:并回的字不重复,挂了行首的那行留下、字清空', () => {
    const h = createHistory(snap([line('AB')], [1]))
    pushSnap(h, snap([line('A'), line('B')], [1, 2]))
    const now = [line('A'), line('B', [block('step')])]               // 光标在新行里点了原来点出的 node
    const r = restoreRows(undo(h)!.rows, now, [1, 2])
    expect(r).toEqual({ lines: [line('AB'), line('', [block('step')])], ids: [1, 2] })
    expect(r.lines.map(l => l.text).join('\n')).toBe('AB\n')
  })
  it('点 node 按钮另起的一行(带行首、之后才有):撤销时留下,跟在它前面那一行后面;没有行首的新行去掉', () => {
    const h = createHistory(snap([line('ab'), line('cd')], [1, 2]))
    const now = [line('ab!'), line('', [block('old_plat')]), line('c'), line('d')]
    pushSnap(h, snap(now, [1, 3, 2, 4]))
    const r = restoreRows(undo(h)!.rows, now, [1, 3, 2, 4])
    expect(r).toEqual({ lines: [line('ab'), line('', [block('old_plat')]), line('cd')], ids: [1, 3, 2] })
  })
})

describe('连着打字并成一步', () => {
  it('同一行、间隔不到 COALESCE_MS 的打字并成一个;换行、隔久了、别的改动另起一步', () => {
    const h = createHistory(snap([line('')], [1]))
    pushSnap(h, snap([line('a')], [1], 'type', 1000))
    pushSnap(h, snap([line('ab')], [1], 'type', 1000 + COALESCE_MS - 1))
    expect(h.stack.map(s => s.rows[0].text)).toEqual(['', 'ab'])
    pushSnap(h, snap([line('abc')], [1], 'type', 1000 + 3 * COALESCE_MS))
    pushSnap(h, snap([line('abc', [], [{ s: 0, e: 3 }])], [1], 'edit', 1000 + 3 * COALESCE_MS + 1))
    pushSnap(h, snap([line('abcd', [], [{ s: 0, e: 3 }])], [1], 'type', 1000 + 3 * COALESCE_MS + 2))
    expect(h.stack.map(s => s.rows[0].text)).toEqual(['', 'ab', 'abc', 'abc', 'abcd'])
  })
  it('撤销后再改,丢掉可重做的那几步;最多留 HISTORY_MAX 步', () => {
    const h = createHistory(snap([line('')], [1]))
    pushSnap(h, snap([line('a')], [1]))
    pushSnap(h, snap([line('b')], [1]))
    undo(h)
    pushSnap(h, snap([line('c')], [1]))
    expect(h.stack.map(s => s.rows[0].text)).toEqual(['', 'a', 'c'])
    expect(redo(h)).toBeNull()
    for (let k = 0; k < HISTORY_MAX + 10; k++) pushSnap(h, snap([line(String(k))], [1]))
    expect(h.stack).toHaveLength(HISTORY_MAX)
    expect(h.i).toBe(HISTORY_MAX - 1)
  })
})

describe('编辑器之外改了各行', () => {
  let n = 100
  const newId = () => ++n
  it('只是行首变了:编号照旧;多了一行空的(点 node 按钮另起):给它新编号', () => {
    const prev = [line('ab'), line('cd')]
    expect(followExternal(prev, [1, 2], [line('ab', [block('step')]), line('cd')], newId)).toEqual([1, 2])
    expect(followExternal(prev, [1, 2], [line('ab'), line('', [block('step')]), line('cd')], newId)).toEqual([1, 101, 2])
  })
  it('认不出(各行的字整个换了,如挑了一条 issue):null,清空重来', () => {
    expect(followExternal([line('ab')], [1], [line('xy')], newId)).toBeNull()
    expect(followExternal([line('ab')], [1], [line('x'), line('y'), line('')], newId)).toBeNull()
  })
  it('rebaseTop:栈顶换成现在的样子,不算一步;之后撤销时新行的字回到它那时的样子', () => {
    const h = createHistory(snap([line('ab')], [1]))
    const withNew = [line('ab'), line('', [block('step')])]
    rebaseTop(h, captureRows(withNew, [1, 2]))
    expect(h.stack).toHaveLength(1)
    const typed = [line('ab'), line('x', [block('step')])]
    pushSnap(h, snap(typed, [1, 2]))
    expect(restoreRows(undo(h)!.rows, typed, [1, 2]).lines).toEqual(withNew)
  })
  it('clampCaret:光标收进换回后的各行', () => {
    expect(clampCaret({ line: 3, s: 9, e: 9 }, [line('ab')])).toEqual({ line: 0, s: 2, e: 2 })
  })
})

describe('整行挑来的那一条(pick)跟着快照走', () => {
  const pick = { issue: null, from: 'f-pc-3', line: 0, share: true, nodes: [], body: ['量不够'] }
  it('撤销一次整行挑选:字换回去,这一行不再连着挑来的那一条;重做又连上', () => {
    const before = [line('量')]
    const after: DraftLine[] = [{ text: '量不够', nodes: [block('step')], pick }]
    const h = createHistory(snap(before, [1]))
    pushSnap(h, snap(after, [1]))
    const back = restoreRows(undo(h)!.rows, after, [1])
    expect(back.lines).toEqual([line('量', [block('step')])])             // 行首照现在的(挑来时加的留着)
    expect(restoreRows(redo(h)!.rows, back.lines, back.ids).lines).toEqual(after)
  })
  it('只换了挑来的那一条、字一样也算一步', () => {
    const h = createHistory(snap([line('量不够')], [1]))
    pushSnap(h, snap([{ text: '量不够', nodes: [], pick }], [1]))
    expect(undo(h)).not.toBeNull()
  })
})
