// 左栏顶行(components/SymbolRandomRow.vue)的状态:
// - 状态单占顶行下面一行(left-top-status),同一时刻只写一个;没有状态时这一行不在;
// - not_found:改输入就消失;点 random 换成 random 的状态;
// - random 的 loading:改输入不消失(按钮这期间点不了),抽完消失;load_failed / empty:改输入、下一次点 random 消失;
// - 左栏收起时它随左栏收起(LeftPanel.vue)。
// 输代码、random 落在哪种看法、记进 random 页见 TopBar.spec.ts、TopBar.mode.spec.ts、FinderList.spec.ts。
import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { mount, flushPromises, type VueWrapper } from '@vue/test-utils'
import { setActivePinia, createPinia } from 'pinia'
import SymbolRandomRow from '../../src/components/SymbolRandomRow.vue'
import LeftPanel from '../../src/components/LeftPanel.vue'
import { usePanelsStore } from '../../src/stores/panels'
import { useViewStore } from '../../src/stores/view'
import * as api from '../../src/api'

vi.mock('../../src/api', () => ({
  getSymbols: vi.fn(() => Promise.resolve(['AAPL', 'MSFT'])),
  getRandom: vi.fn(() => Promise.resolve({ symbol: 'MSFT', start: '2023-01-03', end: '2023-12-28' })),
  getRally: vi.fn(() => Promise.resolve([])),
  getAnnotations: vi.fn(() => new Promise(() => {})),
  getQuestions: vi.fn(() => Promise.resolve({ questions: [], problems: [], problems_bi: [] })),
}))

const mounted: VueWrapper[] = []
function keep<T extends VueWrapper>(w: T): T { mounted.push(w); return w }
afterEach(() => { while (mounted.length) mounted.pop()!.unmount(); document.body.innerHTML = '' })
beforeEach(() => { setActivePinia(createPinia()); vi.clearAllMocks(); localStorage.clear() })

async function mountRow() {
  const w = keep(mount(SymbolRandomRow))
  await flushPromises()
  return w
}
const statusRow = (w: VueWrapper) => w.find('[data-testid="left-top-status"]')
async function enter(w: VueWrapper, code: string) {
  const input = w.get('[data-testid="symbol-input"]')
  await input.setValue(code)
  await input.trigger('keydown', { key: 'Enter' })
}

describe('左栏顶行 · 状态行', () => {
  it('没有状态时没有状态行;not_found 单占下面一行,改输入就消失', async () => {
    const w = await mountRow()
    expect(statusRow(w).exists()).toBe(false)
    await enter(w, 'NEW26')
    expect(statusRow(w).text()).toBe('not_found')
    expect(statusRow(w).find('[data-testid="symbol-status"]').exists()).toBe(true)
    // 状态行在顶行外面、顶行下面(不和输入框、random 挤在同一行)
    expect(w.get('.row').find('[data-testid="symbol-status"]').exists()).toBe(false)
    await w.get('[data-testid="symbol-input"]').setValue('NEW2')
    expect(statusRow(w).exists()).toBe(false)
  })

  it('not_found 之后点 random:状态行换成 random 的,同一时刻只写一个', async () => {
    const w = await mountRow()
    await enter(w, 'NEW26')
    let resolve!: (v: any) => void
    vi.mocked(api.getRandom).mockImplementationOnce(() => new Promise(r => { resolve = r }))
    await w.get('[data-testid="random-button"]').trigger('click')
    expect(statusRow(w).findAll('.status').map(s => s.text())).toEqual(['loading'])
    expect(w.get('[data-testid="random-button"]').attributes('disabled')).toBeDefined()
    // loading 时改输入:loading 留着(还在取,按钮仍点不了)
    await w.get('[data-testid="symbol-input"]').setValue('MS')
    expect(statusRow(w).text()).toBe('loading')
    resolve({ symbol: 'MSFT', start: '2023-01-03', end: '2023-12-28' })
    await flushPromises()
    expect(statusRow(w).exists()).toBe(false)                        // 抽完就消失
    expect(useViewStore().symbol).toBe('MSFT')
  })

  it('load_failed、empty:改输入、下一次点 random 就消失', async () => {
    const w = await mountRow()
    vi.mocked(api.getRandom).mockImplementationOnce(() => Promise.reject(new Error('503')))
    await w.get('[data-testid="random-button"]').trigger('click')
    await flushPromises()
    expect(statusRow(w).get('[data-testid="random-status"]').text()).toBe('load_failed')
    await w.get('[data-testid="symbol-input"]').setValue('A')
    expect(statusRow(w).exists()).toBe(false)

    vi.mocked(api.getRandom).mockImplementationOnce(() => Promise.reject({ status: 404 }))
    await w.get('[data-testid="random-button"]').trigger('click')
    await flushPromises()
    expect(statusRow(w).text()).toBe('empty')
    await w.get('[data-testid="random-button"]').trigger('click')       // 下一次点 random:这次抽到了
    await flushPromises()
    expect(statusRow(w).exists()).toBe(false)
  })

  it('左栏收起时顶行随左栏收起', async () => {
    const w = keep(mount(LeftPanel, { attachTo: document.body }))
    await flushPromises()
    expect(w.get('[data-testid="left-top-row"]').isVisible()).toBe(true)
    usePanelsStore().leftCollapsed = true
    await flushPromises()
    expect(w.get('[data-testid="left-top-row"]').isVisible()).toBe(false)
  })
})
