/**
 * 面板开关(app 看法下):拓扑面板、缩放滑块的开关在图头 display 弹层的 panels 一节,要先点开弹层;
 * 诊断侧栏的开关是右栏栏边的小箭头(同 Shift+R)。图上方没有整宽的控件条。
 */
import { describe, it, expect, beforeEach } from 'vitest'
import { mount } from '@vue/test-utils'
import { setActivePinia, createPinia } from 'pinia'
import ChartArea from '../../src/components/ChartArea.vue'
import { usePanelsStore } from '../../src/stores/panels'
import { useViewStore } from '../../src/stores/view'

function mountIt() {
  useViewStore().mode = 'app'
  const wrapper = mount(ChartArea, {
    attachTo: document.body,
    global: {
      stubs: {
        KlineChart: true,
        DetailSidebar: true,
        TopologyControl: true,
      },
    },
  })
  const panels = usePanelsStore()
  return { wrapper, panels }
}

async function openDisplay(wrapper: ReturnType<typeof mountIt>['wrapper']) {
  await wrapper.get('[data-testid="display-button"]').trigger('click')
}

describe('ChartArea — panel toggles', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    localStorage.clear()
    document.body.innerHTML = ''
  })

  it('no full-width control bar above the chart; the panel toggles exist only once the display popover is open', async () => {
    const { wrapper } = mountIt()
    expect(wrapper.find('.header-row').exists()).toBe(false)
    expect(wrapper.find('.level-bar').exists()).toBe(false)
    expect(wrapper.find('[data-testid="panel-toggle-topology"]').exists()).toBe(false)
    await openDisplay(wrapper)
    expect(wrapper.find('[data-testid="panel-toggle-topology"]').exists()).toBe(true)
    expect(wrapper.find('[data-testid="panel-toggle-slider"]').exists()).toBe(true)
    expect(wrapper.find('[data-testid="panel-toggle-sidebar"]').exists()).toBe(false)
    wrapper.unmount()
  })

  it('by default: TopologyControl + DetailSidebar are not rendered; .no-sidebar class on .chart-area', () => {
    const { wrapper } = mountIt()
    expect(wrapper.findComponent({ name: 'TopologyControl' }).exists()).toBe(false)
    expect(wrapper.findComponent({ name: 'DetailSidebar' }).exists()).toBe(false)
    expect(wrapper.find('.chart-area').classes()).toContain('no-sidebar')
    wrapper.unmount()
  })

  it('checking topology in the popover mounts TopologyControl', async () => {
    const { wrapper, panels } = mountIt()
    await openDisplay(wrapper)
    await wrapper.get('[data-testid="panel-toggle-topology"]').setValue(true)
    expect(panels.showTopology).toBe(true)
    expect(wrapper.findComponent({ name: 'TopologyControl' }).exists()).toBe(true)
    expect((wrapper.get('[data-testid="panel-toggle-topology"]').element as HTMLInputElement).checked).toBe(true)
    wrapper.unmount()
  })

  it('the arrow on the right column edge shows / hides DetailSidebar', async () => {
    const { wrapper, panels } = mountIt()
    const arrow = wrapper.get('[data-testid="detail-edge-toggle"]')
    expect(arrow.attributes('data-collapsed')).toBe('true')
    await arrow.trigger('click')
    expect(panels.showSidebar).toBe(true)
    expect(wrapper.findComponent({ name: 'DetailSidebar' }).exists()).toBe(true)
    expect(wrapper.find('.chart-area').classes()).not.toContain('no-sidebar')
    expect(wrapper.get('[data-testid="detail-edge-toggle"]').attributes('data-collapsed')).toBe('false')
    await wrapper.get('[data-testid="detail-edge-toggle"]').trigger('click')
    expect(panels.showSidebar).toBe(false)
    wrapper.unmount()
  })

  it('checking slider in the popover toggles panels.showSlider (no DOM mount, render-side concern)', async () => {
    const { wrapper, panels } = mountIt()
    await openDisplay(wrapper)
    await wrapper.get('[data-testid="panel-toggle-slider"]').setValue(true)
    expect(panels.showSlider).toBe(true)
    wrapper.unmount()
  })
})
