// 逐处退出(`.scratch/feature-unification/spec.md` 第 3、4 节;存储形状见后端 path2_web/annotation/store.py「退出、自动匹配
// 开关、pattern 定义里的引用」):
// - 原话元素 {exit} 与 body 互转、比较(annotate/atomText.ts),退出随字移动、改到里面只去掉标记,to text 与恢复;
// - 读法(annotate/exits.ts):摊开行里的退出、把 note_exits 对到文字上,和后端 body_marks / exit_spans 的例子对得上;
//   反过来写成 note_exits;
// - 草稿(annotate/draftLines.ts):退出跟着另起、并回、粘贴、撤销走,存成行里的退出;只多了退出的旧形状仍是旧形状、
//   退出存成 note_exits;盲看作答的原话里不放退出;
// - 写进存储的值(annotate/model.ts):没点过 to text 时没有新键;note_exits 有才写、排在最后;
// - 认引用(annotate/hints.ts):退出的不画线、不计处数,也是边界;
// - 旧形状 issue 比内容时连 note_exits 一起比(annotate/feedback.ts);
// - 对照窗里盲看标记的逐处退出与恢复(annotate/atomPeek.ts)。
import { describe, it, expect } from 'vitest'
import {
  bodyOf, bodyRenamed, bodyWithoutAtom, exitAtom, exitAuto, fromBody, moveExits, removeRanges, restoreExit, sameBody,
  spanAt, splitByNewlines,
} from '../src/annotate/atomText'
import { bodyMarks, exitSpans, noteExitItems, recordMentionLines, toCodePoints } from '../src/annotate/exits'
import {
  blindNoteContent, fromNote, fromStored, mergeUp, needsLines, noteExitsOf, optionalNoteContent, setText, splitLine,
  toStoredLines, type DraftLine,
} from '../src/annotate/draftLines'
import { captureRows, createHistory, pushSnap, restoreRows, undo } from '../src/annotate/editHistory'
import {
  feedbackValue, linesNote, sampleValue, withSampleNote, type AnnFeedback, type AnnSample, type AnnState, type NoteExit,
} from '../src/annotate/model'
import { buildHintPool, featureMarks } from '../src/annotate/hints'
import { draftToFeedback, sameContent } from '../src/annotate/feedback'
import { blindExitsToggled, peekLineSegs } from '../src/annotate/atomPeek'

const FEATS = [{ id: 'w-1', name: '放量' }, { id: 'w-2', name: '持续阴跌', definition: '一直跌' }]

describe('原话里的退出:和 body 互转', () => {
  it('bodyOf / fromBody:原子、退出与字串交替;prior 只在原来是原子的退出上', () => {
    const body = bodyOf('持续放量后放量', [{ s: 0, e: 2 }], [{ s: 2, e: 4, prior: 'atom' }, { s: 5, e: 7 }])
    expect(body).toEqual([{ atom: '持续' }, { exit: '放量', prior: 'atom' }, '后', { exit: '放量' }])
    expect(fromBody(body)).toEqual({ text: '持续放量后放量', atoms: [{ s: 0, e: 2 }],
                                     exits: [{ s: 2, e: 4, prior: 'atom' }, { s: 5, e: 7 }] })
  })
  it('sameBody:退出和原子、字串分得开;prior 不同也算不同(共享的一行据此问 all / only this)', () => {
    expect(sameBody([{ exit: '放量' }], [{ exit: '放量' }])).toBe(true)
    expect(sameBody([{ exit: '放量' }], ['放量'])).toBe(false)
    expect(sameBody([{ exit: '放量' }], [{ atom: '放量' }])).toBe(false)
    expect(sameBody([{ exit: '放量', prior: 'atom' }], [{ exit: '放量' }])).toBe(false)
  })
  it('全部退回、改原子的字时退出原样带着', () => {
    const body = [{ atom: '持续' }, { exit: '放量', prior: 'atom' as const }, '后']
    expect(bodyWithoutAtom(body, '持续')).toEqual(['持续', { exit: '放量', prior: 'atom' }, '后'])
    expect(bodyRenamed(body, '持续', '一直')).toEqual([{ atom: '一直' }, { exit: '放量', prior: 'atom' }, '后'])
  })
})

describe('退出随字移动', () => {
  const X = [{ s: 2, e: 4 }]
  it('改它前面、后面的字:平移或不动,仍然退着;紧贴着打字也算旁边', () => {
    expect(moveExits(X, { start: 0, remEnd: 0, ins: '前期' })).toEqual([{ s: 4, e: 6 }])
    expect(moveExits(X, { start: 4, remEnd: 4, ins: '了' })).toEqual([{ s: 2, e: 4 }])
    expect(moveExits(X, { start: 2, remEnd: 2, ins: '大' })).toEqual([{ s: 3, e: 5 }])
    expect(moveExits(X, { start: 0, remEnd: 2, ins: '' })).toEqual([{ s: 0, e: 2 }])
  })
  it('改到它里面的字、或整个删掉:只去掉这一处的标记(字照改,不像原子那样删字)', () => {
    expect(moveExits(X, { start: 3, remEnd: 3, ins: '大' })).toEqual([])
    expect(moveExits(X, { start: 3, remEnd: 4, ins: '' })).toEqual([])
    expect(moveExits(X, { start: 1, remEnd: 5, ins: '' })).toEqual([])
  })
  it('碰坏原子删字时、粘贴拆行时,退出跟着走', () => {
    expect(removeRanges('ab放量cd', [], [{ s: 0, e: 1 }], 0, [{ s: 2, e: 4 }]).exits).toEqual([{ s: 1, e: 3 }])
    expect(splitByNewlines('放量\n又放量', [], [{ s: 0, e: 2 }, { s: 4, e: 6 }]).map(r => r.exits))
      .toEqual([[{ s: 0, e: 2 }], [{ s: 1, e: 3 }]])
  })
})

describe('to text 与恢复', () => {
  it('原子变成退出(prior atom),恢复变回原子;自动匹配上的字变成退出,恢复去掉标记', () => {
    const r = exitAtom([{ s: 0, e: 2 }, { s: 4, e: 6 }], [], { s: 0, e: 2 })
    expect(r).toEqual({ atoms: [{ s: 4, e: 6 }], exits: [{ s: 0, e: 2, prior: 'atom' }] })
    expect(restoreExit(r.atoms, r.exits, r.exits[0])).toEqual({ atoms: [{ s: 0, e: 2 }, { s: 4, e: 6 }], exits: [] })
    const x = exitAuto([{ s: 5, e: 7 }], { s: 1, e: 3 })
    expect(x).toEqual([{ s: 1, e: 3 }, { s: 5, e: 7 }])
    expect(restoreExit([], x, { s: 1, e: 3 })).toEqual({ atoms: [], exits: [{ s: 5, e: 7 }] })
  })
  it('光标挨着哪一处:落在里面的、在它后面的先于在它前面的;选区整个在一处里', () => {
    const spans = [{ s: 0, e: 2, k: 'a' }, { s: 2, e: 4, k: 'b' }, { s: 6, e: 8, k: 'c' }]
    expect(spanAt(spans, 2, 2)?.k).toBe('a')
    expect(spanAt(spans, 6, 6)?.k).toBe('c')
    expect(spanAt(spans, 7, 7)?.k).toBe('c')
    expect(spanAt(spans, 2, 4)?.k).toBe('b')
    expect(spanAt(spans, 5, 5)).toBeNull()
    expect(spanAt(spans, 1, 3)).toBeNull()
  })
})

describe('读法:和后端 store.body_marks / exit_spans 的例子对得上', () => {
  it('bodyMarks:行里的退出摊回普通的字,位置按字数(码位)', () => {
    expect(bodyMarks(['持续', { exit: '放量', prior: 'atom' }])).toEqual(
      { text: '持续放量', body: ['持续放量'], atoms: [], exits: [[2, 4]] })
    expect(bodyMarks(['🙂', { atom: '派发' }, { exit: '放量' }, '了'])).toEqual(
      { text: '🙂派发放量了', body: ['🙂', { atom: '派发' }, '放量了'], atoms: [[1, 3]], exits: [[3, 5]] })
  })
  it('exitSpans:按行认,一字不差的几行只退 line_nth 那一行;nth 数重叠的;对不上的跳过', () => {
    const text = 'aaa\n🙂放量𠀀放量\n🙂放量𠀀放量\n没有'
    const items: NoteExit[] = [
      { line: 'aaa', line_nth: 0, text: 'aa', nth: 1 },
      { line: '🙂放量𠀀放量', line_nth: 1, text: '放量', nth: 1 },
      { line: '🙂放量𠀀放量', line_nth: 2, text: '放量', nth: 0 },
      { line: '不在了', line_nth: 0, text: '在', nth: 0 },
      { line: '没有', line_nth: 0, text: '有', nth: 3 },
    ]
    const spans = exitSpans(text, items)
    expect(spans.map(([s, e]) => text.slice(s, e))).toEqual(['aa', '放量'])
    expect(toCodePoints(text, spans)).toEqual([[1, 3], [15, 17]])            // 后端给的 Python 下标
    expect(exitSpans('放量\n不对\n放量', [{ line: '放量', line_nth: 0, text: '放量', nth: 0 }])).toEqual([[0, 2]])
  })
  it('noteExitItems 是 exitSpans 的反过来(按行认、数重叠的出现、一字不差的几行分开)', () => {
    const text = 'aaa\n放量\n放量'
    const items = noteExitItems(text, [[1, 3], [7, 9]])
    expect(items).toEqual([{ line: 'aaa', line_nth: 0, text: 'aa', nth: 1 }, { line: '放量', line_nth: 1, text: '放量', nth: 0 }])
    expect(exitSpans(text, items)).toEqual([[1, 3], [7, 9]])
  })
  it('recordMentionLines:行里的退出和 note_exits 合在一起、分到各行(盲看标记、旧写法 note)', () => {
    const blind = { lines: [{ body: ['看着像', { atom: '持续阴跌' }] }, { body: ['放量'] }],
                    note_exits: [{ line: '放量', line_nth: 0, text: '放量', nth: 0 }] }
    expect(recordMentionLines(blind).map(m => [m.body, m.exits])).toEqual([
      [['看着像', { atom: '持续阴跌' }], []], [['放量'], [[0, 2]]]])
    const old = { note: '放量后放量\n不该买', note_exits: [{ line: '放量后放量', line_nth: 0, text: '放量', nth: 1 }] }
    expect(recordMentionLines(old).map(m => [m.line, m.body, m.exits])).toEqual([
      [null, ['放量后放量'], [[3, 5]]], [null, ['不该买'], []]])
  })
})

describe('认引用:退出的不画线、不计处数,也是边界', () => {
  it('featureMarks:行里退出的那一处不画,别处同样的字照画;退出的原子不画', () => {
    const body = ['前期', { exit: '放量' }, '，后来又放量，', { exit: '持续阴跌', prior: 'atom' as const }]
    expect(featureMarks(body, FEATS).map(m => [m.s, m.e, m.name, m.state])).toEqual([[8, 10, '放量', 'auto_matched']])
  })
  it('featureMarks:另给的退出(盲看标记的 note_exits 对到这一行的)同样不画', () => {
    expect(featureMarks(['放量又放量'], FEATS, 'feedback', [[0, 2]]).map(m => [m.s, m.e])).toEqual([[3, 5]])
  })
  it('提示里特征的处数:退出的那几处不算(行里的、note_exits 的都是)', () => {
    const fb = (id: string, extra: Partial<AnnFeedback>): AnnFeedback => ({
      id, pattern: 'p', app_id: 'a', app_ver: 'v', start: '2025-01-06', end: '2025-01-06', target: 'point', source: 'picked', ...extra })
    const state: AnnState = {
      machine: 'pc', data_fingerprint: null, features: FEATS, patterns: [],
      charts: [{ symbol: 'AAA', boxes: [], samples: [], feedback: [
        fb('f-pc-1', { note: '放量', lines: [{ body: [{ exit: '放量' }] }] }),
        fb('f-pc-2', { note: '放量', note_exits: [{ line: '放量', line_nth: 0, text: '放量', nth: 0 }] }),
        fb('f-pc-3', { note: '放量了', source: 'random', answer: 'neg', lines: [{ body: ['放量了'] }],
                       note_exits: [{ line: '放量了', line_nth: 0, text: '放量', nth: 0 }] }),
        fb('f-pc-4', { note: '又放量' }),
      ] }],
    }
    const pool = buildHintPool(state)
    expect(pool.features.find(f => f.text === '放量')!.places.map(p => p.id)).toEqual(['f-pc-4'])
  })
})

describe('草稿里的退出', () => {
  const line = (text: string, extra: Partial<DraftLine> = {}): DraftLine => ({ text, nodes: [], ...extra })
  it('另起一行、并回上一行、粘贴拆行时跟着走', () => {
    const one = [line('放量之后放量', { exits: [{ s: 0, e: 2 }, { s: 4, e: 6 }] })]
    const split = splitLine(one, 0, 3)
    expect(split.map(l => l.exits)).toEqual([[{ s: 0, e: 2 }], [{ s: 1, e: 3 }]])
    expect(mergeUp(split, 1)!.lines[0].exits).toEqual([{ s: 0, e: 2 }, { s: 4, e: 6 }])
    expect(setText([line('')], 0, '放量\n放量', [], [{ s: 3, e: 5 }]).map(l => [l.text, l.exits])).toEqual([
      ['放量', undefined], ['放量', [{ s: 0, e: 2 }]]])
  })
  it('存成新形状时退出在行里;打开已存的退回来', () => {
    const lines = [line('前期放量', { atoms: [{ s: 0, e: 2 }], exits: [{ s: 2, e: 4, prior: 'atom' }] })]
    const stored = toStoredLines(lines)
    expect(stored).toEqual([{ body: [{ atom: '前期' }, { exit: '放量', prior: 'atom' }] }])
    expect(fromStored(stored)[0]).toMatchObject({ text: '前期放量', atoms: [{ s: 0, e: 2 }], exits: [{ s: 2, e: 4, prior: 'atom' }] })
  })
  it('只多了退出不翻成新形状:旧写法 note 带上 note_exits;打开旧写法时按 note_exits 还原', () => {
    const lines = [line('放量后放量', { exits: [{ s: 3, e: 5 }] }), line('不该买')]
    expect(needsLines(lines)).toBe(false)
    expect(optionalNoteContent(lines, false)).toEqual({
      note: '放量后放量\n不该买', note_exits: [{ line: '放量后放量', line_nth: 0, text: '放量', nth: 1 }] })
    expect(optionalNoteContent([line('放量')], false)).toEqual({ note: '放量' })               // 没点过 to text:没有新键
    expect(fromNote('放量后放量\n不该买', [{ line: '放量后放量', line_nth: 0, text: '放量', nth: 1 }]).map(l => l.exits))
      .toEqual([[{ s: 3, e: 5 }], undefined])
  })
  it('反馈的旧形状存的是去掉首尾空白的 note:清单照它写', () => {
    const lines = [line('  放量了', { exits: [{ s: 2, e: 4 }] }), line('')]
    expect(noteExitsOf(lines, true)).toEqual([{ line: '放量了', line_nth: 0, text: '放量', nth: 0 }])
  })
  it('盲看作答:行里不放退出,原来是原子的照原子存,退出一律进 note_exits', () => {
    const lines = [line('看着像持续阴跌，放量', { exits: [{ s: 3, e: 7, prior: 'atom' }, { s: 8, e: 10 }] })]
    const r = blindNoteContent(lines)
    expect(r.lines).toEqual([{ body: ['看着像', { atom: '持续阴跌' }, '，放量'] }])
    expect(r.note_exits).toEqual([{ line: '看着像持续阴跌，放量', line_nth: 0, text: '持续阴跌', nth: 0 },
                                  { line: '看着像持续阴跌，放量', line_nth: 0, text: '放量', nth: 0 }])
    expect(blindNoteContent([line('没点过')])).toEqual({ lines: [{ body: ['没点过'] }] })
  })
  it('撤销:to text 之后 Ctrl+Z 换回原子', () => {
    const before = [line('前期放量', { atoms: [{ s: 2, e: 4 }] })]
    const after = [line('前期放量', { exits: [{ s: 2, e: 4, prior: 'atom' }] })]
    const h = createHistory({ rows: captureRows(before, [1]), caret: { line: 0, s: 4, e: 4 }, kind: 'edit', t: 0 })
    pushSnap(h, { rows: captureRows(after, [1]), caret: { line: 0, s: 4, e: 4 }, kind: 'edit', t: 1 })
    expect(restoreRows(undo(h)!.rows, after, [1]).lines).toEqual(before)
  })
})

describe('写进存储的值', () => {
  const fb: AnnFeedback = { id: 'f-pc-1', pattern: 'p', app_id: 'a', app_ver: 'v', start: '2025-01-06', end: '2025-01-06',
                            target: 'point', source: 'random', answer: 'neg', note: '放量', lines: [{ body: ['放量'] }] }
  it('note_exits 有才写、排在最后;空清单不写(后端拒收和「没用」等价的写法)', () => {
    expect(Object.keys(feedbackValue('AAA', fb))).not.toContain('note_exits')
    expect(Object.keys(feedbackValue('AAA', { ...fb, note_exits: [] }))).not.toContain('note_exits')
    const keys = Object.keys(feedbackValue('AAA', { ...fb, note_exits: [{ line: '放量', line_nth: 0, text: '放量', nth: 0 }] }))
    expect(keys[keys.length - 1]).toBe('note_exits')
  })
  it('样本:旧写法 note 带 note_exits;换成新写法时清单去掉', () => {
    const smp: AnnSample = { id: 's-pc-1', date: '2025-01-06', pattern: 'p', judgment: 'pos', members: [] }
    const old = withSampleNote(smp, { note: '放量', note_exits: [{ line: '放量', line_nth: 0, text: '放量', nth: 0 }] })
    expect(sampleValue('AAA', old).note_exits).toEqual([{ line: '放量', line_nth: 0, text: '放量', nth: 0 }])
    const now = withSampleNote(old, { lines: [{ body: [{ exit: '放量' }] }] })
    expect(sampleValue('AAA', now)).not.toHaveProperty('note_exits')
    expect(linesNote(now.lines!)).toBe('放量')
  })
  it('旧形状的反馈:note_exits 跟着 note 存;issue 比内容时连它一起比', () => {
    const x: NoteExit = { line: '放量', line_nth: 0, text: '放量', nth: 0 }
    const out = draftToFeedback({ symbol: 'AAA', start: '2025-01-06', end: '2025-01-06', target: 'point', note: ' 放量 ',
                                  note_exits: [x] }, { id: 'f-pc-1', pattern: 'p', app_id: 'a', app_ver: 'v' })
    expect(out).toMatchObject({ note: '放量', note_exits: [x] })
    expect(sameContent({ note: '放量', note_exits: [x] }, { note: '放量' })).toBe(false)
    expect(sameContent({ note: '放量', note_exits: [x] }, { note: '放量', note_exits: [{ ...x }] })).toBe(true)
  })
})

describe('对照窗里盲看标记的逐处退出与恢复', () => {
  const blind = { kind: 'blind' as const, lines: [{ body: ['前期', { atom: '持续阴跌' }] }, { body: ['之后放量'] }] }
  it('盲看标记:原子、自动匹配上的字、退出各成一段,都能点;位置是在整段原话里的', () => {
    const segs = peekLineSegs(blind, 1, FEATS)
    expect(segs.map(g => [g.text, g.kind, g.s, g.e, g.click])).toEqual([
      ['之后', 'text', 7, 9, false], ['放量', 'auto', 9, 11, true]])
    expect(peekLineSegs(blind, 0, FEATS).map(g => [g.text, g.kind, g.click])).toEqual([
      ['前期', 'text', false], ['持续阴跌', 'atom', true]])
  })
  it('点自动匹配:清单末尾加一项;再点(这一处已是退出)恢复;原子同样', () => {
    const g = peekLineSegs(blind, 1, FEATS)[1]
    const once = blindExitsToggled(blind, g)
    expect(once).toEqual([{ line: '之后放量', line_nth: 0, text: '放量', nth: 0 }])
    const exited = peekLineSegs({ ...blind, note_exits: once }, 1, FEATS)
    expect(exited.map(x => [x.text, x.kind])).toEqual([['之后', 'text'], ['放量', 'exit']])
    expect(blindExitsToggled({ ...blind, note_exits: once }, exited[1])).toEqual([])
    const a = peekLineSegs(blind, 0, FEATS)[1]
    const out = blindExitsToggled({ ...blind, note_exits: once }, a)
    expect(out).toEqual([...once, { line: '前期持续阴跌', line_nth: 0, text: '持续阴跌', nth: 0 }])
    expect(peekLineSegs({ ...blind, note_exits: out }, 0, FEATS)[1].kind).toBe('exit')
  })
  it('别的几处只读:原子、行里的退出照样子画,不能点', () => {
    const picked = { kind: 'feedback' as const, lines: [{ body: [{ atom: '持续' }, { exit: '放量', prior: 'atom' as const }] }] }
    expect(peekLineSegs(picked, 0, FEATS).map(g => [g.text, g.kind, g.click])).toEqual([
      ['持续', 'atom', false], ['放量', 'exit', false]])
  })
})
