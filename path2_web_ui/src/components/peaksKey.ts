/**
 * Shift+K 开关参照层 peaks(App.vue 挂在 window 的 keydown 上;开关本身在图头 display 弹层的 ref 一行,
 * 规矩见 stores/refLayers.ts)。peaks 是唯一每看一张图都要重新开的显示开关(换股票自动关),所以不用开弹层也能开关。
 * 只在 peaks 能用时起作用(annotate、compare 下打开了股票);焦点在任何输入框、下拉框里不响应(keyGuard.ts):
 * 在 note 里打大写 K 是在写字。带 Shift 的理由同 columnKeys.ts。
 */
import { useRefLayerStore } from '../stores/refLayers'
import { focusBlocksKeys } from './keyGuard'

export function onPeaksKey(e: KeyboardEvent): void {
  if (!e.shiftKey || e.ctrlKey || e.metaKey || e.altKey || e.isComposing || e.repeat) return
  if (e.code !== 'KeyK') return
  const refs = useRefLayerStore()
  if (!refs.available || focusBlocksKeys()) return
  e.preventDefault()
  void refs.setPeaks(!refs.peaks)
}
