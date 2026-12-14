// 原话编辑器工具行的 `def`(src/components/LinesEditor.vue;规格 `.scratch/def-nearby-gray-disabled/spec.md` 第三节,D9～D13):
// - 光标挨着一处引用(主动引用或自动匹配,同 places、locate 认的那一处)时能点,点了打开定义面板(`<tid>-mention-def`),
//   显示这处引用指的特征;再点、面板上的 ×、Esc 都能关(装它的一方接 Esc 时叠一层 def,不接时编辑器自己接);
//   光标没挨着引用、面板没开时点不了,悬停写原因;认不准指哪个特征的(以前叫过它的还在的特征不止一个)同样点不了;
// - 面板里分三种:已有定义的只读带 ✎;有记录没定义的、还没有特征记录的(刚标的、选了另起新特征的旧名)直接一格可写;
//   写着旧名的主动引用显示现在那个特征;
// - 开着时光标挨到另一处引用,面板换成那一个;光标离开引用、焦点进了面板那一格,面板留着上一个;
// - 离开那一格,写下的交给装它的一方的 define(name、fid,还没有特征记录的 fid 为 null);装它的一方没给 define 时面板只读;
// - 换一份草稿(historyKey 变了)面板关。
// 真实浏览器里的整套流程(写下就建特征、取消反馈还在、三种编辑器)见 e2e/def-in-lines-editor.spec.ts。
import { describe, it, expect, afterEach, beforeEach } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import { mount, flushPromises, type VueWrapper } from '@vue/test-utils'
import { defineComponent, h, ref } from 'vue'
import LinesEditor, { type LinesOps } from '../src/components/LinesEditor.vue'
import { mergeUp, setText, splitLine, type DraftLine } from '../src/annotate/draftLines'
import { buildHintPool, type HintSource } from '../src/annotate/hints'
import type { AnnState } from '../src/annotate/model'

const STATE: AnnState = {
  machine: 'pc', data_fingerprint: null, patterns: [{ name: 'p' }],
  features: [{ id: 'w-pc-1', name: '派发', definition: '机构在高位卖出离场\n1. 放量滞涨' }, { id: 'w-pc-2', name: '缩量横盘' },
             { id: 'w-pc-3', name: '企稳' }, { id: 'w-pc-4', name: '横走' }],
  charts: [{ symbol: 'BBB', boxes: [], samples: [], feedback: [] }],
}
const HISTORY = { features: [{ id: 'w-pc-3', former_names: ['稳定', '平台'] }, { id: 'w-pc-4', former_names: ['平台'] }],
                  by_name: { 稳定: ['w-pc-3'], 平台: ['w-pc-3', 'w-pc-4'] } }
const SOURCE: HintSource = { pool: buildHintPool({ state: STATE, name_history: HISTORY } as any), pattern: 'p', selfId: null }
//                    0123456789012345678901234567
const TEXT = '先放量突破，之后派发、缩量横盘，稳定，平台'
const LINE: DraftLine[] = [{ text: TEXT, nodes: [], atoms: [{ s: 1, e: 5 }, { s: 16, e: 18 }, { s: 19, e: 21 }] }]

let w: VueWrapper | null = null
// 可写的面板页头有 rename(名字加定义的那一块读标注 store 定灰不灰),要一份 pinia
beforeEach(() => { setActivePinia(createPinia()) })
afterEach(() => { w?.unmount(); w = null })

/** 装一个编辑器;written 记着交给 define 的;held 记着叠上的 Esc 层(exit 留着,测试里调它模拟装它的一方按 Esc)。 */
async function mountEditor(opts: { define?: boolean; holdEsc?: boolean; fresh?: string[] } = {}) {
  const lines = ref<DraftLine[]>(LINE)
  const cur = ref(0)
  const key = ref(0)
  const written: [string, string | null, string][] = []
  const held: { layer: string; exit: () => void; released: boolean }[] = []
  const ops: LinesOps = {
    focus: (i) => { cur.value = i },
    setText: (i, text, atoms, exits) => { lines.value = setText(lines.value, i, text, atoms, exits); return cur.value },
    split: (i, at) => { lines.value = splitLine(lines.value, i, at); cur.value = i + 1 },
    mergeUp: (i) => { const r = mergeUp(lines.value, i); if (!r) return null; lines.value = r.lines; return r.caret },
    restore: (ls, c) => { lines.value = ls; cur.value = c },
  }
  const Host = defineComponent(() => () => h(LinesEditor, {
    lines: lines.value, cur: cur.value, ops, tid: 't', hints: SOURCE, historyKey: key.value, fresh: opts.fresh ?? [],
    ...(opts.holdEsc ? { holdEsc: (layer: string, exit: () => void) => {
      const rec = { layer, exit, released: false }
      held.push(rec)
      return () => { rec.released = true }
    } } : {}),
    ...(opts.define !== false ? { define: (n: string, f: string | null, t: string) => { written.push([n, f, t]) } } : {}),
  }))
  w = mount(Host, { attachTo: document.body })
  await flushPromises()
  return { written, held, key }
}
const area = () => w!.find('[data-testid="t-note"]').element as HTMLTextAreaElement
const btn = () => w!.find('[data-testid="t-def-btn"]')
const panel = () => w!.find('[data-testid="t-mention-def"]')
async function place(s: number) {
  const el = area()
  el.focus()
  el.setSelectionRange(s, s)
  document.dispatchEvent(new Event('selectionchange'))
  await flushPromises()
}

describe('LinesEditor · def', () => {
  it('光标没挨着引用:点不了,悬停写原因;挨着一处引用:能点,data-word 是那几个字', async () => {
    await mountEditor()
    await place(0)
    expect(btn().attributes('disabled')).toBeDefined()
    expect(btn().attributes('title')).toMatch(/^def: with the cursor next to a 引用/)
    await place(5)
    expect(btn().attributes('disabled')).toBeUndefined()
    expect(btn().attributes('data-word')).toBe('放量突破')
    expect(btn().attributes('title')).toMatch(/^def: show the 定义 of the 特征/)
    expect(panel().exists()).toBe(false)
  })
  it('刚标、还没有特征记录的:点了出面板,页头写那几个字,一格可写;按钮按下的样子', async () => {
    await mountEditor()
    await place(3)
    await btn().trigger('click')
    expect(panel().attributes('data-feature')).toBe('放量突破')
    expect(panel().attributes('data-writable')).toBe('true')
    expect(panel().find('[data-testid="t-mention-def-input"]').exists()).toBe(true)
    expect([btn().attributes('data-on'), btn().classes().includes('on')]).toEqual(['true', true])
    expect(document.activeElement).toBe(area())                        // 不抢焦点
  })
  it('自动匹配上的、已有定义:只读带 ✎;有记录没定义:一格可写;写着旧名的:显示现在那个特征', async () => {
    await mountEditor()
    await place(9)
    await btn().trigger('click')
    expect([panel().attributes('data-feature'), panel().attributes('data-defined')]).toEqual(['派发', 'true'])
    expect(panel().find('[data-testid="t-mention-def-edit"]').exists()).toBe(true)
    expect(panel().find('[data-testid="t-mention-def-input"]').exists()).toBe(false)
    await place(12)
    expect([panel().attributes('data-feature'), panel().attributes('data-defined')]).toEqual(['缩量横盘', 'false'])
    expect(panel().find('[data-testid="t-mention-def-input"]').exists()).toBe(true)
    await place(17)
    expect(panel().attributes('data-feature')).toBe('企稳')
  })
  it('选了另起新特征的旧名:算新的;以前叫过它的还在的特征不止一个:点不了,悬停写认不准', async () => {
    await mountEditor({ fresh: ['稳定'] })
    await place(17)
    await btn().trigger('click')
    expect([panel().attributes('data-feature'), panel().attributes('data-writable')]).toEqual(['稳定', 'true'])
    expect(panel().find('[data-testid="t-mention-def-input"]').exists()).toBe(true)
    await btn().trigger('click')
    await place(20)
    expect(btn().attributes('disabled')).toBeDefined()
    expect(btn().attributes('title')).toMatch(/unclear which 特征 these words mean/)
  })
  it('开着时:光标挨到另一处引用换成它;离开引用留着上一个;认不准的不换', async () => {
    await mountEditor()
    await place(9)
    await btn().trigger('click')
    await place(14)
    expect(panel().attributes('data-feature')).toBe('缩量横盘')
    await place(0)
    expect(panel().attributes('data-feature')).toBe('缩量横盘')
    expect(btn().attributes('disabled')).toBeUndefined()               // 开着时能点(再点是关)
    expect(btn().attributes('title')).toMatch(/^def \(on\): close the panel/)
    await place(21)
    expect(panel().attributes('data-feature')).toBe('缩量横盘')
  })
  it('关:再点 def、点 ×、Esc(装它的一方不接 Esc 时编辑器自己接)', async () => {
    await mountEditor()
    await place(9)
    await btn().trigger('click')
    await btn().trigger('click')
    expect(panel().exists()).toBe(false)
    await btn().trigger('click')
    await panel().get('[data-testid="t-mention-def-close"]').trigger('click')
    expect(panel().exists()).toBe(false)
    await btn().trigger('click')
    const esc = new KeyboardEvent('keydown', { key: 'Escape', bubbles: true, cancelable: true })
    area().dispatchEvent(esc)
    await flushPromises()
    expect([panel().exists(), esc.defaultPrevented]).toEqual([false, true])
  })
  it('装它的一方接 Esc:打开时叠一层 def,它退这一层就关;别的方式关时撤下这一层', async () => {
    const { held } = await mountEditor({ holdEsc: true })
    await place(9)
    await btn().trigger('click')
    expect(held.map(x => x.layer)).toEqual(['def'])
    held[0].exit()
    await flushPromises()
    expect(panel().exists()).toBe(false)
    await btn().trigger('click')
    await btn().trigger('click')
    expect(held.map(x => [x.layer, x.released])).toEqual([['def', false], ['def', true]])
  })
  it('离开那一格:写下的交给 define(还没有特征记录的 fid 为 null);没给 define 时面板只读', async () => {
    const { written } = await mountEditor()
    await place(3)
    await btn().trigger('click')
    const input = panel().get('[data-testid="t-mention-def-input"]')
    ;(input.element as HTMLTextAreaElement).focus()
    await input.setValue('放量\n突破前高')
    ;(input.element as HTMLTextAreaElement).blur()
    await flushPromises()
    expect(written).toEqual([['放量突破', null, '放量\n突破前高']])
    await place(12)
    const b = panel().get('[data-testid="t-mention-def-input"]')
    ;(b.element as HTMLTextAreaElement).focus()
    await b.setValue('量缩着横走')
    ;(b.element as HTMLTextAreaElement).blur()
    await flushPromises()
    expect(written[1]).toEqual(['缩量横盘', 'w-pc-2', '量缩着横走'])
    w!.unmount()
    await mountEditor({ define: false })
    await place(12)
    await btn().trigger('click')
    expect(panel().attributes('data-writable')).toBe('false')
    expect(panel().find('[data-testid="t-mention-def-none"]').exists()).toBe(true)
  })
  it('换一份草稿(historyKey 变了):面板关', async () => {
    const { key } = await mountEditor()
    await place(9)
    await btn().trigger('click')
    key.value += 1
    await flushPromises()
    expect(panel().exists()).toBe(false)
  })
})
