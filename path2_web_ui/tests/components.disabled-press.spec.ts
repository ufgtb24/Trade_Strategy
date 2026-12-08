// 点在点不了的按钮上不夺焦点(src/components/disabledPress.ts,App.vue 在 window 捕获阶段挂上;规格
// .scratch/def-nearby-gray-disabled/spec.md 第四节):浏览器对禁用的按钮不派发 mousedown / click,却照样把焦点从原话里
// 拿走;pointerdown 照常派发,取消它的默认动作焦点就留在原处。只管禁用的按钮(连同按钮里的字),别的照旧。
import { describe, it, expect, afterEach } from 'vitest'
import { keepFocusOnDisabled } from '../src/components/disabledPress'

afterEach(() => { document.body.innerHTML = '' })

/** 在 target 上派发一次 pointerdown(jsdom 没有 PointerEvent,用同名的普通事件),返回默认动作被取消没有 */
function pressed(target: Element): boolean {
  const e = new Event('pointerdown', { bubbles: true, cancelable: true })
  window.addEventListener('pointerdown', keepFocusOnDisabled, true)
  try { target.dispatchEvent(e) } finally { window.removeEventListener('pointerdown', keepFocusOnDisabled, true) }
  return e.defaultPrevented
}

describe('keepFocusOnDisabled', () => {
  it('按在禁用的按钮上、按钮里的字上:取消默认动作(焦点不动)', () => {
    document.body.innerHTML = '<button disabled id="b"><span id="s">save</span></button>'
    expect(pressed(document.getElementById('b')!)).toBe(true)
    expect(pressed(document.getElementById('s')!)).toBe(true)
  })
  it('能点的按钮、别的元素:照旧', () => {
    document.body.innerHTML = '<button id="b"><span id="s">save</span></button><textarea id="t"></textarea><div id="d"></div>'
    for (const id of ['b', 's', 't', 'd']) expect(pressed(document.getElementById(id)!)).toBe(false)
  })
})
