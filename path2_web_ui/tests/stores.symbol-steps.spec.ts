// 看过的股票之间后退、前进(stores/symbolSteps.ts、components/symbolStepKeys.ts):标注块里换了股票才算一步,同一只换一段
// 不算;回来时图停在离开时的样子、打开时给的图窗也还在(找图清单认行)、看法不变;后退后开了别的,前进清掉;最多 100 步;
// 扫描块里翻的不算;有没存的先问,不走就什么都不动;快捷键在输入框里不响应(symbol 框里写的就是现在这只时例外)。
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import { nextTick } from 'vue'
import { onSymbolStepKey } from '../src/components/symbolStepKeys'
import { useLeaveDraftStore } from '../src/stores/leaveDraft'
import { MAX_STEPS, useSymbolStepsStore } from '../src/stores/symbolSteps'
import { useViewStore } from '../src/stores/view'

const scan = (symbols: string[]): any => ({
  pattern_ids: ['p1'], per_pattern: { p1: { pattern_spec: {} } },
  results: symbols.map(symbol => ({ symbol, per_pattern: {} })), scan: { name: 's1' },
})
let view: ReturnType<typeof useViewStore>
let steps: ReturnType<typeof useSymbolStepsStore>
/** 假的主图:画着哪只、停在哪;K 线没到时画的还是上一只 */
let chart: { symbol: string | null; zoom: { start: number; end: number } }
const draw = (symbol: string, start: number, end: number) => { chart = { symbol, zoom: { start, end } } }
async function open(s: string, win: { start: string; end: string } | null = null) { view.openSymbol(s, win); await nextTick() }
async function go(dir: 'back' | 'forward') { steps.go(dir); await nextTick() }

beforeEach(() => {
  localStorage.clear()
  setActivePinia(createPinia())
  view = useViewStore()
  steps = useSymbolStepsStore()
  chart = { symbol: null, zoom: { start: 0, end: 100 } }
  steps.readZoomWith(s => (s === chart.symbol ? chart.zoom : null))
})
afterEach(() => { vi.restoreAllMocks(); document.body.innerHTML = '' })

describe('后退、前进', () => {
  it('看过三只,后退两次回到第一只,再前进两次回到第三只;到头了不动', async () => {
    expect([steps.backTo, steps.forwardTo]).toEqual([null, null])
    await open('A'); await open('B'); await open('C')
    expect([steps.backTo, steps.forwardTo]).toEqual(['B', null])
    await go('back'); await go('back')
    expect(view.symbol).toBe('A')
    expect([steps.backTo, steps.forwardTo]).toEqual([null, 'B'])
    await go('back')
    expect(view.symbol).toBe('A')
    await go('forward'); await go('forward')
    expect([view.symbol, steps.backTo, steps.forwardTo]).toEqual(['C', 'B', null])
  })

  it('图停在离开时的样子;打开时给的图窗也还在;换别的开法不带着它', async () => {
    const win = { start: '2024-01-01', end: '2024-03-01' }
    await open('A', win); draw('A', 20, 30)
    await open('B'); draw('B', 40, 60)
    await go('back')
    expect(view.resumeZoom).toEqual({ start: 20, end: 30 })
    expect(view.viewWindow).toEqual(win)
    draw('A', 25, 35)
    await go('forward')
    expect(view.resumeZoom).toEqual({ start: 40, end: 60 })
    draw('B', 40, 60)
    await go('back')
    expect(view.resumeZoom).toEqual({ start: 25, end: 35 })     // 第二次离开时的,不是第一次的
    await open('A')
    expect(view.resumeZoom).toBeNull()
  })

  it('走得快、中间那只的 K 线还没画上:它上次停的地方不丢', async () => {
    await open('A'); draw('A', 1, 2)
    await open('B'); draw('B', 3, 4)
    await open('C'); draw('C', 5, 6)
    await go('back'); await go('back')                          // 图上一直是 C
    await go('forward')
    expect([view.symbol, view.resumeZoom]).toEqual(['B', { start: 3, end: 4 }])
  })

  it('同一只股票换一段不算一步;后退后开了别的,前进清掉', async () => {
    await open('A'); await open('A', { start: '2024-01-01', end: '2024-02-01' })
    expect(steps.backTo).toBeNull()
    await open('B'); await go('back'); await open('A', { start: '2024-05-01', end: '2024-06-01' })
    expect(steps.forwardTo).toBe('B')                            // 还在 A 上,没开别的
    await open('D')
    expect([steps.backTo, steps.forwardTo]).toEqual(['A', null])
  })

  it('看法不变:在 compare 里后退仍在 compare', async () => {
    await open('A'); await open('B')
    view.enterLinked('compare'); await nextTick()
    await go('back')
    expect([view.symbol, view.mode]).toEqual(['A', 'compare'])
  })

  it(`最多记 ${MAX_STEPS} 步,超出丢最早的`, async () => {
    for (let i = 0; i <= MAX_STEPS + 5; i++) await open(`S${i}`)
    let n = 0
    while (steps.backTo) { await go('back'); n++ }
    expect([n, view.symbol]).toEqual([MAX_STEPS, 'S5'])
    while (steps.forwardTo) await go('forward')
    expect(view.symbol).toBe(`S${MAX_STEPS + 5}`)
  })
})

describe('扫描块', () => {
  it('在扫描块里不走、翻过的不算;没选过就回到原来那只,不算一步', async () => {
    await open('A'); await open('B')
    view.loadScanFile(scan(['X', 'Y'])); await nextTick()
    await go('back')
    expect(view.symbol).toBe('X')
    view.enterAnnotate(); await nextTick()
    expect([view.symbol, steps.backTo]).toEqual(['B', 'A'])
  })
  it('带着扫描里选的那只回来算一步,进去之前那只停的地方记着', async () => {
    await open('A'); draw('A', 7, 9)
    view.loadScanFile(scan(['X', 'Y'])); await nextTick()
    view.selectSymbol('X'); await nextTick()
    view.selectSymbol('Y'); await nextTick()
    view.enterAnnotate(); await nextTick()
    expect([view.symbol, steps.backTo]).toEqual(['Y', 'A'])
    await go('back')
    expect([view.symbol, view.resumeZoom]).toEqual(['A', { start: 7, end: 9 }])
  })
  it('从扫描块直接开一只:扫描里停着的那只不混进来', async () => {
    await open('A')
    view.loadScanFile(scan(['X'])); await nextTick()
    await open('B')
    expect(steps.backTo).toBe('A')
  })
})

describe('有没存的', () => {
  it('先问;不走就什么都不动,走就丢掉', async () => {
    await open('A'); await open('B')
    let dirty = true
    const drop = vi.fn(() => { dirty = false })
    useLeaveDraftStore().hold('note', { dirty: () => dirty, drop, sampleId: () => 's-1' })
    const ask = vi.spyOn(window, 'confirm').mockReturnValue(false)
    await go('back')
    expect([view.symbol, steps.backTo, steps.forwardTo]).toEqual(['B', 'A', null])
    expect(drop).not.toHaveBeenCalled()
    ask.mockReturnValue(true)
    await go('back')
    expect([view.symbol, steps.forwardTo]).toEqual(['A', 'B'])
    expect(drop).toHaveBeenCalledOnce()
  })
})

describe('快捷键 Alt+, / Alt+.', () => {
  const press = async (code: string, o: KeyboardEventInit = {}) => {
    const e = new KeyboardEvent('keydown', { code, altKey: true, cancelable: true, ...o })
    onSymbolStepKey(e); await nextTick()
    return e.defaultPrevented
  }
  beforeEach(async () => { await open('A'); await open('B') })

  it('Alt+, 后退、Alt+. 前进;不带 Alt、多带别的修饰键、按住不放的重复都不走', async () => {
    await press('Comma', { altKey: false }); await press('Comma', { shiftKey: true }); await press('Comma', { ctrlKey: true })
    await press('Comma', { repeat: true })
    expect(view.symbol).toBe('B')
    expect(await press('Comma')).toBe(true)
    expect(view.symbol).toBe('A')
    await press('Period')
    expect(view.symbol).toBe('B')
  })
  it('焦点在输入框里不走;symbol 框里写的就是现在这只时照走,正改成别的代码时不走', async () => {
    document.body.innerHTML = '<textarea></textarea><input class="symbol-input">'
    document.querySelector('textarea')!.focus()
    await press('Comma')
    expect(view.symbol).toBe('B')
    const input = document.querySelector('input')!
    input.focus(); input.value = 'NV'
    await press('Comma')
    expect(view.symbol).toBe('B')
    input.value = 'B'
    await press('Comma')
    expect(view.symbol).toBe('A')
  })
  it('扫描块里不起作用', async () => {
    view.loadScanFile(scan(['X'])); await nextTick()
    expect(await press('Comma')).toBe(false)
    expect(view.symbol).toBe('X')
  })
})
