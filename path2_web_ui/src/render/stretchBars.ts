/**
 * 主图顶上的现象时段(原子反馈 spec 第 2 节「图上」:现象时段画在主图顶上)。compare 下画两种来源(取哪种由
 * components/KlineChart.vue 定):作答面板开着时是面板草稿各行的现象时段(没存的也画,当前行那一段加粗);面板关着时是
 * 选中的那条反馈存下的各行的现象时段。
 *
 * 画法:K 线区最上面那一条空白里(价格轴上下各留了空,蜡烛到不了这里),每段一条黑色横杠,两头竖端头,左端压一个
 * 白底黑字的 `stretch`(几行时写 `stretch 2`,数字是行号,同编辑器左边的行号;横杠短、放不下时只写行号或不写);
 * 终点「到当天」的画到这一处范围的末日、端头换成朝右的开口箭头。几段交叠时错行往下排。只用黑与白:不用中蓝
 * (已是没声明颜色的 node 的兜底色)、不靠色相,和 K 线红绿、hit 的琥珀分得开;压在 K 线上面、不挡鼠标。
 */
import { endIndex, startIndex } from '../annotate/boxGeometry'
import type { AnnStretch } from '../annotate/model'
import { toDayEnd } from '../annotate/draftLines'
import { packLanes } from './geometry'
import { INK } from './annotateLanes'
import { MONO } from './fonts'

/** 系列名(按名字合并更新;e2e 按它找) */
export const STRETCH_SERIES = 'feedback-stretch'
/** 第一行横杠的中线离 K 线区上沿几像素;一行多高;端头多高;横杠多粗(当前行加粗) */
export const STRETCH_TOP = 7
export const STRETCH_ROW_H = 13
export const STRETCH_TICK_H = 8
export const STRETCH_LINE_W = 1.5
export const STRETCH_BOLD_W = 3
export const STRETCH_FONT_PX = 10
/** 字左边离起点端头几像素 */
export const STRETCH_TEXT_PAD = 3
/** 等宽字一个字宽约几个字号(同反馈带的估法);字的白底左右各垫 2 像素 */
const CHAR_EM = 0.62
const TEXT_BG_PAD = 2

/** 要画的一段现象时段:起止(到当天的终点已换成这一处范围的末日)、到不到当天、左端写的字、短写(放不下 label 时
 *  写它,如行号;没有为空串)、加不加粗。 */
export interface StretchBar { start: string; end: string; toDay: boolean; label: string; short: string; bold: boolean }

/** 横杠宽 widthPx(像素,图窗里看得到的那一截)时左端写什么:放得下 label 写 label,放不下写短写,再放不下不写字
 *  (字只压在自己那一段上,相邻两段的字不会叠在一起)。 */
export function stretchLabelText(b: Pick<StretchBar, 'label' | 'short'>, widthPx: number): string {
  const fits = (t: string) => t.length * STRETCH_FONT_PX * CHAR_EM + 2 * (STRETCH_TEXT_PAD + TEXT_BG_PAD) <= widthPx
  if (fits(b.label)) return b.label
  return b.short && fits(b.short) ? b.short : ''
}

/**
 * 一条记录(或面板草稿)各行的现象时段 → 要画的几段:last 是这一处范围的末日(到当天的画到它,早于起点时画到起点);
 * 几行时左端写 `stretch` 加行号(从 1 起,同编辑器左边的行号;横杠短、放不下时只写行号),只有一行时只写 `stretch`
 * (放不下时不写);cur 是要加粗的那一行(面板的当前行;没有为 null)。
 */
export function stretchBarsOf(lines: readonly { stretch?: AnnStretch }[], last: string, cur: number | null): StretchBar[] {
  return lines.flatMap((l, k) => {
    const st = l.stretch
    if (!st) return []
    const toDay = 'to_day' in st
    const end = toDay ? toDayEnd(st.start, last) : st.end
    const many = lines.length > 1
    return [{ start: st.start, end, toDay, label: many ? `stretch ${k + 1}` : 'stretch', short: many ? String(k + 1) : '',
              bold: k === cur }]
  })
}

/**
 * 现象时段的 custom 系列;图上落不下的(整段在图外、起点晚于终点)丢掉,交叠的错行。
 * 数据每项 [起点下标, 终点下标, 行, 到当天 1/0, 加粗 1/0],字放在 meta 里按 dataIndex 取。
 */
export function stretchSeries(dates: readonly string[], bars: readonly StretchBar[]): Record<string, unknown> {
  const items = bars.flatMap((b) => {
    if (!dates.length || b.start > b.end || b.start > dates[dates.length - 1] || b.end < dates[0]) return []
    const s = startIndex(dates, b.start), e = endIndex(dates, b.end)
    return s <= e ? [{ start_idx: s, end_idx: e, bar: b }] : []
  })
  const placed = packLanes(items)
  const data = placed.map(p => [p.start_idx, p.end_idx, p.lane, p.bar.toDay ? 1 : 0, p.bar.bold ? 1 : 0])
  const labels = placed.map(p => p.bar)
  return {
    type: 'custom', name: STRETCH_SERIES, xAxisIndex: 0, yAxisIndex: 0, data, silent: true, z: 16,
    encode: { x: [0, 1] }, clip: true, tooltip: { show: false },
    renderItem: (params: any, api: any) => {
      const bw = api.size([1, 0])[0]
      const x0 = api.coord([api.value(0), 0])[0] - bw / 2
      const x1 = api.coord([api.value(1), 0])[0] + bw / 2
      const cs = params.coordSys
      const y = cs.y + STRETCH_TOP + api.value(2) * STRETCH_ROW_H
      const lw = api.value(4) === 1 ? STRETCH_BOLD_W : STRETCH_LINE_W
      const half = STRETCH_TICK_H / 2
      const line = (a: [number, number], b: [number, number]) =>
        ({ type: 'line', shape: { x1: a[0], y1: a[1], x2: b[0], y2: b[1] }, style: { stroke: INK, lineWidth: lw } })
      const children: any[] = [line([x0, y], [x1, y]), line([x0, y - half], [x0, y + half])]
      if (api.value(3) === 1) {
        children.push(line([x1 - half, y - half], [x1, y]), line([x1 - half, y + half], [x1, y]))
      } else {
        children.push(line([x1, y - half], [x1, y + half]))
      }
      // 字压在横杠左端(起点在图窗左边外面时贴着图窗左边写),白底黑字;放不下时短写或不写
      const left = Math.max(x0, cs.x)
      const text = stretchLabelText(labels[params.dataIndex], Math.min(x1, cs.x + cs.width) - left)
      if (text) {
        children.push({
          type: 'text', z2: 1,
          style: { text, x: left + STRETCH_TEXT_PAD, y, align: 'left', verticalAlign: 'middle',
                   font: `${STRETCH_FONT_PX}px ${MONO}`, fill: INK, backgroundColor: '#ffffff', padding: [0, TEXT_BG_PAD] },
        })
      }
      return { type: 'group', children }
    },
  }
}
