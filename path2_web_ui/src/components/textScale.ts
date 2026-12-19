/**
 * 左栏、右栏里的字单独放大(LeftPanel.vue、ChartArea.vue):鼠标停在栏里按着 Ctrl 滚滚轮,只放大这一栏里的内容,
 * 栏宽不变,图的宽高也就不变。图上的 Ctrl+滚轮是 K 线的时间缩放(klineCtrlZoom.ts),别处的是浏览器自己的整页缩放。
 *
 * 做法:栏的内容整个套 CSS zoom(字号、行高、间距一起放大,不必逐处改字号),比例另写进 --text-scale 供栏里的样式用。
 * 栏里写代码、样式时的口径:
 * - 视口像素(不随 zoom 变):getBoundingClientRect、clientX / clientY、window.innerWidth;
 *   栏宽(columnLayout.ts、stores/panels.ts)也都按视口像素记,不含比例;
 * - 栏内像素(画出来要乘比例):style 里写的 px / vw / vh、offsetWidth、clientHeight、scrollTop。
 * 两种混着算时,视口像素除以 zoomOf(元素) 换成栏内像素;position: fixed 的 left / top 用 fixedPx 写。
 */
import { nextTick } from 'vue'

/** 比例的范围与一格滚轮改多少(待验证)。不小于 1:缩小整页用浏览器自己的缩放。 */
export const TEXT_SCALE_MIN = 1
export const TEXT_SCALE_MAX = 2
export const TEXT_SCALE_STEP = 0.1

/** 夹进范围并取整到一格(0.1 累加有误差,取整后能正好滚回 1);不是有限数时按 1。 */
export function normalizeTextScale(v: unknown): number {
  if (typeof v !== 'number' || !Number.isFinite(v)) return TEXT_SCALE_MIN
  const steps = Math.round(v / TEXT_SCALE_STEP)
  return Math.min(TEXT_SCALE_MAX, Math.max(TEXT_SCALE_MIN, Math.round(steps * TEXT_SCALE_STEP * 10) / 10))
}

/**
 * 栏上的滚轮:按着 Ctrl(不带 Shift)时拦下浏览器的整页缩放,往上滚放大一格、往下缩小一格;其余放行。
 * 比例真变了时,等画面更新后发一次窗口的 resize:栏里按位置摆的浮层、按内容长高的文本区都在 resize 时重量,
 * 而放大前后栏内像素的大小可能没变,ResizeObserver 不一定响。
 */
export function onTextWheel(e: WheelEvent, scale: number, set: (v: number) => void): void {
  if (!e.ctrlKey || e.shiftKey) return
  e.preventDefault()
  if (e.deltaY === 0) return
  const next = normalizeTextScale(scale + (e.deltaY < 0 ? TEXT_SCALE_STEP : -TEXT_SCALE_STEP))
  if (next === scale) return
  set(next)
  void nextTick(() => window.dispatchEvent(new Event('resize')))
}

/** 套在栏内容上的样式;比例是 1 时不写,和没有这个功能时一样。 */
export function textScaleStyle(scale: number): Record<string, string> {
  return scale === 1 ? {} : { zoom: String(scale), '--text-scale': String(scale) }
}

/** 元素画出来时放大了多少(含祖先的 zoom);浏览器不支持、单元测试里按 1。 */
export function zoomOf(el: Element | null | undefined): number {
  return el?.currentCSSZoom || 1
}

/** 视口坐标写成 position: fixed 的 left / top / right:在放大的栏里除以比例,栏外照原样。 */
export function fixedPx(v: number): string {
  return `calc(${v}px / var(--text-scale, 1))`
}
