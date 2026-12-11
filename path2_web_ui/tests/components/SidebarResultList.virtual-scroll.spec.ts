/**
 * 扫描结果列表的虚拟滚动:藏起再显示后滚动位置不变。
 *
 * 切到前三档时 scan 档左栏被 v-show 藏起,列表按 0 高度重算、只渲染开头几行,其余用补白行撑高。
 * 补白按行高算;用的行高和实际渲染的行高差 1 px,藏起时内容总高就缩水,浏览器把滚动位置截短,
 * 切回来就往回缩(实际行 27 px、估 26 px 时,12 行的列表滚到底切回少 4 px,行数越多差得越多)。
 *
 * jsdom 没有排版,这里照真实浏览器(Chrome,表格边框合并)量到的样子假装:数据行 27 px(和写死的估值 26 不同),
 * 紧跟在补白行后面的那一行 26.5 px;容器可视高 167 px、表头 60 px;滚动位置由 tbody 相对容器的偏移表示;
 * 藏起时一切量出 0。核对的是浏览器会不会截短滚动位置:藏起时的内容总高(补白加真实行)容得下藏起前的滚动位置,
 * 再显示后渲染的区间与藏起前相同。
 */
import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { setActivePinia, createPinia } from 'pinia'
import { mount, type VueWrapper } from '@vue/test-utils'
import SidebarResultList from '../../src/components/SidebarResultList.vue'
import { useViewStore } from '../../src/stores/view'

const REAL_ROW_H = 27
const REAL_ROW_H_AFTER_PAD = 26.5
const VIEWPORT_H = 167
const THEAD_H = 60
const N = 500

const layout = { hidden: false, scrollTop: 0 }
let roCallback: (() => void) | null = null

function rect(top: number, height: number): DOMRect {
  return { top, height, bottom: top + height, left: 0, right: 100, width: 100, x: 0, y: top,
           toJSON: () => ({}) } as DOMRect
}

function isDataRow(el: Element): boolean {
  return el instanceof HTMLTableRowElement && el.parentElement?.tagName === 'TBODY'
    && !el.classList.contains('vpad') && !el.classList.contains('preview-row')
}

/** 数据行在真实浏览器里的高度:紧跟补白行的那一行矮半个像素。 */
function rowHeight(tr: Element): number {
  return tr.previousElementSibling?.classList.contains('vpad') ? REAL_ROW_H_AFTER_PAD : REAL_ROW_H
}

function longScanFile() {
  const emptyAnalysis = { events: [], hits: [] }
  return {
    pattern_ids: ['bo_only'],
    per_pattern: {
      bo_only: { pattern_spec: { pattern_id: 'bo_only', topology: { nodes: [], edges: [] }, event_styles: {} }, end_node: 'bo' },
    },
    scan: { scan_ts: '20261211T120000', start_date: '2025-01-01', end_date: '2025-12-31',
            workers: 1, scanned: N, hit_stocks: N, errors: 0, dataset_dir: '/d', params: 'd',
            win_start: '2025-01-01', win_end: '2025-12-31', label_horizon: 20 },
    results: Array.from({ length: N }, (_, i) => ({
      symbol: `S${String(i).padStart(4, '0')}`,
      per_pattern: { bo_only: { summary: { hits: 1 }, analysis: emptyAnalysis,
                                max_forward_return: 0.1, min_forward_drawdown: -0.05 } },
    })),
  }
}

const origBCR = HTMLElement.prototype.getBoundingClientRect

beforeEach(() => {
  setActivePinia(createPinia())
  localStorage.clear()
  layout.hidden = false
  layout.scrollTop = 0
  roCallback = null
  vi.stubGlobal('ResizeObserver', class {
    constructor(cb: () => void) { roCallback = cb }
    observe() {}
    unobserve() {}
    disconnect() {}
  })
  HTMLElement.prototype.getBoundingClientRect = function () {
    if (layout.hidden) return rect(0, 0)
    if (this.classList.contains('table-wrap')) return rect(0, VIEWPORT_H)
    if (this.tagName === 'TBODY') return rect(THEAD_H - layout.scrollTop, 0)
    if (isDataRow(this)) return rect(0, rowHeight(this))
    return origBCR.call(this)
  }
  Object.defineProperty(HTMLElement.prototype, 'clientHeight', {
    configurable: true,
    get() { return !layout.hidden && this.classList.contains('table-wrap') ? VIEWPORT_H : 0 },
  })
})

afterEach(() => {
  HTMLElement.prototype.getBoundingClientRect = origBCR
  delete (HTMLElement.prototype as any).clientHeight
  vi.unstubAllGlobals()
})

/** 浏览器排出来的内容高度(表头以下):补白行按 style 的高度,数据行按真实浏览器里的高度。 */
function contentHeight(w: VueWrapper): number {
  return w.findAll('tbody tr').reduce((sum, tr) => sum + (tr.classes('vpad')
    ? parseFloat((tr.element as HTMLElement).style.height)
    : rowHeight(tr.element)), 0)
}

function renderedSymbols(w: VueWrapper): string[] {
  return w.findAll('tbody tr:not(.vpad) td.sym').map(td => td.text())
}

async function fireResize(w: VueWrapper) {
  roCallback?.()
  await w.vm.$nextTick()
}

/** 滚到 top。真实浏览器里一次滚动会连着来几个 scroll 事件,后面几次重算时渲染区间已经挪过、上方有了补白行。 */
async function scrollTo(w: VueWrapper, top: number) {
  layout.scrollTop = top
  for (let k = 0; k < 2; k++) {
    await w.find('.table-wrap').trigger('scroll')
    await w.vm.$nextTick()
  }
}

describe('SidebarResultList — 藏起再显示后滚动位置不变', () => {
  for (const where of ['中间', '底部'] as const) {
    it(`${N} 行的列表滚到${where}:藏起时内容总高容得下原来的滚动位置,再显示后渲染的区间与藏起前相同`, async () => {
      const v = useViewStore()
      v.loadScanFile(longScanFile() as any)
      const w = mount(SidebarResultList)
      await w.vm.$nextTick()
      await scrollTo(w, 6000)
      // 滚到底:浏览器允许的最大滚动位置按此刻实际排出来的内容高度算
      if (where === '底部') await scrollTo(w, THEAD_H + contentHeight(w) - VIEWPORT_H)
      const top = layout.scrollTop
      const before = renderedSymbols(w)
      expect(before.length).toBeLessThan(N)                      // 确实是虚拟滚动,只渲染了一段
      expect(before[0]).not.toBe('S0000')

      // 切到前三档:左栏藏起,ResizeObserver 按 0 高度重算,只渲染开头几行
      layout.hidden = true
      await fireResize(w)
      expect(renderedSymbols(w)[0]).toBe('S0000')
      // 再显示那一刻浏览器允许的最大滚动位置,按藏起时的内容高度算;原来的滚动位置不能超过它,否则被截短
      expect(top).toBeLessThanOrEqual(THEAD_H + contentHeight(w) - VIEWPORT_H)

      // 切回 scan 档:重算回到藏起前的区间
      layout.hidden = false
      await fireResize(w)
      expect(renderedSymbols(w)).toEqual(before)
      w.unmount()
    })
  }
})
