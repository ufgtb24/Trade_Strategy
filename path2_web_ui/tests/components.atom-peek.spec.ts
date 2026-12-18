// 对照窗(components/AtomPeek.vue,状态 stores/atomPeek.ts;规格 `.scratch/feature-unification/spec.md` 第 8 节):
// - 打开:给一处引用的字或特征名,认到特征(写着旧名的照名字历史认到现在那个);按次序记下各处,from 给了先翻到别处;
//   页头一行写特征名、第几处 / 共几处、股票、日期,种类(题带出的作答写 asked 与答了 yes 还是 no)、样本正负、别的
//   pattern、当前 pattern 里他的反馈(自己挑的与答 no 的作答)的状态收在股票与日期的悬停里;原话只列引用了这个特征的那几行(自动匹配的行也算),不列行首;countOf 按特征数处数;
// - 翻:‹ › 与窗取得焦点时的 ← / →,到头绕回;别的键挡在窗里;
// - K 线按股票只取一次(换回同一只不再取);读不到时写 bars load_failed、悬停写原因;那条记录删了写 deleted;
// - Esc:没有面板接时(焦点不在打字的地方)由窗接下关掉,不往下传;焦点在输入框里不接;作答面板的 Esc 逐层退里它排在
//   提示之下(feedback store 的 escTop 是 peek)。
// 后端换成内存里的假实现;图(ECharts)换成假的。
import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { nextTick } from 'vue'
import { setActivePinia, createPinia } from 'pinia'
import type { AnnRead } from '../src/annotate/model'
import { tipLang } from '../src/i18n/tipText'

const fake = vi.hoisted(() => ({ read: null as any, ohlcCalls: [] as string[], failing: new Set<string>() }))

vi.mock('../src/api', async (orig) => {
  const m: Record<string, any> = await orig()
  const out: Record<string, any> = Object.fromEntries(Object.entries(m).map(([k, v]) =>
    [k, typeof v === 'function' && /^[a-z]/.test(k) ? vi.fn(() => new Promise(() => {})) : v]))
  return {
    ...out,
    getAnnotations: async () => structuredClone(fake.read),
    getAllOhlc: async (symbol: string) => {
      fake.ohlcCalls.push(symbol)
      if (fake.failing.has(symbol)) throw new Error(`GET /ohlc?symbol=${symbol} → 404: no data`)
      const bars = Array.from({ length: 80 }, (_, i) => ({
        date: new Date(Date.UTC(2025, 0, 1) + i * 86400000).toISOString().slice(0, 10), o: 1, h: 2, l: 0.5, c: 1.5, v: 10, rv: 1 }))
      return { symbol, bars }
    },
    getFeedbackStatus: async () => ({ app: 'app1', app_ver: 'v1', items: [{ id: 'f-pc-1', status: 'matched' }], reason: null }),
  }
})
vi.mock('echarts', () => ({
  init: vi.fn(() => ({ setOption: vi.fn(), resize: vi.fn(), dispose: vi.fn(), on: vi.fn(), dispatchAction: vi.fn(),
                       getOption: () => ({ dataZoom: [{ start: 0, end: 100 }] }), getHeight: () => 300 })),
}))

import AtomPeek from '../src/components/AtomPeek.vue'
import { useAtomPeekStore } from '../src/stores/atomPeek'
import { useAnnotationStore } from '../src/stores/annotation'
import { useFeedbackStore } from '../src/stores/feedback'
import { useViewStore } from '../src/stores/view'

const X = '持续阴跌'
const BLOCK = { node: 'step', seen: [['2025-01-06', '2025-01-08']] as [string, string][], ver: 'v1' }

function annRead(): AnnRead {
  const fb = (id: string, pattern: string, day: string, lines: any[], extra: Record<string, unknown> = {}) =>
    ({ id, pattern, app_id: 'app1', app_ver: 'v1', start: day, end: day, target: 'point', source: 'picked',
       note: lines.map((l: any) => l.body.map((e: any) => (typeof e === 'string' ? e : e.atom)).join('')).join('\n'), lines, ...extra })
  return {
    state: {
      machine: 'pc', data_fingerprint: null, features: [], patterns: [{ name: 'p' }, { name: 'q' }],
      charts: [
        { symbol: 'AAA', boxes: [], feedback: [
            fb('f-pc-1', 'p', '2025-01-07', [{ body: [{ atom: X }, '后又回落'], nodes: [BLOCK], stretch: { start: '2025-01-09', to_day: true } },
                                             { body: ['第二行'] }]),
            fb('f-pc-2', 'q', '2025-01-20', [{ body: ['别的 pattern ', { atom: X }] }]) ],
          samples: [{ id: 's-pc-1', date: '2025-02-03', pattern: 'p', judgment: 'pos', members: [], note: X, lines: [{ body: [{ atom: X }] }] }] },
        { symbol: 'BBB', boxes: [], samples: [], feedback: [fb('f-pc-3', 'p', '2025-01-15', [{ body: [{ atom: X }] }])] },
      ],
    },
    conflicts: [], unsynced: [], violations: [],
    fingerprint: { local: null, local_error: null, recorded: [], consistent: true }, merges: [],
    revs: { feedback: {}, sample: {} }, next_seq: 20, ignored_files: [], membership: { gap: 20, near: 40 },
    match: { pos: 3, neg: 1, sub: 2 },
  } as any
}

let w: VueWrapper | null = null
async function setup(edit?: (r: AnnRead) => void) {
  setActivePinia(createPinia())
  fake.read = annRead()
  edit?.(fake.read)
  fake.ohlcCalls = []
  fake.failing = new Set()
  const ann = useAnnotationStore()
  await ann.load()
  ann.setCurrentPattern('p')
  const fb = useFeedbackStore()
  fb.statusById = { 'f-pc-1': { status: 'matched' } } as any
  w = mount(AtomPeek, { attachTo: document.body })
  return { ann, peek: useAtomPeekStore(), fb }
}
const get = (id: string) => w!.find(`[data-testid="${id}"]`)
const texts = (id: string) => w!.findAll(`[data-testid="${id}"]`).map(x => x.text())

beforeEach(() => { localStorage.clear() })
afterEach(() => { w?.unmount(); w = null })

describe('打开与页头', () => {
  it('当前 pattern 的在前、再按股票日期;from 给了先翻到别处;页头各项', async () => {
    const { peek } = await setup()
    peek.open(X, { from: 'f-pc-1' })
    await flushPromises()
    expect(peek.ids).toEqual(['f-pc-1', 's-pc-1', 'f-pc-3', 'f-pc-2'])
    expect(get('peek').attributes('data-id')).toBe('s-pc-1')
    expect(get('peek-feature').text()).toBe(X)
    expect(get('peek').attributes('data-feature')).toBe(X)
    expect(get('peek-count').text()).toBe('2/4')
    expect(get('peek-symbol').text()).toBe('AAA')
    expect(get('peek-range').text()).toBe('2025-02-03')
    // 种类、正负收在股票与日期的悬停里;当前 pattern 的不写 pattern,样本没有状态
    const meta = get('peek-meta')
    expect(meta.attributes()).toMatchObject({ 'data-kind': 'sample', 'data-judgment': 'pos', 'data-pattern': 'p', 'data-status': '' })
    expect(meta.attributes('title')).toContain('sample')
    expect(meta.attributes('title')).toContain('pos')
    expect(meta.attributes('title')).not.toContain('pattern p')
    expect(meta.attributes('title')).not.toContain('status ')
    expect(w!.find('.peek-hdr').text()).toBe(`${X}2/4AAA2025-02-03‹›×`)   // 页头只有这一行
  })

  it('反馈:原话只列引用了这个特征的那一行,不列行首;当前 pattern 的状态、别的 pattern 的名字在悬停里', async () => {
    const { peek } = await setup()
    peek.open(X)
    await flushPromises()
    expect(get('peek').attributes('data-id')).toBe('f-pc-1')
    expect(get('peek-meta').attributes()).toMatchObject({ 'data-kind': 'feedback', 'data-status': 'matched' })
    expect(get('peek-meta').attributes('title')).toContain('status matched')
    expect(w!.findAll('[data-testid="peek-line"]').map(x => x.attributes('data-line'))).toEqual(['0'])
    expect(texts('peek-body')).toEqual([`${X}后又回落`])               // 第二行没有引用这个特征:不列
    expect(get('peek-line').attributes('title')).toBe(`${X}后又回落`)    // 截断时悬停出全文
    expect(texts('peek-body-atom')).toEqual([X])
    expect(w!.find('.peek-no').exists()).toBe(false)                     // 只列一行:不写行号
    expect(w!.text()).not.toContain('step')                              // 行首挂的 node 不列
    peek.step(-1)
    await flushPromises()
    expect(get('peek').attributes('data-id')).toBe('f-pc-2')            // 绕回到最后一处
    expect(get('peek-meta').attributes()).toMatchObject({ 'data-pattern': 'q', 'data-status': '' })
    expect(get('peek-meta').attributes('title')).toContain('pattern q')
  })

  it('列几行时左边写行号;他自己在那一行开头打了同一个序号的不再写一遍', async () => {
    const { peek } = await setup((r) => {
      (r.state.charts[0].feedback as any[])[0].lines = [{ body: ['1. ', { atom: X }] }, { body: ['没提到'] }, { body: [{ atom: X }, '又来'] }]
    })
    peek.open(X)
    await flushPromises()
    expect(texts('peek-body')).toEqual([`1. ${X}`, `${X}又来`])
    expect(w!.findAll('.peek-no').map(x => x.text())).toEqual(['', '3'])
  })
})

describe('种类:题带出的作答写 asked', () => {
  afterEach(() => { tipLang.value = 'en' })

  it('asked 悬停写来自答题(按答案分 yes / no,中英两版);答 no 的照写状态,答 yes 的不写;自己挑的、盲看标记、样本照旧', async () => {
    const { peek, fb } = await setup(r => {
      const base = { app_id: 'app1', app_ver: 'v1', target: 'point', pattern: 'p' }
      r.state.features = [{ id: 'w-1', name: X }]                         // 自动匹配要有这个特征
      ;(r.state.charts as any[]).push({ symbol: 'CCC', boxes: [], samples: [], feedback: [
        { ...base, id: 'f-pc-4', start: '2025-01-21', end: '2025-01-21', source: 'asked', answer: 'neg', question: 'q-1',
          note: X, lines: [{ body: [{ atom: X }] }] },
        { ...base, id: 'f-pc-5', start: '2025-01-22', end: '2025-01-22', source: 'asked', answer: 'pos', question: 'q-2',
          note: `还在${X}` },                                               // 答「是」附的一句,自动匹配
        { ...base, id: 'f-pc-6', start: '2025-01-23', end: '2025-01-23', source: 'random', answer: 'neg', note: X,
          lines: [{ body: [{ atom: X }] }] },                              // 盲看标记
      ] })
    })
    fb.statusById = { 'f-pc-1': { status: 'matched' }, 'f-pc-4': { status: 'unmatched' } } as any
    peek.open(X)
    await flushPromises()
    expect(peek.ids).toEqual(['f-pc-1', 's-pc-1', 'f-pc-3', 'f-pc-4', 'f-pc-5', 'f-pc-6', 'f-pc-2'])
    // 每一处:种类、答案、状态;悬停的种类那一句(en、zh)
    const want: Record<string, [string, string, string, string, string]> = {
      'f-pc-1': ['feedback', '', 'matched', 'feedback: picked by you', 'feedback：你自己挑的'],
      's-pc-1': ['sample', '', '', 'sample: one of your samples', 'sample：你放的 sample'],
      'f-pc-4': ['asked', 'neg', 'unmatched', 'asked: this one came from a question you answered no to in the questions page',
                 'asked：来自答题——你在 questions 页答了 no 的那道题'],
      'f-pc-5': ['asked', 'pos', '', 'asked: this one came from a question you answered yes to in the questions page',
                 'asked：来自答题——你在 questions 页答了 yes 的那道题'],
      'f-pc-6': ['blind', '', '', 'blind: a blind mark (it cannot be changed once made)', 'blind：盲看标记（创建后不能改）'],
    }
    const others = ['picked by you', '你自己挑的', 'answered', '来自答题', 'one of your samples', '你放的 sample', 'a blind mark',
                    '盲看标记（']
    for (const id of peek.ids) {
      if (!(id in want)) { peek.step(1); await flushPromises(); continue }
      expect(get('peek').attributes('data-id')).toBe(id)
      const [kind, answer, status, en, zh] = want[id]
      const meta = get('peek-meta')
      expect(meta.attributes(), id).toMatchObject({ 'data-kind': kind, 'data-answer': answer, 'data-status': status })
      expect(meta.attributes('title'), id).toContain(en)
      if (status) expect(meta.attributes('title'), id).toContain(`status ${status}`)
      else expect(meta.attributes('title'), id).not.toContain('status ')
      for (const o of others.filter(o => !en.includes(o) && !zh.includes(o))) expect(meta.attributes('title'), id).not.toContain(o)
      tipLang.value = 'zh'
      await nextTick()
      expect(get('peek-meta').attributes('title'), id).toContain(zh)
      for (const o of others.filter(o => !en.includes(o) && !zh.includes(o))) {
        expect(get('peek-meta').attributes('title'), id).not.toContain(o)
      }
      tipLang.value = 'en'
      if (id === 'f-pc-5') expect(texts('peek-body-auto_matched')).toEqual([X])
      peek.step(1)
      await flushPromises()
    }
  })
})

describe('按特征', () => {
  /** 特征「持续阴跌」(w-1)以前叫「阴跌」;BBB 上加一条只靠自动匹配引用它的、一条把它退掉了的、一条写着旧名的 */
  const withFeature = (r: AnnRead) => {
    r.state.features = [{ id: 'w-1', name: X }]
    ;(r as any).name_history = { features: [{ id: 'w-1', former_names: ['阴跌'] }], by_name: { 阴跌: ['w-1'] } }
    const bbb = r.state.charts[1]
    const fb = (id: string, day: string, body: any[]) => ({ id, pattern: 'p', app_id: 'app1', app_ver: 'v1', start: day, end: day,
      target: 'point', source: 'picked', note: body.map(e => (typeof e === 'string' ? e : e.atom ?? e.exit)).join(''),
      lines: [{ body }] })
    bbb.feedback!.push(fb('f-pc-4', '2025-01-16', ['后来', X, '了']) as any, fb('f-pc-5', '2025-01-17', [{ exit: X }]) as any,
                       fb('f-pc-6', '2025-01-18', [{ atom: '阴跌' }]) as any)
  }

  it('自动匹配的那一处也翻得到、原话里画线;退出的那一处不在;写着旧名的认到现在那个特征;countOf 和窗里的处数一样', async () => {
    const { peek } = await setup(withFeature)
    expect(peek.countOf(X)).toBe(6)
    expect(peek.countOf('阴跌')).toBe(6)                                  // 旧名的字:同一个特征
    peek.open('阴跌')
    await flushPromises()
    expect(peek.name).toBe(X)
    expect(peek.ids).toEqual(['f-pc-1', 's-pc-1', 'f-pc-3', 'f-pc-4', 'f-pc-6', 'f-pc-2'])   // f-pc-5 退掉了:不在
    peek.step(1); peek.step(1); peek.step(1)
    await flushPromises()
    expect(get('peek').attributes('data-id')).toBe('f-pc-4')
    expect(texts('peek-body-auto_matched')).toEqual([X])
    expect(get('peek-body-auto_matched').attributes('data-click')).toBe('false')     // 只读
  })
})

describe('翻与按键', () => {
  it('‹ › 与 ← / → 翻,到头绕回;别的键不往页面传', async () => {
    const { peek } = await setup()
    peek.open(X)
    await flushPromises()
    await get('peek-next').trigger('click')
    expect(peek.at).toBe(1)
    await get('peek-prev').trigger('click')
    await get('peek-prev').trigger('click')
    expect(peek.at).toBe(3)
    const seen = vi.fn()
    window.addEventListener('keydown', seen)
    await get('peek').trigger('keydown', { key: 'ArrowRight' })
    expect(peek.at).toBe(0)
    await get('peek').trigger('keydown', { key: 'ArrowLeft' })
    expect(peek.at).toBe(3)
    await get('peek').trigger('keydown', { key: 'Delete' })
    window.removeEventListener('keydown', seen)
    expect(seen).not.toHaveBeenCalled()
  })
})

describe('K 线与读不到', () => {
  it('按股票只取一次;读不到时写 bars load_failed,悬停写原因;删掉的写 deleted', async () => {
    const { peek, ann } = await setup()
    fake.failing.add('BBB')
    peek.open(X)
    await flushPromises()
    expect(get('peek-chart').exists()).toBe(true)
    peek.step(1)                                                         // AAA 的样本:同一只,不再取
    await flushPromises()
    peek.step(1)                                                         // BBB:取不到
    await flushPromises()
    expect(get('peek-problem').attributes('data-problem')).toBe('bars_load_failed')
    expect(get('peek-problem').attributes('title')).toContain('no data')
    peek.step(1)
    peek.step(-1)
    await flushPromises()
    expect(fake.ohlcCalls).toEqual(['AAA', 'BBB'])
    ann.deleteFeedback('f-pc-3')
    await flushPromises()
    expect(get('peek-problem').attributes('data-problem')).toBe('deleted')
    expect(get('peek-count').text()).toBe('3/4')
  })
})

describe('Esc', () => {
  it('没有面板接时:焦点不在打字的地方,窗接下关掉、不往下传;焦点在输入框里不接', async () => {
    const { peek } = await setup()
    peek.open(X)
    await flushPromises()
    const input = document.createElement('input')
    document.body.appendChild(input)
    input.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }))
    expect(peek.isOpen).toBe(true)
    const after = vi.fn()
    window.addEventListener('keydown', after)
    document.body.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }))
    window.removeEventListener('keydown', after)
    expect(peek.isOpen).toBe(false)
    expect(after).not.toHaveBeenCalled()
    input.remove()
  })

  it('作答面板的逐层退里排在提示之下:开着时 escTop 是 peek,escape 关它而不关面板', async () => {
    const { peek, fb } = await setup()
    useViewStore().mode = 'compare'
    await nextTick()                                                     // 换模式会关面板:等它换完再开
    expect(fb.open({ id: 'f-pc-1' })).toBe(true)
    await nextTick()
    expect(fb.escTop).toBeNull()
    peek.open(X)
    expect(fb.escTop).toBe('peek')
    fb.escape()
    expect(peek.isOpen).toBe(false)
    expect(fb.panel).not.toBeNull()
  })
})
