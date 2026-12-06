// 侧栏条目的收起与展开(stores/itemCollapse.ts):
// - 没点过的条目初始收起;点一条翻一下,点回和基线相同时拿掉例外;
// - setAll 定这一页的基线、清掉当前这一份里的例外,别的份(别的 pattern)的例外留着;之后没点过的 id 跟基线走;
// - 记在 localStorage:新开一个 store 读得回来;坏值回落默认;存不了时本页照常用。
import { describe, it, expect, beforeEach, vi } from 'vitest'
import { setActivePinia, createPinia } from 'pinia'
import { ITEM_COLLAPSE_KEY, useItemCollapseStore } from '../src/stores/itemCollapse'

const fresh = () => { setActivePinia(createPinia()); return useItemCollapseStore() }
const stored = () => JSON.parse(localStorage.getItem(ITEM_COLLAPSE_KEY)!)

beforeEach(() => { localStorage.clear() })

describe('itemCollapse', () => {
  it('初始都收起;点一条展开、再点收起,点回基线后不留例外', () => {
    const s = fresh()
    expect(s.isCollapsed('features', '', 'w-1')).toBe(true)
    s.toggle('features', '', 'w-1')
    expect(s.isCollapsed('features', '', 'w-1')).toBe(false)
    expect(s.isCollapsed('features', '', 'w-2')).toBe(true)
    expect(stored().features).toEqual({ collapsed: true, items: { '': { 'w-1': false } } })
    s.toggle('features', '', 'w-1')
    expect(s.isCollapsed('features', '', 'w-1')).toBe(true)
    expect(stored().features).toEqual({ collapsed: true, items: {} })
  })

  it('setAll:定基线、清掉这一份的例外,新出现的条目跟基线走;两页互不影响', () => {
    const s = fresh()
    s.toggle('feedback', 'p', 'atom:a')
    s.setAll('feedback', 'p', false)
    expect(s.isCollapsed('feedback', 'p', 'atom:a')).toBe(false)
    expect(s.isCollapsed('feedback', 'p', 'atom:new')).toBe(false)
    expect(stored().feedback).toEqual({ collapsed: false, items: {} })
    expect(s.isCollapsed('features', '', 'w-1')).toBe(true)
    s.toggle('feedback', 'p', 'atom:a')
    expect(s.isCollapsed('feedback', 'p', 'atom:a')).toBe(true)
    s.setAll('feedback', 'p', true)
    expect(stored().feedback).toEqual({ collapsed: true, items: {} })
  })

  it('feedback 各 pattern 的例外分开记:一个 pattern 里点的、按的 all 不清掉另一个 pattern 的例外', () => {
    const s = fresh()
    s.toggle('feedback', 'p', 'line:1')
    s.toggle('feedback', 'q', 'line:1')
    expect(s.isCollapsed('feedback', 'p', 'line:1')).toBe(false)
    s.setAll('feedback', 'p', true)
    expect(s.isCollapsed('feedback', 'p', 'line:1')).toBe(true)
    expect(s.isCollapsed('feedback', 'q', 'line:1')).toBe(false)
    expect(s.isCollapsed('feedback', 'q', 'line:2')).toBe(true)
  })

  it('刷新后读得回来(新开一个 store)', () => {
    const a = fresh()
    a.setAll('features', '', false)
    a.toggle('features', '', 'w-1')
    a.toggle('feedback', 'p', 'atom:a')
    const b = fresh()
    expect(b.isCollapsed('features', '', 'w-1')).toBe(true)
    expect(b.isCollapsed('features', '', 'w-2')).toBe(false)
    expect(b.isCollapsed('feedback', 'p', 'atom:a')).toBe(false)
    expect(b.isCollapsed('feedback', 'p', 'atom:b')).toBe(true)
  })

  it('坏值回落默认:不是 JSON、形状不对、例外里不是布尔值的都不算', () => {
    localStorage.setItem(ITEM_COLLAPSE_KEY, '{oops')
    expect(fresh().isCollapsed('features', '', 'w-1')).toBe(true)
    localStorage.setItem(ITEM_COLLAPSE_KEY, JSON.stringify({
      features: { collapsed: 'no', items: { '': { 'w-1': 'x', 'w-2': false }, bad: 3 } }, feedback: 7,
    }))
    const s = fresh()
    expect(s.isCollapsed('features', '', 'w-1')).toBe(true)
    expect(s.isCollapsed('features', '', 'w-2')).toBe(false)
    expect(s.isCollapsed('feedback', 'p', 'x')).toBe(true)
  })

  it('存不了(localStorage 抛错)时本页照常用', () => {
    const s = fresh()
    const spy = vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => { throw new Error('quota') })
    try {
      s.toggle('features', '', 'w-1')
      s.setAll('feedback', 'p', false)
      expect(s.isCollapsed('features', '', 'w-1')).toBe(false)
      expect(s.isCollapsed('feedback', 'p', 'x')).toBe(false)
    } finally { spy.mockRestore() }
  })
})
