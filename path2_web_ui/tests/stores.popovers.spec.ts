/**
 * 弹层共用的开关规矩(src/stores/popovers.ts):一次只开一个(点另一个的开关一下切过去)、Esc 只关弹层不往下走、
 * 点外面收回(默认吞掉这一下,passThrough 的照常落到下面)、点弹层里面和开关不算点外面。用两个假弹层 a、b 测,不依赖哪个组件。
 */
import { describe, it, expect, beforeEach, afterEach } from 'vitest'
import { setActivePinia, createPinia } from 'pinia'
import { installPopoverGuards, usePopoverStore } from '../src/stores/popovers'

installPopoverGuards()   // 先于下面各例自己挂的监听(应用里同样是启动时最先挂)

function el(id: string): HTMLElement {
  const d = document.createElement('div')
  d.id = id
  document.body.appendChild(d)
  return d
}
/** 一次完整的点击:按下、松开、点击,都从 target 派发、会冒泡 */
function press(target: Element): void {
  for (const type of ['pointerdown', 'mousedown', 'pointerup', 'mouseup', 'click']) {
    target.dispatchEvent(new Event(type, { bubbles: true, cancelable: true }))
  }
}

describe('popovers: shared open / close rules', () => {
  let rootA: HTMLElement, openerA: HTMLElement, rootB: HTMLElement, openerB: HTMLElement, outside: HTMLElement
  let offs: (() => void)[] = []

  beforeEach(async () => {
    setActivePinia(createPinia())
    await new Promise(r => setTimeout(r, 0))   // 上一例吞掉的那一下收尾
    document.body.innerHTML = ''
    rootA = el('root-a'); openerA = el('opener-a'); rootB = el('root-b'); openerB = el('opener-b'); outside = el('outside')
    const pop = usePopoverStore()
    offs = [
      pop.register({ key: 'a', root: () => rootA, opener: () => openerA }),
      pop.register({ key: 'b', root: () => rootB, opener: () => openerB, passThrough: true }),
    ]
  })
  afterEach(() => { offs.forEach(f => f()) })

  it('only one is open at a time: opening b closes a', () => {
    const pop = usePopoverStore()
    pop.open('a')
    expect(pop.isOpen('a')).toBe(true)
    pop.open('b')
    expect(pop.isOpen('a')).toBe(false)
    expect(pop.current).toBe('b')
  })

  it('toggle closes the open one; close(key) leaves another open one alone', () => {
    const pop = usePopoverStore()
    pop.toggle('a')
    expect(pop.current).toBe('a')
    pop.close('b')
    expect(pop.current).toBe('a')
    pop.toggle('a')
    expect(pop.current).toBeNull()
  })

  it('Esc closes only the popover: listeners further down the Esc chain never see it', () => {
    const pop = usePopoverStore()
    const seen: string[] = []
    const capture = () => seen.push('capture')   // 作答面板这类:打开时才挂在 window 捕获阶段
    const bubble = () => seen.push('bubble')     // 图上的 Esc(熄工具、退选中)在 window 冒泡阶段
    window.addEventListener('keydown', capture, true)
    window.addEventListener('keydown', bubble)
    try {
      pop.open('a')
      outside.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true, cancelable: true }))
      expect(pop.current).toBeNull()
      expect(seen).toEqual([])
      // 没有弹层开着时 Esc 照常往下走
      outside.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true, cancelable: true }))
      expect(seen).toEqual(['capture', 'bubble'])
    } finally {
      window.removeEventListener('keydown', capture, true)
      window.removeEventListener('keydown', bubble)
    }
  })

  it('Esc while composing (IME) is left alone', () => {
    const pop = usePopoverStore()
    pop.open('a')
    outside.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', isComposing: true, bubbles: true }))
    expect(pop.current).toBe('a')
  })

  it('a press outside closes it and, by default, the press never reaches what is below', () => {
    const pop = usePopoverStore()
    const got: string[] = []
    for (const t of ['pointerdown', 'mousedown', 'pointerup', 'mouseup', 'click']) outside.addEventListener(t, () => got.push(t))
    pop.open('a')
    press(outside)
    expect(pop.current).toBeNull()
    expect(got).toEqual([])
  })

  it('passThrough: the press that closes it still lands on what is below', () => {
    const pop = usePopoverStore()
    const got: string[] = []
    for (const t of ['pointerdown', 'click']) outside.addEventListener(t, () => got.push(t))
    pop.open('b')
    press(outside)
    expect(pop.current).toBeNull()
    expect(got).toEqual(['pointerdown', 'click'])
  })

  it("with a open, clicking b's opener closes a and the click lands on b's opener (one click switches)", () => {
    const pop = usePopoverStore()
    openerB.addEventListener('click', () => pop.toggle('b'))
    pop.open('a')
    press(openerB)
    expect(pop.current).toBe('b')
  })

  it('presses inside the popover or on its opener are not outside', () => {
    const pop = usePopoverStore()
    const inner = document.createElement('button')
    rootA.appendChild(inner)
    let clicks = 0
    inner.addEventListener('click', () => clicks++)
    pop.open('a')
    press(inner)
    press(openerA)
    expect(pop.current).toBe('a')
    expect(clicks).toBe(1)
  })

  it('a click from the keyboard (detail 0) is never swallowed, even right after a swallowed press', () => {
    const pop = usePopoverStore()
    pop.open('a')
    outside.dispatchEvent(new Event('pointerdown', { bubbles: true, cancelable: true }))
    let clicks = 0
    outside.addEventListener('click', () => clicks++)
    outside.dispatchEvent(new MouseEvent('click', { bubbles: true, detail: 0 }))
    expect(clicks).toBe(1)
    outside.dispatchEvent(new MouseEvent('click', { bubbles: true, detail: 1 }))
    expect(clicks).toBe(1)
  })

  it('after a swallowed press, the next click goes through', async () => {
    const pop = usePopoverStore()
    pop.open('a')
    press(outside)
    await new Promise(r => setTimeout(r, 0))
    let clicks = 0
    outside.addEventListener('click', () => clicks++)
    outside.dispatchEvent(new Event('click', { bubbles: true }))
    expect(clicks).toBe(1)
  })

  it('unregistering the open popover closes it', () => {
    const pop = usePopoverStore()
    pop.open('a')
    offs[0]()
    expect(pop.current).toBeNull()
  })
})
