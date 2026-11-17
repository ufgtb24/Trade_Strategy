// 刷新后回到上次看的地方(stores/lastView.ts):档、股票、标注侧栏页签。
// 没存过什么都不做;annotate 回到那只股票;compare / app 等标注与 mapping 读到再切(mapping 晚到也一样),当前 pattern
// 没有能用的 app 就留在 annotate、存下的不被盖掉;代码核不上就不开;等待中用户自己动过就不再往下回;scan 按名字
// 重新加载那份扫描、回到列表上停的那只,回前三档仍落在进 scan 前那只;回的过程中途的样子不记;坏值按缺省。
// 后端换成假实现:股票列表、mapping、扫描文件由测试给,mapping 读的时机由测试放行。
import { describe, it, expect, beforeEach, vi } from 'vitest'
import { setActivePinia, createPinia } from 'pinia'
import { nextTick } from 'vue'
import type { AnnRead } from '../src/annotate/model'

const fake = vi.hoisted(() => ({
  symbols: null as string[] | null,
  mappings: null as any[] | null,
  mappingGate: null as Promise<void> | null,
  scans: {} as Record<string, any>,
}))

vi.mock('../src/api', async () => {
  const actual = await vi.importActual<typeof import('../src/api')>('../src/api')
  return {
    ...actual,
    getAnnotations: async (): Promise<AnnRead> => ({
      state: { machine: 'pc', data_fingerprint: null, features: [], patterns: [{ name: '平台' }], charts: [] },
      conflicts: [], unsynced: [], violations: [],
      fingerprint: { local: 'fp', local_error: null, recorded: [], consistent: true }, merges: [],
      revs: { feature: {}, pattern: {}, box: {}, sample: {}, feedback: {} }, next_seq: 1, ignored_files: [],
      membership: { gap: 20, near: 40 }, match: { pos: 3, neg: 1, sub: 2 },
    } as any),
    getSymbols: async () => {
      if (!fake.symbols) throw new Error('symbols unavailable')
      return [...fake.symbols]
    },
    getMappings: async () => {
      if (fake.mappingGate) await fake.mappingGate
      if (!fake.mappings) throw new Error('mappings unavailable')
      return structuredClone(fake.mappings)
    },
    loadScan: async (name: string) => {
      if (!fake.scans[name]) throw new Error('no such scan')
      return structuredClone(fake.scans[name])
    },
    getPreview: () => new Promise(() => {}),
    getFeedbackStatus: () => new Promise(() => {}),
  }
})

import { useAnnotationStore } from '../src/stores/annotation'
import { readLastView, useLastViewStore, type LastView } from '../src/stores/lastView'
import { useViewStore } from '../src/stores/view'

const KEY = 'path2_web_ui.last_view.v1'
const MAPPING = { app: 'app1', pattern: '平台', features: {}, problem: null, session: null, session_problem: null }
const save = (v: Partial<LastView>) =>
  localStorage.setItem(KEY, JSON.stringify({ tier: 'annotate', symbol: null, front: null, scan: null, tab: 'selection', ...v }))
const scanFile = (name: string, symbols: string[]) => ({
  pattern_ids: ['p1'], per_pattern: { p1: { pattern_spec: {} } },
  results: symbols.map(symbol => ({ symbol, per_pattern: {} })), scan: { name },
})
const settle = async () => { for (let i = 0; i < 8; i++) await new Promise(r => setTimeout(r, 0)) }

beforeEach(() => {
  localStorage.clear()
  localStorage.setItem('path2_web_ui.annotation.current_pattern.v1', JSON.stringify('平台'))
  setActivePinia(createPinia())
  fake.symbols = ['AAPL', 'MSFT', 'NVDA']
  fake.mappings = [MAPPING]
  fake.mappingGate = null
  fake.scans = {}
  void useAnnotationStore().load()
})

describe('回到上次', () => {
  it('没存过:停在没开股票的 annotate;回完以后换档、开股票、翻页签都记下', async () => {
    const view = useViewStore()
    const ann = useAnnotationStore()
    await useLastViewStore().restore()
    expect([view.mode, view.symbol, ann.tab]).toEqual(['annotate', null, 'selection'])
    expect(localStorage.getItem(KEY)).toBeNull()                 // 刚打开的空样子不存
    view.openSymbol('MSFT')
    ann.tab = 'feedback'
    await nextTick()
    expect(readLastView()).toEqual({ tier: 'annotate', symbol: 'MSFT', front: 'MSFT', scan: null, tab: 'feedback' })
  })

  it('annotate:打开那只股票,翻到那页', async () => {
    save({ symbol: 'NVDA', front: 'NVDA', tab: 'pattern' })
    const view = useViewStore()
    await useLastViewStore().restore()
    expect([view.mode, view.symbol, useAnnotationStore().tab]).toEqual(['annotate', 'NVDA', 'pattern'])
  })

  it('compare:等 mapping 读到再切进去(mapping 晚到也一样);等的时候存下的不被中途的 annotate 盖掉', async () => {
    save({ tier: 'compare', symbol: 'MSFT', front: 'MSFT', tab: 'feedback' })
    let open!: () => void
    fake.mappingGate = new Promise(r => { open = r })
    const view = useViewStore()
    const done = useLastViewStore().restore()
    await settle()
    expect([view.mode, view.symbol]).toEqual(['annotate', 'MSFT'])
    expect(readLastView()?.tier).toBe('compare')
    open()
    await done
    expect([view.mode, view.symbol, useAnnotationStore().tab]).toEqual(['compare', 'MSFT', 'feedback'])
  })

  it('app(现算):切进现算的 app 那一档', async () => {
    save({ tier: 'app', symbol: 'AAPL', front: 'AAPL' })
    const view = useViewStore()
    await useLastViewStore().restore()
    expect([view.mode, view.appSource, view.symbol]).toEqual(['app', 'linked', 'AAPL'])
  })

  it('compare 但当前 pattern 没有能用的 app:留在 annotate 打开那只,存下的 compare 还在(下次刷新再试)', async () => {
    fake.mappings = []
    save({ tier: 'compare', symbol: 'MSFT', front: 'MSFT' })
    const view = useViewStore()
    await useLastViewStore().restore()
    expect([view.mode, view.symbol]).toEqual(['annotate', 'MSFT'])
    expect(readLastView()?.tier).toBe('compare')
  })

  it('代码对不上股票列表:不开图,页签照翻', async () => {
    save({ tier: 'compare', symbol: 'GONE', front: 'GONE', tab: 'features' })
    const view = useViewStore()
    await useLastViewStore().restore()
    expect([view.mode, view.symbol, useAnnotationStore().tab]).toEqual(['annotate', null, 'features'])
  })

  it('等 mapping 时用户自己换了股票:不再切 compare', async () => {
    save({ tier: 'compare', symbol: 'MSFT', front: 'MSFT' })
    let open!: () => void
    fake.mappingGate = new Promise(r => { open = r })
    const view = useViewStore()
    const done = useLastViewStore().restore()
    await settle()
    view.openSymbol('NVDA')
    open()
    await done
    expect([view.mode, view.symbol]).toEqual(['annotate', 'NVDA'])
  })

  it('scan:重新加载那份扫描,回到列表上停的那只;回前三档仍落在进 scan 前那只', async () => {
    fake.scans.s1 = scanFile('s1', ['AAPL', 'MSFT'])
    save({ tier: 'scan', symbol: 'MSFT', front: 'NVDA', scan: 's1' })
    const view = useViewStore()
    await useLastViewStore().restore()
    expect([view.scanView, view.symbol, view.currentScanName]).toEqual([true, 'MSFT', 's1'])
    expect(view.frontTierSymbol).toBe('NVDA')
    view.enterAnnotate()
    expect([view.mode, view.symbol]).toEqual(['annotate', 'NVDA'])
  })

  it('scan 但那份扫描已经没了:留在 annotate 打开回前三档那只', async () => {
    save({ tier: 'scan', symbol: 'MSFT', front: 'NVDA', scan: 'deleted' })
    const view = useViewStore()
    await useLastViewStore().restore()
    expect([view.mode, view.symbol]).toEqual(['annotate', 'NVDA'])
  })

  it('keep:不回,只从此开始记(带着直达链接打开时)', async () => {
    save({ tier: 'compare', symbol: 'MSFT', front: 'MSFT' })
    const view = useViewStore()
    useLastViewStore().keep()
    expect(view.symbol).toBeNull()
    view.openSymbol('AAPL')
    await nextTick()
    expect(readLastView()).toMatchObject({ tier: 'annotate', symbol: 'AAPL' })
  })
})

describe('读存下的', () => {
  it('坏 JSON、不是对象为 null;字段坏了按缺省', () => {
    localStorage.setItem(KEY, '{')
    expect(readLastView()).toBeNull()
    localStorage.setItem(KEY, '3')
    expect(readLastView()).toBeNull()
    localStorage.setItem(KEY, JSON.stringify({ tier: 'json', symbol: 3, front: '', scan: null, tab: 'json' }))
    expect(readLastView()).toEqual({ tier: 'annotate', symbol: null, front: null, scan: null, tab: 'selection' })
  })
})
