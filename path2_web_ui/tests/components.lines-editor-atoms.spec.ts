// 原话编辑器里的原子(src/components/LinesEditor.vue;原子反馈 spec 第 1 节「原话编辑器的做法」「标原子」「按键」),
// 在 jsdom 里接上一份最小的宿主(各行的状态照 annotate/draftLines.ts 改):选中字按 Alt+M 或点 to feature 标成原子(主动引用),
// 高亮层里画出它;光标紧贴原子按 Backspace / Delete 整个删,Ctrl+Z 整个回来、Ctrl+Y 再删掉;光标点进原子吸到边上;
// 撤销不动行首(行首是宿主后来改的也留着);输入法组字中的按键编辑器一概不接;光标挨着原子时点 to text,这一处变成
// 退出(字与光标不动,存成 {exit, prior: atom};Ctrl+Z 恢复成原子),没挨着时是灰的。自动匹配上的字的逐处退出见
// tests/components.lines-editor-exits.spec.ts。
// 真实浏览器里的拖选、组字落点见 e2e/feedback-atoms.spec.ts。
import { describe, it, expect, afterEach } from 'vitest'
import { mount, flushPromises, type VueWrapper } from '@vue/test-utils'
import { defineComponent, h, ref } from 'vue'
import LinesEditor, { type LinesOps } from '../src/components/LinesEditor.vue'
import { mergeUp, setText, splitLine, toStoredLines, type DraftLine } from '../src/annotate/draftLines'
import type { AnnLineNode } from '../src/annotate/model'

const STEP: AnnLineNode = { node: 'step', seen: [['2025-01-06', '2025-01-06']], ver: 'v1' }

let w: VueWrapper | null = null
afterEach(() => { w?.unmount(); w = null })

/** 装一个编辑器:各行的状态在宿主里,ops 照 draftLines 改。 */
async function mountEditor(start: DraftLine[]) {
  const lines = ref<DraftLine[]>(start)
  const cur = ref(0)
  const ops: LinesOps = {
    focus: (i) => { cur.value = i },
    setText: (i, text, atoms, exits) => { lines.value = setText(lines.value, i, text, atoms, exits); return cur.value },
    split: (i, at) => { lines.value = splitLine(lines.value, i, at); cur.value = i + 1 },
    mergeUp: (i) => { const r = mergeUp(lines.value, i); if (!r) return null; lines.value = r.lines; return r.caret },
    restore: (ls, c) => { lines.value = ls; cur.value = c },
  }
  const Host = defineComponent(() => () => h(LinesEditor, { lines: lines.value, cur: cur.value, ops, tid: 't' }))
  w = mount(Host, { attachTo: document.body })
  await flushPromises()
  return { lines, body: () => toStoredLines(lines.value).map(l => l.body) }
}
const area = (k = 0) => w!.findAll('[data-testid="t-note"]')[k].element as HTMLTextAreaElement
const atomsShown = () => w!.findAll('[data-testid="t-atom"]').map(a => a.attributes('data-atom'))
/** 在文本区上按一下键;返回有没有被 preventDefault */
function key(el: HTMLElement, k: string, init: KeyboardEventInit = {}) {
  const ev = new KeyboardEvent('keydown', { key: k, bubbles: true, cancelable: true, ...init })
  el.dispatchEvent(ev)
  return ev.defaultPrevented
}
/** 把光标(或选区)放到 [s, e),像浏览器那样发 selectionchange */
async function place(el: HTMLTextAreaElement, s: number, e = s) {
  el.focus()
  el.setSelectionRange(s, e)
  document.dispatchEvent(new Event('selectionchange'))
  await flushPromises()
}
/** 像浏览器那样打字:改值、光标落在 caret、发 input */
async function type(el: HTMLTextAreaElement, value: string, caret: number) {
  el.value = value
  el.setSelectionRange(caret, caret)
  el.dispatchEvent(new Event('input', { bubbles: true }))
  await flushPromises()
}

describe('标原子', () => {
  it('选中自己打的两个字按 Alt+M:标成原子,高亮层画出它;to feature 按钮选中字时才点得了', async () => {
    const { body } = await mountEditor([{ text: '', nodes: [] }])
    const el = area()
    await place(el, 0)
    await type(el, '突破后持续阴跌', 7)
    expect(w!.get('[data-testid="t-mark"]').attributes('disabled')).toBeDefined()
    expect(w!.get('[data-testid="t-mark"]').attributes('title'))                // 灰着时悬停说原因
      .toMatch(/^to feature \(Alt\+M\): select some words you typed in one line first/)
    await place(el, 5, 7)
    expect(w!.get('[data-testid="t-mark"]').attributes('disabled')).toBeUndefined()
    expect(w!.get('[data-testid="t-mark"]').attributes('title')).toMatch(/^to feature \(Alt\+M\): mark the words you selected/)
    expect(key(el, 'm', { code: 'KeyM', altKey: true })).toBe(true)
    await flushPromises()
    expect(body()).toEqual([['突破后持续', { atom: '阴跌' }]])
    expect(atomsShown()).toEqual(['阴跌'])
  })
  it('点 to feature 也一样;选区只有空白、碰到已有原子时点不了', async () => {
    const { body } = await mountEditor([{ text: '放量 突破', nodes: [] }])
    const el = area()
    await place(el, 0, 3)                                  // 「放量 」:首尾空白不算
    await w!.get('[data-testid="t-mark"]').trigger('click')
    expect(body()).toEqual([[{ atom: '放量' }, ' 突破']])
    await place(el, 2, 3)
    expect(w!.get('[data-testid="t-mark"]').attributes('disabled')).toBeDefined()
    await place(el, 0, 5)                                  // 盖住已有原子
    expect(w!.get('[data-testid="t-mark"]').attributes('disabled')).toBeDefined()
  })
})

describe('原子只能整个删;撤销自己管', () => {
  const START = (): DraftLine[] => [{ text: '突破后持续阴跌了', nodes: [STEP], atoms: [{ s: 3, e: 7 }] }]
  it('光标在原子后 Backspace:整个删;Ctrl+Z 整个回来;Ctrl+Y 再删掉;行首一直在', async () => {
    const { lines, body } = await mountEditor(START())
    const el = area()
    await place(el, 7)
    expect(key(el, 'Backspace')).toBe(true)
    await flushPromises()
    expect(body()).toEqual([['突破后了']])
    expect(el.value).toBe('突破后了')
    expect(el.selectionStart).toBe(3)
    expect(key(el, 'z', { code: 'KeyZ', ctrlKey: true })).toBe(true)
    await flushPromises()
    expect(body()).toEqual([['突破后', { atom: '持续阴跌' }, '了']])
    expect(lines.value[0].nodes).toEqual([STEP])
    expect(key(el, 'y', { code: 'KeyY', ctrlKey: true })).toBe(true)
    await flushPromises()
    expect(body()).toEqual([['突破后了']])
  })
  it('光标在原子前 Delete:整个删', async () => {
    const { body } = await mountEditor(START())
    const el = area()
    await place(el, 3)
    expect(key(el, 'Delete')).toBe(true)
    await flushPromises()
    expect(body()).toEqual([['突破后了']])
  })
  it('从原子中间删一个字(像 Ctrl+Backspace、拖放那样直接改了值):整个原子删掉,不留残字', async () => {
    const { body } = await mountEditor(START())
    const el = area()
    await place(el, 8)
    await type(el, '突破后持续阴了', 6)
    expect(body()).toEqual([['突破后了']])
    expect(el.value).toBe('突破后了')
  })
  it('撤销不动行首:打字后宿主才挂上的 node,Ctrl+Z 后还挂着', async () => {
    const { lines, body } = await mountEditor([{ text: '阶跃', nodes: [] }])
    const el = area()
    await place(el, 2)
    await type(el, '阶跃太短', 4)
    lines.value = [{ ...lines.value[0], nodes: [STEP] }]          // 宿主那边点了 node 按钮
    await flushPromises()
    key(el, 'z', { code: 'KeyZ', ctrlKey: true })
    await flushPromises()
    expect(body()).toEqual([['阶跃']])
    expect(lines.value[0].nodes).toEqual([STEP])
  })
  it('Shift+Enter 另起一行再 Ctrl+Z:并回一行,原子跟着回来', async () => {
    const { body } = await mountEditor(START())
    const el = area()
    await place(el, 7)
    expect(key(el, 'Enter', { shiftKey: true })).toBe(true)
    await flushPromises()
    expect(body()).toEqual([['突破后', { atom: '持续阴跌' }], ['了']])
    key(area(1), 'z', { code: 'KeyZ', ctrlKey: true })
    await flushPromises()
    expect(body()).toEqual([['突破后', { atom: '持续阴跌' }, '了']])
  })
})

describe('吸附与组字', () => {
  it('光标点进原子中间:吸到近的一边', async () => {
    await mountEditor([{ text: '突破后持续阴跌了', nodes: [], atoms: [{ s: 3, e: 7 }] }])
    const el = area()
    await place(el, 4)
    expect(el.selectionStart).toBe(3)
    await place(el, 6)
    expect(el.selectionStart).toBe(7)
  })
  it('输入法组字中(isComposing / keyCode 229)的 Backspace、Ctrl+Z、Alt+M 编辑器都不接', async () => {
    const { body } = await mountEditor([{ text: '突破后持续阴跌了', nodes: [], atoms: [{ s: 3, e: 7 }] }])
    const el = area()
    await place(el, 7)
    expect(key(el, 'Backspace', { isComposing: true })).toBe(false)
    expect(key(el, 'z', { code: 'KeyZ', ctrlKey: true, isComposing: true })).toBe(false)
    expect(key(el, 'Process', { keyCode: 229 })).toBe(false)
    await flushPromises()
    expect(body()).toEqual([['突破后', { atom: '持续阴跌' }, '了']])
  })
})

describe('to text 对原子:这一处退出', () => {
  it('光标挨着原子时点得了:这一处变成退出(prior atom),字与光标不动;按钮变成按下的样子;Ctrl+Z 恢复成原子', async () => {
    const { body } = await mountEditor([{ text: '突破后持续阴跌了', nodes: [STEP], atoms: [{ s: 3, e: 7 }] }])
    const el = area()
    const btn = () => w!.get('[data-testid="t-unmark"]')
    await place(el, 1)
    expect(btn().attributes('disabled')).toBeDefined()                   // 没挨着原子:灰的
    await place(el, 7)
    expect(btn().attributes('disabled')).toBeUndefined()
    expect(btn().attributes('data-target')).toBe('atom')
    await btn().trigger('click')
    await flushPromises()
    expect(body()).toEqual([['突破后', { exit: '持续阴跌', prior: 'atom' }, '了']])
    expect(atomsShown()).toEqual([])
    expect(w!.findAll('[data-testid="t-exit"]').map(x => [x.attributes('data-exit'), x.attributes('data-prior')]))
      .toEqual([['持续阴跌', 'atom']])
    expect(el.value).toBe('突破后持续阴跌了')
    expect([el.selectionStart, el.selectionEnd]).toEqual([7, 7])
    expect(btn().attributes('data-on')).toBe('true')                     // 挨着退出:按下的样子,再点是恢复
    key(el, 'z', { code: 'KeyZ', ctrlKey: true })
    await flushPromises()
    expect(body()).toEqual([['突破后', { atom: '持续阴跌' }, '了']])
    expect(atomsShown()).toEqual(['持续阴跌'])
  })
  it('紧贴在原子前面、选区正好是它也点得了;两个原子挨着、光标在中间时取前面那个;别的原子不动;再点恢复', async () => {
    const { body } = await mountEditor([{ text: '放量缩量横盘', nodes: [], atoms: [{ s: 0, e: 2 }, { s: 2, e: 4 }] }])
    const el = area()
    const btn = () => w!.get('[data-testid="t-unmark"]')
    await place(el, 2)
    await btn().trigger('click')
    await flushPromises()
    expect(body()).toEqual([[{ exit: '放量', prior: 'atom' }, { atom: '缩量' }, '横盘']])
    await place(el, 2, 4)
    expect(btn().attributes('disabled')).toBeUndefined()
    await btn().trigger('click')
    await flushPromises()
    expect(body()).toEqual([[{ exit: '放量', prior: 'atom' }, { exit: '缩量', prior: 'atom' }, '横盘']])
    await place(el, 1)
    await btn().trigger('click')                                        // 落在退出里:恢复成原子
    await flushPromises()
    expect(body()).toEqual([[{ atom: '放量' }, { exit: '缩量', prior: 'atom' }, '横盘']])
  })
})
