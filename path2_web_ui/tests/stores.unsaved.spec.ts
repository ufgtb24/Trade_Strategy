// 刷新、关页面前要不要拦(src/stores/unsaved.ts,components/App.vue 在 beforeunload 里问它):标注这边每一种没存的逐个走一遍——
// 打开没动的不算、改了的算、存了(或放弃了、改回去了)又不算。
// - 反馈面板、切法面板(只写了话、切法还没拨的也算)、样本 note、pattern 定义、开着的那道题(没答过的:点了答法或写了话;
//   答过的:和存着的不一样);
// - 字只在组件自己的输入框里的:特征定义(侧栏那一格、原话里 def 打开的面板)、框的 note、框起名、加属性、特征改名、新 pattern;
// - 动作做了、后端还没回话的那一会儿。
// 浏览器真的弹不弹在页面测试 e2e/unsaved-guard.spec.ts 里看。后端换成内存里的假实现(同 stores.band-cut.spec.ts)。
import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { nextTick } from 'vue'
import { setActivePinia, createPinia } from 'pinia'
import { mount, type VueWrapper } from '@vue/test-utils'
import type { AnnOp } from '../src/annotate/model'
import type { EventDict, HitDict } from '../src/types'

const fake = vi.hoisted(() => ({ read: null as any, n: 0, questions: [] as any[], hold: null as Promise<void> | null }))

vi.mock('../src/api', async (orig) => {
  const m: Record<string, any> = await orig()
  const model = await vi.importActual<typeof import('../src/annotate/model')>('../src/annotate/model')
  const out: Record<string, any> = Object.fromEntries(Object.entries(m).map(([k, v]) =>
    [k, typeof v === 'function' && /^[a-z]/.test(k) ? vi.fn(() => new Promise(() => {})) : v]))
  return {
    ...out,
    getAnnotations: async () => structuredClone(fake.read),
    getQuestions: async () => structuredClone({ questions: fake.questions, chat_answers: [], problems: [], problems_bi: [] }),
    postAnnotationBatch: async (ops: AnnOp[]) => {
      if (fake.hold) await fake.hold
      const stem = `pc-20261222T100000.000Z-${++fake.n}`
      const next = model.applyOps(fake.read, ops)
      const revs = structuredClone(fake.read.revs)
      ops.forEach((op, i) => { (revs[op.kind] ??= {})[op.id] = `${stem}#${i}` })
      fake.read = { ...next, revs }
      return { file: `${stem}.json`, ...structuredClone(fake.read) }
    },
    getFeedbackStatus: async () => ({ app: 'app1', app_ver: 'v1', items: [], reason: null }),
    getMappings: async () => [{ app: 'app1', pattern: 'p', problem: null, reference: 'step', features: {}, notes: {} }],
  }
})

import { useAnnotationStore } from '../src/stores/annotation'
import { useAppLinkStore } from '../src/stores/appLink'
import { useBandCutStore } from '../src/stores/bandCut'
import { useFeedbackStore } from '../src/stores/feedback'
import { usePatternDefinitionStore } from '../src/stores/patternDefinition'
import { useQuestionsStore } from '../src/stores/questions'
import { useSampleNoteStore } from '../src/stores/sampleNote'
import { unsavedNow } from '../src/stores/unsaved'
import { useViewStore } from '../src/stores/view'
import BoxPanel from '../src/components/BoxPanel.vue'
import DefinitionField from '../src/components/DefinitionField.vue'
import DefinitionPanel from '../src/components/DefinitionPanel.vue'
import FeatureRename from '../src/components/FeatureRename.vue'
import PatternPicker from '../src/components/PatternPicker.vue'

const DATES = ['2025-01-02', '2025-01-03', '2025-01-06', '2025-01-07', '2025-01-08', '2025-01-09', '2025-01-10']
const ev = (node: string, s: number, e: number, child_refs: Record<string, string[]> = {}): EventDict =>
  ({ instance_id: `${node}_${s}_${e}#0`, node_id: node, instance_idx: 0, start_idx: s, end_idx: e, child_refs })
const S1 = ev('step', 1, 2), T4 = ev('today', 4, 4)
const P0 = ev('plateau', 0, 4, { step: [S1.instance_id], today: [T4.instance_id] })
const run = () => ({
  symbol: 'AAA', app: 'app1',
  analysis: { events: [S1, T4, P0],
              hits: [{ hit_id: 'h4', start_idx: 0, end_idx: 4, node_index: { plateau: P0.instance_id }, children: [] } as HitDict] },
  pattern_spec: { pattern_id: 'app1', event_styles: {}, debug_enabled_nodes: [], topology: { edges: [], nodes: [
    { node_id: 'plateau', where_rules: [] },
    { node_id: 'step', where_rules: [], parent_refs: [['plateau', 'step']] },
    { node_id: 'today', where_rules: [], is_point: true, parent_refs: [['plateau', 'today']] },
  ] } },
  scan: { end_node: 'plateau.today', app_ver: 'v1' } as any,
}) as any
const cap = (n: number) => ({ schema: 1, id: `q-pc-${n}`, pattern: 'p', type: 'cap', created: '2026-12-14T10:00:00Z', machine: 'pc',
                              rank: n, topic: `第 ${n} 件事`, text: '该怎样？', options: ['甲', '乙'], recommendation: 'a' })

async function settle() { for (let i = 0; i < 5; i++) await new Promise(r => setTimeout(r, 0)) }

/** AAA 开着、当前 pattern p、在 compare 里、现算结果放进去了;一条写过的反馈、一个写过 note 的样本、两个框(一个没起名)、
 *  有定义与没定义的特征、答过与没答过的题各一。 */
async function setup() {
  fake.questions = [cap(1), cap(2)]
  fake.read = {
    state: {
      machine: 'pc', data_fingerprint: null,
      features: [{ id: 'w-pc-1', name: '派发', definition: '高位卖出\n之后没有企稳' }, { id: 'w-pc-2', name: '放量' }],
      patterns: [{ name: 'p', definition: '先派发再突破' }],
      replies: [{ id: 'r-pc-1', pattern: 'p', question: 'q-pc-1', value: 'choice', option: 'a', note: '先这样' }],
      charts: [{ symbol: 'AAA',
        boxes: [{ id: 'b-pc-1', feature: 'w-pc-1', start: '2025-01-03', end: '2025-01-06', note: '第一段\n第二段' },
                { id: 'b-pc-2', feature: null, start: '2025-01-07', end: '2025-01-08' }],
        samples: [{ id: 's-pc-1', date: '2025-01-08', pattern: 'p', judgment: 'pos', members: [], note: '放量\n不够' }],
        feedback: [{ id: 'f-pc-1', pattern: 'p', app_id: 'app1', app_ver: 'v0', source: 'picked', target: 'point',
                     start: '2025-01-08', end: '2025-01-08', reference: { node: 'step', spans: [['2025-01-03', '2025-01-06']] },
                     note: '太高了' }] }],
    },
    conflicts: [], unsynced: [], violations: [],
    fingerprint: { local: 'fp', local_error: null, recorded: [], consistent: true }, merges: [],
    revs: { feature: {}, pattern: {}, box: {}, sample: {}, feedback: {}, annotated_cut: {}, reply: { 'r-pc-1': 'pc-20261219T100000.000Z-1#0' } },
    next_seq: 10, ignored_files: [], membership: { gap: 20, near: 40 }, match: { pos: 3, neg: 1, sub: 2 },
  }
  const ann = useAnnotationStore()
  await ann.load()
  ann.setCurrentPattern('p')
  const view = useViewStore()
  view.symbol = 'AAA'
  view.barDates = DATES
  await useAppLinkStore().load()
  useFeedbackStore()
  await settle()
  view.mode = 'compare'
  await nextTick()
  view.setLinkedRun(run())
  await settle()
  return { ann, view }
}

let w: VueWrapper | null = null
const at = (tid: string) => w!.get(`[data-testid="${tid}"]`)

beforeEach(() => {
  setActivePinia(createPinia())
  Object.assign(fake, { n: 0, hold: null })
  localStorage.clear()
  document.body.innerHTML = ''
})
afterEach(() => { w?.unmount(); w = null; useFeedbackStore().$dispose() })

describe('面板与草稿:打开没动不算,改了算,存了又不算', () => {
  it('反馈面板:新开的空面板、打开存过的一条都不算;写了字、只点了 node 都算;改回去不算;存了、关掉不算', async () => {
    const { ann } = await setup()
    const fb = useFeedbackStore()
    expect(unsavedNow()).toEqual([])
    expect(fb.open({ symbol: 'AAA', start: '2025-01-07', end: '2025-01-08', target: 'range' })).toBe(true)
    expect(unsavedNow()).toEqual([])
    fb.toggleNode('step')
    expect(unsavedNow()).toEqual(['feedback'])
    fb.close()
    expect(unsavedNow()).toEqual([])
    fb.open({ id: 'f-pc-1' })
    expect(fb.panel!.editingId).toBe('f-pc-1')
    expect(unsavedNow()).toEqual([])
    fb.setLineText(0, '太高了，回落了')
    expect(unsavedNow()).toEqual(['feedback'])
    fb.setLineText(0, '太高了')
    expect(unsavedNow()).toEqual([])
    fb.setLineText(0, '太高了，回落了')
    expect(fb.save()).toBe(true)
    await ann.flushed()
    expect(unsavedNow()).toEqual([])
    fb.open({ id: 'f-pc-1' })
    expect(unsavedNow()).toEqual([])
  })

  it('切法面板:打开没动不算;只写了话(切法还没拨、存不了)也算;拨了算;存了、重新打开不算', async () => {
    const { ann, view } = await setup()
    const bc = useBandCutStore()
    const openIt = () => { view.focusMark([S1.instance_id]); expect(bc.openSelected()).toBe(true) }
    openIt()
    expect(unsavedNow()).toEqual([])
    bc.lineOps.setText(0, '多走了一天', [])
    expect([bc.dirty, unsavedNow()]).toEqual([false, ['cut']])
    bc.lineOps.setText(0, '', [])
    expect(unsavedNow()).toEqual([])
    bc.headOps.dial!(0, 0, 'end', 1)
    bc.lineOps.setText(0, '多走了一天', [])
    expect(unsavedNow()).toEqual(['cut'])
    expect(bc.save()).toBe(true)
    await ann.flushed()
    expect(unsavedNow()).toEqual([])
    openIt()
    expect(bc.draft!.lines[0].text).toBe('多走了一天')
    expect(unsavedNow()).toEqual([])
  })

  it('样本 note:选中样本不算;改了算;存了不算', async () => {
    const { ann } = await setup()
    const sn = useSampleNoteStore()
    ann.selectSample('s-pc-1')
    await nextTick()
    expect(sn.draft).not.toBeNull()
    expect(unsavedNow()).toEqual([])
    sn.lineOps.setText(0, '放量了', [])
    expect(unsavedNow()).toEqual(['note'])
    expect(sn.save()).toBe(true)
    await ann.flushed()
    expect(unsavedNow()).toEqual([])
  })

  it('pattern 定义:摆着不算;改了算;存了不算', async () => {
    const { ann } = await setup()
    const pd = usePatternDefinitionStore()
    expect(pd.draft!.lines[0].text).toBe('先派发再突破')
    expect(unsavedNow()).toEqual([])
    pd.lineOps.setText(0, '先派发、再企稳', [])
    expect(unsavedNow()).toEqual(['definition'])
    expect(pd.save()).toBe(true)
    await ann.flushed()
    expect(unsavedNow()).toEqual([])
  })

  it('答题:开着没点没写不算;点了答法、只写了话都算;存了不算。答过的:打开不算,只改了话算,改回去不算', async () => {
    const { ann } = await setup()
    const qs = useQuestionsStore()
    await qs.refresh()
    await qs.select(qs.all[1])
    expect([qs.revised, unsavedNow()]).toEqual([true, []])
    qs.noteOps.setText(0, '写了一句', [], [])
    expect(unsavedNow()).toEqual(['question'])
    qs.noteOps.setText(0, '', [], [])
    qs.chooseOption('b')
    expect(unsavedNow()).toEqual(['question'])
    expect(qs.save()).toBe(true)
    await ann.flushed()
    expect(unsavedNow()).toEqual([])
    await qs.openAnswered(qs.all[0])
    expect([qs.draft.option, unsavedNow()]).toEqual(['a', []])
    qs.noteOps.setText(0, '先这样，再看', [], [])
    expect(unsavedNow()).toEqual(['question'])
    qs.noteOps.setText(0, '先这样', [], [])
    expect(unsavedNow()).toEqual([])
    qs.noteOps.setText(0, '收起就不要了', [], [])
    const ask = vi.spyOn(window, 'confirm').mockReturnValue(true)
    await qs.select(qs.all[0])                               // 再点一次同一行:收起(先问一声)
    ask.mockRestore()
    expect(unsavedNow()).toEqual([])
  })
})

describe('字只在组件自己的输入框里的', () => {
  it('特征定义(侧栏那一格):摆着、点开没改不算;写到一半算;Esc 放弃、离开存了不算;拆掉后不再算', async () => {
    const { ann } = await setup()
    const feature = () => ann.featureById.get('w-pc-1')!
    w = mount(DefinitionField, { props: { feature: feature() }, attachTo: document.body })
    expect(unsavedNow()).toEqual([])
    await at('definition-edit').trigger('click')
    expect(unsavedNow()).toEqual([])
    await at('definition-input').setValue('写到一半')
    expect(unsavedNow()).toEqual(['input'])
    await at('definition-input').trigger('keydown', { key: 'Escape' })
    expect(unsavedNow()).toEqual([])
    await at('definition-edit').trigger('click')
    await at('definition-input').setValue('写完了')
    await at('definition-input').trigger('blur')
    await ann.flushed()
    await w.setProps({ feature: feature() })
    expect([feature().definition, unsavedNow()]).toEqual(['写完了', []])
    w.unmount()
    w = mount(DefinitionField, { props: { feature: ann.featureById.get('w-pc-2')! }, attachTo: document.body })
    expect(unsavedNow()).toEqual([])                         // 还没定义的留着一格空的
    await at('definition-input').setValue('写到一半')
    expect(unsavedNow()).toEqual(['input'])
    w.unmount()
    w = null
    expect(unsavedNow()).toEqual([])
  })

  it('特征定义(原话里 def 打开的面板):点进去没改不算;写到一半算;离开那一格就写出去,不算', async () => {
    const { ann } = await setup()
    w = mount(DefinitionPanel, { props: { name: '放量', feature: ann.featureById.get('w-pc-2')!, features: [], writable: true,
                                          anchor: { left: 0, right: 100, top: 10 }, tid: 'd' }, attachTo: document.body })
    ;(at('d-input').element as HTMLTextAreaElement).focus()
    expect(unsavedNow()).toEqual([])
    await at('d-input').setValue('写到一半')
    expect(unsavedNow()).toEqual(['input'])
    ;(at('d-input').element as HTMLTextAreaElement).blur()
    expect([w.emitted('write')?.length, unsavedNow()]).toEqual([1, []])
  })

  it('框:选中不算(存下的 note 带换行也不算);note 打了没离开算、离开存了不算;起名、加属性打了没确认算', async () => {
    const { ann } = await setup()
    ann.selectBox('b-pc-1')
    w = mount(BoxPanel, { attachTo: document.body })
    await nextTick()
    expect(unsavedNow()).toEqual([])
    const note = at('box-note').element as HTMLInputElement
    note.value = '改了'
    expect(unsavedNow()).toEqual(['input'])
    await at('box-note').trigger('change')
    await ann.flushed()
    await nextTick()
    expect(unsavedNow()).toEqual([])
    await at('attr-input').setValue('缩量')
    expect(unsavedNow()).toEqual(['input'])
    await at('attr-add').trigger('click')
    await ann.flushed()
    expect(unsavedNow()).toEqual([])
    ann.selectBox('b-pc-2')
    await nextTick()
    await nextTick()
    expect(unsavedNow()).toEqual([])
    await at('feature-input').setValue('新')
    expect(unsavedNow()).toEqual(['input'])
    await at('feature-input').trigger('keydown', { key: 'Enter' })
    await ann.flushed()
    expect(unsavedNow()).toEqual([])
  })

  it('特征改名:打开(填着现在的名字)不算,打了新名字算;新 pattern 的名字:打开不算,打了没回车算,收起不算', async () => {
    await setup()
    w = mount(FeatureRename, { props: { fid: 'w-pc-1' }, attachTo: document.body })
    expect(unsavedNow()).toEqual([])
    await at('rename-input').setValue('高位派发')
    expect(unsavedNow()).toEqual(['input'])
    await at('rename-input').setValue('')
    expect(unsavedNow()).toEqual([])
    w.unmount()
    w = mount(PatternPicker, { props: { value: 'p', tid: 'x', tip: { en: 'a', zh: '甲' } }, attachTo: document.body })
    await at('x-button').trigger('click')
    await at('x-new').trigger('click')
    expect(unsavedNow()).toEqual([])
    await at('x-new-input').setValue('旗形')
    expect(unsavedNow()).toEqual(['input'])
    await at('x-button').trigger('click')
    expect(unsavedNow()).toEqual([])
  })
})

it('动作做了、后端还没回话:算;回了话不算', async () => {
  const { ann } = await setup()
  let done = () => {}
  fake.hold = new Promise(r => { done = r })
  ann.setJudgment('s-pc-1', 'neg')
  expect(unsavedNow()).toEqual(['saving'])
  done()
  await ann.flushed()
  expect(unsavedNow()).toEqual([])
})
