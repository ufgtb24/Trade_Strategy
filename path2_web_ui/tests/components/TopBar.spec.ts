// 页头没有 rally 按钮(大涨段清单在左栏),也没有 symbol、random(在左栏顶行,见 SymbolRandomRow.spec.ts)。
// ref:参照层 peaks 的复选框(在图头 ChartHeader 最右的 display 弹层里),默认关,只在 annotate / compare 下可用,换股票自动关。
// 页头、左栏顶行与图头一起挂上,和页面上一样
import { describe, it, expect, beforeEach, vi } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import { setActivePinia, createPinia } from 'pinia'
import TopBar from '../../src/components/TopBar.vue'
import ChartHeader from '../../src/components/ChartHeader.vue'
import SymbolRandomRow from '../../src/components/SymbolRandomRow.vue'
import { useViewStore } from '../../src/stores/view'
import * as api from '../../src/api'

const RALLY = [
  { symbol: 'MSFT', date: '2024-03-01', peak_date: '2024-03-20', rise: 0.5, rel: 2.5,
    view_start: '2023-09-12', view_end: '2024-04-26' },
  { symbol: 'AAPL', date: '2025-01-02', peak_date: '2025-02-10', rise: 1.2, rel: 3.1,
    view_start: '2024-07-11', view_end: '2025-02-28' },
]

vi.mock('../../src/api', () => ({
  getSymbols: vi.fn(() => Promise.resolve(['AAPL', 'MSFT'])),
  getRally: vi.fn(() => Promise.resolve(RALLY)),
  getRandom: vi.fn(() => Promise.resolve({ symbol: 'MSFT', start: '2023-01-03', end: '2023-12-28' })),
  getPeaks: vi.fn(() => Promise.resolve([{ date: '2025-01-03', price: 12, end: '2025-01-07' }])),
}))

const Heads = { components: { TopBar, SymbolRandomRow, ChartHeader },
                template: '<div><TopBar /><SymbolRandomRow /><ChartHeader /></div>' }

async function mountIt() {
  const w = mount(Heads)
  await flushPromises()
  return { w, view: useViewStore() }
}

describe('页头', () => {
  beforeEach(() => { setActivePinia(createPinia()); vi.clearAllMocks() })

  it('页头没有 rally 按钮(大涨段清单在左栏 rally 页),也没有 symbol、random(在左栏顶行)', async () => {
    const { w } = await mountIt()
    expect(w.find('[data-testid="rally-button"]').exists()).toBe(false)
    const top = w.get('[data-testid="top-bar"]')
    expect(top.find('[data-testid="symbol-input"]').exists()).toBe(false)
    expect(top.find('[data-testid="random-button"]').exists()).toBe(false)
    expect(top.text()).not.toContain('symbol')
    expect(w.findAll('button').map(b => b.text())).not.toContain('rally')
    expect(api.getRally).not.toHaveBeenCalled()
  })
})

describe('图头 · display 弹层里的 ref', () => {
  beforeEach(() => { setActivePinia(createPinia()); vi.clearAllMocks() })

  const box = (w: any) => w.get('[data-testid="ref-peaks"]').element as HTMLInputElement

  it('点开 display 才有;字段名 ref,复选框 peaks,旁边写 Shift+K;默认关;还没打开股票时不能勾', async () => {
    const { w } = await mountIt()
    expect(w.find('[data-testid="ref-peaks"]').exists()).toBe(false)
    await w.get('[data-testid="display-button"]').trigger('click')
    expect(w.get('[data-testid="ref-group"]').text().replace(/\s+/g, '')).toBe('refpeaksShift+K')
    expect([box(w).checked, box(w).disabled]).toEqual([false, true])
  })

  it('annotate 下勾上 → 要峰,按钮上写 peaks;换股票 → 自动取消勾选', async () => {
    const { w, view } = await mountIt()
    await w.get('[data-testid="display-button"]').trigger('click')
    view.openSymbol('AAPL')
    await flushPromises()
    expect(box(w).disabled).toBe(false)
    await w.get('[data-testid="ref-peaks"]').setValue(true)
    await flushPromises()
    expect(api.getPeaks).toHaveBeenCalledWith('AAPL')
    expect(box(w).checked).toBe(true)
    expect(w.get('[data-testid="display-summary-head"]').text()).toBe('peaks')
    view.openSymbol('MSFT')
    await flushPromises()
    expect(box(w).checked).toBe(false)
    expect(w.find('[data-testid="display-summary-head"]').exists()).toBe(false)
  })

  it('app 下变灰、不能勾', async () => {
    const { w, view } = await mountIt()
    await w.get('[data-testid="display-button"]').trigger('click')
    view.openSymbol('AAPL')
    await flushPromises()
    await w.get('[data-testid="ref-peaks"]').setValue(true)
    view.selectSymbol('AAPL')
    await flushPromises()
    expect([box(w).checked, box(w).disabled]).toEqual([false, true])
    expect(w.get('[data-testid="ref-group"] label').classes()).toContain('off')
  })

  it('没有峰 → empty;没要到 → load_failed(按钮上的摘要跟着写)', async () => {
    const { w, view } = await mountIt()
    await w.get('[data-testid="display-button"]').trigger('click')
    view.openSymbol('AAPL')
    await flushPromises()
    vi.mocked(api.getPeaks).mockImplementationOnce(() => Promise.resolve([]))
    await w.get('[data-testid="ref-peaks"]').setValue(true)
    await flushPromises()
    expect(w.get('[data-testid="ref-status"]').text()).toBe('empty')
    await w.get('[data-testid="ref-peaks"]').setValue(false)
    expect(w.find('[data-testid="ref-status"]').exists()).toBe(false)
    vi.mocked(api.getPeaks).mockImplementationOnce(() => Promise.reject(new Error('503')))
    await w.get('[data-testid="ref-peaks"]').setValue(true)
    await flushPromises()
    expect(w.get('[data-testid="ref-status"]').text()).toBe('load_failed')
    expect(w.get('[data-testid="display-summary-head"]').text()).toBe('peaks load_failed')
  })
})
