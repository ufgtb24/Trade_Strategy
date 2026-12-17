/**
 * 鼠标键(或触控、笔)此刻按没按着,以及「等松手再做」。给自己弹出来的东西用:正在拖框、拖反馈的竖带、平移图窗时
 * 不弹,等松手再弹(通知区 save rejected 自己展开,NoticeArea.vue)。
 *
 * 监听挂在 window 的捕获阶段,只挂一次(installPointerHeld;要在可能按着之前挂好,用它的组件在 setup 里调):按下记成按着;松开、取消(pointercancel)、窗口失焦都算
 * 松手(失焦时收不到松开,不复位就会一直等下去),松手时把攒着的事依次做掉。弹层点外面吞掉的那一下按下
 * (stores/popovers.ts,挂得比这里早)这里收不到,它随后的松开也一样收不到,两边一致:那一下本来就没起拖动。
 */

let held = false
let waiters: (() => void)[] = []
let installed = false

function onDown() { held = true }
function onUp() {
  held = false
  const run = waiters
  waiters = []
  for (const f of run) f()
}

/** 挂上监听;再调不重复挂。 */
export function installPointerHeld(): void {
  if (installed) return
  installed = true
  window.addEventListener('pointerdown', onDown, true)
  window.addEventListener('pointerup', onUp, true)
  window.addEventListener('pointercancel', onUp, true)
  window.addEventListener('blur', onUp)
}

/** 此刻按着没有 */
export function pointerHeld(): boolean {
  installPointerHeld()
  return held
}

/** 没按着就马上做;按着就等松手再做。 */
export function whenPointerReleased(f: () => void): void {
  installPointerHeld()
  if (held) waiters.push(f)
  else f()
}
