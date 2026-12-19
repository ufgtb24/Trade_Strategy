// 定义面板(src/components/DefinitionPanel.vue;规格 .scratch/def-nearby-gray-disabled/spec.md 第一节,D1～D3)与它的几何
// (src/components/definitionPanel.ts):默认贴在锚的右边、放不下到左边,整块在窗口里;写名字与定义全文(多行照原样),
// 写到别的特征的名字照 selection 页的只读显示画线(有定义实线、没定义虚线)、退出的字划掉,只看不点;没定义写 no def。
// 可写的(原话里的引用打开的,第三节、D12):已有定义只读带 ✎、点了才改;没定义的直接一格可写;离开就写给取得焦点时的
// 那个特征(还没有记录的 fid 为 null),一样的、只有空白的不写;Esc 放弃、焦点还回去;正写着换了特征、面板关掉都先写;格里按键不往外传;
// 按下面板不取焦点(格除外);× 发 close。
// 在「[」特征列表里怎么跟着选中的那一条、拖开之后怎么留,见 tests/components.lines-editor-hints.spec.ts;原话里的 `def`
// 怎么开关、跟着光标换,见 tests/components.lines-editor-def.spec.ts。
import { describe, it, expect, afterEach } from 'vitest'
import { mount, type VueWrapper } from '@vue/test-utils'
import DefinitionPanel from '../src/components/DefinitionPanel.vue'
import { fixedPx } from '../src/components/textScale'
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
    expect([el.style.left, el.style.top]).toEqual([fixedPx(104), fixedPx(10)])
    expect(w!.get('[data-testid="d-drag"]').attributes('title')).toMatch(/^the 定义 of this 特征, in full\. Drag here/)
  })
  it('只读的(列表里的):没有 ✎、×、可写的格', () => {
    mountPanel(FEATURES[1])
    expect(w!.attributes('data-writable')).toBe('false')
    expect(['d-edit', 'd-close', 'd-input'].map(t => w!.find(`[data-testid="${t}"]`).exists())).toEqual([false, false, false])
  })
})

describe('DefinitionPanel · 可写(原话里的引用打开的)', () => {
  let w: VueWrapper | null = null
  afterEach(() => { w?.unmount(); w = null })
  const LONG: AnnFeature = { id: 'w-1', name: '派发', definition: '机构在高位卖出离场\n1. 放量滞涨' }
  const NODEF: AnnFeature = { id: 'w-3', name: '缩量横盘' }
  const mountW = (feature: AnnFeature | null, name = feature?.name ?? '刚标的说法') => {
    w = mount(DefinitionPanel, { props: { name, feature, features: [LONG, NODEF], anchor: { left: 0, right: 100, top: 10 }, tid: 'd',
                                          writable: true },
                                 attachTo: document.body })
    return w
  }
  const writes = () => (w!.emitted('write') ?? []) as [string, string | null, string][]
  it('已有定义:只读显示全文,带 ✎、没有可写的格;点 ✎ 变成带着原来定义的一格,取得焦点', async () => {
    mountW(LONG)
    expect(w!.get('[data-testid="d-text"]').element.textContent).toBe(LONG.definition)
    expect(w!.find('[data-testid="d-input"]').exists()).toBe(false)
    await w!.get('[data-testid="d-edit"]').trigger('click')
    const area = w!.get('[data-testid="d-input"]')
    expect((area.element as HTMLTextAreaElement).value).toBe(LONG.definition)
    expect(document.activeElement).toBe(area.element)
    expect(w!.find('[data-testid="d-edit"]').exists()).toBe(false)
  })
  it('有记录没定义、还没有特征记录:直接是空着的一格,占位提示同 features 页;悬停写离开就存、新的写下就建', () => {
    mountW(NODEF)
    const a = w!.get('[data-testid="d-input"]')
    expect([(a.element as HTMLTextAreaElement).value, a.attributes('placeholder')]).toEqual(['', 'gloss fixed · items add / delete · no reword'])
    expect(a.attributes('title')).toMatch(/saved when you leave this box, whether or not the record is saved/)
    expect(w!.find('[data-testid="d-none"]').exists()).toBe(false)
    w!.unmount()
    mountW(null)
    expect(w!.get('[data-testid="d-input"]').attributes('title')).toMatch(/no 特征 has this name yet: leaving this box with a 定义 written makes it/)
  })
  it('离开那一格就写:写给取得焦点时的那个特征(还没有记录的 fid 为 null);和原来一样的、只有空白的不写', async () => {
    mountW(null)
    const a = w!.get('[data-testid="d-input"]')
    await a.trigger('focus')
    await a.setValue('  ')
    await a.trigger('blur')
    expect(writes()).toEqual([])
    await a.trigger('focus')
    await a.setValue('第一行\n第二行')
    await a.trigger('blur')
    expect(writes()).toEqual([['刚标的说法', null, '第一行\n第二行']])
    w!.unmount()
    mountW(NODEF)
    const b = w!.get('[data-testid="d-input"]')
    await b.trigger('focus')
    await b.setValue('跌势停下来')
    await b.trigger('blur')
    expect(writes()).toEqual([['缩量横盘', 'w-3', '跌势停下来']])
  })
  it('格里 Esc:放弃这次改动(格里回到原来的),不写,焦点还给进这一格之前的地方;Enter 不拦;格里的按键不往外传', async () => {
    const line = document.createElement('textarea')
    document.body.appendChild(line)
    line.focus()
    mountW(LONG)
    let outside = 0
    w!.element.parentElement!.addEventListener('keydown', () => { outside += 1 })
    await w!.get('[data-testid="d-edit"]').trigger('click')
    const a = w!.get('[data-testid="d-input"]')
    await a.setValue(LONG.definition + '\n2. 加一条')
    const enter = new KeyboardEvent('keydown', { key: 'Enter', bubbles: true, cancelable: true })
    a.element.dispatchEvent(enter)
    expect(enter.defaultPrevented).toBe(false)
    await a.trigger('keydown', { key: 'Escape' })
    expect(writes()).toEqual([])
    expect(w!.find('[data-testid="d-input"]').exists()).toBe(false)
    expect(w!.get('[data-testid="d-text"]').element.textContent).toBe(LONG.definition)
    expect(outside).toBe(0)
    expect(document.activeElement).toBe(line)
    line.remove()
  })
  it('正写着时换了特征:先写给原来那个;面板关掉时正写着的同样先写', async () => {
    mountW(NODEF)
    const a = w!.get('[data-testid="d-input"]')
    await a.trigger('focus')
    await a.setValue('跌势停下来')
    await w!.setProps({ name: '派发', feature: LONG })
    expect(writes()).toEqual([['缩量横盘', 'w-3', '跌势停下来']])
    expect(w!.find('[data-testid="d-input"]').exists()).toBe(false)
    w!.unmount()
    mountW(null)
    const b = w!.get('[data-testid="d-input"]')
    await b.trigger('focus')
    await b.setValue('新写的')
    const closing = w!
    closing.unmount()
    w = null
    expect(closing.emitted('write')).toEqual([['刚标的说法', null, '新写的']])
  })
  it('按下面板不取得焦点,写定义的格除外;× 发 close', async () => {
    mountW(NODEF)
    // Vue 不让一个事件触发在它发生之后才挂上的监听(按毫秒比):挂完隔一会儿再按,免得和挂载落在同一毫秒
    await new Promise(r => setTimeout(r, 5))
    const down = (el: Element) => { const e = new MouseEvent('mousedown', { bubbles: true, cancelable: true }); el.dispatchEvent(e); return e.defaultPrevented }
    expect([down(w!.get('[data-testid="d-name"]').element), down(w!.get('[data-testid="d-close"]').element),
            down(w!.get('[data-testid="d-input"]').element)]).toEqual([true, true, false])
    await w!.get('[data-testid="d-close"]').trigger('click')
    expect(w!.emitted('close')).toHaveLength(1)
  })
})
