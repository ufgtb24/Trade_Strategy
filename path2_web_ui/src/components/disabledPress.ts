/**
 * 点在点不了的按钮上:无事发生。
 *
 * 浏览器对禁用的按钮不派发 mousedown / click(按钮或外层上的 @mousedown.prevent 也就碰不到它),却照样把焦点从
 * 原话、输入框里拿走(落到 body):光标没了,pattern 定义那一块「焦点离开就存」还会因此存一次。pointerdown 照常
 * 派发、照常冒泡,在 window 的捕获阶段取消它的默认动作,焦点就留在原处(App.vue 挂上)。
 * 只管禁用的按钮(连同按钮里的字);能点的按钮、别的元素照旧。
 */
export function keepFocusOnDisabled(e: Event): void {
  const t = e.target
  if (t instanceof Element && t.closest('button:disabled')) e.preventDefault()
}
