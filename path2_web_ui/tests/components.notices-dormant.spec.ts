// 扫描块页头通知区(NoticeArea)的 dormant_drafts:上次会话遗留、没扫描过的 Working Copy 草稿(休眠,未生效)。
// - 小块写 dormant_drafts N ▾,点开下拉逐个 restore / discard;
// - restore 只装回内容(参数 chip 灰,不自动激活);discard 连同浏览器里存的删掉,小块跟着走;
// - 标注块里不出现。
import { describe, it, expect, beforeEach, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import { nextTick } from 'vue'
import { setActivePinia, createPinia } from 'pinia'
import NoticeArea from '../src/components/NoticeArea.vue'
import { useViewStore } from '../src/stores/view'

const KEY = 'p2wc:20260720T000000:bbb'

function loadScan() {
  localStorage.setItem(KEY, JSON.stringify(
    { dict: { bo: { total_window: 42 } }, baseline: { bo: { total_window: 10 } }, savedAt: 1 }))
  const v = useViewStore()
  v.loadScanFile({
    pattern_ids: ['bbb'],
    per_pattern: { bbb: { pattern_spec: { pattern_id: 'bbb', topology: { nodes: [], edges: [] }, event_styles: {} },
                          end_node: 'tb', params_snapshot: { bo: { total_window: 10 } } } },
    scan: { scan_ts: '20260720T000000', start_date: '2025-01-01', end_date: '2025-06-01', label_horizon: 20 },
    results: [{ symbol: 'A', per_pattern: {} }],
  } as any)
  return v
}

describe('dormant_drafts', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    localStorage.clear()
    vi.stubGlobal('fetch', vi.fn(() => Promise.resolve({ ok: true, json: () => Promise.resolve({}) } as any)))
  })

  it('扫描块:小块写条数,下拉里 restore 装回内容轴(chip 灰,不自动激活)', async () => {
    const v = loadScan()
    v.enterScan()
    const w = mount(NoticeArea)
    await nextTick()
    const chip = w.get('[data-testid="dormant-banner-chip"]')
    expect(chip.text()).toBe('dormant_drafts 1 ▾')
    await chip.trigger('click')
    const list = w.get('[data-testid="dormant-banner-list"]')
    expect(list.text()).toContain('bbb')
    await list.get('[data-testid="dormant-restore-bbb"]').trigger('click')
    expect(v.workingCopy['bbb']!.currentDict).toEqual({ bo: { total_window: 42 } })  // 草稿装回 WC
    expect(v.isExploring).toBe(false)                    // 恢复只回内容轴,视图仍 snapshot
    expect(v.effectiveParamsOverride).toEqual({ bo: { total_window: 10 } })
    v.setWorkingCopyEnabled('bbb', true)                 // chip 点亮
    expect(v.effectiveParamsOverride).toEqual({ bo: { total_window: 42 } })
    await nextTick()
    expect(w.find('[data-testid="dormant-banner"]').exists()).toBe(false)
  })

  it('discard 连同浏览器里存的删掉,小块跟着走;标注块里不出现', async () => {
    const v = loadScan()                                 // 加载扫描落在扫描块
    const w = mount(NoticeArea)
    await nextTick()
    expect(v.scanView).toBe(true)
    expect(w.find('[data-testid="dormant-banner"]').exists()).toBe(true)
    v.mode = 'annotate'                                  // 回标注块
    await nextTick()
    expect(v.dormantDrafts.length).toBe(1)
    expect(w.find('[data-testid="dormant-banner"]').exists()).toBe(false)
    v.enterScan()
    await nextTick()
    await w.get('[data-testid="dormant-banner-chip"]').trigger('click')
    await w.get('[data-testid="dormant-discard-bbb"]').trigger('click')
    expect(localStorage.getItem(KEY)).toBeNull()
    await nextTick()
    expect(w.find('[data-testid="dormant-banner"]').exists()).toBe(false)
  })
})
