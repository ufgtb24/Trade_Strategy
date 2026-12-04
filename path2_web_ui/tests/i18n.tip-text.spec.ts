// 悬停说明中英两版的地基(src/i18n/tipText.ts):bi 两版必填、tipText 取当前语言且拒收普通字符串、rawTip 标数据、
// biJoin 拼接、setTipLang 只在改值时写 localStorage、读到坏值回落 en。
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { bi, biJoin, rawTip, setTipLang, tipLang, tipText } from '../src/i18n/tipText'

const KEY = 'path2_web_ui.tip_lang.v1'

describe('tipText', () => {
  beforeEach(() => { localStorage.clear(); tipLang.value = 'en' })
  afterEach(() => { tipLang.value = 'en'; localStorage.clear() })

  it('bi:两版都要有,任一为空串即抛错', () => {
    expect(bi('a', '甲')).toEqual({ en: 'a', zh: '甲' })
    expect(() => bi('', '甲')).toThrow()
    expect(() => bi('a', '')).toThrow()
  })

  it('tipText:按当前语言取;null / undefined 为空串;普通字符串抛错', () => {
    const b = bi('close', '关闭')
    expect(tipText(b)).toBe('close')
    tipLang.value = 'zh'
    expect(tipText(b)).toBe('关闭')
    expect(tipText(null)).toBe('')
    expect(tipText(undefined)).toBe('')
    expect(() => tipText('close' as never)).toThrow(/rawTip/)
  })

  it('rawTip:数据原样,null 为空串', () => {
    expect(rawTip('2024-01-02')).toBe('2024-01-02')
    expect(rawTip(null)).toBe('')
    expect(rawTip(undefined)).toBe('')
  })

  it('biJoin:Bi 各取各的语言,字符串两版相同,null 跳过;分隔也可以是 Bi', () => {
    const j = biJoin([bi('a', '甲'), 'X', null, bi('b', '乙')], bi('; ', '；'))
    expect(j).toEqual({ en: 'a; X; b', zh: '甲；X；乙' })
    expect(biJoin(['x', 'y'], '\n')).toEqual({ en: 'x\ny', zh: 'x\ny' })
    expect(biJoin([])).toEqual({ en: '', zh: '' })
  })

  it('setTipLang:只在改值时写 localStorage;建立时不写', () => {
    expect(localStorage.getItem(KEY)).toBeNull()
    setTipLang('en')
    expect(localStorage.getItem(KEY)).toBeNull()
    setTipLang('zh')
    expect([tipLang.value, localStorage.getItem(KEY)]).toEqual(['zh', 'zh'])
    setTipLang('en')
    expect([tipLang.value, localStorage.getItem(KEY)]).toEqual(['en', 'en'])
  })

  it('启动时读 localStorage:zh 读成 zh,坏值与没有值回落 en,读时不写', async () => {
    for (const [stored, want] of [['zh', 'zh'], ['fr', 'en'], [null, 'en']] as const) {
      localStorage.clear()
      if (stored !== null) localStorage.setItem(KEY, stored)
      vi.resetModules()
      const m = await import('../src/i18n/tipText')
      expect(m.tipLang.value).toBe(want)
      expect(localStorage.getItem(KEY)).toBe(stored)
    }
  })
})
