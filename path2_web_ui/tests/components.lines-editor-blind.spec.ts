// 原话编辑器装在盲看记录上(原子反馈 spec 第 8 节「盲看作答接同一个面板」:盲看作答界面还没造,这里只证明编辑器
// 组件与存储接得上)。在 jsdom 里搭一个最小的盲看宿主:编辑器(src/components/LinesEditor.vue)加共用的行、行首逻辑
// (src/stores/lineDraft.ts),这一处是盲看那一天(point),行首能挂 node(这只股票的现算结果是一份假的);照前后端共用
// 的例子 tests/path2_web/fixtures/blind_lines_editor_v1.json 的说法挂 step、打字、标原子,写出的盲看记录与例子的
// create 逐键相同(连键的先后);接着再打一个字,写出的修改与例子的 change 逐键相同。块上没有 add(补认只在正样本
// 行首的 none 块上补;这个宿主和以后造的盲看作答一样不说这一处能补认)。存储收 create、拒 change
// (blind_immutable)由后端 tests/path2_web/test_annotation_blind_editor.py 用同一份例子核。
import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { mount, flushPromises, type VueWrapper } from '@vue/test-utils'
import { defineComponent, h, nextTick, ref } from 'vue'
import { setActivePinia, createPinia } from 'pinia'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import LinesEditor, { type HeadOps, type LinesOps } from '../src/components/LinesEditor.vue'
import { blankLine, toStoredLines } from '../src/annotate/draftLines'
import { feedbackValue, linesNodes, linesNote, type AnnRead } from '../src/annotate/model'
import type { EventDict, HitDict } from '../src/types'

vi.mock('../src/api', async (orig) => {
  const m: Record<string, any> = await orig()
  const out: Record<string, any> = Object.fromEntries(Object.entries(m).map(([k, v]) =>
    [k, typeof v === 'function' && /^[a-z]/.test(k) ? vi.fn(() => new Promise(() => {})) : v]))
  return { ...out, getAnnotations: async () => structuredClone(READ) }
})

import { useAnnotationStore } from '../src/stores/annotation'
import { useViewStore } from '../src/stores/view'
import { useLineDraft, type LineDraftCore } from '../src/stores/lineDraft'

const FIXTURE = JSON.parse(readFileSync(resolve(__dirname, '../../tests/path2_web/fixtures/blind_lines_editor_v1.json'), 'utf8'))
const DATES = ['2025-01-02', '2025-01-03', '2025-01-06', '2025-01-07', '2025-01-08']
const DAY = '2025-01-08'

// plateau 容器引用 step(01-06)与买点 today(01-08)
const ev = (node: string, s: number, e: number, child_refs: Record<string, string[]> = {}): EventDict =>
  ({ instance_id: `${node}_${s}_${e}#0`, node_id: node, instance_idx: 0, start_idx: s, end_idx: e, child_refs })
const S2 = ev('step', 2, 2), T4 = ev('today', 4, 4)
const P4 = ev('plateau', 0, 4, { step: [S2.instance_id], today: [T4.instance_id] })
const HIT: HitDict = { hit_id: 'h4', start_idx: 0, end_idx: 4, node_index: { plateau: P4.instance_id }, children: [] }
const RUN = {
  symbol: 'AAA', app: 'app1',
  analysis: { events: [S2, T4, P4], hits: [HIT] },
  pattern_spec: { pattern_id: 'app1', event_styles: {}, debug_enabled_nodes: [], topology: { edges: [], nodes: [
    { node_id: 'plateau', where_rules: [] },
    { node_id: 'step', where_rules: [], parent_refs: [['plateau', 'step']] },
    { node_id: 'today', where_rules: [], is_point: true, parent_refs: [['plateau', 'today']] },
  ] } },
  scan: { end_node: 'plateau.today', app_ver: 'v1' },
} as any
const READ: AnnRead = {
  state: { machine: 'pc', data_fingerprint: null, features: [], patterns: [{ name: 'p' }], charts: [] },
  conflicts: [], unsynced: [], violations: [],
  fingerprint: { local: 'fp', local_error: null, recorded: [], consistent: true }, merges: [],
  revs: { feature: {}, pattern: {}, box: {}, sample: {}, feedback: {}, annotated_cut: {} }, next_seq: 1, ignored_files: [],
  membership: { gap: 20, near: 40 }, match: { pos: 3, neg: 1, sub: 2 },
}

/** 盲看的草稿:这一处是盲看那一天 */
interface BlindDraft extends LineDraftCore { date: string }

let w: VueWrapper | null = null
beforeEach(() => { setActivePinia(createPinia()); localStorage.clear() })
afterEach(() => { w?.unmount(); w = null })

/** 装一个盲看宿主:编辑器 + 共用的行、行首逻辑;一个 node 按钮挂 step。返回草稿。 */
async function mountBlind(day = DAY) {
  const ann = useAnnotationStore()
  await ann.load()
  const view = useViewStore()
  view.symbol = 'AAA'
  view.barDates = DATES
  view.setSelSources({ referenceNode: () => 'step' })
  view.mode = 'compare'
  await nextTick()
  view.setLinkedRun(RUN)
  await flushPromises()
  const draft = ref<BlindDraft | null>({ symbol: 'AAA', date: day, lines: [blankLine()], cur: 0, cuts: [] })
  const Host = defineComponent(() => {
    const ld = useLineDraft<BlindDraft>({
      draft,
      place: d => ({ target: 'point', start: d.date, end: d.date }),
      storedRefs: () => null,
      old: () => null,
      recordApp: () => 'app1',
      pattern: () => 'p',
      attachable: () => true,
      cutChecks: () => ({}),
      holdEsc: () => () => {},
    })
    const ops: LinesOps = {
      focus: i => ld.focusLine(i),
      setText: (i, text, atoms, exits) => ld.setLineText(i, text, atoms, exits),
      split: (i, at) => ld.splitLine(i, at),
      mergeUp: i => ld.mergeUp(i),
      restore: (lines, cur) => ld.replaceLines(lines, cur),
    }
    const headOps: HeadOps = {
      dial: ld.dialHead, agree: ld.agreeHead, reset: ld.resetHead, cycle: ld.cycleGroup, deny: ld.denyHead,
      add: ld.addHead, addDates: ld.addDatesHead,
    }
    return () => h('div', [
      h('button', { 'data-testid': 'node-step', onClick: () => ld.toggleNode('step') }, 'step'),
      h(LinesEditor, { lines: draft.value!.lines, cur: draft.value!.cur, ops, heads: ld.heads.value, headOps, tid: 'b' }),
    ])
  })
  w = mount(Host, { attachTo: document.body })
  await flushPromises()
  return draft
}

const area = () => w!.get('[data-testid="b-note"]').element as HTMLTextAreaElement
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

/** 草稿写成的盲看记录(盲看的那几样照例子:编号、股票、pattern、app、那一天、来源、答案)。 */
function blindValue(draft: { value: BlindDraft | null }) {
  const lines = toStoredLines(draft.value!.lines)
  const c = FIXTURE.create.value
  return feedbackValue('AAA', { id: c.id, pattern: 'p', app_id: 'app1', app_ver: 'v1', start: DAY, end: DAY, target: 'point',
                                source: 'random', answer: 'neg', note: linesNote(lines), nodes: linesNodes(lines), lines })
}

describe('编辑器装在盲看记录上', () => {
  it('挂 step、打字、标原子:写出的盲看记录和例子的 create 逐键相同;再打一个字写出的和 change 相同', async () => {
    const draft = await mountBlind()
    await w!.get('[data-testid="node-step"]').trigger('click')
    await flushPromises()
    expect(w!.findAll('[data-testid="b-head-block"]').map(b => b.attributes('data-node'))).toEqual(['step'])
    const el = area()
    await place(el, 0)
    await type(el, '看着像突破后持续阴跌', 10)
    await place(el, 6, 10)
    el.dispatchEvent(new KeyboardEvent('keydown', { key: 'm', code: 'KeyM', altKey: true, bubbles: true, cancelable: true }))
    await flushPromises()
    expect(w!.findAll('[data-testid="b-atom"]').map(a => a.attributes('data-atom'))).toEqual(['持续阴跌'])
    expect(JSON.stringify(blindValue(draft))).toBe(JSON.stringify(FIXTURE.create.value))

    await place(el, 10)
    await type(el, '看着像突破后持续阴跌了', 11)
    expect(JSON.stringify(blindValue(draft))).toBe(JSON.stringify(FIXTURE.change.value))
  })

  it('块上没有 add(补认只在正样本行首的 none 块上补):有事件的块、none 块都没有', async () => {
    for (const [day, seen] of [[DAY, 1], ['2025-01-07', 0]] as const) {   // 01-07 不买、也没有候选:块是 none
      const draft = await mountBlind(day)
      await w!.get('[data-testid="node-step"]').trigger('click')
      await flushPromises()
      expect(draft.value!.lines[0].nodes.map(b => [b.node, b.seen.length])).toEqual([['step', seen]])
      expect(w!.findAll('[data-testid="b-head-add"]')).toHaveLength(0)
      w!.unmount()
      w = null
    }
  })
})
