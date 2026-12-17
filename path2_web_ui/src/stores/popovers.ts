/**
 * 弹层共用的开关规矩:不挡图、没有遮罩、改了立刻生效的弹出层都照这一套开关(现在用它的是图头的显示设置
 * DisplaySettings.vue、通知区的下拉 NoticeArea.vue、页头的流程面板 FlowNav.vue)。
 *
 * - 同一时刻只开一个:current 只记一个弹层,开一个就关掉另一个。弹层开着时点另一个弹层的开关,当前这个关上,
 *   这一下照常落到那个开关上,一下就切过去。
 * - 有弹层开着时,一下 Esc 只关它,不往下走:Esc 一层层往外退的那条链(右键菜单 → 作答面板、cut 面板 → 亮着的工具
 *   → Shift 配对 → 选中往外退 → 全清)排在它后面,亮着的工具、选中都还在。
 * - 点外面就关:按下落在弹层和它的开关之外。默认这一下按下连同随后的松开、点击一起吞掉、不落到下面:点外面只是收起
 *   弹层,不顺手关掉开着的作答面板、不改选中、不在图上起拖动。登记时 passThrough 为真的,收起后这一下照常落到下面
 *   (给不是用户点开、自己弹出来的弹层用:用户这一下本来是要点下面的东西)。
 * - 再点一下开关也关:开关算在弹层里面,点它不算点外面,由开关自己的 toggle 关。
 * - 弹层和它的开关不关作答面板:组件在弹层根上和开关上挂 data-feedback-keep(FeedbackPanel.vue、CutPanel.vue 的
 *   「点面板外」不算它们);里面嵌着要关作答面板的按钮时,改用 components/pressKeep.ts 的 keepPress 认领(流程面板
 *   那样)。点外面被吞掉的那一下,面板也收不到,所以同样不关。
 *
 * 监听(installPopoverGuards)挂在 window 的捕获阶段,应用一启动就挂(App.vue 的 setup):作答面板、cut 面板是打开时
 * 才在 window 捕获阶段挂 Esc 的监听,同一个目标上的监听按挂的先后跑,这里挂得最早,截下时 stopImmediatePropagation,
 * 它们就收不到。监听里只看有没有弹层开着,没有就什么都不做。
 *
 * 用法(组件里):
 *   const pop = usePopoverStore()
 *   let off = () => {}
 *   onMounted(() => { off = pop.register({ key: 'display', root: () => rootEl.value, opener: () => btnEl.value }) })
 *   onBeforeUnmount(() => off())
 *   开关 @click="pop.toggle('display')",弹层 v-if="pop.current === 'display'";开关和弹层根上挂 data-feedback-keep
 *   (或用 keepPress 认领,见上)。
 * 一个弹层一个 key;同一类有好几个时各用各的 key,照样一次只开一个。
 */
import { defineStore, getActivePinia } from 'pinia'
import { ref } from 'vue'

/** 一个弹层的登记:root 是弹层本身(没开时为 null),opener 是打开它的开关;两者里面的按下都不算点外面。 */
export interface PopoverReg {
  key: string
  root: () => HTMLElement | null
  opener: () => HTMLElement | null
  /** 点外面收回时,这一下点击照常落到下面(默认吞掉) */
  passThrough?: boolean
}

export const usePopoverStore = defineStore('popovers', () => {
  const current = ref<string | null>(null)
  const regs = new Map<string, PopoverReg>()

  function open(key: string) { current.value = key }
  /** 关上:给了 key 只在它开着时关(别的弹层开着不碰);不给就关掉开着的那个。 */
  function close(key?: string) {
    if (key === undefined || current.value === key) current.value = null
  }
  function toggle(key: string) { current.value = current.value === key ? null : key }
  function isOpen(key: string): boolean { return current.value === key }

  /** 登记一个弹层(点外面要知道哪些地方算它里面)。返回撤下登记的函数;撤下时它开着就关上。 */
  function register(reg: PopoverReg): () => void {
    regs.set(reg.key, reg)
    return () => {
      if (regs.get(reg.key) !== reg) return
      regs.delete(reg.key)
      close(reg.key)
    }
  }
  function regOf(key: string): PopoverReg | undefined { return regs.get(key) }
  /** 这个元素在不在某个登记了的弹层的开关上 */
  function onAnyOpener(t: Node): boolean {
    for (const r of regs.values()) if (r.opener()?.contains(t)) return true
    return false
  }

  return { current, open, close, toggle, isOpen, register, regOf, onAnyOpener }
})

/** 监听里取当前的 store;还没有 pinia(单独挂载的组件测试)时什么都不做。 */
function activeStore() {
  return getActivePinia() ? usePopoverStore() : null
}

/** 点外面收回时吞掉的那一下还没结束:按下之后跟着来的松开、点击、右键菜单也吞掉。 */
let swallowing = false
let swallowEnd: ReturnType<typeof setTimeout> | null = null

function onKey(e: KeyboardEvent) {
  // 输入法组字中的 Esc 是取消组字(组字期间 keyCode 恒为 229)
  if (e.key !== 'Escape' || e.isComposing || e.keyCode === 229) return
  const pop = activeStore()
  if (!pop?.current) return
  e.preventDefault()
  e.stopImmediatePropagation()
  pop.close()
}

function onDown(e: Event) {
  swallowing = false
  const pop = activeStore()
  const key = pop?.current
  if (!pop || !key) return
  const reg = pop.regOf(key)
  const t = e.target
  if (reg && t instanceof Node && (reg.root()?.contains(t) || reg.opener()?.contains(t))) return
  pop.close()
  // 按在别的弹层的开关上:这一下照常落到那个开关上,由它打开自己
  if (reg?.passThrough || (t instanceof Node && pop.onAnyOpener(t))) return
  // 取消按下的默认动作:随后的 mousedown、mouseup 不再派发,焦点也留在原处(同 disabledPress.ts)
  swallowing = true
  e.preventDefault()
  e.stopImmediatePropagation()
}

function onFollow(e: Event) {
  if (!swallowing) return
  // 键盘按出来的点击(detail 为 0:在按钮上按 Enter、空格)不是这一下按下的后续,照常
  if (e instanceof MouseEvent && e.type === 'click' && e.detail === 0) return
  e.preventDefault()
  e.stopImmediatePropagation()
  // 松开之后这一下就结束了:点击、auxclick 在同一轮里紧跟着派发,下一轮起不再吞(拖开了没有点击时也一样)
  if (e.type === 'pointerup' || e.type === 'pointercancel') {
    if (swallowEnd) clearTimeout(swallowEnd)
    swallowEnd = setTimeout(() => { swallowing = false; swallowEnd = null }, 0)
  }
}

const FOLLOW_EVENTS = ['mousedown', 'pointerup', 'pointercancel', 'mouseup', 'click', 'auxclick', 'dblclick', 'contextmenu']
let installed = false

/** 挂上 Esc 与点外面的监听(window 捕获阶段),整个应用挂一次;再调不重复挂。 */
export function installPopoverGuards(): void {
  if (installed) return
  installed = true
  window.addEventListener('keydown', onKey, true)
  window.addEventListener('pointerdown', onDown, true)
  for (const t of FOLLOW_EVENTS) window.addEventListener(t, onFollow, true)
}
