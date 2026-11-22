// 反馈作答面板的 Esc 逐层退(annotate/escLayers.ts):先后固定(提示在上、等你拖一段在下),和谁先叠上无关;
// 一层自己收起时撤下、不调它的退法;面板关了全部退掉。
import { describe, it, expect, vi } from 'vitest'
import { ESC_LAYERS, createEscLayers } from '../src/annotate/escLayers'

describe('createEscLayers', () => {
  it('先后固定:提示在上、等你拖一段在下', () => {
    expect(ESC_LAYERS).toEqual(['hints', 'await_drag'])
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
