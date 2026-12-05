/**
 * 对照窗里那张只读小图的 ECharts option(原子反馈 spec 第 1 节「对照窗」;窗在 components/AtomPeek.vue,图的组件在
 * components/PeekChart.vue,画什么由 annotate/atomPeek.ts 定)。纯函数。
 *
 * 照主图画(手感照主图):K 线区 + 成交量带、悬停出这一根的 K 线、两条 y 轴按看得见的那一段算,都是主图的
 * buildMainOption;不画缩放滑块(窗小,滚轮缩放、拖动平移就够),K 线区上的拖动是平移(主图在 annotate / compare
 * 里把拖动留给画框,这里没有框可画)。
 *
 * 在上面叠的(只用黑白,和 K 线红绿分得开,不撞中蓝):
 * - 这一处的日期范围:主图选中框那样的黑色虚线框加很淡的底(mainMarksSeries);样本另在样本日画主图那样的三角
 *   (正样本实心、负样本空心);
 * - 写下这一处时存的各段(各行行首每个 node 见到的段、现象时段):K 线区上面另起一条窄带(第三个 grid,和 K 线区
 *   同一条 x 轴缩放),每段一条主图现象时段那样的黑色横杠(render/stretchBars.ts 的 stretchSeries),左端写 node 名或
 *   `stretch`,几行时带行号(同窗里原话左边的行号),到当天的端头换成箭头;交叠的错行。窄带不压 K 线。
 */
import type { Bar } from '../types'
import type { PeekPlace, PeekSpan } from '../annotate/atomPeek'
import { buildMainOption, emptyEventBundle, mainGridLayout, MAIN_GRID_LEFT, MAIN_GRID_RIGHT } from './chart'
import { mainMarksSeries, mainSamplesSeries } from './annotateLanes'
import { STRETCH_ROW_H, STRETCH_TOP, stretchSeries, type StretchBar } from './stretchBars'

/** 各段那条窄带离容器顶几像素;窄带与 K 线区之间空几像素;没有段时 K 线区离容器顶几像素 */
export const PEEK_TOP = 6
export const PEEK_STRIP_GAP = 4
export const PEEK_BARE_TOP = 12
/** 各段那个系列的名字(e2e 按它找) */
export const PEEK_SPANS_SERIES = 'peek-spans'

/** 各段 → 横杠:左端写 node 名或 stretch,几行时带行号(放不下时只写行号) */
export function peekStretchBars(spans: readonly PeekSpan[], lineCount: number): StretchBar[] {
  const many = lineCount > 1
  return spans.map((s) => {
    const name = s.node ?? 'stretch'
    return { start: s.start, end: s.end, toDay: s.toDay, label: many ? `${name} ${s.line + 1}` : name,
             short: many ? String(s.line + 1) : '', bold: false }
  })
}

/**
 * 小图的 option。
 * @param bars 这只股票的全部 K 线
 * @param place 这一处(日期范围、种类、样本正负、行数)
 * @param spans 要画的各段(annotate/atomPeek.ts 的 peekSpans)
 * @param zoom 图窗(dataZoom 起止百分比);null 为全图
 * @param height 图的容器高(像素)
 */
export function peekOption(bars: Bar[], place: Pick<PeekPlace, 'id' | 'kind' | 'start' | 'end' | 'judgment' | 'lines'>,
                           spans: readonly PeekSpan[], zoom: { start: number; end: number } | null, height: number): any {
  const dates = bars.map(b => b.date)
  const strip = { ...stretchSeries(dates, peekStretchBars(spans, place.lines.length)), name: PEEK_SPANS_SERIES,
                  xAxisIndex: 2, yAxisIndex: 2 } as any
  const rows = (strip.data as number[][]).reduce((m, d) => Math.max(m, d[2] + 1), 0)
  const stripH = rows ? STRETCH_TOP + rows * STRETCH_ROW_H : 0
  const opt: any = buildMainOption(bars, emptyEventBundle(bars), { sliderShow: false, zoomOverride: zoom }, { height })
  opt.grid = [...mainGridLayout(height, false, rows ? PEEK_TOP + stripH + PEEK_STRIP_GAP : PEEK_BARE_TOP),
              { left: MAIN_GRID_LEFT, right: MAIN_GRID_RIGHT, top: PEEK_TOP, height: stripH }]
  // 窄带的 x 轴:全部日期(不写 min / max:类目轴的 dataMin / dataMax 按这条轴上系列的数据取,窄带上只有各段,会把
  // 轴缩成最早到最晚那一截,横杠就铺满整条)
  opt.xAxis.push({ type: 'category', data: dates, gridIndex: 2, boundaryGap: true, show: false })
  opt.yAxis.push({ gridIndex: 2, min: 0, max: 1, show: false })
  // 一个 inside 缩放管三条 x 轴;范围标记、各段是一段日期,只要有一头在图窗里就照画(同主图 annotate 的 weakFilter)
  opt.dataZoom = [{ type: 'inside', xAxisIndex: [0, 1, 2], start: zoom?.start ?? 0, end: zoom?.end ?? 100,
                    filterMode: 'weakFilter' }]
  opt.series.push(strip, mainMarksSeries(dates, { start: place.start, end: place.end }, null))
  if (place.kind === 'sample') {
    opt.series.push(mainSamplesSeries(bars, [{ id: place.id, date: place.start, pos: place.judgment === 'pos', selected: true,
                                              faded: false, letter: null }]))
  }
  return opt
}
