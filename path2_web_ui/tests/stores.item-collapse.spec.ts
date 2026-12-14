// 侧栏条目的收起与展开(stores/itemCollapse.ts):
// - 没点过的条目初始:features 页收起、feedback 页展开;点一条翻一下,点回和基线相同时拿掉例外;
// - setAll 定这一页的基线、清掉当前这一份里的例外,别的份(别的 pattern)的例外留着;之后没点过的 id 跟基线走;
// - 记在 localStorage:新开一个 store 读得回来;坏值回落默认;存不了时本页照常用;
// - feedback 页按原子分组时记下的(存的值里没有 by: 'feature')不读,从全部展开起;features 页照读(D30)。
import { describe, it, expect, beforeEach, vi } from 'vitest'
import { setActivePinia, createPinia } from 'pinia'
import { ITEM_COLLAPSE_KEY, useItemCollapseStore } from '../src/stores/itemCollapse'

const fresh = () => { setActivePinia(createPinia()); return useItemCollapseStore() }
const stored = () => JSON.parse(localStorage.getItem(ITEM_COLLAPSE_KEY)!)

beforeEach(() => { localStorage.clear() })

describe('itemCollapse', () => {
  it('初始 features 页收起、feedback 页展开;点一条展开、再点收起,点回基线后不留例外', () => {
    const s = fresh()
    expect(s.isCollapsed('feedback', 'p', 'feature:a')).toBe(false)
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
    s.toggle('feedback', 'p', 'feature:a')
    s.setAll('feedback', 'p', true)
    expect(s.isCollapsed('feedback', 'p', 'feature:a')).toBe(true)
    expect(s.isCollapsed('feedback', 'p', 'feature:new')).toBe(true)
    expect(stored().feedback).toEqual({ collapsed: true, items: {}, by: 'feature' })
    expect(s.isCollapsed('features', '', 'w-1')).toBe(true)
    s.toggle('feedback', 'p', 'feature:a')
    expect(s.isCollapsed('feedback', 'p', 'feature:a')).toBe(false)
    s.setAll('feedback', 'p', false)
    expect(stored().feedback).toEqual({ collapsed: false, items: {}, by: 'feature' })
  })

  it('feedback 各 pattern 的例外分开记:一个 pattern 里点的、按的 all 不清掉另一个 pattern 的例外', () => {
    const s = fresh()
    s.toggle('feedback', 'p', 'line:1')
    s.toggle('feedback', 'q', 'line:1')
    expect(s.isCollapsed('feedback', 'p', 'line:1')).toBe(true)
    s.setAll('feedback', 'p', false)
    expect(s.isCollapsed('feedback', 'p', 'line:1')).toBe(false)
    expect(s.isCollapsed('feedback', 'q', 'line:1')).toBe(true)
    expect(s.isCollapsed('feedback', 'q', 'line:2')).toBe(false)
  })

  it('刷新后读得回来(新开一个 store)', () => {
    const a = fresh()
    a.setAll('features', '', false)
    a.toggle('features', '', 'w-1')
    a.toggle('feedback', 'p', 'feature:a')
    const b = fresh()
    expect(b.isCollapsed('features', '', 'w-1')).toBe(true)
    expect(b.isCollapsed('features', '', 'w-2')).toBe(false)
    expect(b.isCollapsed('feedback', 'p', 'feature:a')).toBe(true)
    expect(b.isCollapsed('feedback', 'p', 'feature:b')).toBe(false)
  })

  it('按原子分组时记下的 feedback 页不读(基线、例外都不要),从全部展开起;features 页照读;下次存时换成新的', () => {
    localStorage.setItem(ITEM_COLLAPSE_KEY, JSON.stringify({
      features: { collapsed: false, items: { '': { 'w-1': true } } },
      feedback: { collapsed: true, items: { p: { 'atom:a': true, 'i-pc-1': true, 'f-pc-2/1': false } } },
    }))
    const s = fresh()
    for (const id of ['atom:a', 'feature:a', 'i-pc-1', 'f-pc-2/1', 'f-pc-9/1']) expect(s.isCollapsed('feedback', 'p', id)).toBe(false)
    expect(s.isCollapsed('features', '', 'w-1')).toBe(true)
    expect(s.isCollapsed('features', '', 'w-2')).toBe(false)
    s.toggle('features', '', 'w-2')
    expect(stored().feedback).toEqual({ collapsed: false, items: {}, by: 'feature' })
    expect(stored().features).toEqual({ collapsed: false, items: { '': { 'w-1': true, 'w-2': true } } })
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
    expect(s.isCollapsed('feedback', 'p', 'x')).toBe(false)
    localStorage.setItem(ITEM_COLLAPSE_KEY, JSON.stringify({ feedback: { by: 'feature', collapsed: 'no', items: { p: { y: true } } } }))
    expect(fresh().isCollapsed('feedback', 'p', 'x')).toBe(false)
    expect(fresh().isCollapsed('feedback', 'p', 'y')).toBe(true)
  })

  it('存不了(localStorage 抛错)时本页照常用', () => {
    const s = fresh()
    const spy = vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => { throw new Error('quota') })
    try {
      s.toggle('features', '', 'w-1')
      s.setAll('feedback', 'p', true)
      expect(s.isCollapsed('features', '', 'w-1')).toBe(false)
      expect(s.isCollapsed('feedback', 'p', 'x')).toBe(true)
    } finally { spy.mockRestore() }
  })
})
