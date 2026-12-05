<template>
  <div class="chart-area" :class="{ 'no-sidebar': !annotating && !showSidebar, annotating }">
    <!-- row0: 全局 level 控件 + 三 panel toggle chip + 休眠草稿 banner。
         .header-row 包一层让 banner 挂在 chip 行下方,同时对 grid 只占单一自动行——
         不新增显式行号,不改动 topology-row/kline/sidebar 既有的 auto-placement,避免二者同时出现时抢行。 -->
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
        <!-- 现算的 app(顶栏切过来的,app 名写在顶栏):扫描的 pattern 选择与参数副本不适用 -->
        <template v-if="!linkedView">
          <select :value="view.activePatternId ?? ''"
                  data-role="active-pattern"
                  @change="onActivePatternChange"
                  class="active-pattern-select"
                  v-if="view.patternIds.length > 0">
            <option v-for="pid in view.patternIds" :key="pid" :value="pid">
              {{ pid }}
            </option>
          </select>
          <ParamsChip :drawer-open="drawerOpen" @toggle-drawer="drawerOpen = !drawerOpen" />
        </template>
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
    <!-- annotate:标注的提示条(指纹不符、冲突、保存被拒),占 row1 -->
    <AnnotationNotices v-if="annotating" class="notices-row" />
    <!-- row1: 拓扑控制(可隐藏,wrapper .topology-row 让 CSS 精准跨列) -->
    <div v-if="mode !== 'annotate' && showTopology" class="topology-row">
      <TopologyControl @hover-node="onHoverNode" />
    </div>
    <!-- row2: K线 + 右栏(annotate / compare 是标注侧栏,app / scan 是诊断侧栏)。右栏靠图一侧有栏边,拖它改宽度;
         标注侧栏另可用栏边的小箭头或 Shift+R 收起,收起时只藏不拆(页签、正在填的内容都留着),
         收着时选中、画框都不自动打开;诊断侧栏的显隐照旧用 Sidebar 按钮,没有小箭头 -->
    <KlineChart />
    <ColumnEdge v-if="annotating || showSidebar" class="edge" side="right" :tid="annotating ? 'ann-edge' : 'detail-edge'"
                :collapsible="annotating" :collapsed="annotating && annCollapsed"
                :close-tip="ANN_CLOSE_TIP" :open-tip="ANN_OPEN_TIP"
                @toggle="annCollapsed = !annCollapsed" @dragstart="onRightDragStart" @drag="onRightDrag" />
    <AnnotationSidebar v-if="annotating" v-show="!annCollapsed" ref="rightEl" class="sidebar" :style="annStyle" />
    <DetailSidebar v-else-if="showSidebar" ref="rightEl" :style="detailStyle" />
    <!-- scan 档没加载扫描(no_scan):图区空着,只写 no_scan;左栏照旧是扫描面板与空列表 -->
    <div v-if="noScan" class="no-scan" data-testid="no-scan"
         :title="tipText(NO_SCAN_TIP)">no_scan</div>
    <WorkingCopyDrawer :open="drawerOpen" @close="drawerOpen = false" />
    <!-- annotate、compare:同原子的对照窗(浮在图区上,开关在 stores/atomPeek.ts) -->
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
import ParamsChip from './ParamsChip.vue'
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
const { level, annotating, linkedView, mode, scanView, noScan } = storeToRefs(view)
const panels = usePanelsStore()
const { showTopology, showSidebar, annCollapsed, annWidth, detailWidth } = storeToRefs(panels)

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
// 抽屉开关 ref 由 ChartArea 持有,ParamsChip 只 emit toggle-drawer;WorkingCopyDrawer(Task 11)在此渲染
const drawerOpen = ref(false)

// 参数抽屉是扫描的(Working Copy):离开 scan 档就关掉(未存盘的编辑留在共享 model 里,重开不丢)
watch(scanView, (v) => { if (!v) drawerOpen.value = false })

// Shift+P 切换参数抽屉(与 ParamsChip 的 ✎ 按钮同一 toggle),只在 scan 档起作用。
// window bubble 阶段;capture 阶段 onGlobalCharKey 已对 shift 整体让出不抢序。
// 焦点在可编辑元素时放行 → 浏览器默认输入大写 P,不误关抽屉(防误触优先)。
function onKey(e: KeyboardEvent) {
  if (!scanView.value) return
  if (!(e.key === 'P' && e.shiftKey && !e.ctrlKey && !e.metaKey && !e.altKey)) return
  const ae = document.activeElement as HTMLElement | null
  if (ae && ae.closest('input, textarea, select, [contenteditable=""], [contenteditable="true"]')) return
  e.preventDefault()
  drawerOpen.value = !drawerOpen.value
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

function onActivePatternChange(e: Event) {
  view.setActivePattern((e.target as HTMLSelectElement).value)
}
</script>

<style scoped>
/* 三列:图、右栏靠图一侧的边、右栏(宽度由右栏自己的 style 定,没有右栏时后两列为 0);
   图那一列最窄可到 0,右栏变宽时图跟着变窄(echarts 的画布有定宽,不设 0 下限会撑住这一列)。
   row1 用 .topology-row 精准跨列(避开脆弱 nth-child) */
.chart-area {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto auto;
  grid-template-rows: auto auto 1fr;
  gap: 0;
  flex: 1;
  min-height: 0;
  min-width: 0;
}
.chart-area.annotating { grid-template-rows: auto auto auto 1fr; }
.header-row, .level-bar, .chart-area > .topology-row, .chart-area > .notices-row { grid-column: 1 / -1; }
.chart-area > .notices-row { grid-row: 2; }
.chart-area > .kline-wrap-v2, .chart-area > .edge, .chart-area > .sidebar { grid-row: 3; }
.chart-area > .edge { grid-column: 2; }
.chart-area > .sidebar { grid-column: 3; }
/* scan 档没加载扫描:盖住图区(图本身也是空的,压在图上的框选按钮等 z-index 10 的也盖住),只写 no_scan。K 线显式放第一列,和它叠在同一格,
   否则显式放置的 no_scan 先占了第一列,K 线被自动放到新开的第二列 */
.chart-area > .kline-wrap-v2 { grid-column: 1; }
.chart-area > .no-scan {
  grid-row: 3; grid-column: 1; z-index: 20; display: flex; align-items: center; justify-content: center;
  background: #fff; font-family: var(--mono); font-size: 13px; color: var(--ink-empty);
}
/* annotate / compare:顶栏行(compare 才有)、拓扑(compare 才有)、标注提示条、K 线各占一行 */
.chart-area.annotating > .header-row { grid-row: 1; }
.chart-area.annotating > .topology-row { grid-row: 2; }
.chart-area.annotating > .notices-row { grid-row: 3; }
.chart-area.annotating > .kline-wrap-v2, .chart-area.annotating > .edge,
.chart-area.annotating > .sidebar { grid-row: 4; }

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

.active-pattern-select { margin-left: 8px; font-size: 12px; padding: 2px 4px; }

/* Task 12 · 全局 toast:fixed 底部居中,浮在所有面板/弹窗之上 */
.toast {
  position: fixed; left: 50%; bottom: 32px; transform: translateX(-50%);
  background: rgba(30, 41, 59, 0.92); color: #fff; padding: 8px 18px;
  border-radius: 6px; font-size: 12px; box-shadow: 0 4px 14px rgba(0,0,0,0.25);
  z-index: 1200; pointer-events: none;
}
</style>
