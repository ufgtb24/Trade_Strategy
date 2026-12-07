// pattern 页的 definition 换成原话编辑器(票 17;规格 `.scratch/feature-unification/spec.md` 第 2 节「pattern 定义能主动引用、
// 不挂行首」,第 3 节「新存的三样」第 3 样,第 13 节「pattern 定义：右侧在企稳后站上新平台」「pattern 定义：大涨幅，放量」两行):
// - 没有行首、没有现象时段、没有 node 按钮;to feature、to text 在;和特征名一样的字画线;
// - 选中字 to feature 再 Enter:纯文字逐字不变,另存 definition_lines;to text 退掉一处自动匹配,纯文字照旧;
// - 只改字、没标没退:批次里没有 definition_lines;焦点离开这一块就存;Esc 丢掉没存的改动;
// - 存下的定义被别处换了(all to text 等)、草稿没改过时按存下的重开;换当前 pattern 前先存没存的改动;
// - 草稿有没存的改动时算开着的面板(stores/openDrafts.ts)。
// 后端换成内存里的假实现(同 tests/components.delete-undo-hints.spec.ts);真实浏览器里的整套流程见
// e2e/pattern-definition-mentions.spec.ts。
import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { setActivePinia, createPinia } from 'pinia'
import type { AnnOp, AnnRead } from '../src/annotate/model'

const fake = vi.hoisted(() => ({ read: null as any, batches: [] as any[] }))

vi.mock('../src/api', async (orig) => {
  const m: Record<string, any> = await orig()
  const model = await vi.importActual<typeof import('../src/annotate/model')>('../src/annotate/model')
  const out: Record<string, any> = Object.fromEntries(Object.entries(m).map(([k, v]) =>
    [k, typeof v === 'function' && /^[a-z]/.test(k) ? vi.fn(() => new Promise(() => {})) : v]))
  return {
    ...out,
    getAnnotations: async () => structuredClone(fake.read),
    postAnnotationBatch: async (ops: AnnOp[]) => {
      fake.batches.push(structuredClone(ops))
      const next = model.applyOps(fake.read, ops)
      const revs = structuredClone(fake.read.revs)
      ops.forEach((op, i) => { revs[op.kind][op.id] = `pc-batch-${fake.batches.length}#${i}` })
      fake.read = { ...next, revs }
      return { file: 'x.json', ...structuredClone(fake.read) }
    },
  }
})

import PatternPanel from '../src/components/PatternPanel.vue'
import { useAnnotationStore } from '../src/stores/annotation'
import { useOpenDrafts } from '../src/stores/openDrafts'
import { usePatternDefinitionStore } from '../src/stores/patternDefinition'

const DEF = '右侧在企稳后站上新平台\n大涨幅，放量'

function annRead(): AnnRead {
  return {
    state: {
      machine: 'pc', data_fingerprint: null,
      features: [{ id: 'w-pc-1', name: '站上新平台', definition: '突破后站稳' }, { id: 'w-pc-2', name: '放量' }],
      patterns: [{ name: 'p', definition: DEF, flags: [{ feature: 'w-pc-1', mapping_row: 1 }] }, { name: 'q' }],
      charts: [],
    },
    conflicts: [], unsynced: [], violations: [],
    fingerprint: { local: 'fp', local_error: null, recorded: [], consistent: true }, merges: [],
    revs: { feature: {}, pattern: {}, box: {}, sample: {}, feedback: {} }, next_seq: 10, ignored_files: [],
    membership: { gap: 20, near: 40 }, match: { pos: 3, neg: 1, sub: 2 },
  } as any
}

const STUBS = { CountButton: true, CountParts: true, FeatureBlockView: true, PatternPicker: true, SampleCard: true }
let w: VueWrapper | null = null

async function setup() {
  const ann = useAnnotationStore()
  await ann.load()
  ann.setCurrentPattern('p')
  w = mount(PatternPanel, { global: { stubs: STUBS }, attachTo: document.body })
  await flushPromises()
  return ann
}
const areas = () => w!.findAll('[data-testid="pattern-definition-note"]').map(x => x.element as HTMLTextAreaElement)
const underlined = () => w!.findAll('[data-testid="pattern-definition-feature"]').map(x => [x.text(), x.attributes('data-state')])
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
function key(el: HTMLElement, k: string, init: KeyboardEventInit = {}) {
  const ev = new KeyboardEvent('keydown', { key: k, bubbles: true, cancelable: true, ...init })
  el.dispatchEvent(ev)
  return ev
}
async function saved(ann: ReturnType<typeof useAnnotationStore>) {
  await flushPromises()
  await ann.flushed()
}
const patternOp = (b: AnnOp[]) => b.find(o => o.kind === 'pattern')!

beforeEach(() => {
  setActivePinia(createPinia())
  fake.read = annRead()
  fake.batches = []
  localStorage.clear()
})
afterEach(() => { w?.unmount(); w = null })

describe('definition 是原话编辑器', () => {
  it('两行原样打开;没有行首、现象时段、node 按钮;to feature、to text 在;和特征名一样的字画线', async () => {
    await setup()
    expect(areas().map(a => a.value)).toEqual(DEF.split('\n'))
    expect(w!.find('[data-testid="pattern-definition-head"]').exists()).toBe(false)
    expect(w!.find('[data-testid="pattern-definition-head-stretch"]').exists()).toBe(false)
    expect(w!.html()).not.toContain('stretch')
    expect(w!.find('[data-node]').exists()).toBe(false)
    expect(w!.find('[data-testid="pattern-definition-mark"]').exists()).toBe(true)
    expect(w!.find('[data-testid="pattern-definition-unmark"]').exists()).toBe(true)
    expect(w!.find('[data-testid="pattern-definition-places"]').exists()).toBe(false)
    expect(w!.find('[data-testid="pattern-definition-locate"]').exists()).toBe(false)
    expect(underlined()).toEqual([['站上新平台', 'auto_matched'], ['放量', 'auto_matched']])
    expect(w!.get('[data-testid="pattern-definition"]').attributes('title'))
      .toBe('one sentence: what this pattern should catch; grading follows this sentence')
  })

  it('选中「站上新平台」to feature、Enter 存:纯文字逐字不变,另存带引用的各行;重开后那一处是主动引用', async () => {
    const ann = await setup()
    const [first] = areas()
    await place(first, 6, 11)
    await w!.get('[data-testid="pattern-definition-mark"]').trigger('click')
    key(first, 'Enter')
    await saved(ann)
    expect(fake.batches).toHaveLength(1)
    expect(patternOp(fake.batches[0]).value).toEqual({
      name: 'p', definition: DEF, flags: [{ feature: 'w-pc-1', mapping_row: 1 }],
      definition_lines: [{ body: ['右侧在企稳后', { atom: '站上新平台' }] }, { body: ['大涨幅，放量'] }] })
    await flushPromises()
    expect(underlined()).toEqual([['站上新平台', 'marked'], ['放量', 'auto_matched']])
    expect(w!.findAll('[data-testid="pattern-definition-atom"]').map(x => x.attributes('data-atom'))).toEqual(['站上新平台'])
  })

  it('「放量」to text:这一处退出,纯文字照旧;改它旁边的字存了仍退着', async () => {
    const ann = await setup()
    const second = areas()[1]
    await place(second, 6)
    await w!.get('[data-testid="pattern-definition-unmark"]').trigger('click')
    key(second, 'Enter')
    await saved(ann)
    expect(patternOp(fake.batches[0]).value.definition).toBe(DEF)
    expect(patternOp(fake.batches[0]).value.definition_lines[1]).toEqual({ body: ['大涨幅，', { exit: '放量' }] })
    await flushPromises()
    const again = areas()[1]
    await place(again, 3)
    await type(again, '大涨幅很，放量', 4)
    key(again, 'Enter')
    await saved(ann)
    expect(patternOp(fake.batches[1]).value.definition_lines[1]).toEqual({ body: ['大涨幅很，', { exit: '放量' }] })
  })

  it('只改字、没标没退:批次里没有 definition_lines;焦点离开这一块就存', async () => {
    const ann = await setup()
    const [first] = areas()
    await place(first, 0)
    await type(first, '左侧在企稳后站上新平台', 1)
    first.blur()
    await saved(ann)
    expect(fake.batches).toHaveLength(1)
    expect(Object.keys(patternOp(fake.batches[0]).value)).toEqual(['name', 'definition', 'flags'])
    expect(patternOp(fake.batches[0]).value.definition).toBe('左侧在企稳后站上新平台\n大涨幅，放量')
  })

  it('块里换行不算离开;Esc 丢掉没存的改动、不存', async () => {
    const ann = await setup()
    const [first, second] = areas()
    await place(first, 0)
    await type(first, 'X右侧在企稳后站上新平台', 1)
    second.focus()                                           // 块里换一行:不存
    await saved(ann)
    expect(fake.batches).toEqual([])
    key(second, 'Escape')
    await saved(ann)
    expect(fake.batches).toEqual([])
    expect(areas()[0].value).toBe('右侧在企稳后站上新平台')
  })

  it('字改过时照原来的规矩去掉首尾空白(开头末尾的空行不要);清空就拿掉定义', async () => {
    const ann = await setup()
    const [first] = areas()
    await place(first, 0)
    await type(first, '  右侧在企稳后站上新平台', 2)
    key(first, 'Enter')
    await saved(ann)
    expect(fake.batches).toEqual([])                         // 去掉空白后和存下的一样:不写
    const [a, b] = areas()
    await place(a, 0)
    await type(a, '', 0)
    await place(b, 0)
    await type(b, '  ', 0)
    key(b, 'Enter')
    await saved(ann)
    expect(patternOp(fake.batches[0]).value).toEqual({ name: 'p', flags: [{ feature: 'w-pc-1', mapping_row: 1 }] })
  })
})

describe('草稿跟着存下的走', () => {
  it('存下的定义被别处换了、草稿没改过:按存下的重开;改过的留着', async () => {
    const ann = await setup()
    ann.savePatternDefinition('p', [{ body: ['右侧在企稳后', { atom: '站上新平台' }] }, { body: ['大涨幅，放量'] }])
    await saved(ann)
    expect(w!.findAll('[data-testid="pattern-definition-atom"]').map(x => x.attributes('data-atom'))).toEqual(['站上新平台'])
    const pd = usePatternDefinitionStore()
    const [first] = areas()
    await place(first, 0)
    await type(first, '左侧在企稳后站上新平台', 1)
    ann.savePatternDefinition('p', [{ body: ['别处改的'] }])
    await saved(ann)
    expect(pd.text).toBe('左侧在企稳后站上新平台\n大涨幅，放量')
    expect(pd.dirty).toBe(true)
  })

  it('只多敲了首尾空白(Enter 没写)后改名:草稿按改名后存下的重开,离开时不把旧名写回去', async () => {
    const ann = await setup()
    const pd = usePatternDefinitionStore()
    const [first] = areas()
    await place(first, 0)
    await type(first, '  右侧在企稳后站上新平台', 2)
    key(first, 'Enter')
    await saved(ann)
    expect(fake.batches).toEqual([])
    expect(pd.dirty).toBe(false)
    expect(useOpenDrafts().value).toEqual([])                // 改名不被挡
    expect(ann.renameFeature('w-pc-1', '新平台', true)).toBe('ok')
    await saved(ann)
    expect(patternOp(fake.batches[0]).value.definition).toBe('右侧在企稳后新平台\n大涨幅，放量')
    expect(pd.text).toBe('右侧在企稳后新平台\n大涨幅，放量')
    expect(pd.dirty).toBe(false)
    areas()[0].focus()
    areas()[0].blur()
    w!.unmount(); w = null
    await saved(ann)
    expect(fake.batches).toHaveLength(1)
  })

  it('有没存的改动时算开着的面板;换当前 pattern 前先存', async () => {
    const ann = await setup()
    const open = useOpenDrafts()
    const [first] = areas()
    await place(first, 0)
    await type(first, '左侧在企稳后站上新平台', 1)
    expect(open.value).toEqual(['definition'])
    ann.setCurrentPattern('q')
    await saved(ann)
    expect(fake.batches.map(b => patternOp(b).id)).toEqual(['p'])
    expect(patternOp(fake.batches[0]).value.definition).toBe('左侧在企稳后站上新平台\n大涨幅，放量')
    expect(open.value).toEqual([])
    expect(usePatternDefinitionStore().draft?.pattern).toBe('q')
  })
})
