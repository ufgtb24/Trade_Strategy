/**
 * 副图 band 上的横杠(原子反馈 spec 第 2 节「图上」;要画哪几条、各条的样子见 annotate/cutBars.ts):compare 的副图里,
 * 每条画在它那个 node 的 band 顶上一条细窄的带里——黑色横杠,两头竖端头;说过的那一头(拨过、认可)端头加粗;
 * 存下的、不在编辑的切法记录画虚线、细一号;否认着的、补认的日期在左端压一个白底黑字的 `deny` / `add`。
 * 横向和 band 上的事件记号一样宽(起点那根 K 线中心往左 MARK_HALF_W 根到终点那根中心往右 MARK_HALF_W 根),
 * 和 app 的段一样时两头正好对齐;相邻 node 的横杠都在各自 band 的同一高度,重叠、空档上下看得见。同一条 band 上
 * 几条交叠时错行往下排。按住哪个端头(cutEndHit)、拖到哪根 K 线(cutEndIndex)也在这里算。
 * 配色只用黑与白(用户配色规则:靠深浅分):不用中蓝(已是没声明颜色的 node 的兜底色);横杠与端头底下先垫一道白边,
 * 压在深色的事件格、选中的深色粗框上也分得开。压在记号与选中粗框上面、轨名下面;不接鼠标(拖端头的手势在
 * components/annotateGestures.ts,命中与换算日子按下面的 cutEndHit / cutEndIndex)。
 */
import { endIndex, startIndex } from '../annotate/boxGeometry'
import type { CutBar } from '../annotate/cutBars'
import type { HeadEnd } from '../annotate/headCuts'
import { packLanes } from './geometry'
import { INK } from './annotateLanes'
import { MONO } from './fonts'
import { MARK_HALF_W, SUB_TITLE_Z, type BandGeom } from './subGeometry'

/** 系列名(按名字合并更新;e2e 按它找) */
export const CUT_BAR_SERIES = 'cut-bars'
/** 第一行横杠的中线离 band 顶几像素;往下错一行几像素 */
export const CUT_BAR_TOP = 4
export const CUT_BAR_ROW_H = 7
/** 横杠多粗(实线 / 虚线);端头多高、多粗(说过的那一头加粗);虚线的段长与空档 */
export const CUT_LINE_W = 2
export const CUT_DASHED_W = 1.25
export const CUT_TICK_H = 8
export const CUT_DASHED_TICK_H = 6
export const CUT_TICK_W = 1.5
export const CUT_TICK_ON_W = 3.5
export const CUT_DASHED_TICK_W = 1
export const CUT_DASHED_TICK_ON_W = 2.5
export const CUT_DASH: [number, number] = [4, 3]
/** 垫在底下的白边比黑线每边宽几像素 */
export const CUT_HALO = 1.5
export const CUT_HALO_COLOR = '#ffffff'
/** deny / add 的字 */
export const CUT_FONT_PX = 9
export const CUT_TEXT_PAD = 3
/** 压在记号(≤ 12)、选中的粗框(31)上面,轨名(SUB_TITLE_Z)下面 */
export const CUT_BAR_Z = 35
/** 按在端头左右几像素以内算按住了它(agent 默认 D3,待验证);上下在端头的高度外再放宽几像素 */
export const CUT_GRAB_PX = 5
export const CUT_GRAB_Y_PAD = 2

/** 一条排好的横杠:起止下标、在第几条 band(bandGeom 的下标)的第几行。 */
export interface PlacedCutBar { bar: CutBar; s: number; e: number; band: number; row: number }

/**
 * 排横杠:node 落不到 band 上(bandOf 返回 -1)、整条在图外、起点晚于终点的丢掉;同一条 band 上交叠的错行(按起点)。
 */
export function placeCutBars(dates: readonly string[], bars: readonly CutBar[], bandOf: (node: string) => number): PlacedCutBar[] {
  if (!dates.length) return []
  const byBand = new Map<number, { start_idx: number; end_idx: number; bar: CutBar }[]>()
  for (const bar of bars) {
    const band = bandOf(bar.node)
    if (band < 0 || bar.start > bar.end || bar.start > dates[dates.length - 1] || bar.end < dates[0]) continue
    const s = startIndex(dates, bar.start), e = endIndex(dates, bar.end)
    if (s > e) continue
    const list = byBand.get(band) ?? []
    list.push({ start_idx: s, end_idx: e, bar })
    byBand.set(band, list)
  }
  const out: PlacedCutBar[] = []
  for (const [band, items] of byBand) {
    for (const p of packLanes(items)) out.push({ bar: p.bar, s: p.start_idx, e: p.end_idx, band, row: p.lane })
  }
  return out
}

/** 一条横杠中线的 y(副图画布坐标);这条 band 不在时为 null。 */
export function cutBarY(bandGeom: readonly BandGeom[], p: Pick<PlacedCutBar, 'band' | 'row'>): number | null {
  const g = bandGeom[p.band]
  return g ? g.top + CUT_BAR_TOP + p.row * CUT_BAR_ROW_H : null
}

/** 一条横杠两头端头的 x(副图画布坐标):toPx 是下标 → 像素,bw 是一根 K 线宽多少像素。 */
export function cutBarEnds(p: Pick<PlacedCutBar, 's' | 'e'>, toPx: (i: number) => number, bw: number): { x0: number; x1: number } {
  return { x0: toPx(p.s) - MARK_HALF_W * bw, x1: toPx(p.e) + MARK_HALF_W * bw }
}

/** 按住的那个端头:第 line 行第 block 块的哪一头(点事件 node 两头一起挪,按的是哪一头照实记,换算日子要用) */
export interface CutEndGrab { line: number; block: number; which: HeadEnd }

/**
 * 副图上这一点(x、y,副图画布坐标)按住了哪条拖得动的横杠(bar.drag 不为 null)的哪个端头:离端头左右 CUT_GRAB_PX
 * 以内、上下在端头高度加 CUT_GRAB_Y_PAD 以内;两个端头都够得着时取近的那个。toPx、bw 同 cutBarEnds。没有为 null。
 */
export function cutEndHit(placed: readonly PlacedCutBar[], bandGeom: readonly BandGeom[], toPx: (i: number) => number,
                          bw: number, x: number, y: number): CutEndGrab | null {
  let best: { d: number; at: CutEndGrab } | null = null
  for (const p of placed) {
    const drag = p.bar.drag
    const cy = drag ? cutBarY(bandGeom, p) : null
    if (!drag || cy === null || Math.abs(y - cy) > CUT_TICK_H / 2 + CUT_GRAB_Y_PAD) continue
    const { x0, x1 } = cutBarEnds(p, toPx, bw)
    for (const [which, ex] of [['start', x0], ['end', x1]] as const) {
      const d = Math.abs(x - ex)
      if (d > CUT_GRAB_PX || (best && best.d <= d)) continue
      best = { d, at: { line: drag.line, block: drag.block, which } }
    }
  }
  return best?.at ?? null
}

/**
 * 端头拖到了 x 轴上的 v(下标,带小数)时落在哪根 K 线:起点端头在 K 线左边(中心往左 MARK_HALF_W 根)、终点端头在右边,
 * 取端头离得最近的那根;夹在 [0, n - 1] 里。
 */
export function cutEndIndex(v: number, which: HeadEnd, n: number): number {
  return Math.max(0, Math.min(n - 1, Math.round(which === 'start' ? v + MARK_HALF_W : v - MARK_HALF_W)))
}

/** 横杠的 custom 系列(数据每项 [起点下标, 终点下标],别的按 dataIndex 从 placed 取)。 */
export function cutBarsSeries(placed: readonly PlacedCutBar[], bandGeom: readonly BandGeom[]): Record<string, unknown> {
  return {
    type: 'custom', name: CUT_BAR_SERIES, xAxisIndex: 0, yAxisIndex: 0, clip: true, silent: true, animation: false,
    data: placed.map(p => [p.s, p.e]), encode: { x: [0, 1] }, z: Math.min(CUT_BAR_Z, SUB_TITLE_Z - 1), tooltip: { show: false },
    renderItem: (params: any, api: any) => {
      const p = placed[params.dataIndex]
      const y = p ? cutBarY(bandGeom, p) : null
      if (!p || y === null) return { type: 'group', children: [] }
      const bw = api.size([1, 0])[0]
      const { x0, x1 } = cutBarEnds(p, (i) => api.coord([i, 0])[0], bw)
      const { dashed, startStated, endStated, mark } = p.bar
      const lw = dashed ? CUT_DASHED_W : CUT_LINE_W
      const half = (dashed ? CUT_DASHED_TICK_H : CUT_TICK_H) / 2
      const tickW = (on: boolean) => (dashed ? (on ? CUT_DASHED_TICK_ON_W : CUT_DASHED_TICK_W) : (on ? CUT_TICK_ON_W : CUT_TICK_W))
      const seg = (a: [number, number], b: [number, number], w: number, color: string, dash?: [number, number]) => ({
        type: 'line', shape: { x1: a[0], y1: a[1], x2: b[0], y2: b[1] },
        style: { stroke: color, lineWidth: w, ...(dash ? { lineDash: dash } : {}) },
      })
      const parts: [[number, number], [number, number], number, boolean][] = [
        [[x0, y], [x1, y], lw, dashed],
        [[x0, y - half], [x0, y + half], tickW(startStated), false],
        [[x1, y - half], [x1, y + half], tickW(endStated), false],
      ]
      // 白边垫在底下(整段实线),黑线压在上面
      const children: any[] = [
        ...parts.map(([a, b, w]) => seg(a, b, w + 2 * CUT_HALO, CUT_HALO_COLOR)),
        ...parts.map(([a, b, w, d]) => seg(a, b, w, INK, d ? CUT_DASH : undefined)),
      ]
      if (mark) {
        children.push({
          type: 'text', z2: 1,
          style: { text: mark, x: x0 + CUT_TEXT_PAD, y, align: 'left', verticalAlign: 'middle',
                   font: `${CUT_FONT_PX}px ${MONO}`, fill: INK, backgroundColor: CUT_HALO_COLOR, padding: [0, 2] },
        })
      }
      return { type: 'group', children }
    },
  }
}
