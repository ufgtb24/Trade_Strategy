/**
 * 题面、说明里提到的「股票 + 日期」:把一段字切成普通的字和指着一张图的字(components/ChartRefText.vue 画成能点的)。
 * 纯函数,不碰界面。
 *
 * 认的写法(会话写题时的写法):
 * - `YYAI 2025-08-28`;后面带一头的算一段,指着起点那天:`CBUS 2023-01-20～03-15`、`YYAI 2025-08-28～29`;
 * - `GOVX（2022-09-09 那条）`:能点的只是股票代码(括号不拆开),指着括号里的那天;
 * - 省了年份的 `CAPR 12-10`:照同一道题里(context)这只股票写全的日期补年份,取离它最近的那一年;没有写全的日期、
 *   或几个日期补出来的年份不一样,就不认——指错图比不能点更糟。
 * 没跟日期的股票代码(「GEVO 那天」)、隔着字的日期(「SMX 这一版认的阶跃 11-25」)不认。
 */
import { parseLink } from './directLinks'

export interface ChartRef { symbol: string; date: string }
/** 一小段字;ref 是它指着的那张图(普通的字为 null)。 */
export interface RefSeg { text: string; ref: ChartRef | null }

const MENTION = /(?<![A-Za-z0-9_.^-])(\^?[A-Z]{1,5}(?:[.-][A-Z]{1,2})?)( +|\s*[（(]\s*)(\d{4}-)?(\d{2}-\d{2})(?![\d-])(?:\s?[～~…]\s?(?:\d{4}-)?(?:\d{2}-)?\d{2}(?![\d-]))?/g

/** 股票加日期合不合法(日期这一天存在),照直达链接的规则认。 */
const isRef = (symbol: string, date: string): boolean =>
  parseLink(`#${new URLSearchParams({ symbol, date })}`)?.kind === 'chart'

const dayNumber = (date: string): number => Date.parse(`${date}T00:00:00Z`) / 86_400_000

/** 省了年份的月日 md,照写全的日期 full 补成离它最近的那一年(那天不存在的年份跳过)。 */
function nearest(symbol: string, md: string, full: string): string | null {
  const year = Number(full.slice(0, 4))
  const days = [year - 1, year, year + 1].map(y => `${y}-${md}`).filter(d => isRef(symbol, d))
  const gap = (d: string) => Math.abs(dayNumber(d) - dayNumber(full))
  return days.length ? days.reduce((a, b) => (gap(b) < gap(a) ? b : a)) : null
}

/** 一段字切成小段;context 是补年份时看的字(整道题的字,缺省就是这一段)。各小段连起来就是原文。 */
export function chartRefSegs(text: string, context: string = text): RefSeg[] {
  const full = new Map<string, string[]>()
  for (const [, symbol, , year, md] of context.matchAll(MENTION)) {
    if (year && isRef(symbol, year + md)) full.set(symbol, [...(full.get(symbol) ?? []), year + md])
  }
  const dateOf = (symbol: string, year: string | undefined, md: string): string | null => {
    if (year) return isRef(symbol, year + md) ? year + md : null
    const dates = new Set((full.get(symbol) ?? []).map(f => nearest(symbol, md, f)))
    return dates.size === 1 ? [...dates][0] : null
  }
  const segs: RefSeg[] = []
  let at = 0
  for (const m of text.matchAll(MENTION)) {
    const [whole, symbol, sep, year, md] = m
    const date = dateOf(symbol, year, md)
    if (!date) continue
    if (m.index > at) segs.push({ text: text.slice(at, m.index), ref: null })
    const shown = sep.trim() ? symbol : whole
    segs.push({ text: shown, ref: { symbol, date } })
    at = m.index + shown.length
  }
  if (at < text.length) segs.push({ text: text.slice(at), ref: null })
  return segs
}

/** 这张图的直达链接(落在 compare;格式见 directLinks.ts),给 <a href> 用:中键、Ctrl+点在新标签页打开。 */
export function chartRefHash(ref: ChartRef, pattern: string): string {
  return `#${new URLSearchParams({ ...ref, pattern, mode: 'compare' })}`
}
