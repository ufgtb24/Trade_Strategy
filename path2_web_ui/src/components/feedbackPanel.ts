/**
 * 反馈(spec 6.13)作答面板与 feedback 工具在界面上的纯函数(不碰 Vue、ECharts、store),
 * 面板组件见 FeedbackPanel.vue,接线见 KlineChart.vue:
 * - panelKeyAction:面板开着时这一下按键归不归面板——Enter 保存(焦点在面板的按钮上也是保存,浏览器默认的
 *   「Enter 点按钮」被截下;按住不放的自动重复截下但不存)、Esc 退一层(annotate/escLayers.ts);Shift+Enter 不截(note 是多行文本区,它在里面是换行);输入法组字中(isComposing,或 keyCode 229)一律不截:中文理由组字时
 *   Enter 是上屏、Esc 是取消组字。焦点在面板外的输入框里(左栏顶行的代码框、侧栏的 note 等)时也不截,按键归那个框。
 *   ←/→ 不截,照旧在族里走(面板不抢焦点就是为了它);
 * - keepsKeyInPanel / typesText:焦点在面板里时的守卫——按键只作用于面板里的东西,不走到页面的全局快捷键
 *   (Delete 删框或整条反馈、PageUp / PageDown 换股、Shift+F / Shift+B 点亮工具、←/→ ↑/↓ 走动……);
 *   空格在不打字的地方(按钮)不做浏览器默认的「点一下」;
 * - isOnScrollbar:按下的地方是不是元素自己的滚动条(按在滚动条上是滚动,不算「点面板外」);
 * - placePanel:面板的默认位置——横向靠在它管的那段日期的竖带旁边(不压竖带),底边贴住副图上方显示栏的上沿
 *   (显示栏和副图都露着);clampToViewport:按住页头拖动时,面板整块留在视口里;
 * - rangeBandPx:贯穿主副图的竖带(拖选中的那条、选中的反馈那条)的左右(像素):整根 K 线对齐,裁到图区内;
 * - selectedBandPx:选中的反馈那条竖带,另给出哪一侧被图区裁掉(那一侧不画边线);
 * - NOTE_MAX_H / noteHeight:原话每一行的文本区随内容长高,到上限为止(再多就在框里滚动;LinesEditor 用);
 * - cannotSaveYet:save 一类按钮灰着时的悬停「还存不了：」+ 原因(反馈、样本 note、cut 三个面板共用);
 * - NOT_SAVED_TIP:存了没存成时 not saved 的悬停(反馈、cut 两个面板共用)。
 */
import { bi, biJoin, type Bi } from '../i18n/tipText'

/** save 一类按钮点不了(灰)时的悬停:「还存不了：」后接原因 */
export function cannotSaveYet(why: Bi): Bi {
  return biJoin([bi('cannot save yet: ', '还存不了：'), why])
}

/** not saved 的悬停:不叫他刷新,一刷新写的就没了 */
export const NOT_SAVED_TIP = bi('not saved. What you wrote and set here is still here: save again to retry; do not reload the page, '
  + 'that drops it. The reason is under save rejected at the top',
  '没存成。你在这里写的、拨的都还在：再点一次 save 就是再试；别刷新页面，一刷新就没了。原因在页头的 save rejected 里')

/** 判定要用到的按键字段(KeyboardEvent 的子集,单测好造)。 */
export interface KeyLike {
  key: string
  isComposing?: boolean
  keyCode?: number
  shiftKey?: boolean
  repeat?: boolean
  ctrlKey?: boolean
  metaKey?: boolean
  altKey?: boolean
}

export type PanelKeyAction = 'save' | 'back' | 'ignore' | null

/** 输入法组字中:组字期间的按键 keyCode 恒为 229(有的浏览器上屏那一下 isComposing 已为假,靠它兜住)。 */
export function isComposingKey(e: Pick<KeyLike, 'isComposing' | 'keyCode'>): boolean {
  return !!e.isComposing || e.keyCode === 229
}

/**
 * 面板开着时这一下按键归面板做什么:'save'、'back'(Esc 退一层:先退叠在面板上的层,没有了才关面板,
 * 见 annotate/escLayers.ts)、'ignore'(截下不做事:按住 Enter 的自动重复),或 null(不截,照常往下传)。
 * @param e 按键
 * @param outsideEditable 焦点在面板外的输入框 / 文本区 / 可编辑元素、或 OWN_KEYS 里
 */
export function panelKeyAction(e: KeyLike, outsideEditable = false): PanelKeyAction {
  if (isComposingKey(e) || outsideEditable) return null
  if (e.ctrlKey || e.metaKey || e.altKey) return null
  // 按住 Enter 的自动重复不存:按住 Enter 开面板时,重复的那几下不能顺手把它存了(截下但不做事)
  if (e.key === 'Enter') return e.shiftKey ? null : e.repeat ? 'ignore' : 'save'
  if (e.key === 'Escape') return 'back'
  return null
}

/** 焦点在这些里面(面板之外)时按键归它们,开着的面板不截:样本的 note 那一块(Enter 存它、Esc 退它)、展开着的
 *  pattern 下拉(都带 data-own-keys)、对话框、右键菜单。图上的 Enter 也照它让(KlineChart.vue)。 */
export const OWN_KEYS = '[data-own-keys], .backdrop, [role="dialog"], dialog, .driver-menu'

/** 只按下修饰键本身:焦点在面板里也照常往下传(按住 Ctrl 锁十字线等要知道它按着)。 */
const MODIFIER_KEYS = new Set(['Shift', 'Control', 'Alt', 'Meta', 'AltGraph', 'CapsLock'])

/**
 * 焦点在面板里的任何元素上(note、按钮)时,这一下按键要不要挡在面板里、不往页面的全局快捷键传。
 * 一律挡,只放修饰键本身:焦点在面板里就等于焦点在输入框里(页面的快捷键对输入框本来就不接),
 * 挡下的有 Delete(会删框或整条反馈)、PageUp / PageDown(会换股)、Shift+F / Shift+B(会点亮工具)、
 * ←/→ ↑/↓(会走动)、Shift+C / Shift+L / Shift+R 等。只挡往外传,不挡浏览器默认(在 note 里 Delete 照样删字、
 * PageUp 照样挪光标),也不挡面板里的元素自己接这一下;Enter、Esc 在这之前已归面板(panelKeyAction)。
 */
export function keepsKeyInPanel(e: Pick<KeyLike, 'key'>): boolean {
  return !MODIFIER_KEYS.has(e.key)
}

/** 判定「在不在打字」要用到的元素字段(HTMLElement 的子集,单测好造)。 */
export interface ElLike { tagName: string; type?: string; isContentEditable?: boolean }
/** 不打字的输入框类型:这些上面的空格不是打字 */
const NON_TEXT_INPUTS = new Set(['button', 'submit', 'reset', 'checkbox', 'radio', 'range', 'color', 'file', 'image'])

/**
 * 焦点所在的元素是不是在打字(多行文本区、可编辑区、文字类的输入框):空格在这些里面是打一个空格,
 * 在别的地方(按钮)不做浏览器默认的「点一下」(面板里的空格只由面板里的元素自己的按键处理接)。
 * 和 FeedbackPanel.vue 的 editable 不同:那个管「焦点在面板外的框里时 Enter / Esc 归那个框」,下拉框也算。
 */
export function typesText(el: ElLike | null): boolean {
  if (!el) return false
  if (el.isContentEditable || el.tagName === 'TEXTAREA') return true
  return el.tagName === 'INPUT' && !NON_TEXT_INPUTS.has((el.type ?? 'text').toLowerCase())
}

/**
 * 按下的这一点是不是落在元素自己的滚动条上:元素的框里、内容区(clientWidth × clientHeight,不含滚动条)
 * 之外的那一条。按在滚动条上是滚动,不算「点面板外」。行内元素(内容区量出来是 0)没有滚动条。
 * @param r 元素的外框(getBoundingClientRect)
 * @param el 元素的边框宽(clientLeft / clientTop)与内容区宽高(clientWidth / clientHeight)
 * @param x 按下处的横坐标(视口坐标,同 clientX)
 * @param y 按下处的纵坐标(视口坐标,同 clientY)
 */
export function isOnScrollbar(r: { left: number; top: number; right: number; bottom: number },
                            el: { clientLeft: number; clientTop: number; clientWidth: number; clientHeight: number;
                                  currentCSSZoom?: number },
                            x: number, y: number): boolean {
  if (el.clientWidth <= 0 || el.clientHeight <= 0) return false
  if (x < r.left || x >= r.right || y < r.top || y >= r.bottom) return false
  const z = el.currentCSSZoom || 1   // 在放大的栏里(./textScale.ts):外框是视口像素,client* 要乘比例
  const bl = el.clientLeft * z, bt = el.clientTop * z, cw = el.clientWidth * z, ch = el.clientHeight * z
  const dx = x - r.left - bl, dy = y - r.top - bt
  const innerW = r.right - r.left - 2 * bl, innerH = r.bottom - r.top - 2 * bt
  return (dx >= cw && dx < innerW) || (dy >= ch && dy < innerH)
}

export interface Pt { x: number; y: number }
export interface Size { w: number; h: number }

/**
 * 面板落点要用的几样(视口坐标,图表组件量出来给面板):
 * - band:面板管的那段日期的竖带露在图区里的左右;整段在图窗外为 null;
 * - bottom:面板底边贴住的那条线(副图上方显示栏的上沿);
 * - left / right:面板左右不出这个范围(图表区的左右:不压左侧列表和右侧栏)。
 */
export interface PanelAnchor { band: { left: number; right: number } | null; bottom: number; left: number; right: number }

/** 面板离竖带的距离、底边离显示栏的距离(像素,待验证)。 */
export const PANEL_GAP = 8
export const PANEL_BAR_GAP = 4

/**
 * 面板的左上角(视口坐标)。横向:靠在竖带右边;右边放不下翻到竖带左边;两边都放不下(竖带太宽)贴住右边界,
 * 这时会压住竖带的一部分;竖带不在图窗里时放在左右范围的正中。纵向:底边贴住 bottom(显示栏上沿),
 * 上边放不下(主图太矮)贴住视口上沿。
 */
export function placePanel(a: PanelAnchor, size: Size, gap = PANEL_GAP): Pt {
  const hi = Math.max(a.left, a.right - size.w)
  let x: number
  if (!a.band) x = Math.min(Math.max((a.left + a.right - size.w) / 2, a.left), hi)
  else if (a.band.right + gap + size.w <= a.right) x = a.band.right + gap
  else if (a.band.left - gap - size.w >= a.left) x = a.band.left - gap - size.w
  else x = hi
  return { x, y: Math.max(0, a.bottom - PANEL_BAR_GAP - size.h) }
}

/** 拖动后的左上角:整块留在视口里(面板比视口还大时贴住左上)。 */
export function clampToViewport(p: Pt, size: Size, viewport: Size): Pt {
  return { x: Math.min(Math.max(p.x, 0), Math.max(0, viewport.w - size.w)),
           y: Math.min(Math.max(p.y, 0), Math.max(0, viewport.h - size.h)) }
}

/**
 * 拖选竖带的左右:K 线下标 i0..i1(i0 ≤ i1)整根覆盖,toPx 给某根 K 线中心的像素(相对图容器),
 * 一根 K 线宽取相邻两根中心之差;裁到图区 [plotLeft, plotRight]。整段都在图区外时为 null。
 */
export function rangeBandPx(i0: number, i1: number, toPx: (i: number) => number,
                            plotLeft: number, plotRight: number): { left: number; width: number } | null {
  const bw = Math.abs(toPx(i0 + 1) - toPx(i0))
  const left = Math.max(plotLeft, Math.min(toPx(i0), toPx(i1)) - bw / 2)
  const right = Math.min(plotRight, Math.max(toPx(i0), toPx(i1)) + bw / 2)
  return right > left ? { left, width: right - left } : null
}

/**
 * 选中的那条反馈的竖带:左右同 rangeBandPx;另给出哪一侧被图区裁掉了(范围伸到图窗之外),那一侧不画边线,
 * 免得把图窗的边当成范围的头或尾。
 */
export function selectedBandPx(i0: number, i1: number, toPx: (i: number) => number, plotLeft: number, plotRight: number,
): { left: number; width: number; cutLeft: boolean; cutRight: boolean } | null {
  const band = rangeBandPx(i0, i1, toPx, plotLeft, plotRight)
  if (!band) return null
  const bw = Math.abs(toPx(i0 + 1) - toPx(i0))
  return { ...band, cutLeft: Math.min(toPx(i0), toPx(i1)) - bw / 2 < plotLeft,
           cutRight: Math.max(toPx(i0), toPx(i1)) + bw / 2 > plotRight }
}

/** 原话一行的文本区最高多高(像素,待验证):约八行,再多就在框里滚动。 */
export const NOTE_MAX_H = 160

/** 原话一行的文本区该有的高度:内容高 contentH 加上下边框 borderH,不超过上限。 */
export function noteHeight(contentH: number, borderH: number, max = NOTE_MAX_H): number {
  return Math.min(contentH + borderH, max)
}
