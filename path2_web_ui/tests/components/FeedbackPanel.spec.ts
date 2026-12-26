// 反馈作答面板(FeedbackPanel.vue):一打开就是完整的面板(没有「先选答案」)——issues(有可挑的才出)、nodes
// (node 按钮,文字同 band 表头、悬停写 mapping 原话并通知父组件加亮;点任一个后光标进 note)、note(多行文本区,必填);
// 以前存下的带 answer / dag 的记录照样打得开,面板上不出这两样;
// 已有记录多 delete、日期范围的悬停写怎么改起止,pos sample inside、app 还在跑时写 app running;
// 按键(Enter 保存、Shift+Enter 不截、Esc 逐层退、输入法组字不截、焦点在按钮上 Enter 也是保存;焦点在面板里时
// 按键不往页面的全局快捷键传、空格在按钮上不「点」);
// 点面板外就关(有没存的字不关):点一下才关、拖开不关(拖完焦点还回面板),滚动条与带 data-feedback-keep 的控件上按不算
// (每次打开后隔一轮才挂上;显示栏的 feedback 按钮除外)、不抢焦点;
// 位置(默认靠在竖带旁、底边贴住显示栏上沿;按住页头拖动、整块留在视口里;重新打开回默认位置;没拖过时跟着 anchor 走)。
// 后端换成内存里的假实现(同 stores.feedback.spec.ts)。
import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { mount, flushPromises, type VueWrapper } from '@vue/test-utils'
import { setActivePinia, createPinia } from 'pinia'
import type { AnnOp, AnnRead, AnnState } from '../../src/annotate/model'
import { draftText } from '../../src/annotate/draftLines'
import { nextTick } from 'vue'
import { tipLang } from '../../src/i18n/tipText'
import type { EventDict, HitDict } from '../../src/types'

const fake = vi.hoisted(() => ({
  read: null as any,
  batches: [] as any[],
  n: 0,
  previewGate: null as Promise<void> | null,
}))

const ev = (node: string, s: number, e: number, idx = 0, child_refs: Record<string, string[]> = {}): EventDict =>
  ({ instance_id: `${node}_${s}_${e}#${idx}`, node_id: node, instance_idx: idx, start_idx: s, end_idx: e, child_refs })
const S2 = ev('step', 2, 2), T4 = ev('today', 4, 4), T6 = ev('today', 5, 6)
const P4 = ev('plateau', 0, 4, 0, { step: [S2.instance_id], today: [T4.instance_id] })
const P6 = ev('plateau', 0, 6, 0, { step: [S2.instance_id], today: [T6.instance_id] })
const hit = (id: string, p: EventDict): HitDict =>
  ({ hit_id: id, start_idx: p.start_idx, end_idx: p.end_idx, node_index: { plateau: p.instance_id }, children: [] })
const PREVIEW = {
  analysis: { events: [S2, T4, T6, P4, P6], hits: [hit('h4', P4), hit('h6', P6)] },
  pattern_spec: { pattern_id: 'app1', event_styles: {}, debug_enabled_nodes: [], topology: { edges: [], nodes: [
    { node_id: 'plateau', where_rules: [] },
    { node_id: 'step', where_rules: [], parent_refs: [['plateau', 'step']] },
    { node_id: 'today', where_rules: [], parent_refs: [['plateau', 'today']] },
  ] } },
  scan: { end_node: 'plateau.today', app_ver: 'v1' },
  summary: {},
}

vi.mock('../../src/api', async (orig) => {
  const m: Record<string, any> = await orig()
  const model = await vi.importActual<typeof import('../../src/annotate/model')>('../../src/annotate/model')
  const out: Record<string, any> = Object.fromEntries(Object.entries(m).map(([k, v]) =>
    [k, typeof v === 'function' && /^[a-z]/.test(k) ? vi.fn(() => new Promise(() => {})) : v]))
  return {
    ...out,
    getAnnotations: async () => structuredClone(fake.read),
    postAnnotationBatch: async (ops: AnnOp[]) => {
      fake.batches.push(structuredClone(ops))
      const stem = `pc-batch-${++fake.n}`
      const next = model.applyOps(fake.read, ops)
      const revs = structuredClone(fake.read.revs)
      ops.forEach((op, i) => { revs[op.kind][op.id] = `${stem}#${i}` })
      fake.read = { ...next, revs }
      return { file: `${stem}.json`, ...structuredClone(fake.read) }
    },
    getFeedbackStatus: async () => ({ app: 'app1', app_ver: 'v1', items: [], reason: null }),
    getMappings: async () => [{ app: 'app1', pattern: 'p', features: {}, problem: null, reference: 'step',
                                notes: { step: '旧平台里的那一步', plateau: '整体都不像' } }],
    getPreview: async () => {
      if (fake.previewGate) await fake.previewGate
      return structuredClone(PREVIEW)
    },
  }
})

import FeedbackPanel from '../../src/components/FeedbackPanel.vue'
import { PANEL_BAR_GAP, PANEL_GAP, type PanelAnchor } from '../../src/components/feedbackPanel'
import { useAnnotationStore } from '../../src/stores/annotation'
import { useViewStore } from '../../src/stores/view'
import { useFeedbackStore } from '../../src/stores/feedback'
import { useAppLinkStore } from '../../src/stores/appLink'

const DATES = ['2025-01-02', '2025-01-03', '2025-01-06', '2025-01-07', '2025-01-08', '2025-01-09', '2025-01-10']

function annRead(state: Partial<AnnState> = {}): AnnRead {
  return {
    state: { machine: 'pc', data_fingerprint: null, features: [], patterns: [{ name: 'p' }], charts: [], ...state },
    conflicts: [], unsynced: [], violations: [],
    fingerprint: { local: 'fp', local_error: null, recorded: [], consistent: true }, merges: [],
    revs: { feature: {}, pattern: {}, box: {}, sample: {}, feedback: {} }, next_seq: 10, ignored_files: [],
    membership: { gap: 20, near: 40 }, match: { pos: 3, neg: 1, sub: 2 },
  }
}
const withRecord = () => annRead({ charts: [{ symbol: 'AAA', boxes: [], samples: [
  { id: 's-pc-1', date: '2025-01-09', pattern: 'p', judgment: 'pos', members: [] },
], feedback: [
  { id: 'f-pc-1', pattern: 'p', app_id: 'app1', app_ver: 'v0', start: '2025-01-08', end: '2025-01-09', target: 'range',
    source: 'picked', answer: 'neg', note: '太高了' } as any,      // 以前存下的带 answer 的记录
] }] })

async function settle() {
  for (let i = 0; i < 5; i++) await new Promise(r => setTimeout(r, 0))
  await flushPromises()
}

/** 标注读好、当前 pattern p、AAA 打开并进 compare(app 跑完,除非 previewGate 挡着)。 */
async function setup(read: AnnRead = annRead()) {
  fake.read = read
  const ann = useAnnotationStore()
  await ann.load()
  ann.setCurrentPattern('p')
  const view = useViewStore()
  view.symbol = 'AAA'
  view.barDates = DATES
  const appLink = useAppLinkStore()
  await appLink.load()
  const fb = useFeedbackStore()
  view.mode = 'compare'
  await settle()
  return { ann, view, fb, appLink }
}

const RANGE = { symbol: 'AAA', start: '2025-01-08', end: '2025-01-10', target: 'range' as const }
/** 新建反馈存下的基准 event 起止:mapping 声明基准 node step,在买的两个 hit 都只有阶跃 S2(01-06) */
const REF06 = { node: 'step', spans: [['2025-01-06', '2025-01-06']] }
const featureOf = (n: string) => (n === 'step' ? '一步' : null)

let w: VueWrapper<any> | null = null
async function mountPanel(anchor: PanelAnchor | null = null) {
  w = mount(FeedbackPanel, { props: { featureOf, anchor }, attachTo: document.body })
  await flushPromises()
  return w
}
const has = (tid: string) => w!.find(`[data-testid="${tid}"]`).exists()
/** 面板里各行连起来的字、第 i 行行首挂的 node */
const noteOf = (fb: ReturnType<typeof useFeedbackStore>) => (fb.panel ? draftText(fb.panel.lines) : undefined)
const heads = (fb: ReturnType<typeof useFeedbackStore>, i = 0) => fb.panel?.lines[i]?.nodes.map(b => b.node)
/** 挂上 step 时块里存的样子:这段里在买的 h4、h6 都只有阶跃 S2(01-06),对应存下的那一段 */
const STEP_BLOCK = { node: 'step', seen: [['2025-01-06', '2025-01-06']], ver: 'v1', ref: ['2025-01-06', '2025-01-06'],
                     seen_from: 'hit' }
const key = (k: string, init: KeyboardEventInit = {}, target: EventTarget = document.body) =>
  target.dispatchEvent(new KeyboardEvent('keydown', { key: k, bubbles: true, cancelable: true, ...init }))
const press = (target: Element, type = 'mousedown', x = 0, y = 0) =>
  target.dispatchEvent(new MouseEvent(type, { bubbles: true, cancelable: true, clientX: x, clientY: y }))
/** 在 target 上点一下:按下、原地松开 */
const tap = (target: Element, x = 0, y = 0) => { press(target, 'mousedown', x, y); press(target, 'mouseup', x, y) }

beforeEach(() => {
  setActivePinia(createPinia())
  fake.batches = []
  fake.n = 0
  fake.previewGate = null
  localStorage.clear()
  document.body.innerHTML = ''
})
afterEach(() => {
  w?.unmount()
  w = null
  useFeedbackStore().$dispose()
})

/** 日期范围的悬停(还没存时;改已存的后面再写怎么改) */
const SPAN_EN = 'start – end: the app should not buy on any day in this range; if only some days are wrong, cover only those. '
  + 'If a later app stops buying on part of it, no need to shorten it. Which part of the chart your reason is about goes in '
  + 'nodes or stretch'

describe('FeedbackPanel · 样子', () => {
  it('新范围:页头写股票、范围、target;一打开就有 nodes 与 note 两行和 save,没有答案按钮、没有 dag;不抢焦点', async () => {
    const { fb } = await setup()
    fb.open(RANGE)
    await mountPanel()
    expect(w!.get('[data-testid="feedback-symbol"]').text()).toBe('AAA')
    expect(w!.get('[data-testid="feedback-span"]').text()).toBe('2025-01-08 – 2025-01-10')
    expect(w!.get('[data-testid="feedback-target"]').text()).toBe('range')
    expect(w!.findAll('button').map(b => b.text())).toEqual(['plateau', 'step一步', 'today', '+stretch', '+line', 'to feature', 'to text', 'def', 'places', 'locate', 'cancel', 'save'])
    expect(w!.findAll('.fb-kv > .ann-k').map(k => k.text())).toEqual(['nodes', 'stretch', 'lines'])  // 没有可挑的 issue:不出 issues 行
    // +stretch 不混在 node 按钮里:单独一行,行名 stretch,紧接在 nodes 一行下面,这一行只有它
    const nodesRow = w!.get('[data-testid="feedback-nodes"]')
    expect(nodesRow.findAll('button').map(b => b.attributes('data-testid'))).toEqual(['feedback-node', 'feedback-node', 'feedback-node'])
    const stretchKey = nodesRow.element.nextElementSibling as HTMLElement
    expect([stretchKey.className, stretchKey.textContent]).toEqual(['ann-k', 'stretch'])
    const stretchRow = stretchKey.nextElementSibling as HTMLElement
    expect(stretchRow.dataset.testid).toBe('feedback-stretch-row')
    expect([...stretchRow.querySelectorAll('button')].map(b => [b.dataset.testid, b.textContent]))
      .toEqual([['feedback-stretch', '+stretch']])
    for (const t of ['feedback-note', 'feedback-nodes', 'feedback-save']) expect(has(t)).toBe(true)
    for (const t of ['feedback-answer-neg', 'feedback-answer-off_pattern', 'feedback-dag', 'feedback-issues',
                     'feedback-delete', 'feedback-pos-inside', 'feedback-blocked',
                     'feedback-problems', 'feedback-share']) expect(has(t)).toBe(false)
    expect(w!.text()).not.toMatch(/answer|off_pattern|\bneg\b|dag/)
    // 新拖的还没存:日期范围的悬停不写「怎么改起止」
    expect(w!.get('[data-testid="feedback-span"]').attributes('title'))
      .toBe(SPAN_EN)
    expect(document.activeElement).toBe(document.body)                       // 打开时不抢焦点,光标也不进 note
    // 按钮按下不夺焦点
    const btn = w!.findAll('[data-testid="feedback-node"]')[0].element
    const md = new MouseEvent('mousedown', { bubbles: true, cancelable: true })
    btn.dispatchEvent(md)
    expect(md.defaultPrevented).toBe(true)
  })

  it('固定文字的悬停:nodes 先列想说哪一种就用哪个操作,stretch 说什么时候用它、不是 node,lines 说一行一行写、至少一行有字', async () => {
    const { fb } = await setup()
    fb.open(RANGE)
    await mountPanel()
    const keys = w!.findAll('.fb-kv > .ann-k')
    /** nodes 的悬停里「想说什么 → 用哪个操作」那几行,只取操作 */
    const ways = () => keys[0].attributes('title')!.split('\n').filter(l => l.startsWith('- ')).map(l => l.split(' → ')[1] ?? l)
    expect(ways()).toEqual([
      'click its node; leave the dates that show up alone (mostly a where)',
      'click both nodes onto one line (mostly the relation between them)',
      'click its node, then move the date that shows up (the detector)',
      'click its node, then deny (the detector)',
      '+stretch, then drag those days; if they all lie in one segment you may put its node on too',
      'node or no node, both fine; you cannot tell which',
    ])
    expect(keys[0].attributes('title')).toContain("click one to put it on the current line's 行首")
    expect(keys[1].attributes('title')).toMatch(/^stretch: for when what your reason is about happened only on certain days/)
    expect(keys[1].attributes('title')).toContain('without saying how any node is cut')
    expect(keys[2].attributes('title')).toBe('what is wrong with buying here, in your own words, one line per point; '
      + 'at least one line needs text. Points about different segments go on different lines, each with its own node or stretch; '
      + 'a comparison of two segments is one line with both nodes. '
      + 'Enter saves; Shift+Enter or +line starts a new line')
    tipLang.value = 'zh'
    try {
      await nextTick()
      expect(keys[0].attributes('title')!.split('\n').filter(l => l.startsWith('- '))).toHaveLength(6)
      expect(keys[1].attributes('title')).toBe('stretch：理由讲的走势只出在某几天、和 app 怎么分段无关时用它（不是说哪几天不该买，'
        + '那个看最上面的日期）；挂上的是现象时段，不是 node，不表态任何 node 怎么切。想说别的，看上面 nodes 的说明')
    } finally { tipLang.value = 'en' }
    expect(w!.get('[data-testid="feedback-note"]').attributes('placeholder')).toBe('required')
  })

  it('node 按钮:拓扑里的全部 node,文字 = node 名 + 特征名,悬停写点它是在说什么、再写 mapping 原话;点上挂到当前行行首、块写这一处 app 切的起止,一行可挂几个;点上或点掉后光标进那一行', async () => {
    const { fb } = await setup()
    fb.open(RANGE)
    await mountPanel()
    const btns = () => w!.findAll('[data-testid="feedback-node"]')
    expect(btns().map(s => s.attributes('data-node'))).toEqual(['plateau', 'step', 'today'])
    expect(btns()[1].text()).toBe('step一步')
    expect(btns()[1].find('.ann-biz').text()).toBe('一步')
    // 由一条 where 认的特征写在 where 后面(同副图的 node 行)
    await w!.setProps({ whereFeatureOf: (n: string) => (n === 'step' ? '放量' : null) })
    expect(btns()[1].text()).toBe('step一步where放量')
    expect(btns()[0].text()).toBe('plateau')
    await w!.setProps({ whereFeatureOf: undefined })
    const says = (n: string) => `${n}: click to say the current line is about the chart in ${n}; `
      + 'this says nothing about whether the app cut it right'
    expect(btns()[0].attributes('title')).toBe(`${says('plateau')}\n整体都不像`)
    expect(btns()[1].attributes('title')).toBe(`${says('step')}\n旧平台里的那一步`)
    const note = w!.get('[data-testid="feedback-note"]').element
    expect(document.activeElement).toBe(document.body)
    await btns()[1].trigger('click')
    await flushPromises()
    expect(fb.panel?.lines[0].nodes).toEqual([STEP_BLOCK])
    expect(btns()[1].classes()).toContain('on')
    expect(btns()[1].attributes('title')).toBe('step: the current line is about it; click again to take it off\n旧平台里的那一步')
    expect(document.activeElement).toBe(note)                               // 点上:光标进那一行
    const blocks = () => w!.findAll('[data-testid="feedback-head-block"]')
    expect(blocks().map(b => [b.attributes('data-node'), b.find('.ln-dates').text()])).toEqual([['step', '01-06→01-06']])
    expect(blocks()[0].findAll('button').map(x => x.text())).toEqual(['dates', 'deny'])   // 收起日期、否认;反馈上不新补认
    expect(blocks()[0].attributes('title')).toBe('you say: this line is about the chart in step; nothing about whether the app '
      + "cut it right\nstep: the app's segments here\n2025-01-06")
    await btns()[2].trigger('click')                                        // 光标在原话里不妨碍接着挂
    expect(heads(fb)).toEqual(['step', 'today'])
    ;(document.activeElement as HTMLElement).blur()
    await btns()[1].trigger('click')                                        // 点掉:光标也进那一行
    await flushPromises()
    expect(heads(fb)).toEqual(['today'])
    expect(document.activeElement).toBe(note)
    // 悬停:通知父组件加亮那条 band,离开即取消
    await btns()[1].trigger('mouseenter')
    await btns()[1].trigger('mouseleave')
    expect(w!.emitted('hover-node')).toEqual([['step'], [null]])
  })

  it('只挂 node 不写字:save 灰、点不了,悬停写缺字;Enter 照旧试存、标出缺字;写了就能存(新形状:lines,note、nodes 由它派生),值里没有 answer、dag', async () => {
    const { fb } = await setup()
    fb.open(RANGE)
    await mountPanel()
    await w!.findAll('[data-testid="feedback-node"]')[1].trigger('click')
    const save = () => w!.get('[data-testid="feedback-save"]')
    expect(save().attributes('disabled')).toBeDefined()
    expect(save().attributes('title')).toBe('cannot save yet: write something on at least one line first')
    await save().trigger('click')                                             // 灰着:点了无事发生,也不标缺什么
    expect(has('feedback-problems')).toBe(false)
    expect(key('Enter')).toBe(false)                                          // Enter 照旧试存(D17)
    await settle()
    const need = w!.get('[data-testid="feedback-problems"]')
    expect(need.findAll('[data-problem]').map(x => [x.attributes('data-problem'), x.text(), x.attributes('title')]))
      .toEqual([['note', 'text', 'write something on at least one line first']])
    expect(fb.panel).not.toBeNull()
    expect(fake.batches).toEqual([])
    await w!.get('[data-testid="feedback-note"]').setValue('阶跃太小')
    expect(has('feedback-problems')).toBe(false)
    expect(save().attributes('disabled')).toBeUndefined()
    expect(save().attributes('title')).toBe('save (Enter); Shift+Enter starts a new line; Esc closes without saving')
    await save().trigger('click')
    await settle()
    expect(fb.panel).toBeNull()
    expect(fake.batches.at(-1)?.[0].value).toEqual({ id: 'f-pc-10', symbol: 'AAA', pattern: 'p', app_id: 'app1',
      app_ver: 'v1', start: '2025-01-08', end: '2025-01-10', target: 'range', source: 'picked', note: '阶跃太小',
      nodes: ['step'], reference: REF06, lines: [{ body: ['阶跃太小'], nodes: [STEP_BLOCK] }] })
  })

  it('一个 node 都不挂、只写一句:能存,和以前一样是一段 note(没有 nodes、lines)', async () => {
    const { fb } = await setup()
    fb.open(RANGE)
    await mountPanel()
    await w!.get('[data-testid="feedback-note"]').setValue('整体不像')
    await w!.get('[data-testid="feedback-save"]').trigger('click')
    await settle()
    expect(fb.panel).toBeNull()
    expect(fake.batches.at(-1)?.[0].value).toMatchObject({ note: '整体不像' })
    for (const k of ['nodes', 'answer', 'dag', 'lines']) expect(fake.batches.at(-1)?.[0].value).not.toHaveProperty(k)
  })

  it('这段里 app 没买:node 按钮照样是拓扑里的全部;挂上的块写灰字 none(这一处没有它的事件);写了字的行上照样挂在这一行', async () => {
    const r = withRecord()
    r.state.charts[0].feedback![0] = { ...r.state.charts[0].feedback![0], start: '2025-01-02', end: '2025-01-03' } as any
    const { fb } = await setup(r)
    fb.open({ id: 'f-pc-1' })
    await mountPanel()
    expect(w!.findAll('[data-testid="feedback-node"]').map(b => b.attributes('data-node'))).toEqual(['plateau', 'step', 'today'])
    await w!.findAll('[data-testid="feedback-node"]')[1].trigger('click')
    expect(fb.panel?.lines.map(l => [l.text, l.nodes])).toEqual([['太高了', [{ node: 'step', seen: [], ver: 'v1' }]]])
    const block = w!.get('[data-testid="feedback-head-block"]')
    expect(block.text()).toBe('stepnonedates')                              // 没有事件:不能否认;反馈上也不新补认
    expect(block.get('.ann-nil').text()).toBe('none')
    expect(block.findAll('[data-testid="feedback-head-add"]')).toHaveLength(0)
    expect(block.attributes('title')).toBe('step: no 事件 of it here in the current app')
  })

  it('原话一行一个文本区(长文字换行);粘贴带换行的字拆成几行,只有一行时不显示行号', async () => {
    const { fb } = await setup()
    fb.open(RANGE)
    await mountPanel()
    const note = w!.get('[data-testid="feedback-note"]')
    expect(note.element.tagName).toBe('TEXTAREA')
    expect(note.classes()).toContain('ann-area')
    expect(w!.findAll('.ln-no')).toHaveLength(0)
    await note.setValue('第一行\n第二行')
    await flushPromises()
    expect(fb.panel?.lines.map(l => l.text)).toEqual(['第一行', '第二行'])
    expect(w!.findAll('[data-testid="feedback-note"]').map(t => (t.element as HTMLTextAreaElement).value)).toEqual(['第一行', '第二行'])
    expect(w!.findAll('.ln-no').map(x => x.text())).toEqual(['1', '2'])
    expect(w!.findAll('.ln-no')[0].attributes('title')).toBe('line number (added by the page, not saved)')
    // 他自己打了同一个序号的那一行,页面不再写一遍;他的字不动
    await w!.findAll('[data-testid="feedback-note"]')[0].setValue('1. 第一行')
    await flushPromises()
    expect(w!.findAll('.ln-no').map(x => x.text())).toEqual(['', '2'])
    expect(w!.findAll('.ln-no')[0].attributes('title')).toBeFalsy()
    expect(noteOf(fb)).toBe('1. 第一行\n第二行')
    await w!.findAll('[data-testid="feedback-note"]')[0].setValue('第一行')
    await flushPromises()
    expect(noteOf(fb)).toBe('第一行\n第二行')
  })

  it('条件都满足却没存成:兜底写 not saved;草稿一改就撤掉', async () => {
    const { fb, ann } = await setup()
    fb.open(RANGE)
    await mountPanel()
    await w!.get('[data-testid="feedback-note"]').setValue('还在跌')
    const spy = vi.spyOn(ann, 'saveFeedback').mockReturnValue(null)
    await w!.get('[data-testid="feedback-save"]').trigger('click')
    expect(w!.get('[data-testid="feedback-blocked"]').text()).toBe('not saved')
    await w!.get('[data-testid="feedback-note"]').setValue('还在跌,量也不够')
    expect(has('feedback-blocked')).toBe(false)
    spy.mockRestore()
  })

  it('补齐缺的东西之后不挂 not saved', async () => {
    const { fb } = await setup()
    fb.open(RANGE)
    await mountPanel()
    key('Enter')                                                              // 缺 note:没存(save 灰着,Enter 照旧试存)
    await flushPromises()
    expect(has('feedback-problems')).toBe(true)
    await w!.get('[data-testid="feedback-note"]').setValue('还在跌')
    expect(has('feedback-problems')).toBe(false)
    expect(has('feedback-blocked')).toBe(false)
  })

  it('已有记录(以前存下的 neg + note):预填理由,多 delete,日期范围悬停写怎么改起止;范围里有正样本时写 pos sample inside;面板上没有答案', async () => {
    const { fb } = await setup(withRecord())
    fb.open({ id: 'f-pc-1' })
    await mountPanel()
    expect(has('feedback-delete')).toBe(true)
    expect(w!.findAll('.ann-hdr:not(.fb-foot) button').map(b => b.text())).toEqual(['delete'])   // 页头只有 delete
    expect(has('feedback-pos-inside')).toBe(true)
    expect(has('feedback-answer-neg')).toBe(false)
    expect(w!.text()).not.toMatch(/answer|\bneg\b|undefined/)
    expect((w!.get('[data-testid="feedback-note"]').element as HTMLTextAreaElement).value).toBe('太高了')
    expect(w!.findAll('[data-testid="feedback-node"].on')).toHaveLength(0)
    expect(document.activeElement).toBe(document.body)
    expect(w!.get('[data-testid="feedback-span"]').attributes('title')).toBe(
      `${SPAN_EN}. To change it: turn on feedback (Shift+F), then drag the left or right edge of this feedback's band`)
    try {                                                                    // 切到中文:悬停随之换成中文版,没有拼坏的
      tipLang.value = 'zh'
      await nextTick()
      expect(w!.get('[data-testid="feedback-span"]').attributes('title')).toBe(
        '起 – 止：app 在这段日子里哪天买都不对；只有其中几天不对，就只圈那几天。以后的 app 在其中一部分日子不买了，也不用改短。'
        + '理由讲的是哪一段走势，在 nodes 或 stretch 里说。要改它：点亮 feedback（Shift+F），'
        + '再拖这条 feedback 的竖带的左边或右边')
      expect(w!.get('[data-testid="feedback-pos-inside"]').attributes('title'))
        .toBe('这只股票上当前 pattern 的一个 positive sample 落在这段里；照样可以存')
      const titles = w!.findAll('[title]').map(x => x.attributes('title'))
      expect(titles.length).toBeGreaterThan(5)
      expect(titles.filter(t => t!.includes('[object Object]'))).toEqual([])
    } finally {
      tipLang.value = 'en'
    }
  })

  it('以前存下的 off_pattern + node、没写 note:node 预填点上;不补 note 存不了,补了就存成不带 answer 的', async () => {
    const r = withRecord()
    r.state.charts[0].feedback![0] = { ...r.state.charts[0].feedback![0], answer: 'off_pattern', note: undefined,
                                       nodes: ['step', 'gone_node'] } as any
    r.revs.feedback = { 'f-pc-1': 'r1' }
    const { fb } = await setup(r)
    fb.open({ id: 'f-pc-1' })
    await mountPanel()
    const btns = w!.findAll('[data-testid="feedback-node"]')
    // 原来点出的 node 不替你挂到行上:按钮都没点上,单独摆在 old nodes 一行
    expect(btns.map(b => [b.attributes('data-node'), b.classes().includes('on'), b.classes().includes('gone')]))
      .toEqual([['plateau', false, false], ['step', false, false], ['today', false, false], ['gone_node', false, true]])
    expect(btns[3].attributes('title')).toBe('not in the current app')       // 记录里有、当前 app 已没有:排最后、虚线框
    expect(w!.findAll('[data-testid="feedback-legacy-node"]').map(x => x.text())).toEqual(['step', 'gone_node'])
    expect(w!.findAll('.fb-kv > .ann-k').map(k => k.text())).toEqual(['nodes', 'stretch', 'old nodes', 'lines'])
    expect((w!.get('[data-testid="feedback-note"]').element as HTMLTextAreaElement).value).toBe('')
    expect(key('Enter')).toBe(false)
    await settle()
    expect(fb.panel).not.toBeNull()
    expect(fake.batches).toEqual([])
    expect(w!.get('[data-testid="feedback-problems"]').findAll('[data-problem]').map(x => x.attributes('data-problem')))
      .toEqual(['note'])
    await w!.get('[data-testid="feedback-note"]').setValue('阶跃不算数')
    expect(key('Enter')).toBe(false)
    await settle()
    expect(fb.panel).toBeNull()
    expect(fake.batches).toEqual([[{ kind: 'feedback', id: 'f-pc-1', base: 'r1', value: {
      id: 'f-pc-1', symbol: 'AAA', pattern: 'p', app_id: 'app1', app_ver: 'v1', start: '2025-01-08', end: '2025-01-09',
      target: 'range', source: 'picked', note: '阶跃不算数', nodes: ['step', 'gone_node'] } }]])
  })

  it('以前存下的 off_pattern + node + dag + note:预填 node 与理由,没有 dag 按钮;什么都不改按 Enter 也存成不带 answer、dag 的', async () => {
    const r = withRecord()
    r.state.charts[0].feedback![0] = { ...r.state.charts[0].feedback![0], answer: 'off_pattern', note: '关系不对',
                                       nodes: ['step'], dag: true } as any
    r.revs.feedback = { 'f-pc-1': 'r1' }
    const { fb } = await setup(r)
    fb.open({ id: 'f-pc-1' })
    await mountPanel()
    expect(has('feedback-dag')).toBe(false)
    expect(w!.text()).not.toMatch(/answer|off_pattern|dag|undefined/)
    expect(w!.findAll('[data-testid="feedback-node"].on')).toHaveLength(0)
    expect(w!.findAll('[data-testid="feedback-legacy-node"]').map(x => x.text())).toEqual(['step'])
    expect((w!.get('[data-testid="feedback-note"]').element as HTMLTextAreaElement).value).toBe('关系不对')
    expect(key('Enter')).toBe(false)
    await settle()
    expect(fb.panel).toBeNull()
    expect(fake.batches).toEqual([[{ kind: 'feedback', id: 'f-pc-1', base: 'r1', value: {
      id: 'f-pc-1', symbol: 'AAA', pattern: 'p', app_id: 'app1', app_ver: 'v1', start: '2025-01-08', end: '2025-01-09',
      target: 'range', source: 'picked', note: '关系不对', nodes: ['step'] } }]])
  })

  it('重新打开一条存过的:没改动时 save 灰、点不了,悬停写没有要存的,不写 unsaved;改了字写 unsaved、save 能点;改回去又灰', async () => {
    const { fb } = await setup(withRecord())
    fb.open({ id: 'f-pc-1' })
    await mountPanel()
    const save = () => w!.get('[data-testid="feedback-save"]')
    const note = () => w!.get('[data-testid="feedback-note"]')
    expect(save().attributes('disabled')).toBeDefined()
    expect(save().attributes('title')).toBe('no changes to save; Esc closes')
    expect(has('feedback-unsaved')).toBe(false)
    await note().setValue('太高了，也太快')
    expect(save().attributes('disabled')).toBeUndefined()
    expect(w!.get('[data-testid="feedback-unsaved"]').text()).toBe('unsaved')
    await note().setValue('太高了')
    expect(save().attributes('disabled')).toBeDefined()
    await note().setValue('太高了 ')                                      // 存时去首尾空白:多个空格不算改动
    expect(save().attributes('disabled')).toBeDefined()
    expect(has('feedback-unsaved')).toBe(false)
  })

  it('cancel:改了的都不存、面板关掉;没改动时也点得了;重新打开是存下的样子', async () => {
    const { fb } = await setup(withRecord())
    fb.open({ id: 'f-pc-1' })
    await mountPanel()
    expect(w!.get('[data-testid="feedback-cancel"]').attributes('disabled')).toBeUndefined()
    await w!.get('[data-testid="feedback-note"]').setValue('改成别的')
    fb.toggleNode('step')
    fb.dialHead(0, 0, 'end', 1)
    await nextTick()
    await w!.get('[data-testid="feedback-cancel"]').trigger('click')
    await settle()
    expect(fb.panel).toBeNull()
    expect(fake.batches).toEqual([])
    fb.open({ id: 'f-pc-1' })
    await nextTick()
    expect((w!.get('[data-testid="feedback-note"]').element as HTMLTextAreaElement).value).toBe('太高了')
    expect(fb.panel!.lines[0].nodes).toEqual([])
    expect(fb.dirty).toBe(false)
  })

  it('焦点在 cancel 上按 Enter:也是取消,不存', async () => {
    const { fb } = await setup(withRecord())
    fb.open({ id: 'f-pc-1' })
    await mountPanel()
    await w!.get('[data-testid="feedback-note"]').setValue('改成别的')
    const btn = w!.get('[data-testid="feedback-cancel"]').element as HTMLButtonElement
    btn.focus()
    btn.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true, cancelable: true }))
    await settle()
    expect(fb.panel).toBeNull()
    expect(fake.batches).toEqual([])
  })

  it('新建的:什么都没动不写 unsaved;只挂了 node、还缺字存不了也写(点面板外不关,要看得出为什么);写了字照样写', async () => {
    const { fb } = await setup()
    fb.open({ symbol: 'AAA', start: '2025-01-08', end: '2025-01-09', target: 'range' })
    await mountPanel()
    expect(has('feedback-unsaved')).toBe(false)
    fb.toggleNode('step')
    await nextTick()
    expect(has('feedback-unsaved')).toBe(true)
    await w!.get('[data-testid="feedback-note"]').setValue('太高了')
    expect(has('feedback-unsaved')).toBe(true)
  })

  it('delete:删掉那条并关面板', async () => {
    const { fb } = await setup(withRecord())
    fb.open({ id: 'f-pc-1' })
    await mountPanel()
    await w!.get('[data-testid="feedback-delete"]').trigger('click')
    await settle()
    expect(fb.panel).toBeNull()
    expect(fake.batches.at(-1)).toEqual([expect.objectContaining({ kind: 'feedback', id: 'f-pc-1', value: null })])
  })

  it('app 还在跑:写 app running;Enter 不存、面板留着(缺的东西为空)', async () => {
    let release!: () => void
    fake.previewGate = new Promise<void>(r => { release = r })
    const { fb, view, appLink } = await setup(withRecord())
    expect(view.linkedRun).toBeNull()
    expect(appLink.runStatus).toBe('loading')
    fb.open({ id: 'f-pc-1' })
    await mountPanel()
    expect(w!.get('[data-testid="feedback-blocked"]').text()).toBe('app running')
    expect(w!.get('[data-testid="feedback-save"]').attributes('disabled')).toBeDefined()     // 一定存不进去:save 灰
    expect(w!.get('[data-testid="feedback-save"]').attributes('title'))
      .toBe('cannot save yet: the app is still running on this symbol; save after it finishes')
    key('Enter')
    await flushPromises()
    expect(fb.panel).not.toBeNull()
    expect(fb.problems).toEqual([])
    expect(fake.batches).toEqual([])
    expect(w!.get('[data-testid="feedback-blocked"]').text()).toBe('app running')
    release()
  })
})

describe('FeedbackPanel · issue', () => {
  const RANGE2 = { symbol: 'AAA', start: '2025-01-10', end: '2025-01-10', target: 'point' as const }
  const issues = () => w!.findAll('[data-testid="feedback-issue"]')

  it('一打开就列出已有的 issue(排在 nodes 之上);点一条:note 填好、那条加黑边,不夺焦点、不动焦点;再点不再共享', async () => {
    const { fb } = await setup(withRecord())
    fb.open(RANGE2)
    await mountPanel()
    expect(w!.findAll('.fb-kv > .ann-k').map(k => k.text())).toEqual(['issues', 'nodes', 'stretch', 'lines'])
    expect(w!.findAll('.fb-kv > .ann-k')[0].attributes('title')).toBe('issues already written under this pattern, '
      + 'across symbols, latest first; pick one to share it here: its nodes and note fill in')
    expect(issues().map(b => [b.attributes('data-key'), b.attributes('data-places'), b.text()]))
      .toEqual([['f-pc-1', '1', '太高了places 1']])                 // 以前存下的 neg:不写答案
    expect(issues()[0].find('.ann-biz').text()).toBe('太高了')     // 用户写的:正常字体浅灰底
    expect(issues()[0].classes()).not.toContain('on')
    const md = new MouseEvent('mousedown', { bubbles: true, cancelable: true })
    issues()[0].element.dispatchEvent(md)
    expect(md.defaultPrevented).toBe(true)
    await issues()[0].trigger('click')
    expect(fb.panel).toMatchObject({ link: 'f-pc-1' })
    expect(noteOf(fb)).toBe('太高了')
    expect(issues()[0].classes()).toContain('on')
    expect((w!.get('[data-testid="feedback-note"]').element as HTMLTextAreaElement).value).toBe('太高了')
    expect(document.activeElement).toBe(document.body)            // 挑 issue 不动焦点
    expect(has('feedback-share')).toBe(false)
    expect(has('feedback-save')).toBe(true)
    // 再点一次:不再共享,内容留着
    await issues()[0].trigger('click')
    expect(issues()[0].classes()).not.toContain('on')
    expect(noteOf(fb)).toBe('太高了')
    expect(fb.panel).not.toHaveProperty('link')
  })

  it('issue 一条:点出的 node 小标签在前、理由、处数;以前存下的带 dag 的不出 dag 标签', async () => {
    const r = withRecord()
    r.state.charts[0].feedback!.push({ id: 'f-pc-2', pattern: 'p', app_id: 'app1', app_ver: 'v0', start: '2025-01-07',
      end: '2025-01-07', target: 'point', source: 'picked', answer: 'off_pattern', note: '关系不对',
      nodes: ['step', 'today'], dag: true } as any)
    const { fb } = await setup(r)
    fb.open(RANGE2)
    await mountPanel()
    expect(issues().map(b => b.attributes('data-key'))).toEqual(['f-pc-2', 'f-pc-1'])      // 最近用过的在前
    expect(issues()[0].findAll('.fb-chip').map(c => c.text())).toEqual(['step', 'today'])
    expect(issues()[0].text()).toBe('steptoday关系不对places 1')
    await issues()[0].trigger('click')
    expect(fb.panel).toMatchObject({ legacy: ['step', 'today'], link: 'f-pc-2' })
    expect(noteOf(fb)).toBe('关系不对')
    expect(w!.findAll('[data-testid="feedback-node"].on')).toHaveLength(0)              // 不替你挂到行上
    expect(w!.findAll('[data-testid="feedback-legacy-node"]').map(x => x.text())).toEqual(['step', 'today'])
  })

  it('挑一条后直接 Enter:两处带同一个 issue 值(原来那条同批补上,并改写成不带 answer 的)', async () => {
    const { fb } = await setup(withRecord())
    fb.open(RANGE2)
    await mountPanel()
    await issues()[0].trigger('click')
    expect(key('Enter')).toBe(false)
    await settle()
    expect(fb.panel).toBeNull()
    expect(fake.batches).toHaveLength(1)
    expect(fake.batches[0].map((o: any) => [o.id, o.value.issue, o.value.note, 'answer' in o.value]))
      .toEqual([['f-pc-10', 'i-pc-1', '太高了', false], ['f-pc-1', 'i-pc-1', '太高了', false]])
  })

  it('挑了又改字:save 换成 shared by n places + all / only this;Enter 不存、提示要选;only this 只存这一处', async () => {
    const { fb } = await setup(withRecord())
    fb.open(RANGE2)
    await mountPanel()
    await issues()[0].trigger('click')
    await w!.get('[data-testid="feedback-note"]').setValue('太高了,量也不够')
    expect(has('feedback-save')).toBe(false)
    expect(w!.get('[data-testid="feedback-share-count"]').text()).toBe('shared by 2 places')
    expect(w!.get('[data-testid="feedback-share-count"]').attributes('title'))
      .toBe('places using this issue, this one included; the note or nodes here differ from the other places')
    expect(w!.get('[data-testid="feedback-share"]').findAll('button').map(b => b.text())).toEqual(['cancel', 'all', 'only this'])
    expect(w!.get('[data-testid="feedback-share-all"]').attributes('title'))
      .toBe('change every place of this issue to the note and nodes written here')
    expect(has('feedback-problems')).toBe(false)                  // 还没试过保存:不标
    expect(key('Enter')).toBe(false)
    await settle()
    expect(fb.panel).not.toBeNull()
    expect(fake.batches).toEqual([])
    expect(w!.get('[data-testid="feedback-problems"]').findAll('[data-problem]').map(x => [x.attributes('data-problem'), x.text()]))
      .toEqual([['choice', 'all | only this']])
    expect(has('feedback-blocked')).toBe(false)                   // 不算没存成
    await w!.get('[data-testid="feedback-share-only"]').trigger('click')
    await settle()
    expect(fb.panel).toBeNull()
    expect(fake.batches).toHaveLength(1)
    expect(fake.batches[0]).toHaveLength(1)
    expect(fake.batches[0][0].value).toMatchObject({ id: 'f-pc-10', note: '太高了,量也不够' })
    expect(fake.batches[0][0].value).not.toHaveProperty('issue')
  })

  it('挑了以后挂上行首:要存成新形状,不问 all / only this、issues 一行收起,提示存了就离开这个 issue;拿掉又回到旧形状', async () => {
    const { fb } = await setup(withRecord())
    fb.open(RANGE2)
    await mountPanel()
    await issues()[0].trigger('click')
    expect(has('feedback-share')).toBe(false)
    expect(has('feedback-leaves')).toBe(false)
    await w!.findAll('[data-testid="feedback-node"]')[0].trigger('click')    // 第一行写着字:照样挂在这一行
    expect(fb.panel?.lines.map(l => [l.text, l.nodes.map(b => b.node)])).toEqual([['太高了', ['plateau']]])
    expect(has('feedback-share')).toBe(false)
    expect(has('feedback-issues')).toBe(false)
    expect(w!.get('[data-testid="feedback-leaves"]').text()).toBe('issueleavingothers 1')
    expect(w!.get('[data-testid="feedback-leaves"]').attributes('title')).toBe('this place shares an issue with other '
      + 'places; saved with 行首 or 主动引用 it leaves that issue (like only this): the other places keep theirs')
    await w!.findAll('[data-testid="feedback-node"]')[0].trigger('click')    // 拿掉:又是旧形状、内容和它一样
    expect(has('feedback-leaves')).toBe(false)
    expect(has('feedback-share')).toBe(false)
    expect(has('feedback-issues')).toBe(true)
  })

  it('all:各处同一批改掉(以前存下的那处一并改写成不带 answer 的);改回原样后那一行消失、save 回来', async () => {
    const { fb } = await setup(withRecord())
    fb.open(RANGE2)
    await mountPanel()
    await issues()[0].trigger('click')
    const note = w!.get('[data-testid="feedback-note"]')
    await note.setValue('太高了,量也不够')
    expect(has('feedback-share')).toBe(true)
    await note.setValue(' 太高了 ')                                // 只差首尾空白:不算改
    expect(has('feedback-share')).toBe(false)
    expect(has('feedback-save')).toBe(true)
    await note.setValue('太高了,量也不够')
    await w!.get('[data-testid="feedback-share-all"]').trigger('click')
    await settle()
    expect(fb.panel).toBeNull()
    expect(fake.batches).toHaveLength(1)
    expect(fake.batches[0].map((o: any) => [o.id, o.value.issue, o.value.note, 'answer' in o.value]))
      .toEqual([['f-pc-10', 'i-pc-1', '太高了,量也不够', false], ['f-pc-1', 'i-pc-1', '太高了,量也不够', false]])
  })

  it('缺字时 all、only this 灰、点不了;Enter 不存,照常标出缺什么', async () => {
    const { fb } = await setup(withRecord())
    fb.open(RANGE2)
    await mountPanel()
    await issues()[0].trigger('click')
    await w!.get('[data-testid="feedback-note"]').setValue('')               // 改了字(删光):要问
    for (const t of ['feedback-share-all', 'feedback-share-only']) {
      expect(w!.get(`[data-testid="${t}"]`).attributes('disabled')).toBeDefined()
      expect(w!.get(`[data-testid="${t}"]`).attributes('title')).toBe('cannot save yet: write something on at least one line first')
    }
    await w!.get('[data-testid="feedback-share-all"]').trigger('click')
    key('Enter')
    await settle()
    expect(fb.panel).not.toBeNull()
    expect(fake.batches).toEqual([])
    expect(w!.get('[data-testid="feedback-problems"]').findAll('[data-problem]').map(x => x.attributes('data-problem')))
      .toEqual(['note'])
  })

  it('挑一个以前存下的、没写 note 的 issue:不补存不了;补了以后换成 all / only this', async () => {
    const r = withRecord()
    r.state.charts[0].feedback![0] = { ...r.state.charts[0].feedback![0], answer: 'off_pattern', note: undefined,
                                       nodes: ['step'] } as any
    r.revs.feedback = { 'f-pc-1': 'r1' }
    const { fb } = await setup(r)
    fb.open(RANGE2)
    await mountPanel()
    expect(issues()[0].text()).toBe('stepplaces 1')               // 没写理由:只有 node 与处数
    await issues()[0].trigger('click')
    expect(has('feedback-share')).toBe(false)
    expect(key('Enter')).toBe(false)
    await settle()
    expect(fake.batches).toEqual([])
    expect(w!.get('[data-testid="feedback-problems"]').findAll('[data-problem]').map(x => x.attributes('data-problem')))
      .toEqual(['note'])
    await w!.get('[data-testid="feedback-note"]').setValue('阶跃不算数')
    expect(has('feedback-save')).toBe(false)
    expect(w!.get('[data-testid="feedback-share-count"]').text()).toBe('shared by 2 places')
    await w!.get('[data-testid="feedback-share-all"]').trigger('click')
    await settle()
    expect(fb.panel).toBeNull()
    expect(fake.batches).toHaveLength(1)
    expect(fake.batches[0].map((o: any) => [o.id, o.base, o.value.issue, o.value.note, o.value.nodes, 'answer' in o.value]))
      .toEqual([['f-pc-10', null, 'i-pc-1', '阶跃不算数', ['step'], false],
                ['f-pc-1', 'r1', 'i-pc-1', '阶跃不算数', ['step'], false]])
  })
})

describe('FeedbackPanel · 按键', () => {
  it('Enter 保存(写一条 range 反馈)并关面板;输入法组字中的 Enter 不截', async () => {
    const { fb, ann } = await setup()
    fb.open(RANGE)
    await mountPanel()
    const note = w!.get('[data-testid="feedback-note"]')
    await note.setValue('还在跌')
    expect(key('Enter', { isComposing: true }, note.element)).toBe(true)     // 没被 preventDefault
    expect(key('Enter', { keyCode: 229 }, note.element)).toBe(true)
    expect(fb.panel).not.toBeNull()
    expect(key('Enter', {}, note.element)).toBe(false)
    await settle()
    expect(fb.panel).toBeNull()
    expect(fake.batches.at(-1)).toEqual([expect.objectContaining({ kind: 'feedback', value: {
      id: 'f-pc-10', symbol: 'AAA', start: '2025-01-08', end: '2025-01-10', target: 'range', note: '还在跌',
      pattern: 'p', app_id: 'app1', app_ver: 'v1', source: 'picked', reference: REF06 } })])
    expect(ann.tool).toBeNull()
  })

  it('按住 Enter 的自动重复:截下(不往下传)但不保存,面板留着;松开再按一下才保存', async () => {
    const { fb } = await setup(withRecord())                // 已有的一条,理由写着:按一下 Enter 就能存
    fb.open({ id: 'f-pc-1' })
    await mountPanel()
    const bubbled = vi.fn()
    window.addEventListener('keydown', bubbled)
    for (let i = 0; i < 3; i++) expect(key('Enter', { repeat: true })).toBe(false)     // 被 preventDefault
    window.removeEventListener('keydown', bubbled)
    expect(bubbled).not.toHaveBeenCalled()
    await settle()
    expect(fb.panel).not.toBeNull()
    expect(fake.batches).toEqual([])
    expect(has('feedback-problems')).toBe(false)            // 不算「试过保存」
    expect(key('Enter')).toBe(false)
    await settle()
    expect(fb.panel).toBeNull()
    expect(fake.batches).toHaveLength(1)
  })

  it('Shift+Enter 在光标处另起一行(面板不截、不保存),光标落到新一行;Enter 才保存', async () => {
    const { fb } = await setup()
    fb.open(RANGE)
    await mountPanel()
    const note = w!.get('[data-testid="feedback-note"]')
    await note.setValue('还在跌量不够')
    ;(note.element as HTMLTextAreaElement).setSelectionRange(3, 3)
    expect(key('Enter', { shiftKey: true }, note.element)).toBe(false)       // 行自己接下(不插换行)
    await settle()
    expect(fb.panel?.lines.map(l => l.text)).toEqual(['还在跌', '量不够'])
    expect(fb.panel?.cur).toBe(1)
    expect(document.activeElement).toBe(w!.findAll('[data-testid="feedback-note"]')[1].element)
    expect(fake.batches).toEqual([])
    expect(key('Enter', { shiftKey: true, isComposing: true }, document.activeElement!)).toBe(true)   // 组字中不接
    expect(fb.panel?.lines).toHaveLength(2)
    expect(key('Enter', {}, document.activeElement!)).toBe(false)
    await settle()
    expect(fb.panel).toBeNull()
    expect(fake.batches.at(-1)?.[0].value.note).toBe('还在跌\n量不够')     // 没挂行首:旧形状,一段 note
  })

  it('+line:在当前行下面加一行空的,当前行的字不拆、行首留在原行,光标落进新行;在新行上点 node 挂在新行', async () => {
    const { fb } = await setup()
    fb.open(RANGE)
    await mountPanel()
    await w!.get('[data-testid="feedback-note"]').setValue('整体不像')
    await w!.findAll('[data-testid="feedback-node"]')[0].trigger('click')    // plateau 挂在第一行
    await flushPromises()
    const ta = (i: number) => w!.findAll('[data-testid="feedback-note"]')[i].element as HTMLTextAreaElement
    ta(0).focus()
    ta(0).setSelectionRange(2, 2)                                            // 光标在字中间:+line 也不拆这一行
    expect(w!.get('[data-testid="feedback-add-line"]').attributes('title')).toContain('+line')
    await w!.get('[data-testid="feedback-add-line"]').trigger('click')
    await settle()
    expect(fb.panel?.lines.map(l => [l.text, l.nodes.map(b => b.node)])).toEqual([['整体不像', ['plateau']], ['', []]])
    expect(fb.panel?.cur).toBe(1)
    expect(document.activeElement).toBe(ta(1))
    await w!.findAll('[data-testid="feedback-node"]')[1].trigger('click')    // step 挂在新行,不动第一行
    expect(fb.panel?.lines.map(l => [l.text, l.nodes.map(b => b.node)])).toEqual([['整体不像', ['plateau']], ['', ['step']]])
  })

  it('+line:有一行空着(没字、行首也没挂东西)时灰、点不了,悬停写原因;只挂了行首的行不算空(D16);save 只看有没有一行有字', async () => {
    const { fb } = await setup()
    fb.open(RANGE)
    await mountPanel()
    const add = () => w!.get('[data-testid="feedback-add-line"]')
    const save = () => w!.get('[data-testid="feedback-save"]')
    const OFF = '+line: a line is still empty (no words, nothing on its 行首); write in that one first'
    // 一打开:唯一的一行空着,+line 与 save 都灰
    expect(add().attributes('disabled')).toBeDefined()
    expect(add().attributes('title')).toBe(OFF)
    expect(save().attributes('disabled')).toBeDefined()
    await add().trigger('click')
    expect(fb.panel?.lines).toHaveLength(1)
    // 只挂了行首:这一行不算空,+line 能点;save 仍灰(还没有一行有字)
    await w!.findAll('[data-testid="feedback-node"]')[0].trigger('click')
    await flushPromises()
    expect(add().attributes('disabled')).toBeUndefined()
    expect(save().attributes('disabled')).toBeDefined()
    // 只打空白:save 仍灰
    await w!.get('[data-testid="feedback-note"]').setValue('  ')
    expect(save().attributes('disabled')).toBeDefined()
    // 打了字:都能点;+line 加出一行空的,+line 又灰,save 照旧能点
    await w!.get('[data-testid="feedback-note"]').setValue('整体不像')
    expect(add().attributes('disabled')).toBeUndefined()
    expect(save().attributes('disabled')).toBeUndefined()
    await add().trigger('click')
    await settle()
    expect(fb.panel?.lines.map(l => l.text)).toEqual(['整体不像', ''])
    expect(add().attributes('disabled')).toBeDefined()
    expect(add().attributes('title')).toBe(OFF)
    expect(save().attributes('disabled')).toBeUndefined()
  })

  it('行首按 Backspace 并回上一行、行末按 Delete 把下一行接上来;有行首的行不并;↑ ↓ 在行头行尾换行', async () => {
    const { fb } = await setup()
    fb.open(RANGE)
    await mountPanel()
    await w!.get('[data-testid="feedback-note"]').setValue('ab\ncd')
    await flushPromises()
    const ta = (i: number) => w!.findAll('[data-testid="feedback-note"]')[i].element as HTMLTextAreaElement
    ta(1).focus()
    ta(1).setSelectionRange(0, 0)
    expect(key('Backspace', {}, ta(1))).toBe(false)
    await settle()
    expect(fb.panel?.lines.map(l => l.text)).toEqual(['abcd'])
    expect(document.activeElement).toBe(ta(0))
    expect([ta(0).selectionStart, ta(0).selectionEnd]).toEqual([2, 2])
    ta(0).setSelectionRange(2, 2)
    key('Enter', { shiftKey: true }, ta(0))
    await settle()
    ta(0).focus()
    ta(0).setSelectionRange(2, 2)
    expect(key('Delete', {}, ta(0))).toBe(false)
    await settle()
    expect(fb.panel?.lines.map(l => l.text)).toEqual(['abcd'])
    // 有行首的行不并
    ta(0).setSelectionRange(2, 2)
    key('Enter', { shiftKey: true }, ta(0))
    await settle()
    await w!.findAll('[data-testid="feedback-node"]')[1].trigger('click')    // 当前行(第二行)写着 cd:step 挂在这一行
    expect(fb.panel?.lines.map(l => [l.text, l.nodes.length])).toEqual([['ab', 0], ['cd', 1]])
    await settle()
    ta(1).setSelectionRange(0, 0)
    expect(key('Backspace', {}, ta(1))).toBe(true)
    expect(fb.panel?.lines).toHaveLength(2)
    // ↑ 在行头到上一行末尾,↓ 在行尾到下一行开头
    ta(1).focus()
    ta(1).setSelectionRange(0, 0)
    expect(key('ArrowUp', {}, ta(1))).toBe(false)
    await settle()
    expect(document.activeElement).toBe(ta(0))
    expect(ta(0).selectionStart).toBe(2)
    expect(key('ArrowDown', {}, ta(0))).toBe(false)
    await settle()
    expect(document.activeElement).toBe(ta(1))
    expect(ta(1).selectionStart).toBe(0)
  })

  it('焦点在面板的按钮上时 Enter 也是保存(浏览器默认的「点按钮」被截下)', async () => {
    const { fb } = await setup()
    fb.open(RANGE)
    await mountPanel()
    await w!.get('[data-testid="feedback-note"]').setValue('整体不像')
    await w!.findAll('[data-testid="feedback-node"]')[0].trigger('click')    // 第一行写着字:plateau 挂在这一行
    const btn = w!.findAll('[data-testid="feedback-node"]')[1].element as HTMLButtonElement
    btn.focus()
    const bubbled = vi.fn()
    window.addEventListener('keydown', bubbled)
    expect(key('Enter', {}, btn)).toBe(false)
    window.removeEventListener('keydown', bubbled)
    expect(bubbled).not.toHaveBeenCalled()                 // 截下后不再往下传
    await settle()
    expect(fb.panel).toBeNull()
    expect(fake.batches.at(-1)?.[0].value).toMatchObject({ note: '整体不像', nodes: ['plateau'] })
    expect(fake.batches.at(-1)?.[0].value.lines.map((l: any) => [l.body, (l.nodes ?? []).map((b: any) => b.node)]))
      .toEqual([[['整体不像'], ['plateau']]])
  })

  it('Esc:工具亮着时第一下只熄工具(写着的字留着),第二下才关面板;都不往下传;组字中的 Esc 不截', async () => {
    const { fb, ann } = await setup()
    ann.tool = 'feedback'
    fb.open(RANGE)
    await mountPanel()
    fb.setLineText(0, '写了半句')
    expect(fb.escTop).toBe('tool')
    expect(key('Escape', { isComposing: true })).toBe(true)
    expect(fb.panel).not.toBeNull()
    const bubbled = vi.fn()
    window.addEventListener('keydown', bubbled)
    key('Escape')
    expect([ann.tool, fb.panel?.lines[0].text, fb.escTop]).toEqual([null, '写了半句', null])
    key('Escape')
    window.removeEventListener('keydown', bubbled)
    expect(bubbled).not.toHaveBeenCalled()
    expect(fb.panel).toBeNull()
  })

  it('Esc 逐层退:叠着两层时先退提示、再退等拖,第三下才关面板(不存);草稿一直在', async () => {
    const { fb } = await setup()
    fb.open(RANGE)
    await mountPanel()
    fb.setLineText(0, '写了半句')
    const exits: string[] = []
    fb.holdEsc('await_drag', () => exits.push('await_drag'))
    fb.holdEsc('hints', () => exits.push('hints'))
    expect(fb.escTop).toBe('hints')
    key('Escape')
    expect(exits).toEqual(['hints'])
    expect(noteOf(fb)).toBe('写了半句')
    expect(fb.escTop).toBe('await_drag')
    key('Escape')
    expect(exits).toEqual(['hints', 'await_drag'])
    expect(noteOf(fb)).toBe('写了半句')
    key('Escape')
    expect(fb.panel).toBeNull()
    expect(fake.batches).toHaveLength(0)
  })

  it('面板关掉、关旧开新时叠着的层全部退掉;面板没开时叠不上', async () => {
    const { fb } = await setup()
    const exits: string[] = []
    fb.holdEsc('hints', () => exits.push('none'))
    expect(fb.escTop).toBeNull()
    fb.open(RANGE)
    await mountPanel()
    fb.holdEsc('hints', () => exits.push('hints-1'))
    fb.open({ symbol: 'AAA', start: '2025-01-09', end: '2025-01-09', target: 'point' })   // 关旧开新
    expect(exits).toEqual(['hints-1'])
    expect(fb.escTop).toBeNull()
    fb.holdEsc('await_drag', () => exits.push('await_drag-2'))
    fb.close()
    expect(exits).toEqual(['hints-1', 'await_drag-2'])
    expect(fb.escTop).toBeNull()
  })

  it('←/→ 不截;焦点在面板外的输入框里时 Enter 不截', async () => {
    const { fb } = await setup()
    fb.open(RANGE)
    await mountPanel()
    expect(key('ArrowLeft')).toBe(true)
    const outside = document.createElement('input')
    document.body.appendChild(outside)
    expect(key('Enter', {}, outside)).toBe(true)
    expect(fb.panel).not.toBeNull()
  })

  it('焦点在自己管按键的那几块里(样本的 note、对话框、展开着的 pattern 下拉)的按钮上:Enter、Esc 归它们,面板不截;收着的 pattern 下拉上照旧归面板', async () => {
    const { fb } = await setup()
    fb.open(RANGE)
    await mountPanel()
    fb.setLineText(0, '写了半句')
    for (const html of ['<div data-own-keys><button></button></div>', '<div role="dialog"><button></button></div>',
                        '<div class="pattern-picker" data-own-keys="true"><button></button></div>']) {
      const box = document.createElement('div')
      box.innerHTML = html
      document.body.appendChild(box)
      const b = box.querySelector('button')!
      expect([key('Enter', {}, b), key('Escape', {}, b), noteOf(fb)], html).toEqual([true, true, '写了半句'])
      box.remove()
    }
    const shut = document.createElement('div')
    shut.innerHTML = '<div class="pattern-picker"><button></button></div>'
    document.body.appendChild(shut)
    expect([key('Escape', {}, shut.querySelector('button')!), fb.panel]).toEqual([false, null])
    shut.remove()
    expect(fake.batches).toEqual([])
  })
})

describe('FeedbackPanel · 焦点在面板里时的按键守卫', () => {
  /** 在 window、document 的冒泡阶段收到了哪些键(页面的全局快捷键都挂在这两处) */
  function listen() {
    const got: string[] = []
    const on = (e: Event) => got.push((e as KeyboardEvent).key)
    window.addEventListener('keydown', on)
    document.addEventListener('keydown', on)
    return { got, off: () => { window.removeEventListener('keydown', on); document.removeEventListener('keydown', on) } }
  }

  it('焦点在 note 里:Delete、PageUp / PageDown、Shift+F / Shift+B、←/→、空格都不往外传,也不挡浏览器默认(照样删字、打字)', async () => {
    const { fb } = await setup()
    fb.open(RANGE)
    await mountPanel()
    const note = w!.get('[data-testid="feedback-note"]').element as HTMLTextAreaElement
    note.focus()
    const l = listen()
    for (const [k, init] of [['Delete', {}], ['PageUp', {}], ['PageDown', {}], ['F', { shiftKey: true }],
                             ['B', { shiftKey: true }], ['ArrowLeft', {}], [' ', {}]] as const) {
      expect(key(k, init, note)).toBe(true)                 // 没被 preventDefault
    }
    l.off()
    expect(l.got).toEqual([])
    expect(fb.panel).not.toBeNull()
  })

  it('焦点在面板的按钮上:同样不往外传;空格被 preventDefault(不「点」按钮)', async () => {
    const { fb } = await setup()
    fb.open(RANGE)
    await mountPanel()
    const btn = w!.findAll('[data-testid="feedback-node"]')[0].element as HTMLButtonElement
    btn.focus()
    const l = listen()
    expect(key('Delete', {}, btn)).toBe(true)
    expect(key('PageDown', {}, btn)).toBe(true)
    expect(key('F', { shiftKey: true }, btn)).toBe(true)
    expect(key(' ', {}, btn)).toBe(false)
    l.off()
    expect(l.got).toEqual([])
    expect(heads(fb)).toEqual([])
  })

  it('放:只按修饰键本身照常往外传;面板里的元素自己先接到这一下(以后行首上的空格认可等)', async () => {
    const { fb } = await setup()
    fb.open(RANGE)
    await mountPanel()
    const btn = w!.findAll('[data-testid="feedback-node"]')[0].element as HTMLButtonElement
    btn.focus()
    const own = vi.fn()
    btn.addEventListener('keydown', own)
    const l = listen()
    key('Control', {}, btn)
    key('Shift', {}, btn)
    key(' ', {}, btn)
    l.off()
    btn.removeEventListener('keydown', own)
    expect(l.got).toEqual(['Control', 'Control', 'Shift', 'Shift'])
    expect(own).toHaveBeenCalledTimes(3)
  })

  it('焦点在面板外(body):不管,照常往外传', async () => {
    const { fb } = await setup()
    fb.open(RANGE)
    await mountPanel()
    const l = listen()
    key('Delete')
    key('ArrowLeft')
    l.off()
    expect(l.got).toEqual(['Delete', 'Delete', 'ArrowLeft', 'ArrowLeft'])
  })
})

// 点面板外是点一下才关:按下面板外、原地松开(DRAG_PX 以内)那一刻关;拖开再松不关
const tick = () => new Promise(r => setTimeout(r, 0))

describe('FeedbackPanel · 点面板外就关', () => {
  it('打开后同一轮里的点(打开它的那次点击、拖选松手)不关;之后点面板外关、点面板里不关', async () => {
    const { fb } = await setup()
    fb.open(RANGE)
    w = mount(FeedbackPanel, { props: { featureOf, anchor: null }, attachTo: document.body })   // 不等:同一轮里接着按下
    tap(document.body)
    press(document.body, 'click')
    await tick()
    expect(fb.panel).not.toBeNull()
    tap(w!.get('[data-testid="feedback-note"]').element)
    await tick()
    expect(fb.panel).not.toBeNull()
    tap(document.body)
    expect(fb.panel).toBeNull()
  })

  it('按下时不关(图上的手势接这一下时面板还开着),原地松开那一刻关', async () => {
    const { fb } = await setup()
    fb.open(RANGE)
    await mountPanel()
    await tick()
    let during: unknown = 'unset'
    const probe = () => { during = fb.panel }                // 冒泡阶段(在面板的捕获监听之后)看一眼
    document.body.addEventListener('mousedown', probe)
    press(document.body, 'mousedown', 100, 100)
    document.body.removeEventListener('mousedown', probe)
    expect(during).not.toBeNull()
    await tick()
    expect(fb.panel).not.toBeNull()
    press(document.body, 'mouseup', 103, 102)                // DRAG_PX 以内:算点一下
    expect(fb.panel).toBeNull()
  })

  it('拖开再松(平移图窗、拖滚动条):不关,草稿留着', async () => {
    const { fb } = await setup()
    fb.open(RANGE)
    await mountPanel()
    await tick()
    fb.setLineText(0, '写了半句')
    press(document.body, 'mousedown', 100, 100)
    press(document.body, 'mouseup', 160, 100)
    await tick()
    expect(noteOf(fb)).toBe('写了半句')
    tap(document.body, 200, 200)                            // 点一下:写了没存的字,也不关
    expect(noteOf(fb)).toBe('写了半句')
    fb.setLineText(0, '')
    tap(document.body, 200, 200)                            // 又什么都没有了:照旧点一下就关
    expect(fb.panel).toBeNull()
  })

  it('拖完:按下时焦点在面板里、拖动中被拿走(落到 body 或按钮上),还给面板里原来那一处;落进别的输入框不抢', async () => {
    const { fb } = await setup()
    fb.open(RANGE)
    await mountPanel()
    await tick()
    const note = w!.get('[data-testid="feedback-note"]').element as HTMLTextAreaElement
    note.focus()
    press(document.body, 'mousedown', 100, 100)
    note.blur()                                             // 图上按下让出了输入框的焦点
    press(document.body, 'mouseup', 160, 100)
    expect(document.activeElement).toBe(note)
    const other = document.createElement('button')
    document.body.appendChild(other)
    press(other, 'mousedown', 100, 100)
    other.focus()                                           // 按下按钮,焦点到了按钮上
    press(other, 'mouseup', 160, 100)
    expect(document.activeElement).toBe(note)
    const input = document.createElement('input')
    document.body.appendChild(input)
    press(input, 'mousedown', 100, 100)
    input.focus()
    press(input, 'mouseup', 160, 100)
    expect(document.activeElement).toBe(input)
    expect(fb.panel).not.toBeNull()
  })

  it('按下面板外之后、松手之前又开了新面板(opens 变了):新面板不被关', async () => {
    const { fb } = await setup()
    fb.open(RANGE)
    await mountPanel()
    await tick()
    press(document.body)
    fb.open({ symbol: 'AAA', start: '2025-01-09', end: '2025-01-09', target: 'point' })
    press(document.body, 'mouseup')
    await tick()
    await tick()
    expect(fb.panel).toMatchObject({ target: 'point', start: '2025-01-09' })
  })

  it('关旧开新(组件不卸载):新开的那一下同样不被外部点击关掉,之后照常', async () => {
    const { fb } = await setup()
    fb.open(RANGE)
    await mountPanel()
    await tick()
    fb.open({ symbol: 'AAA', start: '2025-01-09', end: '2025-01-09', target: 'point' })
    tap(document.body)
    await tick()
    expect(fb.panel?.target).toBe('point')
    tap(document.body)
    expect(fb.panel).toBeNull()
  })
})

describe('FeedbackPanel · 点外面就关的例外', () => {
  it('点显示栏的 feedback 按钮(带 data-feedback-opener)不关:开关由按钮自己管', async () => {
    const { fb } = await setup()
    fb.open(RANGE)
    await mountPanel()
    await new Promise(r => setTimeout(r, 0))
    const opener = document.createElement('button')
    opener.setAttribute('data-feedback-opener', '')
    const inner = document.createElement('span')
    opener.appendChild(inner)
    document.body.appendChild(opener)
    tap(opener)
    tap(inner)                                          // 点在按钮里面的字上也一样
    await tick()
    expect(fb.panel).not.toBeNull()
    tap(document.body)
    expect(fb.panel).toBeNull()
  })

  it('点带 data-feedback-keep 的控件(副图 band 的缩放按钮)不关,焦点还回面板', async () => {
    const { fb } = await setup()
    fb.open(RANGE)
    await mountPanel()
    await tick()
    const note = w!.get('[data-testid="feedback-note"]').element as HTMLTextAreaElement
    note.focus()
    const keep = document.createElement('div')
    keep.setAttribute('data-feedback-keep', '')
    const zoom = document.createElement('button')
    keep.appendChild(zoom)
    document.body.appendChild(keep)
    press(zoom)
    zoom.focus()
    press(zoom, 'mouseup')
    expect(fb.panel).not.toBeNull()
    expect(document.activeElement).toBe(note)
  })

  it('按在元素自己的滚动条上(原地松开)不关:按在滚动条上是滚动', async () => {
    const { fb } = await setup()
    fb.open(RANGE)
    await mountPanel()
    await tick()
    const box = document.createElement('div')
    document.body.appendChild(box)
    // jsdom 不排版:量出来的外框与内容区照着「右边一条 15px 宽的竖滚动条」造
    box.getBoundingClientRect = () => ({ left: 100, top: 50, right: 300, bottom: 250 } as DOMRect)
    Object.defineProperty(box, 'clientWidth', { value: 185 })
    Object.defineProperty(box, 'clientHeight', { value: 200 })
    tap(box, 290, 100)
    expect(fb.panel).not.toBeNull()
    tap(box, 200, 100)                                  // 按在内容区里:照常是点了面板外
    expect(fb.panel).toBeNull()
  })
})

describe('FeedbackPanel · 位置与拖动', () => {
  // jsdom 不排版:面板量出来的尺寸由这里给(300×200);视口是 jsdom 默认的 1024×768
  const SIZE = { w: 300, h: 200 }
  const VW = window.innerWidth
  const VH = window.innerHeight
  const ANCHOR: PanelAnchor = { band: { left: 400, right: 420 }, bottom: 600, left: 100, right: 1000 }
  const DEFAULT = { x: 420 + PANEL_GAP, y: 600 - PANEL_BAR_GAP - SIZE.h }
  let rectSpy: ReturnType<typeof vi.spyOn> | null = null
  beforeEach(() => {
    const orig = HTMLElement.prototype.getBoundingClientRect
    rectSpy = vi.spyOn(HTMLElement.prototype, 'getBoundingClientRect').mockImplementation(function (this: HTMLElement) {
      if (!this.classList.contains('fb-panel')) return orig.call(this)
      const x = parseFloat(this.style.left) || 0
      const y = parseFloat(this.style.top) || 0
      return { x, y, left: x, top: y, right: x + SIZE.w, bottom: y + SIZE.h, width: SIZE.w, height: SIZE.h,
               toJSON: () => ({}) } as DOMRect
    })
  })
  afterEach(() => { rectSpy?.mockRestore(); rectSpy = null })

  const posOf = () => {
    const el = w!.get('[data-testid="feedback-panel"]').element as HTMLElement
    return { x: parseFloat(el.style.left), y: parseFloat(el.style.top) }
  }
  const hdr = () => w!.get('[data-testid="feedback-drag"]').element
  const mouse = (target: EventTarget, type: string, x: number, y: number, button = 0) => {
    const e = new MouseEvent(type, { bubbles: true, cancelable: true, clientX: x, clientY: y, button })
    target.dispatchEvent(e)
    return e
  }
  /** 按住页头从 (x0, y0) 拖到 (x1, y1) 再松开 */
  async function drag(x0: number, y0: number, x1: number, y1: number) {
    const down = mouse(hdr(), 'mousedown', x0, y0)
    mouse(window, 'mousemove', x1, y1)
    mouse(window, 'mouseup', x1, y1)
    await flushPromises()
    return down
  }

  it('默认落点:靠在竖带右边、底边贴住显示栏上沿', async () => {
    const { fb } = await setup()
    fb.open(RANGE)
    await mountPanel(ANCHOR)
    await flushPromises()
    expect(posOf()).toEqual(DEFAULT)
  })

  it('量不出落点(anchor 为 null):落在视口底部正中', async () => {
    const { fb } = await setup()
    fb.open(RANGE)
    await mountPanel(null)
    await flushPromises()
    expect(posOf()).toEqual({ x: (VW - SIZE.w) / 2, y: VH - PANEL_BAR_GAP - SIZE.h })
  })

  it('按住页头拖:面板跟着走、不关、不夺焦点(按下被 preventDefault);松开后再动鼠标不跟', async () => {
    const { fb } = await setup()
    fb.open(RANGE)
    await mountPanel(ANCHOR)
    await flushPromises()
    await new Promise(r => setTimeout(r, 0))            // 点外面就关的监听已挂上
    const down = await drag(DEFAULT.x + 10, DEFAULT.y + 5, DEFAULT.x + 10 - 150, DEFAULT.y + 5 - 100)
    expect(down.defaultPrevented).toBe(true)
    expect(posOf()).toEqual({ x: DEFAULT.x - 150, y: DEFAULT.y - 100 })
    expect(fb.panel).not.toBeNull()
    expect(document.activeElement).toBe(document.body)
    mouse(window, 'mousemove', 10, 10)
    await flushPromises()
    expect(posOf()).toEqual({ x: DEFAULT.x - 150, y: DEFAULT.y - 100 })
  })

  it('拖动时整块留在视口里', async () => {
    const { fb } = await setup()
    fb.open(RANGE)
    await mountPanel(ANCHOR)
    await flushPromises()
    await drag(DEFAULT.x, DEFAULT.y, DEFAULT.x - 5000, DEFAULT.y - 5000)
    expect(posOf()).toEqual({ x: 0, y: 0 })
    await drag(0, 0, 5000, 5000)
    expect(posOf()).toEqual({ x: VW - SIZE.w, y: VH - SIZE.h })
  })

  it('按在页头的 delete 上、或用右键按下:不拖', async () => {
    const { fb } = await setup(withRecord())
    fb.open({ id: 'f-pc-1' })
    await mountPanel(ANCHOR)
    await flushPromises()
    const del = w!.get('[data-testid="feedback-delete"]').element
    mouse(del, 'mousedown', DEFAULT.x + 280, DEFAULT.y + 5)
    mouse(window, 'mousemove', DEFAULT.x + 100, DEFAULT.y - 100)
    mouse(window, 'mouseup', DEFAULT.x + 100, DEFAULT.y - 100)
    await flushPromises()
    expect(posOf()).toEqual(DEFAULT)
    const right = mouse(hdr(), 'mousedown', DEFAULT.x + 10, DEFAULT.y + 5, 2)
    mouse(window, 'mousemove', DEFAULT.x - 100, DEFAULT.y - 100)
    mouse(window, 'mouseup', DEFAULT.x - 100, DEFAULT.y - 100)
    await flushPromises()
    expect(right.defaultPrevented).toBe(false)
    expect(posOf()).toEqual(DEFAULT)
    expect(fb.panel).not.toBeNull()
  })

  it('拖到哪只管这一次:重新打开(关旧开新)回到默认位置', async () => {
    const { fb } = await setup()
    fb.open(RANGE)
    await mountPanel(ANCHOR)
    await flushPromises()
    await drag(DEFAULT.x, DEFAULT.y, DEFAULT.x - 200, DEFAULT.y - 200)
    expect(posOf()).not.toEqual(DEFAULT)
    fb.open({ symbol: 'AAA', start: '2025-01-09', end: '2025-01-09', target: 'point' })
    await flushPromises()
    expect(posOf()).toEqual(DEFAULT)
  })

  it('重新打开时正拖着:拖动作废,之后动鼠标不跟', async () => {
    const { fb } = await setup()
    fb.open(RANGE)
    await mountPanel(ANCHOR)
    await flushPromises()
    mouse(hdr(), 'mousedown', DEFAULT.x, DEFAULT.y)
    mouse(window, 'mousemove', DEFAULT.x - 50, DEFAULT.y - 50)
    fb.open({ symbol: 'AAA', start: '2025-01-09', end: '2025-01-09', target: 'point' })
    await flushPromises()
    mouse(window, 'mousemove', DEFAULT.x - 300, DEFAULT.y - 300)
    await flushPromises()
    expect(posOf()).toEqual(DEFAULT)
  })

  it('没拖过:anchor 变了(竖带、显示栏挪了)跟着回到新的默认位置;拖过就不跟', async () => {
    const { fb } = await setup()
    fb.open(RANGE)
    await mountPanel(ANCHOR)
    await flushPromises()
    const moved: PanelAnchor = { ...ANCHOR, band: { left: 500, right: 540 }, bottom: 650 }
    await w!.setProps({ anchor: moved })
    await flushPromises()
    expect(posOf()).toEqual({ x: 540 + PANEL_GAP, y: 650 - PANEL_BAR_GAP - SIZE.h })
    const from = posOf()
    await drag(from.x, from.y + 10, from.x - 200, from.y - 90)     // 往左上拖 (200, 100)
    const at = posOf()
    expect(at).toEqual({ x: from.x - 200, y: from.y - 100 })
    await w!.setProps({ anchor: ANCHOR })
    await flushPromises()
    expect(posOf()).toEqual(at)
  })
})
