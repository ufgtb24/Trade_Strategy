// 页头、图头的行数与图头收起多少只看宽度(components/headerFit.ts):界线两侧收起多少、几行;挂上时按元素的宽度定,
// 量不到宽度(宽度 0)按最宽(一行、不收);图头收起键名时 mode、tool 各按钮的悬停先写键名那一句(中英两版),app 名的
// 悬停写全名;收起多少与通知、看法无关。标注块里图头按三种看法的图那一列里最窄的宽度收起(ChartArea 算好传给图头:
// 整块图区减栏边,再减标注侧栏、诊断侧栏里开着时较宽的那个;compare 和 app 都点不了(当前 pattern 没有 app,或还没打开
// 股票)时诊断侧栏不算),扫描块按图头自己的宽度。
// 收起的样子(藏 app 名、键名,折两行)在样式里,由页面测试 e2e/header-heights.spec.ts 量。
import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import { setActivePinia, createPinia } from 'pinia'
import TopBar from '../../src/components/TopBar.vue'
import ChartHeader from '../../src/components/ChartHeader.vue'
import ChartArea from '../../src/components/ChartArea.vue'
import { usePanelsStore } from '../../src/stores/panels'
import { EDGE_W } from '../../src/components/columnLayout'
import { useViewStore } from '../../src/stores/view'
import { useAnnotationStore } from '../../src/stores/annotation'
import { useAppLinkStore } from '../../src/stores/appLink'
import { tipLang } from '../../src/i18n/tipText'
import {
  CHART_ONE_ROW_MIN, PAGE_ONE_ROW_MIN, chartHeaderFit, narrowestChartWidth, pageHeaderRows,
} from '../../src/components/headerFit'

vi.mock('../../src/api', () => ({
  getSymbols: vi.fn(() => Promise.resolve(['AAPL'])),
  getPeaks: vi.fn(() => Promise.resolve([])),
  getProgress: vi.fn(() => Promise.resolve({ patterns: {} })),
  getQuestions: vi.fn(() => Promise.resolve({ questions: [], chat_answers: [], problems: [], problems_bi: [] })),
  getMappings: vi.fn(() => Promise.resolve([
    { app: 'bo_only', pattern: 'P', features: { 'w-pc-1': 'bo' }, reference: 'bo', problem: null },
  ])),
  getPreview: vi.fn(() => new Promise(() => {})),
  getAnnotations: vi.fn(() => new Promise(() => {})),
}))

/** 让挂上的元素量出 width 宽(jsdom 里默认是 0) */
function widthIs(width: number) {
  vi.spyOn(HTMLElement.prototype, 'getBoundingClientRect').mockReturnValue(
    { width, height: 0, x: 0, y: 0, top: 0, left: 0, right: width, bottom: 0, toJSON: () => ({}) } as DOMRect)
}

async function mountHeads() {
  const w = mount({ components: { TopBar, ChartHeader }, template: '<div><TopBar /><ChartHeader /></div>' })
  const links = useAppLinkStore()
  await links.load()
  useAnnotationStore().setCurrentPattern('P')
  const view = useViewStore()
  view.openSymbol('AAPL')
  await flushPromises()
  return { w, view }
}
const head = (w: any) => w.get('[data-testid="chart-header"]')
const bar = (w: any) => w.get('[data-testid="top-bar"]')

describe('两条头的行数、图头收起多少只看宽度', () => {
  beforeEach(() => { setActivePinia(createPinia()); localStorage.clear(); tipLang.value = 'en' })
  afterEach(() => { vi.restoreAllMocks(); tipLang.value = 'en' })

  it('页头:界线及以上一行,窄 1px 两行;量不到宽度(0)一行', () => {
    expect(pageHeaderRows(PAGE_ONE_ROW_MIN)).toBe(1)
    expect(pageHeaderRows(PAGE_ONE_ROW_MIN + 500)).toBe(1)
    expect(pageHeaderRows(PAGE_ONE_ROW_MIN - 1)).toBe(2)
    expect(pageHeaderRows(0)).toBe(1)
  })

  it('图头:每条界线及以上停在这一步,窄 1px 多收一样,keys 也放不下改两行;量不到宽度(0)全露', () => {
    const { none, app, keys } = CHART_ONE_ROW_MIN
    expect(chartHeaderFit(none + 300)).toEqual({ fold: 'none', rows: 1 })
    expect(chartHeaderFit(none)).toEqual({ fold: 'none', rows: 1 })
    expect(chartHeaderFit(none - 1)).toEqual({ fold: 'app', rows: 1 })
    expect(chartHeaderFit(app)).toEqual({ fold: 'app', rows: 1 })
    expect(chartHeaderFit(app - 1)).toEqual({ fold: 'keys', rows: 1 })
    expect(chartHeaderFit(keys)).toEqual({ fold: 'keys', rows: 1 })
    expect(chartHeaderFit(keys - 1)).toEqual({ fold: 'keys', rows: 2 })
    expect(chartHeaderFit(200)).toEqual({ fold: 'keys', rows: 2 })
    expect(chartHeaderFit(0)).toEqual({ fold: 'none', rows: 1 })
  })

  it('量不到宽度(0)时按最宽:一行、不收', async () => {
    const { w } = await mountHeads()
    expect(bar(w).attributes('data-rows')).toBe('1')
    expect([head(w).attributes('data-fold'), head(w).attributes('data-rows')]).toEqual(['none', '1'])
  })

  it('挂上时按宽度定;窄了页头两行、图头收起键名并两行,换看法、来通知都不变', async () => {
    widthIs(CHART_ONE_ROW_MIN.keys - 1)
    const { w, view } = await mountHeads()
    const fitOf = () => [bar(w).attributes('data-rows'), head(w).attributes('data-fold'), head(w).attributes('data-rows')]
    expect(fitOf()).toEqual(['2', 'keys', '2'])
    useAppLinkStore().setMode('compare')
    useAnnotationStore().saveError = [{ code: 'x', message: 'e2e' }] as never
    await flushPromises()
    expect(view.mode).toBe('compare')
    expect(fitOf()).toEqual(['2', 'keys', '2'])
  })

  it('收起键名时 mode、tool 各按钮的悬停先写键名那一句(中英两版);只收起 app 名时不写', async () => {
    widthIs(CHART_ONE_ROW_MIN.app - 1)
    const { w } = await mountHeads()
    expect(head(w).attributes('data-fold')).toBe('keys')
    expect(w.get('[data-testid="mode-annotate"]').attributes('title'))
      .toBe('mode: pressed = your choice; grayed = unavailable now\nyour annotation only')
    expect(w.get('[data-testid="tool-box"]').attributes('title')).toMatch(/^tool: what dragging on the chart does; none on: drag pans, click selects\non: drag/)
    tipLang.value = 'zh'
    await flushPromises()
    expect(w.get('[data-testid="mode-annotate"]').attributes('title')).toBe('mode：按下 = 你选的；变灰 = 现在用不了\n只有你的标注')
    expect(w.get('[data-testid="tool-box"]').attributes('title')).toMatch(/^tool：在图上拖动做什么；都不亮时：拖动是平移，点击是选中\n点亮后/)
    w.unmount()
    vi.restoreAllMocks()

    setActivePinia(createPinia())
    widthIs(CHART_ONE_ROW_MIN.none - 1)
    const one = (await mountHeads()).w
    expect(head(one).attributes('data-fold')).toBe('app')
    expect(one.get('[data-testid="mode-annotate"]').attributes('title')).toBe('只有你的标注')
  })

  it('app 名的悬停写全名(名字长了截成省略号)', async () => {
    const { w } = await mountHeads()
    useAppLinkStore().setMode('compare')
    await flushPromises()
    expect(w.get('[data-testid="linked-app"]').attributes('title')).toBe('the app of the current pattern: bo_only')
    tipLang.value = 'zh'
    await flushPromises()
    expect(w.get('[data-testid="linked-app"]').attributes('title')).toBe('当前 pattern 的 app：bo_only')
  })
})

describe('标注块:三种看法按图那一列里最窄的宽度收起', () => {
  const innerWidth = window.innerWidth
  beforeEach(() => { setActivePinia(createPinia()); localStorage.clear() })
  afterEach(() => { vi.restoreAllMocks(); window.innerWidth = innerWidth })

  it('narrowestChartWidth:图区减栏边,再减两种右栏里较宽的;都收着只减栏边;图区量不到为 0,挤没了按 1', () => {
    expect(narrowestChartWidth(1500, [320, 0])).toBe(1500 - EDGE_W - 320)
    expect(narrowestChartWidth(1500, [320, 600])).toBe(1500 - EDGE_W - 600)
    expect(narrowestChartWidth(1500, [0, 0])).toBe(1500 - EDGE_W)
    expect(narrowestChartWidth(0, [320, 600])).toBe(0)
    expect(narrowestChartWidth(500, [320, 600])).toBe(1)
    expect(chartHeaderFit(narrowestChartWidth(500, [320, 600]))).toEqual({ fold: 'keys', rows: 2 })
  })

  it('图头给了 fitWidth 就按它收起,不看自己的宽度', async () => {
    widthIs(CHART_ONE_ROW_MIN.none + 300)
    const w = mount(ChartHeader, { props: { fitWidth: CHART_ONE_ROW_MIN.keys - 1 } })
    await flushPromises()
    expect([head(w).attributes('data-fold'), head(w).attributes('data-rows')]).toEqual(['keys', '2'])
  })

  it('诊断侧栏比标注侧栏宽:annotate、compare、app 都按 app 那一列收起;扫描块按图头自己的宽度', async () => {
    window.innerWidth = 2000                                     // 半屏 1000,两个右栏都不截
    const area = 1348
    widthIs(area)                                                // 图区、图头量出来都是 1348
    const panels = usePanelsStore()
    panels.showSidebar = true
    panels.detailWidth = 500                                     // app 那一列 1348 - 10 - 500 = 838:收起键名、两行
                                                                 // compare 那一列 1348 - 10 - 320 = 1018:只收 app 名
    const w = mount(ChartArea, { global: { stubs: { KlineChart: true, DetailSidebar: true, TopologyControl: true } } })
    const links = useAppLinkStore()                              // 当前 pattern 有 app,compare、app 才切得过去
    await links.load()
    useAnnotationStore().setCurrentPattern('P')
    const view = useViewStore()
    view.openSymbol('AAPL')
    await flushPromises()
    const fitOf = () => [head(w).attributes('data-fold'), head(w).attributes('data-rows')]
    const want = chartHeaderFit(area - EDGE_W - 500)
    expect(want).toEqual({ fold: 'keys', rows: 2 })
    for (const m of ['annotate', 'compare', 'app'] as const) {
      links.setMode(m)
      await flushPromises()
      expect([view.mode, view.scanView]).toEqual([m, false])
      expect(fitOf(), m).toEqual([want.fold, String(want.rows)])
    }
    panels.showSidebar = false                                   // 诊断侧栏收起:最窄的是 compare 那一列(1018)
    await flushPromises()
    expect(fitOf()).toEqual(['app', '1'])
    panels.annCollapsed = true                                   // 两个都收着:只减栏边(1338)
    await flushPromises()
    expect(fitOf()).toEqual(['none', '1'])
    panels.showSidebar = true
    view.appSource = 'scan'                                      // 扫描块:看图头自己的宽度(1348,全露)
    await flushPromises()
    expect([view.mode, view.scanView]).toEqual(['app', true])
    expect(fitOf()).toEqual(['none', '1'])
  })

  it('当前 pattern 没有 app(compare、app 都点不了):诊断侧栏再宽也不算,annotate 按标注侧栏那一列收起;换到有 app 的照旧取最窄', async () => {
    window.innerWidth = 2000
    widthIs(1348)
    const panels = usePanelsStore()
    panels.showSidebar = true
    panels.detailWidth = 500                                     // app 那一列 838(收起键名、两行),compare 那一列 1018
    const w = mount(ChartArea, { global: { stubs: { KlineChart: true, DetailSidebar: true, TopologyControl: true } } })
    const links = useAppLinkStore()
    await links.load()
    const view = useViewStore()
    view.openSymbol('AAPL')
    useAnnotationStore().setCurrentPattern('Q')                  // mapping 里没有 Q:compare、app 都点不了
    await flushPromises()
    expect([view.mode, links.available]).toEqual(['annotate', false])
    expect(w.get('[data-testid="mode-compare"]').attributes('disabled')).toBeDefined()
    expect(w.get('[data-testid="mode-app"]').attributes('disabled')).toBeDefined()
    const fitOf = () => [head(w).attributes('data-fold'), head(w).attributes('data-rows')]
    expect(fitOf()).toEqual(['app', '1'])                        // 按 1018 收:只收 app 名
    useAnnotationStore().setCurrentPattern('P')                  // P 有 app(bo_only)
    await flushPromises()
    expect(links.available).toBe(true)
    expect(w.get('[data-testid="mode-app"]').attributes('disabled')).toBeUndefined()
    expect(fitOf()).toEqual(['keys', '2'])                       // 按最窄的 app 那一列 838 收
  })

  it('还没打开股票(compare、app 也点不了):同样不算诊断侧栏;打开股票后取最窄', async () => {
    window.innerWidth = 2000
    widthIs(1348)
    const panels = usePanelsStore()
    panels.showSidebar = true
    panels.detailWidth = 500
    const w = mount(ChartArea, { global: { stubs: { KlineChart: true, DetailSidebar: true, TopologyControl: true } } })
    const links = useAppLinkStore()
    await links.load()
    useAnnotationStore().setCurrentPattern('P')
    await flushPromises()
    expect(links.available).toBe(false)
    const fitOf = () => [head(w).attributes('data-fold'), head(w).attributes('data-rows')]
    expect(fitOf()).toEqual(['app', '1'])
    useViewStore().openSymbol('AAPL')
    await flushPromises()
    expect(links.available).toBe(true)
    expect(fitOf()).toEqual(['keys', '2'])
  })
})

