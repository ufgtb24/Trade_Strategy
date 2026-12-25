/**
 * 副图上停下来弹说明的字(行名、表头):接鼠标、弹 Bi 说明的那几个 graphic 属性,以及按屏幕位置翻转的定位函数
 * (记号悬停也用它,见 render/chart.ts)。
 */
import { MONO } from './fonts'
import { tipText, type Bi } from '../i18n/tipText'

/** 说明最宽多少像素;长句在里面折行(ECharts 的悬停框默认不折行) */
const ROW_TIP_MAX_W = 560

/**
 * 摊进一个 graphic 文字元素:停上去弹 tip(弹的那一刻才取当前语言)。tip 里各行用 \n 分开;拼着 node 名这类
 * 数据,由这里转义。confine 关掉、按屏幕翻转:说明比副图还高时照样整个留在屏幕里。getChartEl:副图的容器。
 */
export function rowTip(tip: Bi, getChartEl?: () => HTMLElement | null): Record<string, unknown> {
  const esc = (s: string) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/\n/g, '<br>')
  return {
    silent: false, cursor: 'default',
    tooltip: {
      show: true,
      ...(getChartEl ? { confine: false, position: makeViewportAwarePosition(getChartEl) } : {}),
      formatter: () => `<div style='font-family:${MONO};color:#111;max-width:${ROW_TIP_MAX_W}px;white-space:normal'>${esc(tipText(tip))}</div>`,
    },
  }
}

/**
 * Viewport-aware tooltip position factory —— 双实例架构下必须用此 factory 传入
 * 正确的源 chart element getter,否则 querySelector('[_echarts_instance_]') 返回
 * DOM 第一个匹配(通常 chartMain),副图 markerTooltip 与族底线摘要的 flip 判定会拿到错的
 * chartRect(cursorPageY 少了副图 top offset)导致不翻转、tooltip 超屏。
 * 逻辑与 legacy `viewportAwareTooltipPosition` 一致,只是 chartRect 源改自参数。
 */
export function makeViewportAwarePosition(getChartEl: () => HTMLElement | null) {
  return function viewportAwarePositionFn(
    point: [number, number],
    _params: unknown,
    _dom: HTMLElement,
    _rect: unknown,
    size: { contentSize: [number, number]; viewSize: [number, number] },
  ): [number, number] {
    const [tooltipW, tooltipH] = size.contentSize
    const margin = 8
    const chartEl = getChartEl()
    const chartRect = chartEl
      ? chartEl.getBoundingClientRect()
      : { left: 0, top: 0 }
    const cursorPageX = chartRect.left + point[0]
    const cursorPageY = chartRect.top + point[1]
    let pageX = cursorPageX + margin
    if (pageX + tooltipW > window.innerWidth - margin) {
      pageX = cursorPageX - tooltipW - margin
    }
    if (pageX < margin) pageX = margin
    let pageY = cursorPageY + margin
    if (pageY + tooltipH > window.innerHeight - margin) {
      pageY = cursorPageY - tooltipH - margin
    }
    if (pageY < margin) pageY = margin
    if (pageY + tooltipH > window.innerHeight - margin) {
      pageY = margin
    }
    return [pageX - chartRect.left, pageY - chartRect.top]
  }
}
