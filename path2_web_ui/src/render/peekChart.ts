/**
 * 对照窗里那张只读小图的 ECharts option(原子反馈 spec 第 1 节「对照窗」;窗在 components/AtomPeek.vue,图的组件在
 * components/PeekChart.vue,标什么由 annotate/atomPeek.ts 的 peekMarks 定)。纯函数。
 *
 * 照主图画(手感照主图):K 线区 + 成交量带、悬停出这一根的 K 线、两条 y 轴按看得见的那一段算,都是主图的
 * buildMainOption;不画缩放滑块(窗小,滚轮缩放、拖动平移就够),K 线区上的拖动是平移(主图在 annotate / compare
 * 里把拖动留给画框,这里没有框可画)。K 线区贴着容器顶,整张图除了成交量带和日期刻度都是 K 线。悬停提示不挂 body、
 * 留在窗里(窗在最上层,挂 body 的会被窗盖住)。
 *
 * 在上面叠的只有这个原子指的范围(只用黑白,和 K 线红绿分得开,不撞中蓝):每个标记一个竖直占满 K 线区的框
 * (很淡的底,同主图选中的范围),左上角压一个白底黑字的小字写它是哪一级——
 * - `stretch`:这一行声明的现象时段,实线框(到当天的画到这一处范围的末日);
 * - node 名:这一行行首那个 node 写下时存的范围,虚线框(比这个原子指的宽);
 * - `range`:这条记录的日期范围(样本是样本日),虚线框。
 * 窗里列了几行原话时,前两种后面带行号(同原话左边的行号)。几个框交叠时,小字错行往下排。样本另在样本日画主图
 * 那样的三角(正样本实心、负样本空心)。
 */
import type { Bar } from '../types'
import type { PeekMark, PeekPlace } from '../annotate/atomPeek'
import { endIndex, startIndex } from '../annotate/boxGeometry'
import { buildMainOption, emptyEventBundle, mainGridLayout } from './chart'
import { BOX_DASH, INK, mainSamplesSeries, SELECTED_SPAN_FILL } from './annotateLanes'
import { packLanes } from './geometry'
import { MONO } from './fonts'

/** K 线区离容器顶几像素 */
export const PEEK_TOP = 6
/** 标记那个系列的名字(e2e 按它找) */
export const PEEK_MARKS_SERIES = 'peek-marks'
/** 小字:字号、第一行离 K 线区上沿几像素、一行多高、离框左边几像素 */
export const PEEK_LABEL_FONT_PX = 10
export const PEEK_LABEL_TOP = 8
export const PEEK_LABEL_ROW_H = 13
export const PEEK_LABEL_PAD = 3
/** 实线框(现象时段)的线宽;虚线框的线宽 */
export const PEEK_SOLID_W = 1.5
export const PEEK_DASH_W = 1

/** 一个标记左上角写的字:stretch / node 名 / range;numbered 为真(窗里列了几行原话)时前两种带行号。 */
export function peekMarkLabel(m: Pick<PeekMark, 'kind' | 'node' | 'line'>, numbered: boolean): string {
  const name = m.kind === 'node' ? (m.node ?? '') : m.kind
  return numbered && m.line !== null ? `${name} ${m.line + 1}` : name
}

/**
 * 标记的 custom 系列;图上落不下的(整段在图外、起点晚于终点)丢掉,交叠的把小字错行。
 * 数据每项 [起点下标, 终点下标, 小字的行, 实线 1/0],字放在 labels 里按 dataIndex 取。
 */
export function peekMarksSeries(dates: readonly string[], marks: readonly PeekMark[], numbered: boolean): Record<string, unknown> {
  const items = marks.flatMap((m) => {
    if (!dates.length || m.start > m.end || m.start > dates[dates.length - 1] || m.end < dates[0]) return []
    const s = startIndex(dates, m.start), e = endIndex(dates, m.end)
    return s <= e ? [{ start_idx: s, end_idx: e, mark: m }] : []
  })
  const placed = packLanes(items)
  const data = placed.map(p => [p.start_idx, p.end_idx, p.lane, p.mark.kind === 'stretch' ? 1 : 0])
  const labels = placed.map(p => peekMarkLabel(p.mark, numbered))
  return {
    type: 'custom', name: PEEK_MARKS_SERIES, xAxisIndex: 0, yAxisIndex: 0, data, labels, silent: true, z: 1,
    encode: { x: [0, 1] }, clip: true, tooltip: { show: false },
    renderItem: (params: any, api: any) => {
      const bw = api.size([1, 0])[0]
      const x0 = api.coord([api.value(0), 0])[0] - bw / 2
      const x1 = api.coord([api.value(1), 0])[0] + bw / 2
      const cs = params.coordSys
      const solid = api.value(3) === 1
      // 字贴着框的左上角(起点在图窗左边外面时贴着图窗左边写),白底黑字
      const left = Math.max(x0, cs.x)
      return {
        type: 'group',
        children: [{
          type: 'rect',
          shape: { x: x0, y: cs.y, width: Math.max(1, x1 - x0), height: cs.height },
          style: { fill: SELECTED_SPAN_FILL, stroke: INK, lineWidth: solid ? PEEK_SOLID_W : PEEK_DASH_W,
                   lineDash: solid ? null : BOX_DASH },
        }, {
          type: 'text', z2: 1,
          style: { text: labels[params.dataIndex], x: left + PEEK_LABEL_PAD,
                   y: cs.y + PEEK_LABEL_TOP + api.value(2) * PEEK_LABEL_ROW_H, align: 'left', verticalAlign: 'middle',
                   font: `${PEEK_LABEL_FONT_PX}px ${MONO}`, fill: INK, backgroundColor: '#ffffff', padding: [0, 2] },
        }],
      }
    },
  }
}

/**
 * 小图的 option。
 * @param bars 这只股票的全部 K 线
 * @param place 这一处(编号、种类、样本日与正负)
 * @param marks 要标的范围(annotate/atomPeek.ts 的 peekMarks)
 * @param numbered 小字带不带行号(窗里列了几行原话时带)
 * @param zoom 图窗(dataZoom 起止百分比);null 为全图
 * @param height 图的容器高(像素)
 */
export function peekOption(bars: Bar[], place: Pick<PeekPlace, 'id' | 'kind' | 'start' | 'judgment'>,
                           marks: readonly PeekMark[], numbered: boolean, zoom: { start: number; end: number } | null,
                           height: number): any {
  const dates = bars.map(b => b.date)
  const opt: any = buildMainOption(bars, emptyEventBundle(bars), { sliderShow: false, zoomOverride: zoom }, { height })
  opt.grid = mainGridLayout(height, false, PEEK_TOP)
  // 悬停提示留在窗里:主图的挂在 body 上(z-index 9999999),对照窗在它之上,挂 body 就被窗自己盖住了
  opt.tooltip = { ...opt.tooltip, appendToBody: false, confine: true }
  // 一个 inside 缩放管两条 x 轴;标记是一段日期,只要有一头在图窗里就照画(同主图 annotate 的 weakFilter)
  opt.dataZoom = [{ type: 'inside', xAxisIndex: [0, 1], start: zoom?.start ?? 0, end: zoom?.end ?? 100,
                    filterMode: 'weakFilter' }]
  opt.series.push(peekMarksSeries(dates, marks, numbered))
  if (place.kind === 'sample') {
    opt.series.push(mainSamplesSeries(bars, [{ id: place.id, date: place.start, pos: place.judgment === 'pos', selected: true,
                                              faded: false, letter: null }]))
  }
  return opt
}
