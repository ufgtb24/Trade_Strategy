// 原话一行里的原子(src/annotate/atomText.ts;原子反馈 spec 第 1 节「原话编辑器的做法」「标原子」、第 5 节原话的存法):
// 原话 ↔ 存储格式往返一致、去掉标记后等于这一行的字;碰到原子的改动整个删这个原子(从中间删、在中间插字、
// 选区盖住半个),整个删掉的随字没了,紧贴着打字不碰它;光标、选区落进原子吸到边上(按方向、往外包住);标原子去掉
// 首尾空白、碰到已有原子的不标;粘进来带换行的按行分原子;退回普通文字(to text 认哪个原子、all to text 改存下的原话)
// 字不动、相邻字串并成一个。
import { describe, it, expect } from 'vitest'
import {
  applyEdit, atomAt, bodyHasAtom, bodyOf, bodyWithoutAtom, canMark, findEdit, fromBody, markAtom, removeRanges, sameBody,
  snapCaret, snapSelection, splitByNewlines, unmarkAtom, type AtomSpan,
} from '../src/annotate/atomText'
import { lineText } from '../src/annotate/model'

/** 改一次:old → nv(hint 是改之前的光标),原子跟着挪、碰坏的整个删;返回改完的 body。 */
function edit(old: string, atoms: AtomSpan[], nv: string, hint: number) {
  const ed = findEdit(old, nv, hint, atoms)
  const moved = applyEdit(atoms, ed)
  const r = removeRanges(nv, moved.atoms, moved.cuts, hint)
  return bodyOf(r.text, r.atoms)
}

describe('原话 ↔ 存储格式', () => {
  const bodies = [
    ['突破后', { atom: '持续阴跌' }, { atom: '缩量横盘' }, ',跌掉一半,', { atom: '派发' }],
    [{ atom: '放量突破' }, '之后没有回踩'],
    ['只有字'],
    [],
    [{ atom: '𠮷野家' }, '🙂', { atom: 'a' }],                            // 生僻字、emoji:按 UTF-16 下标也往返一致
  ]
  it('往返一致;去掉标记后等于这一行的字(lineText,同 note 的派生规则)', () => {
    for (const body of bodies) {
      const { text, atoms } = fromBody(body as any)
      expect(bodyOf(text, atoms)).toEqual(body)
      expect(text).toBe(lineText({ body: body as any }))
      expect(atoms.map(a => text.slice(a.s, a.e))).toEqual((body as any[]).filter(e => typeof e !== 'string').map(e => e.atom))
    }
  })
  it('相邻的字串并成一个、空串去掉;两个挨着的原子仍是两个', () => {
    expect(bodyOf('ab', [])).toEqual(['ab'])
    expect(bodyOf('', [])).toEqual([])
    expect(bodyOf('阴跌横盘', [{ s: 0, e: 2 }, { s: 2, e: 4 }])).toEqual([{ atom: '阴跌' }, { atom: '横盘' }])
    expect(sameBody(['a', { atom: 'b' }], ['a', { atom: 'b' }])).toBe(true)
    expect(sameBody(['ab'], ['a', { atom: 'b' }])).toBe(false)
  })
})

describe('碰到原子的改动整个删这个原子', () => {
  // 「突破后[持续阴跌]了」:原子在 3..7
  const T = '突破后持续阴跌了', A = [{ s: 3, e: 7 }]
  it('从原子末尾删一个字(Ctrl+Backspace、拖放这类走的也是这条):整个原子没了,不留残字', () => {
    expect(edit(T, A, '突破后持续阴了', 7)).toEqual(['突破后了'])
  })
  it('在原子中间插字:整个原子连同两截残字删掉,只留新打的', () => {
    expect(edit(T, A, '突破后持续x阴跌了', 5)).toEqual(['突破后x了'])
  })
  it('选区盖住半个原子再打字:整个原子没了', () => {
    expect(edit(T, A, '突破后持y了', 5)).toEqual(['突破后y了'])          // 选中「续阴跌」打 y
  })
  it('整个落在删掉的那段里:随字没了;紧前紧后打字不碰它', () => {
    expect(edit(T, A, '突破后了', 7)).toEqual(['突破后了'])
    expect(edit(T, A, '突破后z持续阴跌了', 3)).toEqual(['突破后z', { atom: '持续阴跌' }, '了'])
    expect(edit(T, A, '突破后持续阴跌z了', 7)).toEqual(['突破后', { atom: '持续阴跌' }, 'z了'])
  })
  it('两个挨着的原子中间打字:字落在中间,两个都完整', () => {
    const t = '阴跌横盘', a = [{ s: 0, e: 2 }, { s: 2, e: 4 }]
    expect(edit(t, a, '阴跌又横盘', 2)).toEqual([{ atom: '阴跌' }, '又', { atom: '横盘' }])
  })
  it('普通字紧跟同样的字的原子:往回删、Ctrl+Backspace 删的是光标前的普通字,原子不动;选中原子再删才删原子', () => {
    // 「跌[跌]」光标在两者之间按 Backspace:删的是前面的普通字
    const ed = findEdit('跌跌', '跌', { s: 1, e: 1, backward: true }, [{ s: 1, e: 2 }])
    expect(ed).toEqual({ start: 0, remEnd: 1, ins: '' })
    expect(applyEdit([{ s: 1, e: 2 }], ed).atoms).toEqual([{ s: 0, e: 1 }])
    // 「阴跌|[阴跌]」Ctrl+Backspace 删掉前面的「阴跌」
    expect(findEdit('阴跌阴跌', '阴跌', { s: 2, e: 2, backward: true }, [{ s: 2, e: 4 }])).toEqual({ start: 0, remEnd: 2, ins: '' })
    // 往前删(Delete)在光标处起;选中了原子再删,删的就是选中的那段
    expect(findEdit('跌跌', '跌', { s: 1, e: 1 }, [{ s: 1, e: 2 }])).toEqual({ start: 1, remEnd: 2, ins: '' })
    expect(findEdit('跌跌', '跌', { s: 1, e: 2, backward: true }, [{ s: 1, e: 2 }])).toEqual({ start: 1, remEnd: 2, ins: '' })
  })
  it('同样说得通的几种认法里挑不碰坏原子的(原子后面再打一遍同样的字)', () => {
    const t = '阴跌', a = [{ s: 0, e: 2 }]
    expect(edit(t, a, '阴跌阴跌', 2)).toEqual([{ atom: '阴跌' }, '阴跌'])
  })
  it('removeRanges:删几段,原子跟着平移,光标跟着挪', () => {
    const r = removeRanges('ab[cd]ef', [{ s: 2, e: 6 }], [{ s: 0, e: 1 }], 7)
    expect(r).toEqual({ text: 'b[cd]ef', atoms: [{ s: 1, e: 5 }], exits: [], caret: 6 })
  })
})

describe('吸附', () => {
  const A = [{ s: 2, e: 6 }]
  it('光标落进原子:点进去的吸到近的一边,按方向键的按方向吸;不在原子里原样', () => {
    expect(snapCaret(A, 3)).toBe(2)
    expect(snapCaret(A, 5)).toBe(6)
    expect(snapCaret(A, 4)).toBe(2)                     // 一样近吸到前面
    expect(snapCaret(A, 3, 1)).toBe(6)
    expect(snapCaret(A, 5, -1)).toBe(2)
    expect(snapCaret(A, 2)).toBe(2)
    expect(snapCaret(A, 6)).toBe(6)
  })
  it('鼠标新拖出来的选区(没有上一次):两头都往外扩,包住整个原子', () => {
    expect(snapSelection(A, 4, 8, null)).toEqual([2, 8])           // 从原子中间往右拖
    expect(snapSelection(A, 0, 3, null)).toEqual([0, 6])
    expect(snapSelection(A, 3, 5, null)).toEqual([2, 6])           // 整个在原子里
  })
  it('Shift+方向键:动了的那一头按方向吸;往回缩时越过原子,不被弹回去', () => {
    expect(snapSelection(A, 2, 3, { s: 2, e: 2 })).toEqual([2, 6])   // 从原子前 Shift+→
    expect(snapSelection(A, 5, 6, { s: 6, e: 6 })).toEqual([2, 6])   // 从原子后 Shift+←
    expect(snapSelection(A, 2, 5, { s: 2, e: 6 })).toEqual([2, 2])   // 选着整个原子再 Shift+←:缩回光标
    expect(snapSelection(A, 0, 5, { s: 0, e: 6 })).toEqual([0, 2])
  })
})

describe('标原子', () => {
  it('选中的字标成原子,去掉首尾空白;按起点排好', () => {
    const r = markAtom(' 放量 突破', [{ s: 4, e: 6 }], 0, 3)
    expect(r).toEqual({ atoms: [{ s: 1, e: 3 }, { s: 4, e: 6 }], span: { s: 1, e: 3 } })
  })
  it('只有空白、没选中、碰到已有原子的不标', () => {
    expect(markAtom('a  b', [], 1, 3)).toBe('empty')
    expect(markAtom('ab', [], 1, 1)).toBe('empty')
    expect(markAtom('abcd', [{ s: 1, e: 3 }], 0, 2)).toBe('overlap')
    expect(markAtom('abcd', [{ s: 1, e: 3 }], 0, 4)).toBe('overlap')
    expect(canMark('abcd', [{ s: 1, e: 3 }], 3, 4)).toBe(true)      // 紧挨着原子的字能标
  })
})

describe('粘进来带换行', () => {
  it('按换行拆成几行,原子分到各自那一行', () => {
    expect(splitByNewlines('ab\ncd\r\nef', [{ s: 0, e: 1 }, { s: 3, e: 5 }])).toEqual([
      { text: 'ab', atoms: [{ s: 0, e: 1 }], exits: [] }, { text: 'cd', atoms: [{ s: 0, e: 2 }], exits: [] },
      { text: 'ef', atoms: [], exits: [] }])
  })
})

describe('原子退回普通文字', () => {
  const atoms: AtomSpan[] = [{ s: 2, e: 4 }, { s: 4, e: 6 }, { s: 8, e: 10 }]
  it('to text 认哪个原子:光标紧贴时先取结束在这里的(同 Backspace),再取从这里开始的;选区整个在一个原子里', () => {
    expect(atomAt(atoms, 2, 2)).toEqual({ s: 2, e: 4 })            // 紧贴在前面
    expect(atomAt(atoms, 4, 4)).toEqual({ s: 2, e: 4 })            // 两个原子之间:前面那个
    expect(atomAt(atoms, 6, 6)).toEqual({ s: 4, e: 6 })
    expect(atomAt(atoms, 9, 9)).toEqual({ s: 8, e: 10 })           // 落在里面(吸附之前)
    expect(atomAt(atoms, 7, 7)).toBeNull()                         // 没挨着
    expect(atomAt(atoms, 8, 10)).toEqual({ s: 8, e: 10 })          // 选区正好是它
    expect(atomAt(atoms, 10, 8)).toEqual({ s: 8, e: 10 })          // 反着选也一样
    expect(atomAt(atoms, 2, 6)).toBeNull()                         // 盖住两个
    expect(atomAt(atoms, 6, 8)).toBeNull()                         // 选的是普通字
    expect(atomAt([], 0, 0)).toBeNull()
  })
  it('去掉标记:只拿掉那一个,别的原子与字不动', () => {
    expect(unmarkAtom(atoms, { s: 4, e: 6 })).toEqual([{ s: 2, e: 4 }, { s: 8, e: 10 }])
    expect(unmarkAtom(atoms, { s: 0, e: 1 })).toEqual(atoms)
  })
  it('存下的原话里这个原子都退回:换成同样的字、和前后的字串并成一个,别的原子照旧;字不变', () => {
    const body = ['突破后', { atom: '持续阴跌' }, ',', { atom: '缩量' }, { atom: '持续阴跌' }]
    const out = bodyWithoutAtom(body, '持续阴跌')
    expect(out).toEqual(['突破后持续阴跌,', { atom: '缩量' }, '持续阴跌'])
    expect(lineText({ body: out })).toBe(lineText({ body }))
    expect(bodyWithoutAtom([{ atom: '放量' }], '放量')).toEqual(['放量'])
    expect(bodyWithoutAtom([{ atom: '放量' }, { atom: '放量' }], '放量')).toEqual(['放量放量'])
    expect(bodyWithoutAtom(['a', { atom: 'b' }], 'x')).toEqual(['a', { atom: 'b' }])
    expect(body).toEqual(['突破后', { atom: '持续阴跌' }, ',', { atom: '缩量' }, { atom: '持续阴跌' }])   // 不改入参
    expect(bodyHasAtom(body, '缩量')).toBe(true)
    expect(bodyHasAtom(body, '突破后')).toBe(false)                // 普通字不算
  })
})
