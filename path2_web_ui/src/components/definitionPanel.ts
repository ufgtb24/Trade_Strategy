/**
 * 定义面板(./DefinitionPanel.vue)的几何:默认放在哪。纯函数,与 DOM 解耦,可单测(jsdom 量不到矩形);拖动后整块
 * 留在窗口里用 ./feedbackPanel.ts 的 clampToViewport(和反馈面板同一条)。
 */
import { clampToViewport, type Pt, type Size } from './feedbackPanel'

/** 面板默认贴着放的那一块(视口坐标):左右边与上沿。「[」特征列表里是选中的那一行(左右取列表的两边)。 */
export interface DefAnchor { left: number; right: number; top: number }

/** 面板和它贴着的那一块之间留多宽(像素,待验证) */
export const DEF_GAP = 4

/**
 * 默认位置(左上角):贴在锚的右边、上沿和锚对齐(规格 D6:右边放不下就到左边);两边都放不下时放在空得多的那一边;
 * 最后整块钳进窗口(放不下的那一截往里挪,宁可盖住锚的一部分)。
 */
export function placeBeside(a: DefAnchor, size: Size, viewport: Size, gap = DEF_GAP): Pt {
  const right = a.right + gap
  const left = a.left - gap - size.w
  let x: number
  if (right + size.w <= viewport.w) x = right
  else if (left >= 0) x = left
  else x = viewport.w - a.right >= a.left ? right : left
  return clampToViewport({ x, y: a.top }, size, viewport)
}
