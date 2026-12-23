<template>
  <div v-if="d" ref="root" class="cut-panel" data-testid="cut-panel" :data-event="d.instanceId"
       :style="{ left: `${pos.x}px`, top: `${pos.y}px` }" @keydown="onInsideKey">
    <div class="ann-hdr cut-drag" data-testid="cut-drag" :title="tipText(DRAG_TIP)" @mousedown="onHdrDown">
      <span class="ann-sym" data-testid="cut-kind" :title="tipText(CUT_HINT)">cut</span>
      <span class="ann-biz" data-testid="cut-symbol" :title="tipText(SYMBOL_TIP)">{{ d.symbol }}</span>
      <span class="ann-grow" />
    </div>
    <LinesEditor ref="editor" :lines="d.lines" :cur="0" :ops="bc.lineOps" tid="cut" placeholder="optional" single
                 :max-line-h="NOTE_MAX_H" :heads="bc.heads" :head-ops="bc.headOps" :history-key="bc.opens"
                 :hold-esc="bc.holdEsc" />
    <div v-if="shownProblems.length" class="cut-line" data-testid="cut-problems">
      <span class="ann-k" :title="tipText(NEED_TIP)">need</span>
      <span v-for="q in shownProblems" :key="q" class="ann-sym" :data-problem="q" :title="tipText(problemHint(q))">{{ q }}</span>
    </div>
    <div v-if="failed" class="cut-line">
      <span class="ann-sym" data-testid="cut-blocked" :title="tipText(NOT_SAVED_TIP)">not saved</span>
    </div>
    <div class="ann-hdr cut-foot">
      <span v-if="bc.unsaved" class="ann-sym" data-testid="cut-unsaved" :title="tipText(UNSAVED_TIP)">unsaved</span>
      <span class="ann-grow" />
      <button type="button" class="ann-btn" data-testid="cut-cancel" :title="tipText(CANCEL_TIP)"
              @mousedown.prevent @click="bc.close()">cancel</button>
      <button type="button" class="ann-btn" data-testid="cut-save" :disabled="!!saveOff" :title="tipText(saveOff ?? SAVE_TIP)"
              @mousedown.prevent @click="trySave">save</button>
    </div>
  </div>
</template>

<script setup lang="ts">
/**
 * 副图 band 上起的切法记录的小面板(原子反馈 spec 第 3 节入口「副图 band 上选中一个 event 直接拨(从 band 上起的
 * 可以写一句)」;状态在 stores/bandCut.ts):compare 下在副图 band 上选中一个事件,按 Enter 或点显示栏的 `feedback`
 * 打开。挂在 KlineChart.vue。
 *
 * - 页头:`cut`(悬停写这是什么)、股票;按住页头空白处拖走(只管这一次打开);
 * - 一行(./LinesEditor.vue 的 single):行首是这个事件的 node 块——日期先点再滚 / ↑↓ 拨、Shift 加速、空格认可、
 *   Backspace 回到没动、`deny`,和反馈行首里的块一样;这次形状上已经存着一份补认时块上还有 `add`(亮着,点掉、点日期
 *   重新在主图上拖一段;没存着补认的块不给,新补认只在正样本上补);副图这个 node 的 band 上这一块的横杠端头照样拖。
 *   下面一句话可写可不写(占位字 optional),存进这个面板存的每一份切法记录的 note;
 * - 页脚:有没存的改动时写 `unsaved`(只写了那句话、save 还灰着时也写);cancel(关掉不存)、save。试过保存之后存不了时 need 一行写缺什么:`end`(这一块什么都没说:先拨、
 *   认可一头,或 deny)、`cut`(拨到、补认的日期和同一个 node 上另一份相交);这一块还什么都没说时 save 是灰的、
 *   点不了,悬停写原因,Enter 照旧试存(规格 `.scratch/def-nearby-gray-disabled/spec.md` D14、D17);
 * - 位置、点面板外就关(有没存的时不关;点一下才关,拖动不关;按在副图当前行横杠的端头上不算,./pressKeep.ts;等你在主图上拖一段时
 *   按在主图上不算,带 data-feedback-await)、Enter 存、Esc 逐层退(先退出等你拖一段,再关)、焦点在面板里时按键
 *   挡在面板里,都同反馈面板(./FeedbackPanel.vue,判法共用 ./feedbackPanel.ts)。
 */
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useBandCutStore, type BandCutProblem } from '../stores/bandCut'
import { useFeedbackStore } from '../stores/feedback'
import { isDrag } from '../annotate/boxGeometry'
import {
  cannotSaveYet, clampToViewport, isOnScrollbar, keepsKeyInPanel, NOTE_MAX_H, OWN_KEYS, panelKeyAction, placePanel, typesText,
  type PanelAnchor, type Pt, type Size,
} from './feedbackPanel'
import LinesEditor from './LinesEditor.vue'
import { pressKept } from './pressKeep'
import { bi, tipText, type Bi } from '../i18n/tipText'

const props = defineProps<{
  /** 默认落点要用的竖带(选中的事件那几天)与显示栏(视口坐标);量不出来时为 null,面板落在视口底部正中 */
  anchor: PanelAnchor | null
}>()

const bc = useBandCutStore()
const fb = useFeedbackStore()
const d = computed(() => bc.draft)

const DRAG_TIP = bi('drag to move the panel', '拖动挪开面板')
const SYMBOL_TIP = bi('symbol', '股票代码')
const NEED_TIP = bi('missing before it can be saved', '存之前还缺这一项')
const NOT_SAVED_TIP = bi('not saved; reload the page and try again', '没存上；刷新页面再试')
const UNSAVED_TIP = bi('the 切法 here differs from what is saved: clicking outside keeps the panel open; Esc or cancel drops it',
  '这里的切法和存下的不一样：点面板外面不会关；按 Esc 或点 cancel 就不要了')
const CANCEL_TIP = bi('cancel: close and drop what is not saved here (Esc closes too)',
  'cancel：关掉面板，这里没存的改动都不要（按 Esc 也能关）')
const SAVE_TIP = bi('save (Enter); Esc closes without saving', '保存（Enter）；Esc 不保存直接关')
const CUT_HINT = bi('cut: how this node is cut on this shape here (a 切法记录). A record of its own, '
  + 'not tied to any feedback: a feedback or a positive sample here with the same node shows this same one',
  'cut：这个 node 在这里这一次形状上怎么切（一份切法记录）。它是单独的一份记录，不挂在任何 feedback 上：'
  + '这里同一个 node 的 feedback 或 positive sample 显示的也是这同一份')
const PROBLEM_HINT: Record<BandCutProblem, Bi> = {
  end: bi('move or agree at least one end of the dates first (click a date, then wheel or ↑ / ↓; Space agrees), '
    + 'or deny the 事件',
    '先拨动或 agree 日期的至少一头（点一下日期，再滚轮或 ↑ / ↓；按 Space 就是 agree），或者 deny 这个事件'),
  cut: bi('the 切法 now overlaps another 切法记录 of the same node on this symbol; only one may cover a span of days: '
    + 'move it back, or press Backspace on its dates',
    '这个切法现在和这只股票上同一 node 的另一份切法记录重叠；同一段日子只能有一份：拨回去，或在它的日期上按 Backspace'),
}
/** need 一行里各项的悬停 */
const problemHint = (q: BandCutProblem): Bi => PROBLEM_HINT[q]
/** save 此刻点不了的原因(点得了为 null):这一块还什么都没说(problems 的 end,和 save 用同一份判据;规格
 *  `.scratch/def-nearby-gray-disabled/spec.md` D14)。灰着时 Enter 照旧试存、标出缺什么(D17)。 */
const saveOff = computed<Bi | null>(() => (bc.problems.includes('end')
  ? cannotSaveYet(PROBLEM_HINT.end) : null))

// 试过保存之后才标缺什么;每打开一次清掉
const tried = ref(false)
const failed = ref(false)
const shownProblems = computed<BandCutProblem[]>(() => (tried.value ? bc.problems : []))
/** 保存(Enter、save):试过之后才标缺什么;别的都不缺却没存成时兜底写 not saved */
function trySave() {
  tried.value = true
  failed.value = !bc.save() && !bc.problems.length
}

// ── 位置:默认靠在竖带旁、贴住显示栏上沿;拖过就停在拖到的地方 ──
const root = ref<HTMLElement | null>(null)
const editor = ref<InstanceType<typeof LinesEditor> | null>(null)
const viewport = (): Size => ({ w: window.innerWidth, h: window.innerHeight })
const anchorOr = (): PanelAnchor => props.anchor ?? { band: null, bottom: window.innerHeight, left: 0, right: window.innerWidth }
/** 面板此刻的宽高 */
function size(): Size {
  const r = root.value?.getBoundingClientRect()
  return { w: r?.width ?? 0, h: r?.height ?? 0 }
}
/** 这一次打开里拖到的左上角;没拖过为 null(跟着默认位置走) */
const dragged = ref<Pt | null>(null)
const pos = ref<Pt>(placePanel(anchorOr(), { w: 0, h: 0 }))
/** 摆到默认位置(靠竖带、贴显示栏上沿),拖过就停在拖到的地方(都留在视口里) */
function place() {
  pos.value = dragged.value ? clampToViewport(dragged.value, size(), viewport()) : placePanel(anchorOr(), size())
}
let grab: { dx: number; dy: number } | null = null
/** 按住页头空白处拖走面板(页头里的按钮照常点);按下不夺焦点 */
function onHdrDown(e: MouseEvent) {
  if (e.button !== 0) return
  if (e.target instanceof Element && e.target.closest('button')) return
  e.preventDefault()
  grab = { dx: e.clientX - pos.value.x, dy: e.clientY - pos.value.y }
  window.addEventListener('mousemove', onDragMove)
  window.addEventListener('mouseup', endDrag)
}
/** 拖页头:面板跟着走,留在视口里 */
function onDragMove(e: MouseEvent) {
  if (!grab) return
  dragged.value = clampToViewport({ x: e.clientX - grab.dx, y: e.clientY - grab.dy }, size(), viewport())
  pos.value = dragged.value
}
/** 松开页头 */
function endDrag() {
  grab = null
  window.removeEventListener('mousemove', onDragMove)
  window.removeEventListener('mouseup', endDrag)
}

// ── 点面板外就关(点一下才关,拖动不关):每次打开后隔一轮才挂上(同反馈面板) ──
let armTimer: ReturnType<typeof setTimeout> | null = null
/** 面板外的这一次按下:按在哪(视口坐标)、那时是第几次打开、焦点原来在面板里的哪一处、是不是不算点面板外的按下 */
let press: { x: number; y: number; opens: number; focus: HTMLElement | null; keep: boolean } | null = null
/** 面板外按下:记下这一下(滚动条、data-feedback-keep 的控件、副图上当前行横杠的端头、等你拖一段时按在主图上
 *  不算点面板外) */
function onDocDown(e: MouseEvent) {
  press = null
  const t = e.target as Node | null
  if (root.value && t && root.value.contains(t)) return
  // 对照窗里的按下(data-feedback-aside)不关面板、焦点也不要回来,同反馈面板
  if (t instanceof Element && t.closest('[data-feedback-opener], [data-feedback-aside]')) return
  const keep = (t instanceof Element
    && (!!t.closest('[data-feedback-keep]') || isOnScrollbar(t.getBoundingClientRect(), t, e.clientX, e.clientY)
        || (!!bc.awaiting && !!t.closest('[data-feedback-await]')))) || pressKept(e)
  const a = document.activeElement
  press = { x: e.clientX, y: e.clientY, opens: bc.opens, keep,
            focus: a instanceof HTMLElement && root.value?.contains(a) ? a : null }
}
/** 松手:没拖开就是点了面板外,没有没存的才关;拖开了不关,焦点还回面板。期间又开了一次就不管 */
function onDocUp(e: MouseEvent) {
  const pr = press
  press = null
  if (!pr || bc.opens !== pr.opens) return
  if (!pr.keep && !isDrag(pr.x, pr.y, e.clientX, e.clientY)) { if (!bc.unsaved) bc.close(); return }
  const a = document.activeElement
  const away = !a || !(root.value?.contains(a) ?? false)
  if (pr.focus?.isConnected && away && !typesText(a as HTMLElement | null)) pr.focus.focus({ preventScroll: true })
}
/** 撤下点面板外的监听 */
function disarm() {
  if (armTimer) { clearTimeout(armTimer); armTimer = null }
  press = null
  document.removeEventListener('mousedown', onDocDown, true)
  document.removeEventListener('mouseup', onDocUp, true)
}
/** 挂上点面板外的监听:隔一轮才挂,打开它的那一下碰不到 */
function arm() {
  disarm()
  armTimer = setTimeout(() => {
    armTimer = null
    document.addEventListener('mousedown', onDocDown, true)
    document.addEventListener('mouseup', onDocUp, true)
  }, 0)
}

// ── 按键:Enter 保存、Esc 退一层(没有叠着的层就关面板);焦点在面板里时按键挡在面板里 ──
/** 焦点在不在能打字的元素上 */
function editable(el: HTMLElement | null): boolean {
  return !!el && (el.tagName === 'INPUT' || el.tagName === 'TEXTAREA' || el.tagName === 'SELECT' || el.isContentEditable)
}
/** window 捕获阶段:Enter 存、Esc 退一层(没有叠着的层就关);组字中、焦点在面板外的输入框里不截 */
function onKey(e: KeyboardEvent) {
  const t = e.target instanceof HTMLElement ? e.target : null
  const outside = !!t && !(root.value?.contains(t) ?? false)
  const act = panelKeyAction(e, outside && (editable(t) || !!t.closest(OWN_KEYS)))
  if (!act) return
  // 有没存的、去选中了图上另一处:Enter 是对那一处打开(同 ./FeedbackPanel.vue)
  if (act === 'save' && (outside || !t) && bc.selMoved && (fb.selTarget || bc.target)) return
  e.preventDefault()
  e.stopPropagation()
  if (act === 'back') bc.escape()
  else if (act === 'save' && t?.dataset.testid === 'cut-cancel') bc.close()       // 焦点在 cancel 上时 Enter 是按它
  else if (act === 'save' && !editor.value?.takeEnter()) trySave()
}
/** 焦点在面板里时按键挡在面板里,不往页面的全局快捷键传;空格在不打字的地方不「点一下」 */
function onInsideKey(e: KeyboardEvent) {
  if (!keepsKeyInPanel(e)) return
  e.stopPropagation()
  if (e.key === ' ' && !typesText(e.target instanceof HTMLElement ? e.target : null)) e.preventDefault()
}

// 关旧开新(组件不卸载)时重挂外部点击的监听、清掉保存提示、回到默认位置
watch(() => bc.opens, () => {
  tried.value = false
  failed.value = false
  arm()
  endDrag()
  dragged.value = null
  void nextTick(place)
}, { flush: 'sync' })
watch(() => props.anchor, () => place(), { deep: true })
watch(() => [d.value?.lines, d.value?.cuts], () => { failed.value = false })

let ro: ResizeObserver | null = null
onMounted(() => {
  arm()
  place()
  window.addEventListener('keydown', onKey, true)
  if (root.value && typeof ResizeObserver !== 'undefined') {
    ro = new ResizeObserver(() => requestAnimationFrame(() => { if (root.value) place() }))
    ro.observe(root.value)
  }
})
onBeforeUnmount(() => {
  ro?.disconnect()
  ro = null
  disarm()
  endDrag()
  window.removeEventListener('keydown', onKey, true)
})
</script>

<style src="./annotationPanel.css"></style>

<style scoped>
/* 同反馈面板:z-index 压过图上的悬停提示 */
.cut-panel {
  position: fixed; z-index: 10000000; min-width: 240px; max-width: 420px; padding: 8px 10px;
  background: #fff; border: 1px solid var(--line-strong); border-radius: 4px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.18); color: var(--ink);
}
.cut-drag { cursor: move; margin-bottom: 6px; }
.cut-line { display: flex; align-items: center; gap: 6px; margin: 6px 0 0; }
.cut-foot { margin: 6px 0 0; }
</style>
