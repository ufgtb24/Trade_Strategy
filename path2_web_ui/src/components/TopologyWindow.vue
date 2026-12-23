<template>
  <div ref="root" class="topo-win" data-testid="topology-window" :style="style" @dblclick="onDblClick">
    <!-- 窗头:按住拖动(× 除外);窗头和 × 带 data-feedback-keep,开着作答面板时拖它、点 × 面板不关 -->
    <div class="topo-win-hdr" data-testid="topology-drag" data-feedback-keep :title="tipText(TITLE_TIP)"
         @pointerdown="onDrag">
      <span class="topo-win-name">topology</span>
      <span class="topo-win-grow" />
      <button type="button" class="topo-win-btn" data-testid="topology-close" :title="tipText(CLOSE_TIP)"
              @click="close">×</button>
    </div>
    <div class="topo-win-body">
      <TopologyControl />
    </div>
    <div class="topo-win-resize" data-testid="topology-resize" data-feedback-keep :title="tipText(RESIZE_TIP)"
         @pointerdown="onResize" />
  </div>
</template>

<script setup lang="ts">
/**
 * 拓扑浮窗:拓扑面板(./TopologyControl.vue,pattern 的 DAG 图,点节点切显隐、双击拉诊断、点边标签看 miss_reasons 明细)
 * 装在一个浮在图上的小窗里。挂在 ./ChartArea.vue,compare、app、扫描块下 panels 的 topology 开着时显示(annotate 下没有)。
 *
 * - 为什么是浮窗:拓扑图只有两三百到五百来像素宽,放在图上方整宽一条要占掉一两百像素高、挤矮 K 线;浮在图上,
 *   开不开它 K 线区的上沿与高度都不变。代价是开着时盖住图的一块,拖走就是。
 * - 开关:`×` 关窗和图头 display 弹层里 panels · topology 的勾选是同一个开关(stores/panels.ts 的 showTopology,
 *   记在浏览器里)。
 * - 位置:按住窗头拖动(./useFloatingPanel.ts),松手时记在本浏览器里,关掉重开、刷新后照旧;存不进浏览器时只在本页
 *   记住。没记过时摆在主图左上角往里 GAP(老的 K 线那一侧;不压图头),量不到主图时贴视口左上角。
 * - 大小:跟着图走——窗按当前 pattern 的图加窗头撑开(放不下视口时在窗里滚),点边标签弹出的明细卡片也在窗里、
 *   窗跟着长。拖右下角能临时改大小(在窗里滚着看);只在这一次打开、这一个 pattern 里有效,关掉重开、换 pattern 后
 *   又跟着图走:各 pattern 的图大小差很多(两百来宽、两百五高到五百来宽、一百九高),记下一个大小换个 pattern 就不合身。
 * - 不打断作答面板(作答面板、cut 面板没有没存的时点外面就关):窗头(拖动)、`×`、右下角把手、节点(点节点切显隐)带
 *   data-feedback-keep,开着面板时按它们不算「点面板外」,面板不关、松手后焦点还回面板。拉诊断的两样照拓扑面板在图上方
 *   时的规矩:边标签和窗里空白处不带,点它们照旧算点面板外、关面板;双击节点(节点带着 keep,两下按下都不关)由这里在
 *   dblclick 时关掉面板,和点面板外一样(有没存的就不关)。
 * - 不进 Esc 一层层往外退的那条链,也不归弹层的开关规矩(stores/popovers.ts)管:它是特意开着参照的,只用 `×` 或
 *   display 弹层里的勾选关。所以这里不接任何按键,根上也不挡按键,窗开着时页面的全局快捷键照常走。
 * - 层级(z-index 90):压过图上的东西(主图、副图、跟着鼠标的读数 70),低于图上的右键菜单、扫描的对话框(1000)、
 *   作答面板与 cut 面板(10000000)、display 等弹层(10000005)和对照窗(10000010):它是背景参照,临时弹出来的、
 *   正在写的都该在它上面。
 * data-testid:窗 `topology-window`、窗头 `topology-drag`、`topology-close`、右下角 `topology-resize`;里面的节点、
 * 边标签照拓扑面板(`.topo`、`[data-node-id]`、`.elabel`)。
 */
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { storeToRefs } from 'pinia'
import TopologyControl from './TopologyControl.vue'
import { useFloatingPanel, type PanelRect } from './useFloatingPanel'
import { usePanelsStore } from '../stores/panels'
import { useFeedbackStore } from '../stores/feedback'
import { useBandCutStore } from '../stores/bandCut'
import { useViewStore } from '../stores/view'
import { bi, tipText } from '../i18n/tipText'

const panels = usePanelsStore()
const { effectivePattern } = storeToRefs(useViewStore())

const TITLE_TIP = bi('拓扑面板: click a node = show / hide it · double-click a node = its node 诊断 · click a 边 label = '
  + 'miss_reasons details · hover a node = its class-level thresholds. Drag here to move the window',
  '拓扑面板：点 node 切显隐 · 双击 node 拉 node 诊断 · 点边标签看 miss_reasons 明细 · 悬停 node 看类级阈值。按住这里拖动窗口')
const CLOSE_TIP = bi('close (same switch as display · panels · topology)', '关掉（和 display · panels · topology 是同一个开关）')
const RESIZE_TIP = bi('drag to resize', '拖动调大小')

// ── 位置与大小 ──
/** 存位置的键、拖右下角时的尺寸下限(待验证)、没记过时离主图边多远 */
const RECT_KEY = 'p2topo:rect'
const MIN = { w: 160, h: 80 }
const GAP = 8
/** 窗当前的大小(没挂上时为 0) */
function measured(): { w: number; h: number } {
  const r = root.value?.getBoundingClientRect()
  return { w: r?.width ?? 0, h: r?.height ?? 0 }
}
/** 没记过时的位置:主图左上角往里 GAP;量不到主图时贴视口左上角 */
function initialRect(_vw: number, _vh: number): PanelRect {
  const { w, h } = measured()
  const main = document.querySelector('.kline-wrap-v2 .main-chart')?.getBoundingClientRect()
  if (!main || main.width <= 0) return { x: GAP, y: GAP, w, h }
  return { x: main.left + GAP, y: main.top + GAP, w, h }
}
const root = ref<HTMLElement | null>(null)
const { rect, onDragPointerDown, onResizePointerDown, reload } = useFloatingPanel({ key: RECT_KEY, min: MIN, initial: initialRect })
/** 拖过右下角(这一次打开、这一个 pattern 里):大小按拖出来的,否则跟着图走 */
const sized = ref(false)

/** rect 的宽高记成窗现在的大小(位置钳进视口时按它算) */
function syncSize() {
  if (sized.value) return
  const { w, h } = measured()
  if (w > 0) rect.value = { ...rect.value, w, h }
}
// 打开时(挂上后才量得到窗与主图)按记下的(没记过按主图左上角)重新取一次位置
onMounted(() => { void nextTick(() => { reload(); syncSize() }) })
// 换 pattern:大小重新跟着图走
watch(effectivePattern, () => { sized.value = false; void nextTick(syncSize) })

const style = computed(() => ({
  left: `${rect.value.x}px`, top: `${rect.value.y}px`,
  ...(sized.value ? { width: `${rect.value.w}px`, height: `${rect.value.h}px` } : {}),
}))

function onDrag(e: PointerEvent) {
  syncSize()
  onDragPointerDown(e)
}
function onResize(e: PointerEvent) {
  const { w, h } = measured()
  rect.value = { ...rect.value, w, h }
  sized.value = true
  onResizePointerDown(e)
}

function close() { panels.showTopology = false }

// 双击节点拉诊断:作答面板、cut 面板照点面板外关掉(有没存的字就留着),同拓扑面板在图上方时
const fb = useFeedbackStore()
const cut = useBandCutStore()
function onDblClick(e: MouseEvent) {
  if (!(e.target instanceof Element) || !e.target.closest('[data-node-id]')) return
  if (!fb.dirty) fb.close()
  if (!cut.unsaved) cut.close()
}
</script>

<style scoped>
.topo-win {
  position: fixed; z-index: 90; display: flex; flex-direction: column; box-sizing: border-box;
  max-width: calc(100vw - 16px); max-height: calc(100vh - 16px);
  background: #fff; border: 1px solid var(--line-strong); border-radius: 4px; box-shadow: 0 2px 8px rgba(0, 0, 0, 0.18);
  color: var(--ink); overflow: hidden;
}
/* 窗头:程序固定字(等宽黑字);按住拖动 */
.topo-win-hdr {
  flex: none; display: flex; align-items: center; gap: 6px; padding: 2px 4px 2px 8px; cursor: move;
  border-bottom: 1px solid var(--line); font-family: var(--mono); font-size: 12px; user-select: none;
}
.topo-win-grow { flex: 1; }
.topo-win-btn {
  flex: none; border: 1px solid var(--line-strong); background: #fff; color: var(--ink); border-radius: 3px;
  font: 13px/1 var(--mono); padding: 1px 6px; cursor: pointer;
}
.topo-win-btn:hover { border-color: var(--ink); }
/* 图在窗里:放不下(视口小、拖小了)就在这里滚 */
.topo-win-body { flex: 1 1 auto; min-height: 0; overflow: auto; }
.topo-win-body :deep(.topo) { border-bottom: none; }
/* 右下角调大小:一个小三角把手(同对照窗) */
.topo-win-resize {
  position: absolute; right: 0; bottom: 0; width: 14px; height: 14px; cursor: nwse-resize;
  background: linear-gradient(135deg, transparent 50%, var(--line-strong) 50%);
}
</style>
