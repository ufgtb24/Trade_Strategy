/**
 * 主图上给逐天题要他答的几天编号:左栏 questions 页开着的那一行并了几天(stores/questions.ts 的 days)时,每一天的 K 线下面挂
 * 一个小方块,写它在题里排第几,一条细线连到那根 K 线。照他现在点的画:白底还没答、黑底白字 upheld(还带)、灰底
 * 划掉 cleared(不带),drop / later 也是划掉。只靠深浅和那一道划线分,不靠色相。
 *
 * 他标的那几天(拿来比的)写在 K 线区顶上:一段横杠、旁边 `feedback`,一条细线垂到那几天最高的那根 K 线。
 *
 * 挨着的几天方块放不下时往下错行:横向碰得上的算一簇,一簇从里面最低的那根 K 线往下排;快排出 K 线区时整簇往上提。
 */
import { endIndex, startIndex } from '../annotate/boxGeometry'
import { MONO } from './fonts'

/** 系列名(按名字合并更新;e2e 按它找) */
export const ASKED_DAYS_SERIES = 'asked-days'
/** 方块多宽、多高,离 K 线多远,两块之间至少隔多少 */
export const ASKED_W = 18
export const ASKED_H = 14
const DROP = 10
const GAP = 2
const DARK = '#333333'
const OFF = '#cccccc'

/** 要编号的一天:n 是它在题里排第几;value 是他现在点的(没点为 null)。 */
export interface AskedDay { date: string; n: number; value: string | null }

/**
 * 几个方块的上沿放在哪(像素)。xs 是各天的横坐标(从左到右),lows 是各天 K 线最低处的纵坐标(越大越低),bottom 是 K 线区下沿。
 */
export function askedTops(xs: readonly number[], lows: readonly number[], bottom: number): number[] {
  const out: number[] = []
  for (let a = 0; a < xs.length;) {
    let b = a + 1
    while (b < xs.length && xs[b] - xs[b - 1] < ASKED_W + GAP) b++
    const ends: number[] = []   // 每一行最右边那块的中线
    const lane = xs.slice(a, b).map((x) => {
      const free = ends.findIndex(e => x - e >= ASKED_W + GAP)
      const k = free < 0 ? ends.length : free
      ends[k] = x
      return k
    })
    const row = ASKED_H + GAP
    const top = Math.min(Math.max(...lows.slice(a, b)) + DROP, bottom - ends.length * row)
    for (const k of lane) out.push(top + k * row)
    a = b
  }
  return out
}

/** 几天编号的 custom 系列;不在这张图上的丢掉。bars 是全部 K 线(取最低价,连同左右各一根,方块不压住挨着的);marked 是他标的
 *  那几天 [起, 止](没有要编号的为 null)。 */
export function askedDaysSeries(bars: readonly { date: string; h: number; l: number }[], days: readonly AskedDay[],
                                marked: readonly [string, string] | null): Record<string, unknown> {
  const at = new Map(bars.map((b, i) => [b.date, i]))
  const items = days.flatMap((d) => {
    const i = at.get(d.date)
    return i === undefined ? [] : [{ ...d, i, low: Math.min(...bars.slice(Math.max(0, i - 1), i + 2).map(b => b.l)) }]
  }).sort((a, b) => a.i - b.i)
  const dates = bars.map(b => b.date)
  const inside = marked && bars.length && marked[1] >= dates[0] && marked[0] <= dates[dates.length - 1]
  const [ms, me] = inside ? [startIndex(dates, marked[0]), endIndex(dates, marked[1])] : [0, -1]
  const tops = bars.slice(ms, me + 1).map(b => b.h)
  const high = tops.length ? { i: ms + tops.indexOf(Math.max(...tops)), h: Math.max(...tops) } : null
  return {
    type: 'custom', name: ASKED_DAYS_SERIES, xAxisIndex: 0, yAxisIndex: 0, data: [...items.map(d => [d.i, bars[d.i].l]), ...(high ? [[high.i, high.h]] : [])], silent: true, z: 17,
    encode: { x: 0 }, clip: true, tooltip: { show: false },
    renderItem: (params: any, api: any) => {
      if (high && params.dataIndex === items.length) return markedGroup(params, api, ms, me, high)
      const pts = items.map(d => api.coord([d.i, d.low]) as [number, number])
      const cs = params.coordSys
      const k = params.dataIndex
      const top = askedTops(pts.map(p => p[0]), pts.map(p => p[1]), cs.y + cs.height)[k]
      const x = pts[k][0]
      const d = items[k]
      const from = api.coord([d.i, bars[d.i].l])[1] + 2
      const dark = d.value === 'upheld'
      return { type: 'group', children: [
        ...(top > from ? [{ type: 'line', shape: { x1: x, y1: from, x2: x, y2: top }, style: { stroke: DARK, lineWidth: 1 } }] : []),
        { type: 'rect', z2: 1, shape: { x: x - ASKED_W / 2, y: top, width: ASKED_W, height: ASKED_H, r: 2 },
          style: { fill: dark ? DARK : d.value === null ? '#ffffff' : OFF, stroke: DARK, lineWidth: 1 } },
        { type: 'text', z2: 2, style: { text: String(d.n), x, y: top + ASKED_H / 2, align: 'center', verticalAlign: 'middle',
                                       font: `bold 11px ${MONO}`, fill: dark ? '#ffffff' : '#000000' } },
        ...(d.value !== null && !dark ? [{ type: 'line', z2: 3, style: { stroke: DARK, lineWidth: 1.5 },
          shape: { x1: x - ASKED_W / 2 + 2, y1: top + ASKED_H / 2, x2: x + ASKED_W / 2 - 2, y2: top + ASKED_H / 2 } }] : []),
      ] }
    },
  }
}

/** 他标的那几天:顶上一段横杠、旁边的字,一条细线垂到最高的那根 K 线。字在横杠左边,左边放不下时在右边。 */
function markedGroup(params: any, api: any, from: number, to: number, high: { i: number; h: number }) {
  const cs = params.coordSys
  const half = api.size([1, 0])[0] / 2
  const x0 = api.coord([from, 0])[0] - half
  const x1 = api.coord([to, 0])[0] + half
  const y = cs.y + 8
  const [x, tip] = api.coord([high.i, high.h])
  const line = (a: number, b: number, c: number, d: number, w: number) =>
    ({ type: 'line', shape: { x1: a, y1: b, x2: c, y2: d }, style: { stroke: DARK, lineWidth: w } })
  const left = x0 - cs.x > 60
  return { type: 'group', children: [
    ...(tip - 3 > y ? [line(x, y, x, tip - 3, 1)] : []), line(x0, y, x1, y, 3),
    { type: 'text', z2: 1, style: { text: 'feedback', x: left ? x0 - 3 : x1 + 3, y, align: left ? 'right' : 'left', verticalAlign: 'middle',
                                   font: `11px ${MONO}`, fill: '#000000', backgroundColor: '#ffffff', padding: [0, 2] } },
  ] }
}
