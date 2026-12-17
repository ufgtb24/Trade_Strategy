/**
 * 显示档位(app 看法下):三选一在图头 display 弹层 layers 一节的 level 一行,先点开弹层。
 */
import { describe, it, expect, beforeEach } from 'vitest'
import { mount } from '@vue/test-utils'
import { setActivePinia, createPinia } from 'pinia'
import ChartArea from '../../src/components/ChartArea.vue'
import { useViewStore } from '../../src/stores/view'

describe('ChartArea – level control', () => {
  beforeEach(() => { setActivePinia(createPinia()); localStorage.clear() })

  async function mountIt() {
    const v = useViewStore()
    v.mode = 'app'
    const wrapper = mount(ChartArea, {
      global: {
        stubs: {
          KlineChart: true,
          DetailSidebar: true,
          TopologyControl: true,
        },
      },
    })
    await wrapper.get('[data-testid="display-button"]').trigger('click')
    return { wrapper, v }
  }
  const levelButtons = (w: Awaited<ReturnType<typeof mountIt>>['wrapper']) =>
    w.get('[data-testid="level-control"]').findAll('button')

  it('renders 3 level options (in_hit / qualified / detected)', async () => {
    const { wrapper } = await mountIt()
    expect(levelButtons(wrapper).map(b => b.text())).toEqual(['in_hit', 'qualified', 'detected'])
  })

  it('defaults to "in_hit" pressed', async () => {
    const { wrapper } = await mountIt()
    const on = levelButtons(wrapper).filter(b => b.classes().includes('on'))
    expect(on.map(b => b.text())).toEqual(['in_hit'])
  })

  it('clicking "detected" updates store.level and moves the pressed state', async () => {
    const { wrapper, v } = await mountIt()
    await levelButtons(wrapper).find(b => b.text() === 'detected')!.trigger('click')
    expect(v.level).toBe('detected')
    const on = levelButtons(wrapper).filter(b => b.classes().includes('on'))
    expect(on.map(b => b.text())).toEqual(['detected'])
  })
})
