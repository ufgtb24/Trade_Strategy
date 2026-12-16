<template>
  <div class="chart-area" :class="{ 'no-sidebar': !annotating && !showSidebar, annotating }">
    <!-- 第 1 行:扫描块的休眠草稿条(只在有休眠草稿时出现)。显示设置(显示档位、node 显隐、副图缩放、拓扑面板与滑块的
         开关)在图头最右的 display 弹层(DisplaySettings.vue);扫描的 active pattern 下拉与参数 chip 在页头扫描块(TopBar.vue) -->
    <DormantDraftBanner v-if="scanView" class="dormant-row" />
    <!-- 第 2 行:拓扑面板(开关在显示设置 panels · topology;annotate 下没有。wrapper .topology-row 让 CSS 精准跨列) -->
    <div v-if="mode !== 'annotate' && showTopology" class="topology-row">
      <TopologyControl @hover-node="onHoverNode" />
    </div>
    <!-- 第 3 行:annotate、compare 下标注的提示条(指纹不符、冲突、保存被拒) -->
    <AnnotationNotices v-if="annotating" class="notices-row" />
    <!-- 第 4 行:图那一列(图头 + K 线)+ 右栏(annotate / compare 是标注侧栏,app / 扫描块是诊断侧栏)。图头只横跨图那一列,
         右栏和它并排。右栏靠图一侧有栏边,开着时拖它改宽度;两种右栏都用栏边的小箭头或 Shift+R 收起、打开(columnKeys.ts)。
         标注侧栏收起时只藏不拆(页签、正在填的内容都留着),收着时选中、画框都不自动打开;诊断侧栏收起就是不显示(开没开
         记在 stores/panels.ts 的 showSidebar) -->
    <div class="chart-col">
      <ChartHeader />
      <KlineChart />
    </div>
    <ColumnEdge class="edge" side="right" :tid="annotating ? 'ann-edge' : 'detail-edge'"
                collapsible :collapsed="annotating ? annCollapsed : !showSidebar"
                :close-tip="annotating ? ANN_CLOSE_TIP : DETAIL_CLOSE_TIP" :open-tip="annotating ? ANN_OPEN_TIP : DETAIL_OPEN_TIP"
                @toggle="onRightToggle" @dragstart="onRightDragStart" @drag="onRightDrag" />
    <AnnotationSidebar v-if="annotating" v-show="!annCollapsed" ref="rightEl" class="sidebar" :style="annStyle" />
    <DetailSidebar v-else-if="showSidebar" ref="rightEl" :style="detailStyle" />
    <!-- 扫描块没加载扫描(no_scan):图那一列(连图头)空着,只写 no_scan;左栏照旧是扫描面板与空列表 -->
    <div v-if="noScan" class="no-scan" data-testid="no-scan"
         :title="tipText(NO_SCAN_TIP)">no_scan</div>
    <WorkingCopyDrawer :open="paramsDrawer" @close="paramsDrawer = false" />
    <!-- annotate、compare:对照窗(浮在图区上,开关在 stores/atomPeek.ts) -->
    <AtomPeek v-if="annotating" />
    <!-- Task 12 · 全局一次性提示(如 scan 完成自动固化 WC) -->
    <div v-if="view.toastMsg" class="toast">{{ view.toastMsg }}</div>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, watch, onMounted, onBeforeUnmount } from 'vue'
import { storeToRefs } from 'pinia'
import TopologyControl from './TopologyControl.vue'
import KlineChart from './KlineChart.vue'
import DetailSidebar from './DetailSidebar.vue'
import ChartHeader from './ChartHeader.vue'
import WorkingCopyDrawer from './WorkingCopyDrawer.vue'
import DormantDraftBanner from './DormantDraftBanner.vue'
import AnnotationSidebar from './AnnotationSidebar.vue'
import AnnotationNotices from './AnnotationNotices.vue'
import AtomPeek from './AtomPeek.vue'
import ColumnEdge from './ColumnEdge.vue'
import { bi, tipText } from '../i18n/tipText'
const ANN_CLOSE_TIP = bi('collapse the 标注侧栏 (Shift+R)', '收起标注侧栏（Shift+R）')
const ANN_OPEN_TIP = bi('open the 标注侧栏 (Shift+R)', '打开标注侧栏（Shift+R）')
const DETAIL_CLOSE_TIP = bi('hide the 诊断侧栏 (Shift+R)', '收起诊断侧栏（Shift+R）')
const DETAIL_OPEN_TIP = bi('show the 诊断侧栏 (Shift+R)', '打开诊断侧栏（Shift+R）')
import { ANN_SIZE, DETAIL_SIZE, rightDragged, rightStyle } from './columnLayout'
import { useViewStore } from '../stores/view'
import { usePanelsStore } from '../stores/panels'
import { useAnnotationStore } from '../stores/annotation'
import { useFeedbackStore } from '../stores/feedback'

const view = useViewStore()
const { annotating, mode, scanView, noScan } = storeToRefs(view)
const panels = usePanelsStore()
const { showTopology, showSidebar, annCollapsed, annWidth, detailWidth, paramsDrawer } = storeToRefs(panels)

// 右栏的宽度(几何见 columnLayout.ts;标注侧栏、诊断侧栏各记一份,stores/panels.ts)
const rightEl = ref<{ $el: HTMLElement } | null>(null)   // 当前显示的那个右栏
const annStyle = computed(() => rightStyle(annWidth.value, ANN_SIZE))
const detailStyle = computed(() => rightStyle(detailWidth.value, DETAIL_SIZE))
let rightStart = 0
/** 栏边的小箭头、收着时点栏边:标注侧栏收起 / 打开,诊断侧栏显示 / 不显示(同 Shift+R) */
function onRightToggle() {
  if (annotating.value) annCollapsed.value = !annCollapsed.value
  else showSidebar.value = !showSidebar.value
}
function onRightDragStart() {
  rightStart = rightEl.value?.$el.getBoundingClientRect().width ?? 0
}
function onRightDrag(dx: number) {
  const w = rightStart - dx   // 栏边在右栏的左侧:往左拖变宽
  if (annotating.value) annWidth.value = rightDragged(w, ANN_SIZE, window.innerWidth)
  else detailWidth.value = rightDragged(w, DETAIL_SIZE, window.innerWidth)
}
// 参数抽屉(WorkingCopyDrawer)画在这里;开没开记在 stores/panels.ts,开关是页头扫描块的 ParamsChip 与下面的 Shift+P。
// 参数抽屉是扫描的(Working Copy):离开扫描块就关掉(未存盘的编辑留在共享 model 里,重开不丢)
watch(scanView, (v) => { if (!v) paramsDrawer.value = false })

// Shift+P 切换参数抽屉(与 ParamsChip 的 ✎ 按钮同一 toggle),只在扫描块起作用。
// window bubble 阶段;capture 阶段 onGlobalCharKey 已对 shift 整体让出不抢序。
// 焦点在可编辑元素时放行 → 浏览器默认输入大写 P,不误关抽屉(防误触优先)。
function onKey(e: KeyboardEvent) {
  if (!scanView.value) return
  if (!(e.key === 'P' && e.shiftKey && !e.ctrlKey && !e.metaKey && !e.altKey)) return
  const ae = document.activeElement as HTMLElement | null
  if (ae && ae.closest('input, textarea, select, [contenteditable=""], [contenteditable="true"]')) return
  e.preventDefault()
  paramsDrawer.value = !paramsDrawer.value
}
onMounted(() => window.addEventListener('keydown', onKey))
onBeforeUnmount(() => window.removeEventListener('keydown', onKey))

// Delete 删掉选中的东西:
// - 有选中的框就删框(与 selection 页的 delete 按钮同一动作:成员关系与挂在它上面的 attach 一并拿掉)。
//   选中一条反馈时框的选中已取消(点记号、侧栏点行都会),两者同时在只会是反馈之后又选了框,删框;
// - 否则 compare 下选中的最里面一节是一条反馈(点记号、侧栏点行、←/→ 换到旁边一条;就是 Enter 会打开的那条)时删它,
//   与面板、侧栏行上的 delete 同一动作(stores/feedback.ts 的 remove,可撤);从它走进收进来的买点日后它成了外层,不删。
// 只认 Delete、不认 Backspace(后者在别处常用,误触代价是删掉用户的标注);
// 焦点在可编辑元素时放行,写特征名、属性、定义、反馈的 note 时按 Delete 只删字。
const ann = useAnnotationStore()
const fb = useFeedbackStore()
function onDeleteKey(e: KeyboardEvent) {
  if (e.key !== 'Delete' || e.ctrlKey || e.metaKey || e.altKey || e.shiftKey) return
  if (!annotating.value) return
  const t = fb.selTarget
  const feedbackId = t && 'id' in t ? t.id : null
  const boxId = ann.selectedBoxId
  if (!feedbackId && !boxId) return
  const ae = document.activeElement as HTMLElement | null
  if (ae && ae.closest('input, textarea, select, [contenteditable=""], [contenteditable="true"]')) return
  e.preventDefault()
  if (boxId) ann.deleteBox(boxId)
  else fb.remove(feedbackId!)
}
onMounted(() => window.addEventListener('keydown', onDeleteKey))
onBeforeUnmount(() => window.removeEventListener('keydown', onDeleteKey))

const NO_SCAN_TIP = bi('no 扫描 loaded; open or run one in the left panel', '没加载扫描；在左栏打开或跑一个')

function onHoverNode(_nodeId: string | null) { /* 高亮交互留 KlineChart 内部增强 */ }
</script>

<style scoped>
/* 三列:图那一列、右栏靠图一侧的边、右栏(宽度由右栏自己的 style 定,没有右栏时后两列为 0);
   图那一列最窄可到 0,右栏变宽时图跟着变窄(echarts 的画布有定宽,不设 0 下限会撑住这一列)。
   四行:扫描块的休眠草稿条、拓扑、标注提示条(各自整宽,不在时那一行高 0),图那一列与右栏。 */
.chart-area {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto auto;
  grid-template-rows: auto auto auto 1fr;
  gap: 0;
  flex: 1;
  min-height: 0;
  min-width: 0;
}
.chart-area > .dormant-row, .chart-area > .topology-row, .chart-area > .notices-row { grid-column: 1 / -1; }
.chart-area > .dormant-row { grid-row: 1; }
.chart-area > .topology-row { grid-row: 2; }
.chart-area > .notices-row { grid-row: 3; }
.chart-area > .chart-col, .chart-area > .edge, .chart-area > .sidebar { grid-row: 4; }
.chart-area > .chart-col { grid-column: 1; }
.chart-area > .edge { grid-column: 2; }
.chart-area > .sidebar { grid-column: 3; }
/* 图那一列:图头一行(高度不随看法变)+ K 线占其余 */
.chart-col { display: flex; flex-direction: column; min-width: 0; min-height: 0; }
.chart-col > .kline-wrap-v2 { flex: 1 1 0; height: auto; min-height: 0; }
/* 扫描块没加载扫描:盖住图那一列(连图头;图本身也是空的),只写 no_scan */
.chart-area > .no-scan {
  grid-row: 4; grid-column: 1; z-index: 20; display: flex; align-items: center; justify-content: center;
  background: #fff; font-family: var(--mono); font-size: 13px; color: var(--ink-empty);
}

/* Task 12 · 全局 toast:fixed 底部居中,浮在所有面板/弹窗之上 */
.toast {
  position: fixed; left: 50%; bottom: 32px; transform: translateX(-50%);
  background: rgba(30, 41, 59, 0.92); color: #fff; padding: 8px 18px;
  border-radius: 6px; font-size: 12px; box-shadow: 0 4px 14px rgba(0,0,0,0.25);
  z-index: 1200; pointer-events: none;
}
</style>
