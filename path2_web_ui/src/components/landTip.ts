/** 没能落到一张图的 compare 时的悬停(答题那一格、题面与说明里能点的股票日期共用):说明是哪种原因。 */
import type { LinkProblem } from '../stores/directLinks'
import { bi, biJoin, type Bi } from '../i18n/tipText'

export function landTip(p: LinkProblem | null): Bi | null {
  if (!p) return null
  const head = bi('could not open this chart in compare: ', '没能落到这张图的 compare：')
  if (p.code === 'compare_unavailable') return biJoin([head, p.reason])
  if (p.code === 'not_found') return biJoin([head, bi(`${p.kind} not found: `, `找不到 ${p.kind}：`), p.id])
  return biJoin([head, p.raw])
}
