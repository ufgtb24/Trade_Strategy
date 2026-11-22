// 反馈作答面板与 feedback 工具的纯函数:面板开着时按键归不归面板(含输入法组字)、焦点在面板里时的按键守卫、
// Esc 逐层退、按下处是不是滚动条、面板默认落点与拖动时留在视口里、拖选竖带的左右。
import { describe, it, expect } from 'vitest'
import { vi } from 'vitest'
import {
  ESC_LAYERS, NOTE_MAX_H, PANEL_BAR_GAP, PANEL_GAP, clampToViewport, createEscLayers, isComposingKey,
  keepsKeyInPanel, noteHeight, onScrollbar, panelKeyAction, placePanel, rangeBandPx, selectedBandPx, typesText,
  type PanelAnchor,
} from '../src/components/feedbackPanel'

describe('panelKeyAction', () => {
  it('Enter 保存、Esc 退一层(没有叠着的层就关面板)', () => {
    expect(panelKeyAction({ key: 'Enter' })).toBe('save')
    expect(panelKeyAction({ key: 'Escape' })).toBe('esc')
  })
  it('Shift+Enter 不截(note 里是换行);Shift+Esc 照关', () => {
    expect(panelKeyAction({ key: 'Enter', shiftKey: true })).toBeNull()
    expect(panelKeyAction({ key: 'Escape', shiftKey: true })).toBe('esc')
  })

  it('按住 Enter 的自动重复:截下不做事(ignore),不保存;Shift+Enter 的重复照旧不截;Esc 的重复照关', () => {
    expect(panelKeyAction({ key: 'Enter', repeat: true })).toBe('ignore')
    expect(panelKeyAction({ key: 'Enter', repeat: false })).toBe('save')
    expect(panelKeyAction({ key: 'Enter', repeat: true, shiftKey: true })).toBeNull()
    expect(panelKeyAction({ key: 'Escape', repeat: true })).toBe('esc')
    expect(panelKeyAction({ key: 'Enter', repeat: true, isComposing: true })).toBeNull()
    expect(panelKeyAction({ key: 'Enter', repeat: true, ctrlKey: true })).toBeNull()
    expect(panelKeyAction({ key: 'Enter', repeat: true }, true)).toBeNull()      // 焦点在面板外的输入框里
  })

  it('输入法组字中一律不截:isComposing,或 keyCode 229(Enter 是上屏、Esc 是取消组字)', () => {
    expect(panelKeyAction({ key: 'Enter', isComposing: true })).toBeNull()
    expect(panelKeyAction({ key: 'Escape', isComposing: true })).toBeNull()
    expect(panelKeyAction({ key: 'Enter', keyCode: 229 })).toBeNull()
    expect(panelKeyAction({ key: 'Process', keyCode: 229 })).toBeNull()
    expect(panelKeyAction({ key: 'Escape', keyCode: 229 })).toBeNull()
    expect(isComposingKey({ isComposing: false, keyCode: 13 })).toBe(false)
    expect(isComposingKey({ keyCode: 229 })).toBe(true)
  })

  it('←/→ 与别的键不截(照旧在族里走)', () => {
    for (const key of ['ArrowLeft', 'ArrowRight', 'ArrowUp', 'Delete', 'a', 'Tab', ' ']) {
      expect(panelKeyAction({ key })).toBeNull()
    }
  })

  it('带 Ctrl / Meta / Alt 的不截;焦点在面板外的输入框里不截', () => {
    expect(panelKeyAction({ key: 'Enter', ctrlKey: true })).toBeNull()
    expect(panelKeyAction({ key: 'Enter', metaKey: true })).toBeNull()
    expect(panelKeyAction({ key: 'Escape', altKey: true })).toBeNull()
    expect(panelKeyAction({ key: 'Enter' }, true)).toBeNull()
    expect(panelKeyAction({ key: 'Escape' }, true)).toBeNull()
  })
})

describe('placePanel', () => {
  // 图表区左右 200..1200,显示栏上沿 600;面板 300×200
  const SIZE = { w: 300, h: 200 }
  const a = (band: PanelAnchor['band'], extra: Partial<PanelAnchor> = {}): PanelAnchor =>
    ({ band, bottom: 600, left: 200, right: 1200, ...extra })
  const Y = 600 - PANEL_BAR_GAP - 200

  it('横向:靠在竖带右边,不压竖带;纵向:底边贴住显示栏上沿(留一点空)', () => {
    const p = placePanel(a({ left: 400, right: 420 }), SIZE)
    expect(p).toEqual({ x: 420 + PANEL_GAP, y: Y })
    expect(p.y + SIZE.h).toBe(600 - PANEL_BAR_GAP)
  })
  it('右边刚好放得下仍放右边;差一点就翻到竖带左边', () => {
    expect(placePanel(a({ left: 880, right: 892 }), SIZE)).toEqual({ x: 892 + PANEL_GAP, y: Y })      // 900 + 300 = 1200
    expect(placePanel(a({ left: 880, right: 893 }), SIZE)).toEqual({ x: 880 - PANEL_GAP - 300, y: Y })
  })
  it('左边也放不下(竖带太宽):贴住图表区右边,这时压住竖带的一部分', () => {
    expect(placePanel(a({ left: 300, right: 1000 }), SIZE)).toEqual({ x: 1200 - 300, y: Y })
    // 左边刚好放得下:翻到左边
    expect(placePanel(a({ left: 508, right: 1000 }), SIZE)).toEqual({ x: 200, y: Y })
  })
  it('竖带不在图窗里(null):放在左右范围的正中', () => {
    expect(placePanel(a(null), SIZE)).toEqual({ x: (200 + 1200 - 300) / 2, y: Y })
  })
  it('图表区比面板还窄:贴住左边界,不越出左边', () => {
    expect(placePanel(a(null, { left: 200, right: 400 }), SIZE)).toEqual({ x: 200, y: Y })
    expect(placePanel(a({ left: 250, right: 260 }, { left: 200, right: 400 }), SIZE)).toEqual({ x: 200, y: Y })
  })
  it('上边放不下(主图太矮):贴住视口上沿', () => {
    expect(placePanel(a(null, { bottom: 150 }), SIZE).y).toBe(0)
  })
  it('gap 可另给', () => {
    expect(placePanel(a({ left: 400, right: 420 }), SIZE, 20).x).toBe(440)
    expect(placePanel(a({ left: 880, right: 900 }), SIZE, 20).x).toBe(880 - 20 - 300)
  })
})

describe('clampToViewport', () => {
  const VP = { w: 1000, h: 800 }
  const SIZE = { w: 300, h: 200 }
  it('整块在视口里:原样', () => {
    expect(clampToViewport({ x: 100, y: 50 }, SIZE, VP)).toEqual({ x: 100, y: 50 })
    expect(clampToViewport({ x: 700, y: 600 }, SIZE, VP)).toEqual({ x: 700, y: 600 })
  })
  it('越出哪边就贴住哪边', () => {
    expect(clampToViewport({ x: -40, y: -10 }, SIZE, VP)).toEqual({ x: 0, y: 0 })
    expect(clampToViewport({ x: 900, y: 750 }, SIZE, VP)).toEqual({ x: 700, y: 600 })
  })
  it('面板比视口还大:贴住左上', () => {
    expect(clampToViewport({ x: 300, y: 300 }, { w: 2000, h: 2000 }, VP)).toEqual({ x: 0, y: 0 })
  })
})

describe('rangeBandPx', () => {
  // 第 i 根 K 线中心在 100 + 10·i(一根宽 10)
  const toPx = (i: number) => 100 + 10 * i
  it('整根 K 线覆盖首尾两根', () => {
    expect(rangeBandPx(2, 5, toPx, 56, 900)).toEqual({ left: 115, width: 40 })
    expect(rangeBandPx(3, 3, toPx, 56, 900)).toEqual({ left: 125, width: 10 })
  })
  it('裁到图区内;整段在图区外为 null', () => {
    expect(rangeBandPx(0, 2, toPx, 100, 900)).toEqual({ left: 100, width: 25 })
    expect(rangeBandPx(0, 2, toPx, 200, 900)).toBeNull()
  })
})

describe('selectedBandPx', () => {
  const toPx = (i: number) => 100 + 10 * i
  it('左右同拖选的竖带;范围都在图区里时两侧都不算被裁', () => {
    expect(selectedBandPx(2, 5, toPx, 56, 900)).toEqual({ left: 115, width: 40, cutLeft: false, cutRight: false })
    expect(selectedBandPx(3, 3, toPx, 56, 900)).toEqual({ left: 125, width: 10, cutLeft: false, cutRight: false })
  })
  it('伸出图区的那一侧标成被裁(那一侧不画边线);整段在图区外为 null', () => {
    expect(selectedBandPx(0, 2, toPx, 100, 900)).toEqual({ left: 100, width: 25, cutLeft: true, cutRight: false })
    expect(selectedBandPx(2, 5, toPx, 56, 140)).toEqual({ left: 115, width: 25, cutLeft: false, cutRight: true })
    expect(selectedBandPx(0, 9, toPx, 120, 140)).toEqual({ left: 120, width: 20, cutLeft: true, cutRight: true })
    expect(selectedBandPx(0, 2, toPx, 200, 900)).toBeNull()
    expect(selectedBandPx(0, 2, () => NaN, 56, 900)).toBeNull()        // 图还没有 x 轴:换不出像素
  })
})

describe('noteHeight', () => {
  it('内容高加边框,到上限为止', () => {
    expect(noteHeight(19, 2)).toBe(21)
    expect(noteHeight(57, 2)).toBe(59)
    expect(noteHeight(1000, 2)).toBe(NOTE_MAX_H)
    expect(noteHeight(1000, 2, 80)).toBe(80)
  })
})

describe('keepsKeyInPanel(焦点在面板里时挡不挡在面板里)', () => {
  it('挡:会删框或反馈、换股、点亮工具、走动、复制、收栏的键,打字的键,空格', () => {
    for (const key of ['Delete', 'Backspace', 'PageUp', 'PageDown', 'F', 'B', 'C', 'L', 'R', 'f',
                       'ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown', ' ', 'Tab', 'Home', 'End']) {
      expect(keepsKeyInPanel({ key })).toBe(true)
    }
  })
  it('放:只按修饰键本身(按住 Ctrl 锁十字线等要知道它按着)', () => {
    for (const key of ['Shift', 'Control', 'Alt', 'Meta', 'AltGraph', 'CapsLock']) {
      expect(keepsKeyInPanel({ key })).toBe(false)
    }
  })
})

describe('typesText(空格在这里是不是打字)', () => {
  it('多行文本区、可编辑区、文字类输入框:是', () => {
    expect(typesText({ tagName: 'TEXTAREA' })).toBe(true)
    expect(typesText({ tagName: 'DIV', isContentEditable: true })).toBe(true)
    expect(typesText({ tagName: 'INPUT' })).toBe(true)
    expect(typesText({ tagName: 'INPUT', type: 'text' })).toBe(true)
    expect(typesText({ tagName: 'INPUT', type: 'search' })).toBe(true)
  })
  it('按钮、勾选框、别的元素、没有焦点:不是(空格不做「点一下」)', () => {
    expect(typesText({ tagName: 'BUTTON' })).toBe(false)
    expect(typesText({ tagName: 'INPUT', type: 'checkbox' })).toBe(false)
    expect(typesText({ tagName: 'INPUT', type: 'button' })).toBe(false)
    expect(typesText({ tagName: 'SPAN' })).toBe(false)
    expect(typesText(null)).toBe(false)
  })
})

describe('createEscLayers(Esc 逐层退)', () => {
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

describe('onScrollbar(按下处是不是元素自己的滚动条)', () => {
  // 外框 100..300 × 50..250,边框 1px;内容区宽 183(右边一条 15px 宽的竖滚动条)、高 198(没有横滚动条)
  const R = { left: 100, top: 50, right: 300, bottom: 250 }
  const EL = { clientLeft: 1, clientTop: 1, clientWidth: 183, clientHeight: 198 }
  it('按在右边那条竖滚动条上:是', () => {
    expect(onScrollbar(R, EL, 290, 100)).toBe(true)
    expect(onScrollbar(R, EL, 284, 100)).toBe(true)
  })
  it('按在内容区里、边框上、框外:不是', () => {
    expect(onScrollbar(R, EL, 200, 100)).toBe(false)
    expect(onScrollbar(R, EL, 283, 100)).toBe(false)
    expect(onScrollbar(R, EL, 299.5, 100)).toBe(false)
    expect(onScrollbar(R, EL, 320, 100)).toBe(false)
  })
  it('横滚动条也认;没有滚动条的元素、行内元素(内容区量出来是 0)都不是', () => {
    expect(onScrollbar(R, { ...EL, clientWidth: 198, clientHeight: 183 }, 200, 240)).toBe(true)
    expect(onScrollbar(R, { ...EL, clientWidth: 198 }, 290, 100)).toBe(false)
    expect(onScrollbar(R, { clientLeft: 0, clientTop: 0, clientWidth: 0, clientHeight: 0 }, 200, 100)).toBe(false)
  })
})
