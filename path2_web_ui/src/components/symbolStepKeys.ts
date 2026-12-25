/**
 * 看过的股票之间走的快捷键(App.vue 挂在 window 的 keydown 上;走法在 stores/symbolSteps.ts,箭头在 ChartHeader.vue):
 * Alt+, 后退,Alt+. 前进。只在标注块起作用。按住不放只走一步。
 *
 * 焦点在输入框、下拉框里时不响应(keyGuard.ts,同找图清单的翻页键)。左栏的 symbol 输入框例外:里面写的就是现在这只
 * 股票时照样走(输代码回车开了图,光标还留在框里);正在改成别的代码时不走。
 * 认物理键位(e.code):中文标点状态下 e.key 不是 , 和 .。
 */
import { useViewStore } from '../stores/view'
import { useSymbolStepsStore } from '../stores/symbolSteps'
import { focusBlocksKeys } from './keyGuard'

const DIR: Record<string, 'back' | 'forward'> = { Comma: 'back', Period: 'forward' }

export function onSymbolStepKey(e: KeyboardEvent): void {
  if (!e.altKey || e.shiftKey || e.ctrlKey || e.metaKey || e.isComposing) return
  const dir = DIR[e.code]
  const view = useViewStore()
  if (!dir || view.scanView) return
  const el = document.activeElement
  const idleSymbolInput = el instanceof HTMLInputElement && el.matches('.symbol-input') && el.value === view.symbol
  if (!idleSymbolInput && focusBlocksKeys()) return
  e.preventDefault()
  if (!e.repeat) useSymbolStepsStore().go(dir)
}
