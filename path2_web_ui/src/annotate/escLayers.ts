/**
 * 反馈作答面板的 Esc 逐层退(spec 第 1 节「按键」,`.scratch/feedback-atom-concept/spec.md`):面板上临时叠着的几层
 * 按固定的先后退,都退完了才关面板。登记处是普通对象、不碰 Vue(单测好造);面板那一份在 stores/feedback.ts,
 * 面板组件(components/FeedbackPanel.vue)按 Esc 时经它退一层,显示栏(components/WalkStatusBar.vue)的 Esc 悬停
 * 用 ESC_LAYER_TIP 写这一下退的是哪一层。样本的 note(stores/sampleNote.ts)、副图上起切法记录的 cut 面板
 * (stores/bandCut.ts,显示栏同样照它写)各有一份。
 */
import { bi, type Bi } from '../i18n/tipText'

/**
 * 面板上会临时叠着、Esc 先退的几层,从上到下(spec 第 1 节「按键」:Esc 先关提示、再关对照窗、再退出「等你在图上
 * 拖一段」、最后关面板;def 打开的面板排在提示之后、对照窗之前):hints = 原话编辑器弹出的提示列表;def = 原话编辑器
 * 工具行 `def` 打开的那块定义面板(components/DefinitionPanel.vue;规格 `.scratch/def-nearby-gray-disabled/spec.md` D9);
 * peek = 对照窗(stores/atomPeek.ts;它不属于哪个
 * 面板,开着时各个面板都把它算作叠在自己上面的一层,见 createEscLayers 的 shared);await_drag = 等你在图上拖一段——
 * 点了行首块上的 `add` 给补认日期,或点了 `+stretch`、现象时段的日期给现象时段(stores/lineDraft.ts 的 awaiting);
 * 退掉它只是不再等,补认留着、不带日期,新挂的现象时段什么都不留,重拖的照旧;
 * tool = 亮着的画图工具(stores/annotation.ts 的 toolEscLayer,也不属于哪个面板):按 Esc 是熄工具,不能把写了一半的面板关掉。
 * 先后是固定的,和哪一层先叠上去无关。
 */
export const ESC_LAYERS = ['hints', 'def', 'peek', 'await_drag', 'tool'] as const
export type EscLayer = typeof ESC_LAYERS[number]
/** 显示栏 Esc 一格的悬停:这一下退掉哪一层 */
export const ESC_LAYER_TIP: Record<EscLayer, Bi> = {
  hints: bi('Esc: close the hint list', 'Esc：收起提示列表'),
  def: bi('Esc: close the panel opened by def', 'Esc：关掉 def 打开的面板'),
  peek: bi('Esc: close the 对照窗', 'Esc：关掉对照窗'),
  await_drag: bi('Esc: stop waiting for a drag on the chart', 'Esc：不再等你在图上拖一段'),
  tool: bi('Esc: turn off the tool', 'Esc：关掉工具'),
}

/**
 * 不属于这个面板、开着时算叠在它上面的一层(对照窗、亮着的画图工具):held 说它此刻开没开着,exit 是 Esc 退掉它时做的事。
 * 它不经 hold 登记、面板关了也不跟着退(clear 不碰它):它自己开关。
 */
export interface SharedEscLayer { layer: EscLayer; held: () => boolean; exit: () => void }

/** Esc 逐层退的登记处(反馈面板一份,在 stores/feedback.ts)。 */
export interface EscLayers {
  /**
   * 叠上一层:exit 是这一层被 Esc 退掉时要做的事(收起提示列表、退出等拖)。同一层再叠一次换成新的 exit。
   * 返回撤下这一层的函数:这一层自己收起时调(提示选完了、拖完了),撤下时不调 exit;已被换掉或退掉的不再撤。
   */
  hold(layer: EscLayer, exit: () => void): () => void
  /** 按一下 Esc:退掉最上面那一层(调它的 exit)并返回它;一层都没有返回 null(这时由调用方关面板)。 */
  escape(): EscLayer | null
  /** 最上面那一层;没有为 null。 */
  top(): EscLayer | null
  /** 面板关了:叠着的各层从上到下全部退掉(调各自的 exit);shared 的层不碰。 */
  clear(): void
}

/**
 * 建一个 Esc 逐层退的登记处;onChange 在叠上、撤下、退掉之后调(给界面重算「Esc 这一下退到哪」)。
 * shared 是不属于这个面板的层(见 SharedEscLayer):按 ESC_LAYERS 的先后和登记的层排在一起,开着时 Esc 照样退它。
 * 界面要跟着它开关重算时,在响应式里调 top(held 读的是响应式状态)。
 */
export function createEscLayers(onChange: () => void = () => {}, shared: readonly SharedEscLayer[] = []): EscLayers {
  const held = new Map<EscLayer, { exit: () => void }>()
  const sharedOn = (l: EscLayer): SharedEscLayer | null => shared.find(x => x.layer === l && x.held()) ?? null
  const top = (): EscLayer | null => ESC_LAYERS.find(l => held.has(l) || sharedOn(l)) ?? null
  const drop = (layer: EscLayer): (() => void) | null => {
    const h = held.get(layer)
    if (!h) return null
    held.delete(layer)
    onChange()
    return h.exit
  }
  return {
    hold(layer, exit) {
      const h = { exit }
      held.set(layer, h)
      onChange()
      return () => { if (held.get(layer) === h) drop(layer) }
    },
    escape() {
      const layer = top()
      if (!layer) return null
      if (held.has(layer)) drop(layer)?.()
      else sharedOn(layer)?.exit()
      return layer
    },
    top,
    clear() {
      for (const layer of ESC_LAYERS) drop(layer)?.()
    },
  }
}
