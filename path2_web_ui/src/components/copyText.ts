/**
 * 把一行字放进剪贴板,底部提示条写明复制了什么、或没复制成(「复制指代」stores/copyRef.ts 与题号 QuestionId.vue 共用)。
 * 写成普通函数、不挂在 store 上:开发服务器热更新时,已经开着的页面拿得到新函数,拿不到 store 里新加的方法。
 */
import { useViewStore } from '../stores/view'

export function copyText(text: string): void {
  const view = useViewStore()
  const failed = () => view.showToast(`copy failed  ${text}`)
  const p = navigator.clipboard?.writeText(text)
  if (p) void p.then(() => view.showToast(`copied  ${text}`), failed)
  else failed()
}
