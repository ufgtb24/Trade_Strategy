/**
 * 反馈面板、副图 band 上起的 cut 面板里有没存的字时,不替他丢掉(用户 2026-12-23 定):
 * - 点面板外、按键走出面板对着的那一块:面板留着,要关按 Esc 或点 cancel;什么都没写的照旧关。两个面板和它们的 store
 *   各自看 draftUnsaved;
 * - 面板没法留着的动作(换股票、换模式、换 pattern、切到扫描块、打开另一条反馈或另一个事件),和显示栏那个关面板的按钮:动手
 *   之前问一声 mayLeave,他确认了才做。问在动作的最前面、别的状态还没变的时候;新加一处会换走面板的,也先问它。
 * 刷新、关页面由浏览器问(stores/unsaved.ts)。app 自己重跑(mapping 换了 app)时面板照旧关:那不是他的动作,没有可问的时刻。
 */
import { bi, tipText } from '../i18n/tipText'
import { useAnnotationStore } from './annotation'
import { useBandCutStore } from './bandCut'
import { useFeedbackStore } from './feedback'
import { useViewStore } from './view'

const ASK = bi('The open panel has something not saved; going on drops it. Go on?', '开着的面板里有没存的，继续就不要了。继续吗？')

/** 开着的反馈面板或 cut 面板里有没存的字(同时只开一个)。 */
export function draftUnsaved(): boolean {
  return useFeedbackStore().dirty || useBandCutStore().unsaved
}

/**
 * 能不能往下做:没有没存的字直接能;有就问一声,他确认了先关掉面板(后面的步骤不再问第二遍),不要返回 false,调用方什么都不做。
 * to:要去的图。已经在 compare 下看着同一只股票、同一个 pattern 时面板留得住,不问。
 */
export function mayLeave(to?: { symbol: string; pattern?: string | null }): boolean {
  if (!draftUnsaved()) return true
  const view = useViewStore()
  if (to && view.comparing && to.symbol === view.symbol && (to.pattern === undefined || to.pattern === useAnnotationStore().currentPattern)) return true
  if (!window.confirm(tipText(ASK))) return false
  useFeedbackStore().close()
  useBandCutStore().close()
  return true
}
