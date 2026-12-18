// 面板里一行一行写的草稿(annotate/draftLines.ts):起一行挂 node、另起一行、并回上一行、粘贴拆行、旧 note 拆行、
// 存回的 lines(原话没改的行原样存回,改了的存成现在的字与原子、不再带共享标识),原子跟着另起一行、并行、粘贴走,
// 标了原子就存成新形状,以及四条不变量里能由纯函数守的两条:各行连起来就是 note,一字不动(原子的字就在里面);
// 整条至少一行有字才存得了;note 可以不写的记录(样本)要存的内容;现象时段挂到哪一行、和存储格式互转。
import { describe, it, expect } from 'vitest'
import {
  blankLine, draftNodes, draftStretch, draftText, fromNote, fromStored, hasHeads, mergeUp, needsLines, optionalNoteContent,
  pageLineNo, placeStretch, saveable, setStretch, setText, splitLine, storedStretch, toggleNode, toStoredLines, linesToStore,
  type DraftLine,
} from '../src/annotate/draftLines'
import { linesNote, type AnnLine, type AnnLineNode } from '../src/annotate/model'

const block = (node: string): AnnLineNode => ({ node, seen: [['2025-01-02', '2025-01-03']], ver: 'v1', seen_from: 'hit' })
const line = (text: string, ...nodes: string[]): DraftLine => ({ text, nodes: nodes.map(block) })

describe('行号:页面写的和用户自己打的不叠在一起', () => {
  it('这一行自己开头打着同一个序号:页面不再写;没打、打的是别的号、只是小数或日期开头:照写', () => {
    expect(['1. 阶跃终点不对', ' 1、阶跃终点不对', '1)阶跃终点不对'].map(t => pageLineNo(t, 0))).toEqual(['', '', ''])
    expect(pageLineNo('2. 07-25 到 08-01 阶跃上涨耗时较久', 1)).toBe('')
    expect(['阶跃终点不对', '1.5 倍都没到', '07-25 到 08-01', '2. 阶跃终点不对', ''].map(t => pageLineNo(t, 0)))
      .toEqual(['1', '1', '1', '1', '1'])
  })
})

describe('挂 node:点 node 按钮(总是当前行,不另起一行)', () => {
  it('当前行还没写字:加到这一行的行首;再点一个也加在同一行', () => {
    let r = toggleNode([blankLine()], 0, 'step', () => block('step'))
    expect(r.cur).toBe(0)
    r = toggleNode(r.lines, r.cur, 'new_plat', () => block('new_plat'))
    expect(r).toEqual({ lines: [line('', 'step', 'new_plat')], cur: 0 })
  })
  it('当前行已写了字:照样加到这一行的行首,不另起一行,当前行不变(写完话再补挂)', () => {
    const r = toggleNode([line('阶跃太短', 'step'), line('后面那行')], 0, 'old_plat', () => block('old_plat'))
    expect(r).toEqual({ lines: [line('阶跃太短', 'step', 'old_plat'), line('后面那行')], cur: 0 })
    expect(toggleNode([line('没挂过的一行')], 0, 'step', () => block('step')))
      .toEqual({ lines: [line('没挂过的一行', 'step')], cur: 0 })
  })
  it('当前行行首已有它:拿掉(写了字也一样),不现取块', () => {
    let called = false
    const r = toggleNode([line('x', 'step', 'today')], 0, 'step', () => { called = true; return block('step') })
    expect(r).toEqual({ lines: [line('x', 'today')], cur: 0 })
    expect(called).toBe(false)
  })
  it('别的行挂着它不算:照样加到当前行', () => {
    const r = toggleNode([line('x', 'step'), line('')], 1, 'step', () => block('step'))
    expect(r.lines[1]).toEqual(line('', 'step'))
  })
  it('不改入参', () => {
    const lines = [line('', 'step')]
    toggleNode(lines, 0, 'today', () => block('today'))
    expect(lines).toEqual([line('', 'step')])
  })
})

describe('另起一行、并回上一行、改字', () => {
  it('Shift+Enter 在光标处拆:行首留在前一行,后一行没有行首', () => {
    expect(splitLine([line('阶跃太短放量不够', 'step')], 0, 4)).toEqual([line('阶跃太短', 'step'), line('放量不够')])
    expect(splitLine([line('ab')], 0, 2)).toEqual([line('ab'), line('')])
  })
  it('行首按 Backspace:没有行首的一行接到上一行末尾,给出接缝处;第一行、有行首的不并', () => {
    expect(mergeUp([line('ab', 'step'), line('cd')], 1)).toEqual({ lines: [line('abcd', 'step')], caret: 2 })
    expect(mergeUp([line('ab'), line('cd', 'step')], 1)).toBeNull()
    expect(mergeUp([line('ab')], 0)).toBeNull()
  })
  it('粘贴带换行的字按换行拆成几行,拆出来的行没有行首', () => {
    expect(setText([line('', 'step')], 0, 'a\nb\r\nc')).toEqual([line('a', 'step'), line('b'), line('c')])
    expect(setText([line('x', 'step'), line('y')], 1, 'yz')).toEqual([line('x', 'step'), line('yz')])
  })
})

describe('旧形状与已存的新形状', () => {
  it('旧 note 严格按换行拆成没有行首的行,空行留着;往回连出的一字不差', () => {
    const note = '阶跃太短\n\n 新平台太长 '
    const lines = fromNote(note)
    expect(lines).toEqual([line('阶跃太短'), line(''), line(' 新平台太长 ')])
    expect(draftText(lines)).toBe(note)
    expect(hasHeads(lines)).toBe(false)
  })
  it('已存的 lines 原样打开;什么都不改存回逐键相同(原子、现象时段、共享标识、from 都在)', () => {
    const stored: AnnLine[] = [
      { body: ['先', { atom: '放量' }, '后缩'], nodes: [block('step')], issue: 'i-pc-7', from: 'f-pc-3' },
      { body: [], nodes: [block('new_plat')], stretch: { start: '2025-01-02', to_day: true } },
      { body: ['整体不像'] },
    ]
    const draft = fromStored(stored)
    expect(draft.map(l => l.text)).toEqual(['先放量后缩', '', '整体不像'])
    expect(toStoredLines(draft)).toEqual(stored)
    expect(hasHeads(fromStored([{ body: ['x'], stretch: { start: '2025-01-02', end: '2025-01-03' } }]))).toBe(true)
  })
  it('原话改了的行(这里改成一段没有原子的字)存成现在的样子,不再带共享标识(等于只改这一处);行首、现象时段、from 照带', () => {
    const draft = fromStored([{ body: ['先', { atom: '放量' }], nodes: [block('step')], issue: 'i-pc-7', from: 'f-pc-3' }])
    const edited = setText(draft, 0, '先放量了')
    expect(toStoredLines(edited)).toEqual([{ body: ['先放量了'], nodes: [block('step')], from: 'f-pc-3' }])
  })
})

describe('存回的 lines 与四条不变量', () => {
  it('末尾既没字、也没行首的空行不存;中间的空行、只挂行首的行照存;各行连起来就是 note', () => {
    const draft = [line('', 'step'), line('阶跃太短'), line(''), line('新平台'), line(''), line('')]
    const out = toStoredLines(draft)
    expect(out).toEqual([{ body: [], nodes: [block('step')] }, { body: ['阶跃太短'] }, { body: [] }, { body: ['新平台'] }])
    expect(linesNote(out)).toBe('\n阶跃太短\n\n新平台')
  })
  it('字照用户写的存,首尾空白不去掉', () => {
    expect(toStoredLines([line(' a ', 'step')])).toEqual([{ body: [' a '], nodes: [block('step')] }])
  })
  it('至少一行有字才存得了;挂着的 node 按第一次出现的先后去重', () => {
    expect(saveable([line('', 'step'), line(' ')])).toBe(false)
    expect(saveable([line('', 'step'), line('x')])).toBe(true)
    expect(draftNodes([line('', 'step', 'today'), line('x', 'old_plat', 'step')])).toEqual(['step', 'today', 'old_plat'])
  })
  it('存出的每一块是拷贝,不和草稿共用数组', () => {
    const draft = [line('x', 'step')]
    const out = toStoredLines(draft)
    expect(out[0].nodes![0].seen).not.toBe(draft[0].nodes[0].seen)
  })
})

describe('原子', () => {
  const at = (text: string, atoms: { s: number; e: number }[], ...nodes: string[]): DraftLine =>
    ({ text, nodes: nodes.map(block), atoms })
  it('已存的原子打开成区间;只标了原子(字没改)也算改了原话:存成带原子的 body,不再带共享标识', () => {
    const draft = fromStored([{ body: ['先放量后缩'], nodes: [block('step')], issue: 'i-pc-7' }])
    expect(draft[0].atoms).toBeUndefined()
    const marked = setText(draft, 0, '先放量后缩', [{ s: 1, e: 3 }])
    expect(toStoredLines(marked)).toEqual([{ body: ['先', { atom: '放量' }, '后缩'], nodes: [block('step')] }])
    const reopened = fromStored(toStoredLines(marked))
    expect(reopened[0].atoms).toEqual([{ s: 1, e: 3 }])
    expect(draftText(reopened)).toBe('先放量后缩')
  })
  it('原话连同原子没改的行原样存回,共享标识留着', () => {
    const stored: AnnLine[] = [{ body: [{ atom: '持续阴跌' }, '了'], issue: 'i-pc-7' }]
    const draft = fromStored(stored)
    expect(toStoredLines(setText(draft, 0, '持续阴跌了', [{ s: 0, e: 4 }]))).toEqual(stored)
  })
  it('另起一行:原子按位置分到两行;拆点落在原子中间时挪到它末尾,原子不被切开', () => {
    expect(splitLine([at('ab持续阴跌cd', [{ s: 2, e: 6 }], 'step')], 0, 6))
      .toEqual([at('ab持续阴跌', [{ s: 2, e: 6 }], 'step'), { text: 'cd', nodes: [] }])
    expect(splitLine([at('ab持续阴跌cd', [{ s: 2, e: 6 }])], 0, 2))
      .toEqual([{ text: 'ab', nodes: [] }, at('持续阴跌cd', [{ s: 0, e: 4 }])])
    expect(splitLine([at('ab持续阴跌cd', [{ s: 2, e: 6 }])], 0, 4))
      .toEqual([at('ab持续阴跌', [{ s: 2, e: 6 }]), { text: 'cd', nodes: [] }])
  })
  it('并回上一行:原子跟着接过去', () => {
    expect(mergeUp([at('阴跌', [{ s: 0, e: 2 }], 'step'), at('又横盘', [{ s: 1, e: 3 }])], 1))
      .toEqual({ lines: [at('阴跌又横盘', [{ s: 0, e: 2 }, { s: 3, e: 5 }], 'step')], caret: 2 })
  })
  it('粘贴带换行:原子分到各自那一行,拆出的行没有行首', () => {
    expect(setText([line('', 'step')], 0, '阴跌\n横盘了', [{ s: 0, e: 2 }, { s: 3, e: 5 }]))
      .toEqual([at('阴跌', [{ s: 0, e: 2 }], 'step'), at('横盘了', [{ s: 0, e: 2 }])])
  })
  it('标了原子就存成新形状(D11);旧 note 拆出的行、只改字的不算', () => {
    expect(needsLines(fromNote('a\nb'))).toBe(false)
    expect(needsLines(setText(fromNote('a\nb'), 1, 'b', [{ s: 0, e: 1 }]))).toBe(true)
    expect(needsLines([line('', 'step')])).toBe(true)
  })
})

describe('整行挑来的行(pick)与保存时的共享安排', () => {
  const pick = { issue: 'i-pc-7', from: 'f-pc-3', line: 0, share: true, nodes: ['step'], body: ['量不够'] as AnnLine['body'] }
  it('挑来的一行就要存成新形状(共享标识、from 只存得在行上)', () => {
    expect(needsLines([{ text: '量不够', nodes: [], pick }])).toBe(true)
  })
  it('不给安排时:挑来的记 from、不带 issue(要不要共享由保存时定);给了安排照安排带', () => {
    const lines: DraftLine[] = [{ text: '量不够', nodes: [], pick }, line('自己写的')]
    expect(toStoredLines(lines)).toEqual([{ body: ['量不够'], from: 'f-pc-3' }, { body: ['自己写的'] }])
    expect(toStoredLines(lines, [{ issue: 'i-pc-7', from: 'f-pc-3' }, {}]))
      .toEqual([{ body: ['量不够'], issue: 'i-pc-7', from: 'f-pc-3' }, { body: ['自己写的'] }])
  })
  it('挑来的那一行不带挑来那一处的现象时段:现象时段只照这一行自己的', () => {
    const base: AnnLine = { body: ['原来的'], stretch: { start: '2025-01-02', end: '2025-01-03' } }
    const [own] = fromStored([base])
    expect(toStoredLines([{ ...own, text: '量不够', pick }], [{ from: 'f-pc-3' }]))
      .toEqual([{ body: ['量不够'], stretch: { start: '2025-01-02', end: '2025-01-03' }, from: 'f-pc-3' }])
  })
  it('要存的各行:末尾的空行去掉(安排和存的各行一一对应)', () => {
    expect(linesToStore([line('a'), line(''), line('')]).map(l => l.text)).toEqual(['a'])
  })
})

describe('note 可以不写的记录要存的内容(optionalNoteContent,正样本、负样本的 note)', () => {
  it('什么都没有(没有字、行首、整行挑来):什么都不存;只有空白的字同样', () => {
    expect(optionalNoteContent([blankLine()], false)).toEqual({})
    expect(optionalNoteContent([line('  '), line('')], true)).toEqual({})
  })
  it('只有字:存一段 note(各行连起来,不 trim);原来是新写法的仍存 lines', () => {
    expect(optionalNoteContent([line('放量'), line('不够 ')], false)).toEqual({ note: '放量\n不够 ' })
    expect(optionalNoteContent([line('放量')], true)).toEqual({ lines: [{ body: ['放量'] }] })
  })
  it('挂了行首、标了原子、整行挑来的:存 lines;挑来的只记出处,不带共享标识(复制)', () => {
    expect(optionalNoteContent([line('', 'step')], false)).toEqual({ lines: [{ body: [], nodes: [block('step')] }] })
    expect(optionalNoteContent([{ text: '持续阴跌', nodes: [], atoms: [{ s: 0, e: 4 }] }], false))
      .toEqual({ lines: [{ body: [{ atom: '持续阴跌' }] }] })
    const pick = { issue: 'i-pc-1', from: 'f-pc-2', line: 0, share: false, nodes: [], body: ['阶跃太短'] }
    expect(optionalNoteContent([{ text: '阶跃太短', nodes: [], pick }], false))
      .toEqual({ lines: [{ body: ['阶跃太短'], from: 'f-pc-2' }] })
  })
})

describe('现象时段(行首的另一种槽)', () => {
  const st = { start: '2025-01-02', end: '2025-01-06' }
  it('拖完总是落到当前行:写没写字都一样,不另起一行;当前行已有现象时段就换成这一段', () => {
    expect(placeStretch([line('', 'step')], 0, st)).toEqual({ lines: [{ ...line('', 'step'), stretch: st }], cur: 0 })
    expect(placeStretch([line('派发', 'step'), line('后面')], 0, st))
      .toEqual({ lines: [{ ...line('派发', 'step'), stretch: st }, line('后面')], cur: 0 })
    const had = { ...line(''), stretch: { start: '2025-01-03', end: '2025-01-03' } }
    expect(placeStretch([had], 0, st)).toEqual({ lines: [{ ...line(''), stretch: st }], cur: 0 })
  })
  it('改、拿掉一行的现象时段;挂了现象时段就算有行首(存成新形状、不能并回上一行)', () => {
    const lines = setStretch([line('a'), line('b')], 1, st)
    expect(lines[1].stretch).toEqual(st)
    expect(hasHeads(lines)).toBe(true)
    expect(needsLines(lines)).toBe(true)
    expect(mergeUp(lines, 1)).toBeNull()
    expect('stretch' in setStretch(lines, 1)[1]).toBe(false)
  })
  it('另起一行时现象时段留在前一行', () => {
    const r = splitLine([{ ...line('派发持续'), stretch: st }], 0, 2)
    expect(r.map(l => [l.text, l.stretch ?? null])).toEqual([['派发', st], ['持续', null]])
  })
  it('和存储格式互转:到当天存成 {start, to_day: true},记着的终点不存;没有终点的按单日存', () => {
    expect(draftStretch({ start: '2025-01-02', to_day: true })).toEqual({ start: '2025-01-02', toDay: true })
    expect(storedStretch({ start: '2025-01-02', end: '2025-01-06', toDay: true })).toEqual({ start: '2025-01-02', to_day: true })
    expect(storedStretch(st)).toEqual(st)
    expect(storedStretch({ start: '2025-01-02' })).toEqual({ start: '2025-01-02', end: '2025-01-02' })
    expect(toStoredLines([{ ...line('x'), stretch: { start: '2025-01-02', end: '2025-01-06', toDay: true } }]))
      .toEqual([{ body: ['x'], stretch: { start: '2025-01-02', to_day: true } }])
  })
})
