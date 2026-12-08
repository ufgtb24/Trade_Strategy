// 定义面板(src/components/DefinitionPanel.vue;规格 .scratch/def-nearby-gray-disabled/spec.md 第一节,D1～D3)与它的几何
// (src/components/definitionPanel.ts):默认贴在锚的右边、放不下到左边,整块在窗口里;写名字与定义全文(多行照原样),
// 写到别的特征的名字照 selection 页的只读显示画线(有定义实线、没定义虚线)、退出的字划掉,只看不点;没定义写 no def。
// 在「[」特征列表里怎么跟着选中的那一条、拖开之后怎么留,见 tests/components.lines-editor-hints.spec.ts。
import { describe, it, expect, afterEach } from 'vitest'
import { mount, type VueWrapper } from '@vue/test-utils'
import DefinitionPanel from '../src/components/DefinitionPanel.vue'
import { placeBeside } from '../src/components/definitionPanel'
import type { AnnFeature } from '../src/annotate/model'

describe('placeBeside', () => {
  const vp = { w: 1000, h: 800 }
  const size = { w: 300, h: 200 }
  it('右边放得下:贴在右边,上沿和锚对齐', () => {
    expect(placeBeside({ left: 100, right: 400, top: 50 }, size, vp)).toEqual({ x: 404, y: 50 })
  })
  it('右边放不下:贴在左边', () => {
    expect(placeBeside({ left: 500, right: 900, top: 50 }, size, vp)).toEqual({ x: 196, y: 50 })
  })
  it('两边都放不下:放在空得多的那一边,整块钳进窗口', () => {
    expect(placeBeside({ left: 150, right: 750, top: 50 }, size, vp)).toEqual({ x: 700, y: 50 })
    expect(placeBeside({ left: 250, right: 850, top: 50 }, size, vp)).toEqual({ x: 0, y: 50 })
  })
  it('下面放不下:往上挪,整块在窗口里', () => {
    expect(placeBeside({ left: 100, right: 400, top: 700 }, size, vp)).toEqual({ x: 404, y: 600 })
  })
})

describe('DefinitionPanel', () => {
  let w: VueWrapper | null = null
  afterEach(() => { w?.unmount(); w = null })
  const FEATURES: AnnFeature[] = [
    { id: 'w-1', name: '派发', definition: '机构在高位卖出离场\n都要有:\n  1. 之后没有缩量企稳\n  2. 缩量横盘也不算\n  3. 派发自己不画',
      definition_exits: [{ line: '  2. 缩量横盘也不算', line_nth: 0, text: '缩量横盘', nth: 0 }] },
    { id: 'w-2', name: '缩量企稳', definition: '跌势停下来' },
    { id: 'w-3', name: '缩量横盘' },
  ]
  const mountPanel = (feature: AnnFeature | null, name = feature?.name ?? '新说法') => {
    w = mount(DefinitionPanel, { props: { name, feature, features: FEATURES, anchor: { left: 0, right: 100, top: 10 }, tid: 'd' },
                                 attachTo: document.body })
    return w
  }
  it('定义照原样写全文;写到别的特征的名字画线(有定义实线、没定义虚线),退出的字划掉,它自己的名字不画;都不能点', () => {
    mountPanel(FEATURES[0])
    expect(w!.get('[data-testid="d-name"]').text()).toBe('派发')
    expect(w!.attributes('data-defined')).toBe('true')
    expect(w!.get('[data-testid="d-text"]').element.textContent).toBe(FEATURES[0].definition)
    expect(w!.findAll('[data-testid="d-feature"]').map(x => [x.text(), x.attributes('data-defined'), x.classes().includes('is-def')]))
      .toEqual([['缩量企稳', 'true', true]])
    expect(w!.findAll('[data-testid="d-exit"]').map(x => [x.text(), x.classes()])).toEqual([['缩量横盘', ['ann-exit']]])
    expect(w!.find('.ann-click').exists()).toBe(false)
    expect(w!.find('[data-testid="d-none"]').exists()).toBe(false)
  })
  it('没定义(有记录没写、还没有特征记录的说法)写 no def', () => {
    mountPanel(FEATURES[2])
    expect(w!.attributes('data-defined')).toBe('false')
    expect(w!.get('[data-testid="d-none"]').text()).toBe('no def')
    w!.unmount()
    mountPanel(null, '刚标的说法')
    expect(w!.get('[data-testid="d-name"]').text()).toBe('刚标的说法')
    expect(w!.get('[data-testid="d-none"]').text()).toBe('no def')
  })
  it('默认贴在锚的右边;页头悬停写怎么拖', () => {
    mountPanel(FEATURES[1])
    const el = w!.element as HTMLElement
    expect([el.style.left, el.style.top]).toEqual(['104px', '10px'])
    expect(w!.get('[data-testid="d-drag"]').attributes('title')).toMatch(/^the 定义 of this 特征, in full\. Drag here/)
  })
})
