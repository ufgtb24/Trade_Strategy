/**
 * 左右栏的收起与拖宽:几何的常数与纯函数(组件只管量和画,怎么夹宽度都在这里)。
 *
 * - 左栏(四档,components/LeftPanel.vue)像抽屉:清单按内容排成自己的宽度(最少 LEFT_FLOOR、最多半屏,
 *   叫「内容全宽」),拖栏边不重排内容,只改露出多少;从靠图的一侧遮起,代码列在最左、最后遮。
 *   露出宽度 = min(记下的宽度, 内容全宽);记下的宽度是 null 时全开。
 * - 右栏(annotate / compare 的标注侧栏、app / scan 的诊断侧栏,components/ChartArea.vue)内容跟着宽度重排;
 *   没拖过时用各自的默认宽度,拖宽夹在 [最窄, 半屏] 里。
 * - 拖到最窄就停,不会拖成收起:收起只靠栏边的小箭头和 Shift+L / Shift+R。
 * - 栏里的字放大(textScale.ts)不改栏宽:这里的宽度都是视口像素,内容全宽指没放大时的。左栏放大后内容比栏宽,
 *   靠图一侧被遮;要看就把栏边拖出去,拖过内容全宽的那一段另记(leftWide),回到 100% 时不算。
 *
 * 数值是会话默认(spec 第 10 节「左栏抽屉的边界」「右栏拖宽的边界」,detail 类,用起来再调)。
 */

import { textScaleStyle } from './textScale'

/** 左栏内容全宽的下限:内容不足这么宽时按这么宽算。 */
export const LEFT_FLOOR = 220
/** 左栏拖到最窄的固定宽度:刚好露出代码列(找图清单三页、扫描列表的 symbol 列都在最左)。 */
export const LEFT_MIN = 70

/** 右栏的宽度范围:没拖过时的宽度与最窄(最宽统一是半屏)。 */
export interface RightSize { dflt: number; min: number }
/** 标注侧栏:最窄时 compare 下四个页签一行排得下,字段名一列加值一列不挤坏。 */
export const ANN_SIZE: RightSize = { dflt: 320, min: 300 }
/** 诊断侧栏。 */
export const DETAIL_SIZE: RightSize = { dflt: 280, min: 220 }

/**
 * 左栏拖到 w(CSS 像素)时记下的宽度。
 * full:当前内容的全宽(已含 LEFT_FLOOR 与半屏两道边);prev:拖之前记下的宽度。
 * - 夹在 [LEFT_MIN, full] 里,取整;
 * - 拖到或拖过 full:先前记下的宽度本来就不小于 full 时(这一页内容窄、栏边已经在最外面,往外拖拖不动)照旧,
 *   换回内容宽的页时还是先前拖出的宽度;否则记 null(全开)。
 */
export function leftDragged(w: number, full: number, prev: number | null): number | null {
  if (w >= full - 0.5) return prev !== null && prev >= full ? prev : null
  return Math.round(Math.max(LEFT_MIN, w))
}

/**
 * 左栏的字放大着时露出多宽(视口像素):拖出过内容全宽时按拖出的(wide),否则和没放大时一样是
 * min(记下的宽度, 内容全宽 full)。full 还没量到(0)、也没有记下的宽度时返回 null(不截)。
 */
export function leftExposed(dragged: number | null, wide: number | null, full: number): number | null {
  if (wide !== null) return wide
  if (full <= 0) return dragged
  return dragged === null ? full : Math.min(dragged, full)
}

/**
 * 左栏的字放大着时拖到 w,拖过内容全宽 full 的那一段:夹在放大后内容的宽度 scaledFull 里,取整;没拖过 full 为 null。
 * (full 以内的照 leftDragged 记。)
 */
export function leftWideDragged(w: number, full: number, scaledFull: number): number | null {
  return w <= full + 0.5 ? null : Math.round(Math.min(w, scaledFull))
}

/**
 * 右栏拖到 w 时记下的宽度:夹在 [最窄, 半屏] 里(半屏不足最窄时取最窄)。
 * viewportW:窗口宽度(CSS 像素)。
 */
export function rightDragged(w: number, size: RightSize, viewportW: number): number {
  return Math.round(Math.min(Math.max(size.min, viewportW / 2), Math.max(size.min, w)))
}

/**
 * 右栏的样式:没拖过用默认宽度;窗口变窄时 CSS 再按半屏截一道,但不窄过最窄。实际占多宽见 rightWidth。
 * scale:栏里的字放大多少(textScale.ts)。zoom 和宽度写在同一个元素上,宽度会跟着放大,所以三个宽度都先除以它,
 * 画出来的栏宽不变。
 */
export function rightStyle(dragged: number | null, size: RightSize, scale = 1): Record<string, string> {
  return { width: `${(dragged ?? size.dflt) / scale}px`, maxWidth: `${50 / scale}vw`, minWidth: `${size.min / scale}px`,
           ...textScaleStyle(scale) }
}

/**
 * 右栏开着时实际占的宽度(CSS 像素),与 rightStyle 的样式算出来的一致:没拖过用默认宽度,不超过半屏,但不窄过最窄
 * (最窄压过半屏,同 CSS 的 min-width 压过 max-width)。不在显示的那个右栏也能这样算出它开着会有多宽(图头按三种看法
 * 里最窄的图那一列收起,要知道另一种右栏的宽度,见 headerFit.ts)。收着的右栏不占宽度,由调用方按 0 算。
 * viewportW:窗口宽度(CSS 像素,同 50vw 的基准)。
 */
export function rightWidth(dragged: number | null, size: RightSize, viewportW: number): number {
  return Math.max(size.min, Math.min(dragged ?? size.dflt, viewportW / 2))
}

/** 栏边的宽度(CSS 像素,含两侧的分隔线;左右栏的栏边一样宽,components/ColumnEdge.vue 照它画)。 */
export const EDGE_W = 10
