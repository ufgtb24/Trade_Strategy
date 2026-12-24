// 反馈作答面板的 Esc 逐层退(annotate/escLayers.ts):先后固定(提示在上、def 打开的面板其次、再是对照窗、等你拖一段、亮着的画图工具在最下),
// 和谁先叠上无关;
// 一层自己收起时撤下、不调它的退法;面板关了全部退掉;不属于面板的对照窗(shared)开着时照先后退它,面板关了不碰它。
import { describe, it, expect, vi } from 'vitest'
import { ESC_LAYERS, createEscLayers } from '../src/annotate/escLayers'

describe('createEscLayers', () => {
  it('先后固定:提示在上、def 打开的面板其次、再是对照窗、等你拖一段,亮着的画图工具在最下', () => {
    expect(ESC_LAYERS).toEqual(['hints', 'def', 'peek', 'await_drag', 'tool'])
  })
  it('def 打开的面板:排在提示之下、对照窗之上', () => {
    let open = true
    const exits: string[] = []
    const peek = { layer: 'peek' as const, held: () => open, exit: () => { exits.push('peek'); open = false } }
    const esc = createEscLayers(() => {}, [peek])
    esc.hold('def', () => exits.push('def'))
    esc.hold('hints', () => exits.push('hints'))
    expect(esc.escape()).toBe('hints')
    expect(esc.escape()).toBe('def')
    expect(esc.escape()).toBe('peek')
    expect(exits).toEqual(['hints', 'def', 'peek'])
  })
  it('对照窗(shared):开着时排在提示之下、等拖之上,Esc 调它自己的关法;没开着时不算一层;面板关了不碰它', () => {
    let open = true
    const exits: string[] = []
    const peek = { layer: 'peek' as const, held: () => open, exit: () => { exits.push('peek'); open = false } }
    const esc = createEscLayers(() => {}, [peek])
    esc.hold('await_drag', () => exits.push('await_drag'))
    esc.hold('hints', () => exits.push('hints'))
    expect(esc.escape()).toBe('hints')
    expect(esc.top()).toBe('peek')
    expect(esc.escape()).toBe('peek')
    expect(open).toBe(false)
    expect(esc.top()).toBe('await_drag')
    open = true
    esc.clear()
    expect(exits).toEqual(['hints', 'peek', 'await_drag'])
    expect(open).toBe(true)                                   // 面板关了:对照窗照旧开着
    expect(esc.top()).toBe('peek')
    open = false
    expect(esc.escape()).toBeNull()
  })
  it('构造两层:Esc 先退上面一层(提示),再退下一层(等拖),都退完返回 null(这时关面板)', () => {
    const exits: string[] = []
    const esc = createEscLayers()
    esc.hold('await_drag', () => exits.push('await_drag'))
    esc.hold('hints', () => exits.push('hints'))
    expect(esc.top()).toBe('hints')
    expect(esc.escape()).toBe('hints')
    expect(exits).toEqual(['hints'])
    expect(esc.top()).toBe('await_drag')
    expect(esc.escape()).toBe('await_drag')
    expect(exits).toEqual(['hints', 'await_drag'])
    expect(esc.escape()).toBeNull()
    expect(esc.top()).toBeNull()
  })
  it('叠上去的先后反过来,退的先后不变(按层级,不按谁后叠)', () => {
    const exits: string[] = []
    const esc = createEscLayers()
    esc.hold('hints', () => exits.push('hints'))
    esc.hold('await_drag', () => exits.push('await_drag'))
    expect(esc.escape()).toBe('hints')
    expect(esc.escape()).toBe('await_drag')
    expect(exits).toEqual(['hints', 'await_drag'])
  })
  it('一层自己收起(调撤下函数):不调它的 exit,Esc 直接退到下一层;撤下两次、撤已被换掉的那份都不碰新的', () => {
    const exits: string[] = []
    const esc = createEscLayers()
    esc.hold('await_drag', () => exits.push('await_drag'))
    const release = esc.hold('hints', () => exits.push('hints-1'))
    release()
    release()
    expect(esc.top()).toBe('await_drag')
    const old = esc.hold('hints', () => exits.push('hints-2'))
    esc.hold('hints', () => exits.push('hints-3'))          // 同一层再叠:换成新的 exit
    old()                                                   // 撤旧的那份:新的还在
    expect(esc.escape()).toBe('hints')
    expect(exits).toEqual(['hints-3'])
  })
  it('clear(面板关了):从上到下全部退掉;onChange 在叠上、撤下、退掉之后调', () => {
    const exits: string[] = []
    const changed = vi.fn()
    const esc = createEscLayers(changed)
    esc.hold('await_drag', () => exits.push('await_drag'))
    esc.hold('hints', () => exits.push('hints'))
    expect(changed).toHaveBeenCalledTimes(2)
    esc.clear()
    expect(exits).toEqual(['hints', 'await_drag'])
    expect(esc.top()).toBeNull()
    expect(changed).toHaveBeenCalledTimes(4)
    esc.clear()                                             // 没有层时什么都不做
    expect(changed).toHaveBeenCalledTimes(4)
  })
})
