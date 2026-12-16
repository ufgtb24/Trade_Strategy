// annotate 模式的图:按代码取全部 K 线,主图只有 K 线 + 成交量,副图留空,没有 app 的产物和 app 的交互
import { describe, it, expect, beforeEach, vi } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import { setActivePinia, createPinia } from 'pinia'
import KlineChart from '../../src/components/KlineChart.vue'
import { useViewStore } from '../../src/stores/view'
import { useRefLayerStore } from '../../src/stores/refLayers'
import * as api from '../../src/api'
import { SCAN_FILE } from '../fixtures'
import { MAIN_GRID_TOP, MAIN_GRID_TOP_ANNOTATE, mainGridTop } from '../../src/render/chart'

vi.stubGlobal('ResizeObserver', class { observe() {} unobserve() {} disconnect() {} })

const BARS = Array.from({ length: 30 }, (_, i) => ({
  date: `2025-12-${String(i + 1).padStart(2, '0')}`, o: 10, h: 11, l: 9, c: 10 + (i % 2), v: 1000 + i, rv: 1,
}))

vi.mock('../../src/api', () => ({
  saveWcMirror: async () => ({ ok: true } as any), clearWcMirror: async () => ({ ok: true } as any),
  getOhlc: vi.fn(() => Promise.resolve({ bars: [] })),
  getAllOhlc: vi.fn((symbol: string) => Promise.resolve({ symbol, bars: BARS })),
  getPeaks: vi.fn(() => Promise.resolve([{ date: '2025-12-03', price: 11, end: '2025-12-09' }])),
}))

const charts: any[] = []
function makeFakeChart() {
  const zr = { on: vi.fn(), off: vi.fn() }
  const c = {
    setOption: vi.fn(), resize: vi.fn(), dispose: vi.fn(), clear: vi.fn(),
    on: vi.fn(), off: vi.fn(), getZr: () => zr, getOption: () => ({}),
    dispatchAction: vi.fn(), convertToPixel: () => [0, 0], getWidth: () => 800, getHeight: () => 600,
  }
  charts.push(c)
  return c
}
vi.mock('echarts', () => ({ init: vi.fn(() => makeFakeChart()) }))

describe('KlineChart · annotate', () => {
  beforeEach(() => { setActivePinia(createPinia()); charts.length = 0; vi.clearAllMocks() })

  it('按代码打开(扫描里也有这只):取全部 K 线;主图只有 K 线和成交量,app 的系列全空;副图清空', async () => {
    const view = useViewStore()
    view.loadScanFile(SCAN_FILE)                 // 扫描结果里 AAPL 有 app 产物
    const w = mount(KlineChart)
    await flushPromises()
    view.openSymbol('AAPL')
    await flushPromises()
    expect(api.getAllOhlc).toHaveBeenLastCalledWith('AAPL')
    const [main, sub] = charts
    const opt = main.setOption.mock.calls.filter((c: any[]) => c[1] === true).at(-1)[0]
    const byName = Object.fromEntries(opt.series.map((s: any) => [s.name, s]))
    expect(byName.kline.data).toHaveLength(BARS.length)
    expect(byName.volume.data).toHaveLength(BARS.length)
    for (const n of ['price-points', 'selection-price', 'shift-veil-price']) expect(byName[n].data).toEqual([])
    expect(opt.grid).toHaveLength(2)
    expect(sub.clear).toHaveBeenCalled()
    // 股票代码、brush 按钮在图头(ChartHeader.vue),主图上不画
    expect(w.find('[data-symbol="AAPL"]').exists()).toBe(false)
    expect(w.text()).not.toContain('框选')
  })

  it('K 线区上沿:annotate 下缩到只够价格轴刻度字;compare、app、扫描块下 40(页面上各看法的实测见页面测试 block-tabs)', async () => {
    expect(MAIN_GRID_TOP).toBe(40)
    expect(MAIN_GRID_TOP_ANNOTATE).toBeLessThan(MAIN_GRID_TOP)
    expect(['annotate', 'compare', 'app'].map(m => mainGridTop(m as any)))
      .toEqual([MAIN_GRID_TOP_ANNOTATE, MAIN_GRID_TOP, MAIN_GRID_TOP])
    const view = useViewStore()
    mount(KlineChart)
    await flushPromises()
    view.openSymbol('AAPL')
    await flushPromises()
    const opt = charts[0].setOption.mock.calls.filter((c: any[]) => c[1] === true).at(-1)[0]
    expect(opt.grid[0].top).toBe(MAIN_GRID_TOP_ANNOTATE)
  })

  it('参照层 peaks:默认不画;勾上画出峰线;换股票后不画', async () => {
    const view = useViewStore()
    const refs = useRefLayerStore()
    mount(KlineChart)
    view.openSymbol('AAPL')
    await flushPromises()
    const main = charts[0]
    const peaksData = () => main.setOption.mock.calls.flatMap((c: any[]) => c[0].series ?? [])
      .filter((s: any) => s.name === 'ref-peaks').at(-1)?.data
    expect(peaksData()).toEqual([])
    await refs.setPeaks(true)
    await flushPromises()
    expect(peaksData()).toEqual([[2, 8, 11]])
    view.openSymbol('MSFT')
    await flushPromises()
    expect(peaksData()).toEqual([])
  })

  it('右键不弹 driver 菜单', async () => {
    const view = useViewStore()
    const w = mount(KlineChart)
    view.openSymbol('AAPL')
    await flushPromises()
    await w.get('.main-chart').trigger('contextmenu')
    expect(w.find('.driver-menu').exists()).toBe(false)
  })

  it('后端说没有这只股票(404)→ 提示 not_found;其他失败 → load_failed', async () => {
    vi.mocked(api.getAllOhlc)
      .mockImplementationOnce(() => Promise.reject({ status: 404 }))
      .mockImplementationOnce(() => Promise.reject({ status: 503 }))
    const view = useViewStore()
    mount(KlineChart)
    await flushPromises()
    view.openSymbol('NOPE')
    await flushPromises()
    expect(view.toastMsg).toBe('NOPE: not_found')
    view.openSymbol('DOWN')
    await flushPromises()
    expect(view.toastMsg).toBe('DOWN: load_failed')
  })

  it('打开时给了图窗:停在那段上;同一只股票换一段也重画;不给图窗按默认缩放(整只股票)', async () => {
    const view = useViewStore()
    mount(KlineChart)
    await flushPromises()
    const zoomOf = () => {
      const opt = charts[0].setOption.mock.calls.filter((c: any[]) => c[1] === true).at(-1)[0]
      return { start: opt.dataZoom[0].start, end: opt.dataZoom[0].end }
    }
    view.openSymbol('AAPL', { start: '2025-12-11', end: '2025-12-20' })   // 第 10..19 根(共 30 根)
    await flushPromises()
    expect(zoomOf()).toEqual({ start: (10 / 30) * 100, end: (20 / 30) * 100 })
    view.openSymbol('AAPL', { start: '2025-12-01', end: '2025-12-03' })
    await flushPromises()
    expect(zoomOf()).toEqual({ start: 0, end: 10 })
    view.openSymbol('AAPL')
    await flushPromises()
    expect(zoomOf()).toEqual({ start: 0, end: 100 })
  })

  it('连续换股:只认最后一次请求的 K 线', async () => {
    let resolveSlow: (v: any) => void = () => {}
    vi.mocked(api.getAllOhlc)
      .mockImplementationOnce(() => new Promise((r) => { resolveSlow = r }))   // 先发的 SLOW 慢
      .mockImplementationOnce((s: string) => Promise.resolve({ symbol: s, bars: BARS.slice(0, 5) }))
    const view = useViewStore()
    mount(KlineChart)
    await flushPromises()
    view.openSymbol('SLOW')
    await flushPromises()
    view.openSymbol('FAST')
    await flushPromises()
    resolveSlow({ symbol: 'SLOW', bars: BARS })
    await flushPromises()
    const main = charts[0]
    const last = main.setOption.mock.calls.filter((c: any[]) => c[1] === true).at(-1)[0]
    expect(last.series.find((s: any) => s.name === 'kline').data).toHaveLength(5)
  })
})
