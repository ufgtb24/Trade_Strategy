// 左右栏里的字单独放大(src/components/textScale.ts、stores/panels.ts):滚轮怎么改比例、夹在哪、记在哪;按着 Ctrl 才拦。
// 真几何(栏宽、图的宽高不变,折行,浮层的位置)在 e2e/text-scale.spec.ts。
import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import { nextTick } from 'vue'
import { TEXT_SCALE_MAX, normalizeTextScale, onTextWheel, textScaleStyle } from '../src/components/textScale'
import { isOnScrollbar } from '../src/components/feedbackPanel'
import { usePanelsStore } from '../src/stores/panels'

const KEY = 'path2_web_ui.panels.v1'
const wheel = (deltaY: number, o: WheelEventInit = { ctrlKey: true }) => {
  const e = new WheelEvent('wheel', { deltaY, cancelable: true, ...o })
  // jsdom 的 WheelEvent 可能不收 ctrlKey / shiftKey
  for (const k of ['ctrlKey', 'shiftKey'] as const) if (e[k] !== !!o[k]) Object.defineProperty(e, k, { value: !!o[k] })
  return e
}

describe('onTextWheel', () => {
  let scale = 1
  const turn = (e: WheelEvent) => onTextWheel(e, scale, v => { scale = v })
  beforeEach(() => { scale = 1 })

  it('往上滚一格放大一格,往下缩小;累加不留误差,正好滚回 1;两头停住', () => {
    const seen: number[] = []
    for (let i = 0; i < 12; i++) { turn(wheel(-100)); seen.push(scale) }
    expect(seen.slice(0, 4)).toEqual([1.1, 1.2, 1.3, 1.4])
    expect(scale).toBe(TEXT_SCALE_MAX)
    for (let i = 0; i < 12; i++) turn(wheel(100))
    expect(scale).toBe(1)
  })
  it('只认按着 Ctrl 的:拦下浏览器的整页缩放(到头了也拦);不按 Ctrl、带 Shift 的放行', () => {
    const atMin = wheel(100)
    turn(atMin)
    expect([scale, atMin.defaultPrevented]).toEqual([1, true])
    for (const o of [{}, { ctrlKey: true, shiftKey: true }]) {
      const e = wheel(-100, o)
      turn(e)
      expect([scale, e.defaultPrevented]).toEqual([1, false])
    }
  })
  it('比例变了之后发一次 resize(栏里的浮层、文本区照它重量);没变不发', async () => {
    const onResize = vi.fn()
    window.addEventListener('resize', onResize)
    turn(wheel(100))
    await nextTick()
    expect(onResize).not.toHaveBeenCalled()
    turn(wheel(-100))
    await nextTick()
    expect(onResize).toHaveBeenCalledTimes(1)
    window.removeEventListener('resize', onResize)
  })
})

describe('比例的取值与样式', () => {
  it('坏值按 1;夹进范围、取整到一格', () => {
    for (const bad of [undefined, null, 'x', NaN, Infinity]) expect(normalizeTextScale(bad)).toBe(1)
    expect([0.5, 1.26, 9].map(normalizeTextScale)).toEqual([1, 1.3, TEXT_SCALE_MAX])
  })
  it('没放大时不写任何样式', () => {
    expect(textScaleStyle(1)).toEqual({})
    expect(textScaleStyle(1.2)).toEqual({ zoom: '1.2', '--text-scale': '1.2' })
  })
})

describe('记在 stores/panels.ts', () => {
  beforeEach(() => { localStorage.clear(); setActivePinia(createPinia()) })
  afterEach(() => localStorage.clear())
  it('两栏各一份,刷新后还在;左栏回到 1 时清掉拖出去的那一段', async () => {
    const p = usePanelsStore()
    p.setLeftScale(1.3); p.rightScale = 1.5; p.leftWide = 290
    await nextTick()
    setActivePinia(createPinia())
    const q = usePanelsStore()
    expect([q.leftScale, q.rightScale, q.leftWide]).toEqual([1.3, 1.5, 290])
    q.setLeftScale(1)
    await nextTick()
    expect(JSON.parse(localStorage.getItem(KEY)!)).toMatchObject({ leftScale: 1, leftWide: null, rightScale: 1.5 })
  })
})

describe('isOnScrollbar:在放大的栏里', () => {
  // 放大 1.5 倍的盒子:栏内 200 × 100、竖滚动条 10,画出来 300 × 150、滚动条 15
  const r = { left: 0, top: 0, right: 300, bottom: 150 }
  const el = { clientLeft: 0, clientTop: 0, clientWidth: 190, clientHeight: 100, currentCSSZoom: 1.5 }
  it('内容区的右边一截不当成滚动条;滚动条照认', () => {
    expect(isOnScrollbar(r, el, 250, 50)).toBe(false)
    expect(isOnScrollbar(r, el, 290, 50)).toBe(true)
  })
})
