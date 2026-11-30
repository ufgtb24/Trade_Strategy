/**
 * 面板外的哪些按下不算「点面板外」(原子反馈 spec 第 1 节「面板开着时不关面板」):浮着的面板(反馈作答面板
 * components/FeedbackPanel.vue、副图上起切法记录的 components/CutPanel.vue)在按下时问一声,有一处认领就不关,
 * 松手后焦点照样还回面板。DOM 上能标的控件用 data-feedback-keep;画在画布上、按像素才认得出的(副图 band 上当前行
 * 横杠的端头,components/KlineChart.vue 登记)走这里。
 */

const keepers = new Set<(e: MouseEvent) => boolean>()

/** 登记一处:按下落在它认领的地方时返回 true。返回撤下它的函数。 */
export function keepPress(f: (e: MouseEvent) => boolean): () => void {
  keepers.add(f)
  return () => { keepers.delete(f) }
}

/** 这一下按下有没有哪一处认领(认领了就不算点面板外)。 */
export function pressKept(e: MouseEvent): boolean {
  for (const f of keepers) if (f(e)) return true
  return false
}
