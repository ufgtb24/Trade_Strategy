// annotate 模式的外壳:不显示 app 相关的控件,右侧是 selection / features / pattern 三页
// (compare 下多一页 feedback,见 tests/components.feedback-page.spec.ts)
import { describe, it, expect, beforeEach } from 'vitest'
import { mount } from '@vue/test-utils'
import { setActivePinia, createPinia } from 'pinia'
import ChartArea from '../../src/components/ChartArea.vue'
import { useViewStore } from '../../src/stores/view'
import { usePanelsStore } from '../../src/stores/panels'

function mountIt() {
  return mount(ChartArea, {
    global: { stubs: { KlineChart: true, DetailSidebar: true, TopologyControl: true } },
  })
}

describe('ChartArea · annotate', () => {
  beforeEach(() => { setActivePinia(createPinia()); localStorage.clear() })

  it('档位点不了、不画拓扑和诊断侧栏(即使面板开关开着)', async () => {
    const panels = usePanelsStore()
    panels.toggle('topology')
    panels.toggle('sidebar')
    const w = mountIt()
    expect(useViewStore().mode).toBe('annotate')
    await w.get('[data-testid="display-button"]').trigger('click')
    const levels = w.get('[data-testid="level-control"]').findAll('button')
    expect(levels.every(b => b.attributes('disabled') !== undefined)).toBe(true)
    expect(w.findComponent({ name: 'TopologyControl' }).exists()).toBe(false)
    expect(w.findComponent({ name: 'DetailSidebar' }).exists()).toBe(false)
  })

  it('右侧栏四页 selection / features / pattern / feedback,没有 json 页,annotate 下也有 feedback 页;点页签切页', async () => {
    const w = mountIt()
    const tabs = w.findAll('[role="tab"]')
    expect(tabs.map(t => t.text())).toEqual(['selection', 'features', 'pattern', 'feedback'])
    expect(w.find('[data-testid="annotation-page-selection"]').exists()).toBe(true)
    await w.get('[data-testid="annotation-tab-features"]').trigger('click')
    expect(w.find('[data-testid="annotation-page-features"]').exists()).toBe(true)
    expect(w.get('[data-testid="annotation-tab-features"]').attributes('aria-selected')).toBe('true')
  })

  it('切到 app(从扫描列表进来)→ 档位能点,右栏换成诊断侧栏的栏边', async () => {
    const w = mountIt()
    useViewStore().mode = 'app'
    await w.vm.$nextTick()
    await w.get('[data-testid="display-button"]').trigger('click')
    const levels = w.get('[data-testid="level-control"]').findAll('button')
    expect(levels.every(b => b.attributes('disabled') === undefined)).toBe(true)
    expect(w.find('[data-testid="annotation-sidebar"]').exists()).toBe(false)
    expect(w.find('[data-testid="detail-edge"]').exists()).toBe(true)
  })
})
