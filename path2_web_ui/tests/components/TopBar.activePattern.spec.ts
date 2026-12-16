// 页头扫描块的 active pattern 下拉(从深色副图控件条挪来):扫描文件里每个 app 一项,改选即换 active pattern;
// 标注块里没有它
import { describe, it, expect, beforeEach, vi } from 'vitest'
import { setActivePinia, createPinia } from 'pinia'
import { mount, flushPromises } from '@vue/test-utils'
import TopBar from '../../src/components/TopBar.vue'
import { useViewStore } from '../../src/stores/view'

vi.mock('../../src/api', () => ({
  getSymbols: vi.fn(() => Promise.resolve([])),
  getProgress: vi.fn(() => new Promise(() => {})),
  getParamsDiff: vi.fn(() => new Promise(() => {})),
}))

const file = {
  pattern_ids: ['bo_only', 'bbb'],
  per_pattern: {
    bo_only: { pattern_spec: { pattern_id: 'bo_only', topology: { nodes: [], edges: [] }, event_styles: {} }, end_node: 'bo' },
    bbb:     { pattern_spec: { pattern_id: 'bbb', topology: { nodes: [], edges: [] }, event_styles: {} }, end_node: 'tb' },
  },
  scan: { scan_ts: '20260627T120000', start_date: '2024-01-01', end_date: '2024-06-30',
          workers: 1, scanned: 1, hit_stocks: 1, errors: 0, dataset_dir: '/d', params: 'd',
          win_start: '2023-09-01', win_end: '2024-07-15', label_horizon: 20 },
  results: [],
}

describe('页头 · active pattern 下拉', () => {
  beforeEach(() => setActivePinia(createPinia()))

  it('扫描块:一个 pattern_id 一项,前面是字段名 active', async () => {
    const v = useViewStore()
    v.loadScanFile(file as any)
    const w = mount(TopBar)
    await flushPromises()
    const sel = w.find('select[data-role="active-pattern"]')
    expect(sel.exists()).toBe(true)
    expect(sel.findAll('option').map(o => o.attributes('value'))).toEqual(['bo_only', 'bbb'])
    expect(w.get('[data-testid="active-group"] .key').text()).toBe('active')
  })

  it('改选即换 active pattern', async () => {
    const v = useViewStore()
    v.loadScanFile(file as any)
    const w = mount(TopBar)
    await flushPromises()
    await w.find('select[data-role="active-pattern"]').setValue('bbb')
    expect(v.activePatternId).toBe('bbb')
  })

  it('标注块里没有', async () => {
    const v = useViewStore()
    v.loadScanFile(file as any)
    v.openSymbol('AAPL')
    const w = mount(TopBar)
    await flushPromises()
    expect(w.find('select[data-role="active-pattern"]').exists()).toBe(false)
    expect(w.find('[data-testid="active-group"]').exists()).toBe(false)
  })
})
