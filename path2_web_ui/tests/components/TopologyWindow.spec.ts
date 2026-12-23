/**
 * 拓扑浮窗(src/components/TopologyWindow.vue):装拓扑面板的小窗。
 * - 窗头写 topology,× 关的是 panels 里同一个开关(showTopology);
 * - 没记过位置时摆在主图左上角往里 8px(jsdom 里量不到主图,贴视口左上角);记过的照记下的摆;
 * - 按住窗头拖动,松手记在浏览器里;存不进浏览器时不报错,本页再开照旧;
 * - 作答面板「点面板外」不算的地方:窗头、×、右下角把手和节点带 data-feedback-keep,边标签与窗根不带(点边标签照旧关面板);
 *   双击节点照旧关作答面板、cut 面板(有没存的字的留着);
 * - 不接按键:窗开着时按 Esc 不关它(不进 Esc 一层层往外退的那条链,它是特意开着参照的)。
 */
import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import { setActivePinia, createPinia } from 'pinia'
import TopologyWindow from '../../src/components/TopologyWindow.vue'
import { usePanelsStore } from '../../src/stores/panels'
import { useViewStore } from '../../src/stores/view'
import { useFeedbackStore } from '../../src/stores/feedback'
import { useBandCutStore } from '../../src/stores/bandCut'
import { SCAN_FILE } from '../fixtures'

// jsdom 未实现 PointerEvent 构造函数(仅 MouseEvent),补最小 polyfill(同 components.floating-panel 测试)
if (typeof globalThis.PointerEvent === 'undefined') {
  class PointerEventPolyfill extends MouseEvent {
    pointerId: number
    constructor(type: string, params: MouseEventInit & { pointerId?: number } = {}) {
      super(type, params)
      this.pointerId = params.pointerId ?? 0
    }
  }
  // @ts-expect-error jsdom 测试环境 polyfill
  globalThis.PointerEvent = PointerEventPolyfill
}

const KEY = 'p2topo:rect'

async function mountIt() {
  const v = useViewStore()
  v.loadScanFile(SCAN_FILE)
  v.selectSymbol('AAPL')
  v.mode = 'app'
  const panels = usePanelsStore()
  panels.showTopology = true
  const wrapper = mount(TopologyWindow, { attachTo: document.body })
  await flushPromises()
  return { wrapper, panels, v }
}

function pos(el: Element): [string, string] {
  const s = (el as HTMLElement).style
  return [s.left, s.top]
}

function drag(el: Element, from: [number, number], to: [number, number]) {
  el.dispatchEvent(new PointerEvent('pointerdown', { clientX: from[0], clientY: from[1], button: 0, pointerId: 1, bubbles: true }))
  window.dispatchEvent(new PointerEvent('pointermove', { clientX: to[0], clientY: to[1], pointerId: 1 }))
  window.dispatchEvent(new PointerEvent('pointerup', { clientX: to[0], clientY: to[1], pointerId: 1 }))
}

describe('TopologyWindow', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    localStorage.clear()
    document.body.innerHTML = ''
    Object.defineProperty(window, 'innerWidth', { value: 1600, writable: true, configurable: true })
    Object.defineProperty(window, 'innerHeight', { value: 900, writable: true, configurable: true })
  })
  afterEach(() => { vi.restoreAllMocks() })

  it('窗头写 topology,里面是拓扑面板;× 关的是 panels 里同一个开关', async () => {
    const { wrapper, panels } = await mountIt()
    expect(wrapper.get('[data-testid="topology-drag"] .topo-win-name').text()).toBe('topology')
    expect(wrapper.find('.topo').exists()).toBe(true)
    expect(wrapper.findAll('[data-node-id]').length).toBe(4)
    await wrapper.get('[data-testid="topology-close"]').trigger('click')
    expect(panels.showTopology).toBe(false)
    wrapper.unmount()
  })

  it('没记过位置:量不到主图时贴视口左上角;记过的照记下的摆', async () => {
    const a = await mountIt()
    expect(pos(a.wrapper.get('[data-testid="topology-window"]').element)).toEqual(['8px', '8px'])
    a.wrapper.unmount()
    localStorage.setItem(KEY, JSON.stringify({ x: 300, y: 200, w: 400, h: 200 }))
    const b = await mountIt()
    expect(pos(b.wrapper.get('[data-testid="topology-window"]').element)).toEqual(['300px', '200px'])
    b.wrapper.unmount()
  })

  it('按住窗头拖动,松手记在浏览器里;按在 × 上不拖', async () => {
    const { wrapper } = await mountIt()
    const win = wrapper.get('[data-testid="topology-window"]').element
    drag(wrapper.get('[data-testid="topology-close"]').element, [20, 12], [220, 112])
    expect(pos(win)).toEqual(['8px', '8px'])
    drag(wrapper.get('[data-testid="topology-drag"]').element, [20, 12], [220, 112])
    await flushPromises()
    expect(pos(win)).toEqual(['208px', '108px'])
    expect(JSON.parse(localStorage.getItem(KEY)!)).toMatchObject({ x: 208, y: 108 })
    wrapper.unmount()
  })

  it('存不进浏览器:拖动不报错,本页再开照旧', async () => {
    // 只让窗的位置与面板开关这两个键读写抛错(别处的读写不归这里管)
    const blocked = (k: string) => k === KEY || k === 'path2_web_ui.panels.v1'
    const set = Storage.prototype.setItem
    const get = Storage.prototype.getItem
    vi.spyOn(Storage.prototype, 'setItem').mockImplementation(function (this: Storage, k: string, v: string) {
      if (blocked(k)) throw new Error('quota')
      return set.call(this, k, v)
    })
    vi.spyOn(Storage.prototype, 'getItem').mockImplementation(function (this: Storage, k: string) {
      if (blocked(k)) throw new Error('denied')
      return get.call(this, k)
    })
    const a = await mountIt()
    drag(a.wrapper.get('[data-testid="topology-drag"]').element, [20, 12], [120, 62])
    await flushPromises()
    expect(pos(a.wrapper.get('[data-testid="topology-window"]').element)).toEqual(['108px', '58px'])
    a.wrapper.unmount()
    const b = await mountIt()
    expect(pos(b.wrapper.get('[data-testid="topology-window"]').element)).toEqual(['108px', '58px'])
    b.wrapper.unmount()
  })

  it('窗头、×、右下角把手与节点带 data-feedback-keep;边标签、窗根不带', async () => {
    const { wrapper } = await mountIt()
    const win = wrapper.get('[data-testid="topology-window"]').element
    expect(win.hasAttribute('data-feedback-keep')).toBe(false)
    expect(win.closest('[data-feedback-aside]')).toBeNull()
    expect(wrapper.get('[data-testid="topology-close"]').element.closest('[data-feedback-keep]')).not.toBeNull()
    expect(wrapper.get('[data-testid="topology-resize"]').attributes()).toHaveProperty('data-feedback-keep')
    for (const n of wrapper.findAll('[data-node-id]')) expect(n.attributes()).toHaveProperty('data-feedback-keep')
    const labels = wrapper.findAll('.elabel')
    expect(labels.length).toBeGreaterThan(0)
    for (const l of labels) expect(l.element.closest('[data-feedback-keep]')).toBeNull()
    wrapper.unmount()
  })

  it('双击节点:照旧拉诊断,并关掉作答面板、cut 面板(同点面板外);双击窗头不关', async () => {
    const { wrapper, v } = await mountIt()
    const fbClose = vi.spyOn(useFeedbackStore(), 'close')
    const cutClose = vi.spyOn(useBandCutStore(), 'close')
    await wrapper.get('[data-testid="topology-drag"]').trigger('dblclick')
    expect(fbClose).not.toHaveBeenCalled()
    await wrapper.get('[data-node-id="bo"]').trigger('dblclick')
    expect(v.expandedNodeIds.has('bo')).toBe(true)
    expect(fbClose).toHaveBeenCalledTimes(1)
    expect(cutClose).toHaveBeenCalledTimes(1)
    wrapper.unmount()
  })

  it('按 Esc 不关它', async () => {
    const { wrapper, panels } = await mountIt()
    const node = wrapper.get('[data-node-id="bo"]').element as HTMLElement
    node.focus()
    document.activeElement!.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }))
    window.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }))
    await flushPromises()
    expect(panels.showTopology).toBe(true)
    expect(wrapper.find('[data-testid="topology-window"]').exists()).toBe(true)
    wrapper.unmount()
  })
})
