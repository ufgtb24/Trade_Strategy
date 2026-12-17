// 页头、图头的行数与图头收起多少只看宽度(components/headerFit.ts):界线两侧收起多少、几行;挂上时按元素的宽度定,
// 量不到宽度(宽度 0)按最宽(一行、不收);图头收起键名时 mode、tool 各按钮的悬停先写键名那一句(中英两版),app 名的
// 悬停写全名;收起多少与通知、看法无关。收起的样子(藏 app 名、键名,折两行)在样式里,由页面测试 e2e/header-heights.spec.ts 量。
import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import { setActivePinia, createPinia } from 'pinia'
import TopBar from '../../src/components/TopBar.vue'
import ChartHeader from '../../src/components/ChartHeader.vue'
import { useViewStore } from '../../src/stores/view'
import { useAnnotationStore } from '../../src/stores/annotation'
import { useAppLinkStore } from '../../src/stores/appLink'
import { tipLang } from '../../src/i18n/tipText'
import { CHART_ONE_ROW_MIN, PAGE_ONE_ROW_MIN, chartHeaderFit, pageHeaderRows } from '../../src/components/headerFit'

vi.mock('../../src/api', () => ({
  getSymbols: vi.fn(() => Promise.resolve(['AAPL'])),
  getPeaks: vi.fn(() => Promise.resolve([])),
  getProgress: vi.fn(() => Promise.resolve({ patterns: {} })),
  getQuestions: vi.fn(() => Promise.resolve({ questions: [], chat_answers: [], problems: [], problems_bi: [] })),
  getMappings: vi.fn(() => Promise.resolve([
    { app: 'bo_only', pattern: 'P', features: { 'w-pc-1': 'bo' }, reference: 'bo', problem: null },
  ])),
  getPreview: vi.fn(() => new Promise(() => {})),
  getAnnotations: vi.fn(() => new Promise(() => {})),
}))

/** 让挂上的元素量出 width 宽(jsdom 里默认是 0) */
function widthIs(width: number) {
  vi.spyOn(HTMLElement.prototype, 'getBoundingClientRect').mockReturnValue(
    { width, height: 0, x: 0, y: 0, top: 0, left: 0, right: width, bottom: 0, toJSON: () => ({}) } as DOMRect)
}

async function mountHeads() {
  const w = mount({ components: { TopBar, ChartHeader }, template: '<div><TopBar /><ChartHeader /></div>' })
  const links = useAppLinkStore()
  await links.load()
  useAnnotationStore().setCurrentPattern('P')
  const view = useViewStore()
  view.openSymbol('AAPL')
  await flushPromises()
  return { w, view }
}
const head = (w: any) => w.get('[data-testid="chart-header"]')
const bar = (w: any) => w.get('[data-testid="top-bar"]')

describe('两条头的行数、图头收起多少只看宽度', () => {
  beforeEach(() => { setActivePinia(createPinia()); localStorage.clear(); tipLang.value = 'en' })
  afterEach(() => { vi.restoreAllMocks(); tipLang.value = 'en' })

  it('页头:界线及以上一行,窄 1px 两行;量不到宽度(0)一行', () => {
    expect(pageHeaderRows(PAGE_ONE_ROW_MIN)).toBe(1)
    expect(pageHeaderRows(PAGE_ONE_ROW_MIN + 500)).toBe(1)
    expect(pageHeaderRows(PAGE_ONE_ROW_MIN - 1)).toBe(2)
    expect(pageHeaderRows(0)).toBe(1)
  })

  it('图头:每条界线及以上停在这一步,窄 1px 多收一样,keys 也放不下改两行;量不到宽度(0)全露', () => {
    const { none, app, keys } = CHART_ONE_ROW_MIN
    expect(chartHeaderFit(none + 300)).toEqual({ fold: 'none', rows: 1 })
    expect(chartHeaderFit(none)).toEqual({ fold: 'none', rows: 1 })
    expect(chartHeaderFit(none - 1)).toEqual({ fold: 'app', rows: 1 })
    expect(chartHeaderFit(app)).toEqual({ fold: 'app', rows: 1 })
    expect(chartHeaderFit(app - 1)).toEqual({ fold: 'keys', rows: 1 })
    expect(chartHeaderFit(keys)).toEqual({ fold: 'keys', rows: 1 })
    expect(chartHeaderFit(keys - 1)).toEqual({ fold: 'keys', rows: 2 })
    expect(chartHeaderFit(200)).toEqual({ fold: 'keys', rows: 2 })
    expect(chartHeaderFit(0)).toEqual({ fold: 'none', rows: 1 })
  })

  it('量不到宽度(0)时按最宽:一行、不收', async () => {
    const { w } = await mountHeads()
    expect(bar(w).attributes('data-rows')).toBe('1')
    expect([head(w).attributes('data-fold'), head(w).attributes('data-rows')]).toEqual(['none', '1'])
  })

  it('挂上时按宽度定;窄了页头两行、图头收起键名并两行,换看法、来通知都不变', async () => {
    widthIs(CHART_ONE_ROW_MIN.keys - 1)
    const { w, view } = await mountHeads()
    const fitOf = () => [bar(w).attributes('data-rows'), head(w).attributes('data-fold'), head(w).attributes('data-rows')]
    expect(fitOf()).toEqual(['2', 'keys', '2'])
    useAppLinkStore().setMode('compare')
    useAnnotationStore().saveError = [{ code: 'x', message: 'e2e' }] as never
    await flushPromises()
    expect(view.mode).toBe('compare')
    expect(fitOf()).toEqual(['2', 'keys', '2'])
  })

  it('收起键名时 mode、tool 各按钮的悬停先写键名那一句(中英两版);只收起 app 名时不写', async () => {
    widthIs(CHART_ONE_ROW_MIN.app - 1)
    const { w } = await mountHeads()
    expect(head(w).attributes('data-fold')).toBe('keys')
    expect(w.get('[data-testid="mode-annotate"]').attributes('title'))
      .toBe('mode: pressed = your choice; grayed = unavailable now\nyour annotation only')
    expect(w.get('[data-testid="tool-box"]').attributes('title')).toMatch(/^tool: what dragging on the chart does; none on: drag pans, click selects\non: drag/)
    tipLang.value = 'zh'
    await flushPromises()
    expect(w.get('[data-testid="mode-annotate"]').attributes('title')).toBe('mode：按下 = 你选的；变灰 = 现在用不了\n只有你的标注')
    expect(w.get('[data-testid="tool-box"]').attributes('title')).toMatch(/^tool：在图上拖动做什么；都不亮时：拖动是平移，点击是选中\n点亮后/)
    w.unmount()
    vi.restoreAllMocks()

    setActivePinia(createPinia())
    widthIs(CHART_ONE_ROW_MIN.none - 1)
    const one = (await mountHeads()).w
    expect(head(one).attributes('data-fold')).toBe('app')
    expect(one.get('[data-testid="mode-annotate"]').attributes('title')).toBe('只有你的标注')
  })

  it('app 名的悬停写全名(名字长了截成省略号)', async () => {
    const { w } = await mountHeads()
    useAppLinkStore().setMode('compare')
    await flushPromises()
    expect(w.get('[data-testid="linked-app"]').attributes('title')).toBe('the app of the current pattern: bo_only')
    tipLang.value = 'zh'
    await flushPromises()
    expect(w.get('[data-testid="linked-app"]').attributes('title')).toBe('当前 pattern 的 app：bo_only')
  })
})
