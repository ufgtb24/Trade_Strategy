<template>
  <div class="chart-area" :class="{ 'no-sidebar': !annotating && !showSidebar, annotating }">
    <!-- 第 1 行:深色副图控件条(显示档位 + 副图缩放 + 三个面板开关)+ 休眠草稿 banner,banner 挂在开关那行下方。
         扫描的 active pattern 下拉与参数 chip 在页头扫描块(TopBar.vue)。 -->
    <!-- annotate 不显示 app 相关的控件;compare 的副图就是 app / scan 档那张,档位按钮、拓扑面板共用同一份状态
         (诊断侧栏只在 app、scan 档:compare 右栏是标注侧栏) -->
    <div v-if="mode !== 'annotate'" class="header-row">
      <div class="level-bar" data-testid="level-control">
        <button
          v-for="opt in LEVEL_OPTIONS"
          :key="opt.value"
          :class="['level-btn', { active: level === opt.value }]"
          :title="tipText(opt.title)"
          @click="view.setLevel(opt.value)"
        >{{ opt.label }}</button>
        <span class="spacer" />
        <!-- 副图竖直缩放(KlineChart 传送过来):放在顶栏,不盖副图里的东西 -->
        <span id="band-zoom-slot" class="band-zoom-slot" />
        <button
          v-for="t in panelToggles"
          :key="t.key"
          :class="['level-btn', 'panel-toggle', { active: panels[t.refKey] }]"
          :data-testid="`panel-toggle-${t.key}`"
          :title="tipText(t.title)"
          @click="panels.toggle(t.key)"
        >{{ t.label }}</button>
      </div>
      <!-- 扫描的休眠草稿只在 scan 档提示 -->
      <DormantDraftBanner v-if="scanView" />
    </div>
    <!-- 第 2 行:拓扑控制(可隐藏,wrapper .topology-row 让 CSS 精准跨列) -->
    <div v-if="mode !== 'annotate' && showTopology" class="topology-row">
      <TopologyControl @hover-node="onHoverNode" />
    </div>
    <!-- 第 3 行:annotate、compare 下标注的提示条(指纹不符、冲突、保存被拒) -->
    <AnnotationNotices v-if="annotating" class="notices-row" />
    <!-- 第 4 行:图那一列(图头 + K 线)+ 右栏(annotate / compare 是标注侧栏,app / 扫描块是诊断侧栏)。图头只横跨图那一列,
         右栏和它并排。右栏靠图一侧有栏边,拖它改宽度;标注侧栏另可用栏边的小箭头或 Shift+R 收起,收起时只藏不拆
         (页签、正在填的内容都留着),收着时选中、画框都不自动打开;诊断侧栏的显隐照旧用 Sidebar 按钮,没有小箭头 -->
    <div class="chart-col">
      <ChartHeader />
      <KlineChart />
    </div>
    <ColumnEdge v-if="annotating || showSidebar" class="edge" side="right" :tid="annotating ? 'ann-edge' : 'detail-edge'"
                :collapsible="annotating" :collapsed="annotating && annCollapsed"
                :close-tip="ANN_CLOSE_TIP" :open-tip="ANN_OPEN_TIP"
                @toggle="annCollapsed = !annCollapsed" @dragstart="onRightDragStart" @drag="onRightDrag" />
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
import { bi, tipText, type Bi } from '../i18n/tipText'
const ANN_CLOSE_TIP = bi('collapse the 标注侧栏 (Shift+R)', '收起标注侧栏（Shift+R）')
const ANN_OPEN_TIP = bi('open the 标注侧栏 (Shift+R)', '打开标注侧栏（Shift+R）')
import { ANN_SIZE, DETAIL_SIZE, rightDragged, rightStyle } from './columnLayout'
import { useViewStore } from '../stores/view'
import { usePanelsStore, type PanelKey } from '../stores/panels'
import { useAnnotationStore } from '../stores/annotation'
import { useFeedbackStore } from '../stores/feedback'
import type { Level } from '../types'

const view = useViewStore()
const { level, annotating, mode, scanView, noScan } = storeToRefs(view)
const panels = usePanelsStore()
const { showTopology, showSidebar, annCollapsed, annWidth, detailWidth, paramsDrawer } = storeToRefs(panels)

// 右栏的宽度(几何见 columnLayout.ts;标注侧栏、诊断侧栏各记一份,stores/panels.ts)
const rightEl = ref<{ $el: HTMLElement } | null>(null)   // 当前显示的那个右栏
const annStyle = computed(() => rightStyle(annWidth.value, ANN_SIZE))
const detailStyle = computed(() => rightStyle(detailWidth.value, DETAIL_SIZE))
let rightStart = 0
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

// Shift+P 切换参数抽屉(与 ParamsChip 的 ✎ 按钮同一 toggle),只在 scan 档起作用。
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

const LEVEL_OPTIONS: { value: Level; label: string; title: Bi }[] = [
  { value: 'in_hit', label: 'in_hit', title: bi('show only 事件 that are in some hit', '仅显示进了某一次 hit 的事件') },
  { value: 'qualified', label: 'qualified',
    title: bi('show 事件 that are in a hit or take part in a diagnosis trace', '显示进了 hit 或出现在诊断留痕里的事件') },
  { value: 'detected', label: 'detected', title: bi('show every 事件 the detector found', '显示所有被 detector 检出的事件') },
]

const PANEL_TOGGLES: { key: PanelKey; refKey: 'showTopology' | 'showSidebar' | 'showSlider'; label: string; title: Bi }[] = [
  { key: 'topology', refKey: 'showTopology', label: 'Topology', title: bi('show / hide the 拓扑面板', '显示 / 隐藏拓扑面板') },
  { key: 'sidebar',  refKey: 'showSidebar',  label: 'Sidebar',  title: bi('show / hide the 诊断侧栏 on the right', '显示 / 隐藏右侧诊断侧栏') },
  { key: 'slider',   refKey: 'showSlider',   label: 'Slider',   title: bi('show / hide the zoom slider below the bars', '显示 / 隐藏 K 线下方缩放滑块') },
]
const NO_SCAN_TIP = bi('no 扫描 loaded; open or run one in the left panel', '没加载扫描；在左栏打开或跑一个')

// compare 下只留拓扑开关:诊断侧栏不出、缩放滑块常显
const panelToggles = computed(() => (annotating.value ? PANEL_TOGGLES.filter(t => t.key === 'topology') : PANEL_TOGGLES))

function onHoverNode(_nodeId: string | null) { /* 高亮交互留 KlineChart 内部增强 */ }
</script>

<style scoped>
/* 三列:图那一列、右栏靠图一侧的边、右栏(宽度由右栏自己的 style 定,没有右栏时后两列为 0);
   图那一列最窄可到 0,右栏变宽时图跟着变窄(echarts 的画布有定宽,不设 0 下限会撑住这一列)。
   四行:深色副图控件条、拓扑、标注提示条(各自整宽,不在时那一行高 0),图那一列与右栏。 */
.chart-area {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto auto;
  grid-template-rows: auto auto auto 1fr;
  gap: 0;
  flex: 1;
  min-height: 0;
  min-width: 0;
}
.header-row, .level-bar, .chart-area > .topology-row, .chart-area > .notices-row { grid-column: 1 / -1; }
.chart-area > .header-row { grid-row: 1; }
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

.level-bar {
  display: flex;
  align-items: center;
  gap: 2px;
  padding: 4px 8px;
  background: #1a1a2e;
  border-bottom: 1px solid #2a2a4a;
}
.spacer { flex: 1; }
.band-zoom-slot { display: flex; align-items: center; }

.level-btn {
  padding: 3px 14px;
  border: 1px solid #3a3a5a;
  border-radius: 4px;
  background: transparent;
  color: #aaa;
  font-size: 12px;
  cursor: pointer;
  transition: background 0.15s, color 0.15s;
}
.level-btn:not(.panel-toggle) { font-family: var(--mono); }   /* 三档的固定文字是档位值本身 */
.level-btn:hover { background: #2a2a4a; color: #ddd; }
.level-btn.active { background: #4a4aaa; color: #fff; border-color: #6a6acc; }

/* Task 12 · 全局 toast:fixed 底部居中,浮在所有面板/弹窗之上 */
.toast {
  position: fixed; left: 50%; bottom: 32px; transform: translateX(-50%);
  background: rgba(30, 41, 59, 0.92); color: #fff; padding: 8px 18px;
  border-radius: 6px; font-size: 12px; box-shadow: 0 4px 14px rgba(0,0,0,0.25);
  z-index: 1200; pointer-events: none;
}
</style>
