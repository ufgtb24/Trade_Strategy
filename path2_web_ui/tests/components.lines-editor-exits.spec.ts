// 原话编辑器里的逐处退出(src/components/LinesEditor.vue;`.scratch/feature-unification/spec.md` 第 4 节「`to text` 管
// 这一处」),在 jsdom 里接上一份最小的宿主(各行的状态照 annotate/draftLines.ts 改)和一份带特征的提示来源:
// 光标挨着自动匹配上的字(画着线的特征名)时 to text 点得了,点了这一处变成退出(字与光标不动,不再画线、不会被认回去,
// 别处同样的字照画);改它旁边的字仍然退着,改到它里面的字只去掉标记;光标挨着退出时按钮是按下的样子,再点恢复照认;
// 对原子点 to text、而有同名特征时,字留着、不是主动引用了、也不被自动匹配认回去。原子那一半见
// tests/components.lines-editor-atoms.spec.ts,真实浏览器里的整套流程见 e2e/feedback-exit-one-place.spec.ts。
import { describe, it, expect, afterEach } from 'vitest'
import { mount, flushPromises, type VueWrapper } from '@vue/test-utils'
import { defineComponent, h, ref } from 'vue'
import LinesEditor, { type LinesOps } from '../src/components/LinesEditor.vue'
import { mergeUp, setText, splitLine, toStoredLines, type DraftLine } from '../src/annotate/draftLines'
import { buildHintPool, type HintSource } from '../src/annotate/hints'
import type { AnnState } from '../src/annotate/model'

const STATE: AnnState = {
  machine: 'pc', data_fingerprint: null, patterns: [{ name: 'p' }], charts: [],
  features: [{ id: 'w-pc-1', name: '放量' }, { id: 'w-pc-2', name: '持续阴跌', definition: '一直跌' }],
}
const SOURCE: HintSource = { pool: buildHintPool({ state: STATE }), pattern: 'p', selfId: null }

let w: VueWrapper | null = null
afterEach(() => { w?.unmount(); w = null })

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
  const Host = defineComponent(() => () => h(LinesEditor, { lines: lines.value, cur: cur.value, ops, tid: 't', hints: SOURCE }))
  w = mount(Host, { attachTo: document.body })
  await flushPromises()
  return { lines, body: () => toStoredLines(lines.value).map(l => l.body) }
}
const area = () => w!.get('[data-testid="t-note"]').element as HTMLTextAreaElement
const btn = () => w!.get('[data-testid="t-unmark"]')
const underlined = () => w!.findAll('[data-testid="t-feature"]').map(x => [x.text(), x.attributes('data-state')])
const exitsShown = () => w!.findAll('[data-testid="t-exit"]').map(x => [x.attributes('data-exit'), x.attributes('data-prior')])
function key(el: HTMLElement, k: string, init: KeyboardEventInit = {}) {
  const ev = new KeyboardEvent('keydown', { key: k, bubbles: true, cancelable: true, ...init })
  el.dispatchEvent(ev)
  return ev.defaultPrevented
}
async function place(el: HTMLTextAreaElement, s: number, e = s) {
  el.focus()
  el.setSelectionRange(s, e)
  document.dispatchEvent(new Event('selectionchange'))
  await flushPromises()
}
async function type(el: HTMLTextAreaElement, value: string, caret: number) {
  el.value = value
  el.setSelectionRange(caret, caret)
  el.dispatchEvent(new Event('input', { bubbles: true }))
  await flushPromises()
}

describe('to text 对自动匹配上的字', () => {
  it('光标挨着画线的特征名才点得了;点了这一处退出、不再画线,别处同样的字照画;字与光标不动', async () => {
    const { body } = await mountEditor([{ text: '持续放量后又放量', nodes: [] }])
    const el = area()
    expect(underlined()).toEqual([['放量', 'auto_matched'], ['放量', 'auto_matched']])
    await place(el, 0)
    expect(btn().attributes('disabled')).toBeDefined()
    await place(el, 4)                                              // 紧贴在第一处「放量」后面
    expect(btn().attributes('data-target')).toBe('auto_matched')
    await btn().trigger('click')
    await flushPromises()
    expect(body()).toEqual([['持续', { exit: '放量' }, '后又放量']])
    expect(underlined()).toEqual([['放量', 'auto_matched']])
    expect(exitsShown()).toEqual([['放量', '']])
    expect(el.value).toBe('持续放量后又放量')
    expect([el.selectionStart, el.selectionEnd]).toEqual([4, 4])
    expect(btn().attributes('data-on')).toBe('true')
  })
  it('改它旁边的字仍然退着;改到它里面的字只去掉标记(字照改)', async () => {
    const { body } = await mountEditor([{ text: '持续放量了', nodes: [], exits: [{ s: 2, e: 4 }] }])
    const el = area()
    await type(el, '前期持续放量了', 2)                              // 在前面加字
    expect(body()).toEqual([['前期持续', { exit: '放量' }, '了']])
    await type(el, '前期持续放量了吧', 8)                            // 在后面加字
    expect(body()).toEqual([['前期持续', { exit: '放量' }, '了吧']])
    await type(el, '前期持续放大量了吧', 6)                          // 在它中间插字
    expect(body()).toEqual([['前期持续放大量了吧']])
    expect(exitsShown()).toEqual([])
  })
  it('光标挨着退出时再点 to text:恢复照认,又画线;Ctrl+Z 撤销这一步', async () => {
    const { body } = await mountEditor([{ text: '持续放量', nodes: [], exits: [{ s: 2, e: 4 }] }])
    const el = area()
    expect(underlined()).toEqual([])
    await place(el, 3)
    expect(btn().attributes('data-on')).toBe('true')
    await btn().trigger('click')
    await flushPromises()
    expect(body()).toEqual([['持续放量']])
    expect(underlined()).toEqual([['放量', 'auto_matched']])
    key(el, 'z', { code: 'KeyZ', ctrlKey: true })
    await flushPromises()
    expect(body()).toEqual([['持续', { exit: '放量' }]])
  })
  it('对主动引用点 to text、而有同名特征:字留着、不是主动引用了,也没有被自动匹配认回去;Ctrl+Z 恢复成主动引用', async () => {
    const { body } = await mountEditor([{ text: '前期持续阴跌', nodes: [], atoms: [{ s: 2, e: 6 }] }])
    const el = area()
    expect(underlined()).toEqual([['持续阴跌', 'marked']])
    await place(el, 6)
    await btn().trigger('click')
    await flushPromises()
    expect(body()).toEqual([['前期', { exit: '持续阴跌', prior: 'atom' }]])
    expect(underlined()).toEqual([])
    expect(w!.findAll('[data-testid="t-atom"]')).toHaveLength(0)
    key(el, 'z', { code: 'KeyZ', ctrlKey: true })
    await flushPromises()
    expect(body()).toEqual([['前期', { atom: '持续阴跌' }]])
    expect(underlined()).toEqual([['持续阴跌', 'marked']])
  })
  it('选中一段把退出也盖住、标成原子:退出的标记作废', async () => {
    const { body } = await mountEditor([{ text: '持续放量', nodes: [], exits: [{ s: 2, e: 4 }] }])
    const el = area()
    await place(el, 0, 4)
    key(el, 'm', { code: 'KeyM', altKey: true })
    await flushPromises()
    expect(body()).toEqual([[{ atom: '持续放量' }]])
  })
})
