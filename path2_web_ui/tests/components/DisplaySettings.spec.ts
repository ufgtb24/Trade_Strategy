/**
 * 图头 display 按钮与显示设置弹层(src/components/DisplaySettings.vue):
 * - 各看法下同一个样子,用不上的变灰、悬停写原因:annotate 下只有 peaks 能点;app 下 peaks 变灰;compare 下 slider
 *   勾着点不了(annotate、compare 常显);
 * - nodes 勾选和拓扑面板改的是同一个开关(view.toggleNode),按钮上藏了 node 时写 nodes k/n;
 * - 点外面、Esc、再点 display 都关(规矩在 stores/popovers.ts);
 * - Shift+K 开关 peaks(components/peaksKey.ts):只在 annotate、compare 下打开了股票时,焦点在输入框里不接。
 */
import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { mount, flushPromises, type VueWrapper } from '@vue/test-utils'
import { setActivePinia, createPinia } from 'pinia'
import DisplaySettings from '../../src/components/DisplaySettings.vue'
import { installPopoverGuards, usePopoverStore } from '../../src/stores/popovers'
import { onPeaksKey } from '../../src/components/peaksKey'
import { useViewStore } from '../../src/stores/view'
import { useRefLayerStore } from '../../src/stores/refLayers'
import { tipLang } from '../../src/i18n/tipText'
import { scanOf } from '../fixtures'

vi.mock('../../src/api', () => ({
  getPeaks: vi.fn(() => Promise.resolve([{ date: '2025-01-03', price: 12, end: '2025-01-07' }])),
}))

installPopoverGuards()

let w: VueWrapper | null = null
async function mountOpen(): Promise<VueWrapper> {
  w = mount(DisplaySettings, { attachTo: document.body })
  await w.get('[data-testid="display-button"]').trigger('click')
  return w
}
const input = (tid: string) => w!.get(`[data-testid="${tid}"]`).element as HTMLInputElement
const disabledAll = (sel: string) => w!.findAll(sel).every(b => b.attributes('disabled') !== undefined)
/** 按一下 Shift+K(焦点在哪由 document.activeElement 定) */
function shiftK(): KeyboardEvent {
  const e = new KeyboardEvent('keydown', { key: 'K', code: 'KeyK', shiftKey: true, bubbles: true, cancelable: true })
  onPeaksKey(e)
  return e
}

describe('DisplaySettings', () => {
  beforeEach(() => { setActivePinia(createPinia()); localStorage.clear(); document.body.innerHTML = '' })
  afterEach(() => { w?.unmount(); w = null; tipLang.value = 'en' })

  it('annotate: only peaks can be clicked; every other row is gray and says why', async () => {
    useViewStore().openSymbol('AAPL')
    await mountOpen()
    expect(input('ref-peaks').disabled).toBe(false)
    expect(disabledAll('[data-testid="level-control"] button')).toBe(true)
    expect(disabledAll('[data-testid="display-row-band-zoom"] button')).toBe(true)
    expect(input('panel-toggle-topology').disabled).toBe(true)
    expect([input('panel-toggle-slider').checked, input('panel-toggle-slider').disabled]).toEqual([true, true])
    for (const row of ['level', 'nodes', 'band-zoom', 'topology']) {
      expect(w!.get(`[data-testid="display-row-${row}"] .key`).attributes('title'))
        .toBe('only in compare / app / scan: annotate draws no app output')
    }
    tipLang.value = 'zh'
    await flushPromises()
    expect(w!.get('[data-testid="display-row-level"] .key').attributes('title'))
      .toBe('只在 compare / app / scan 下可用：annotate 不画 app 的输出')
    // annotate 下按钮上不写档位
    expect(w!.find('[data-testid="display-summary-tail"]').exists()).toBe(false)
  })

  it('app (scan block): peaks gray; level, nodes, band_zoom, topology, slider can be clicked', async () => {
    const view = useViewStore()
    view.loadScanFile(scanOf(['AAPL']))
    await mountOpen()
    expect(input('ref-peaks').disabled).toBe(true)
    expect(w!.get('[data-testid="ref-group"] label').classes()).toContain('off')
    expect(w!.get('[data-testid="ref-group"] label').attributes('title')).toBe('only in annotate / compare, with a symbol open')
    expect(w!.findAll('[data-testid="level-control"] button').some(b => b.attributes('disabled') !== undefined)).toBe(false)
    expect(input('panel-toggle-topology').disabled).toBe(false)
    expect(input('panel-toggle-slider').disabled).toBe(false)
    expect(w!.findAll('[data-testid="display-node"]').length).toBe(view.effectivePattern!.topology.nodes.length)
    expect(w!.get('[data-testid="display-summary-tail"]').text()).toBe('in_hit')
  })

  it('nodes: the popover and the topology panel flip the same switch; the button counts hidden ones', async () => {
    const view = useViewStore()
    view.loadScanFile(scanOf(['AAPL']))
    await mountOpen()
    const ids = view.effectivePattern!.topology.nodes.map(n => n.node_id)
    const first = w!.get(`[data-testid="display-node"][data-node-id="${ids[0]}"]`)
    await first.setValue(false)
    expect(view.nodeVisible[ids[0]]).toBe(false)
    expect(w!.get('[data-testid="display-summary-tail"]').text()).toBe(`in_hit · nodes ${ids.length - 1}/${ids.length}`)
    view.toggleNode(ids[1])                       // 拓扑面板里点节点调的是它
    await flushPromises()
    expect((w!.get(`[data-testid="display-node"][data-node-id="${ids[1]}"]`).element as HTMLInputElement).checked).toBe(false)
    expect(w!.get('[data-testid="display-summary-tail"]').text()).toBe(`in_hit · nodes ${ids.length - 2}/${ids.length}`)
  })

  it('compare: slider checked but gray (always shown); level can be clicked', async () => {
    const view = useViewStore()
    view.openSymbol('AAPL')
    view.mode = 'compare'
    await mountOpen()
    expect([input('panel-toggle-slider').checked, input('panel-toggle-slider').disabled]).toEqual([true, true])
    expect(w!.get('[data-testid="display-row-slider"] label').attributes('title'))
      .toBe('the zoom slider below the bars is always shown in annotate / compare')
    expect(disabledAll('[data-testid="level-control"] button')).toBe(false)
    expect(input('ref-peaks').disabled).toBe(false)
  })

  it('closes on Esc, on a press outside, and on clicking display again', async () => {
    await mountOpen()
    const pop = usePopoverStore()
    expect(w!.find('[data-testid="display-popover"]').exists()).toBe(true)
    window.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }))
    await flushPromises()
    expect(w!.find('[data-testid="display-popover"]').exists()).toBe(false)

    await w!.get('[data-testid="display-button"]').trigger('click')
    expect(pop.current).toBe('display')
    // 弹层里面按下不关
    w!.get('[data-testid="display-row-level"]').element.dispatchEvent(new Event('pointerdown', { bubbles: true }))
    expect(pop.current).toBe('display')
    for (const t of ['pointerdown', 'pointerup', 'click']) document.body.dispatchEvent(new Event(t, { bubbles: true, cancelable: true }))
    await new Promise(r => setTimeout(r, 0))
    expect(w!.find('[data-testid="display-popover"]').exists()).toBe(false)

    await w!.get('[data-testid="display-button"]').trigger('click')
    await w!.get('[data-testid="display-button"]').trigger('click')
    expect(w!.find('[data-testid="display-popover"]').exists()).toBe(false)
  })

  it('the button and the popover carry data-feedback-keep (the answer panel stays open)', async () => {
    await mountOpen()
    expect(w!.get('[data-testid="display-button"]').attributes()).toHaveProperty('data-feedback-keep')
    expect(w!.get('[data-testid="display-popover"]').attributes()).toHaveProperty('data-feedback-keep')
  })
})

describe('Shift+K', () => {
  beforeEach(() => { setActivePinia(createPinia()); localStorage.clear(); document.body.innerHTML = '' })

  it('turns peaks on / off in annotate and compare with a symbol open', async () => {
    const view = useViewStore()
    const refs = useRefLayerStore()
    view.openSymbol('AAPL')
    expect(shiftK().defaultPrevented).toBe(true)
    await flushPromises()
    expect(refs.peaks).toBe(true)
    view.mode = 'compare'
    shiftK()
    expect(refs.peaks).toBe(false)
  })

  it('does nothing while typing in an input, nor in app', () => {
    const view = useViewStore()
    const refs = useRefLayerStore()
    view.openSymbol('AAPL')
    const box = document.createElement('textarea')
    document.body.appendChild(box)
    box.focus()
    expect(shiftK().defaultPrevented).toBe(false)
    expect(refs.peaks).toBe(false)
    box.blur()
    view.loadScanFile(scanOf(['AAPL']))
    expect(shiftK().defaultPrevented).toBe(false)
    expect(refs.peaks).toBe(false)
  })

  it('needs Shift and no other modifier; auto-repeat is ignored', () => {
    const view = useViewStore()
    const refs = useRefLayerStore()
    view.openSymbol('AAPL')
    for (const init of [{ shiftKey: false }, { shiftKey: true, ctrlKey: true }, { shiftKey: true, repeat: true }]) {
      onPeaksKey(new KeyboardEvent('keydown', { key: 'K', code: 'KeyK', ...init }))
    }
    expect(refs.peaks).toBe(false)
  })
})
