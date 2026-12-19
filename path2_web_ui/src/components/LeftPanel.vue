<template>
  <aside class="left-panel" data-testid="left-panel">
    <!-- 抽屉:content 按内容排成自己的宽度(最少 220px、最多半屏),clip 只决定露出多少、把靠图一侧遮掉,
         内容不重排、不出横向滚动条。收起时 clip 藏起来(只藏不拆:页签、滚动位置、列表位置都留着)。
         Ctrl+滚轮放大栏里的字:content 整个放大,clip 露出多少不变 -->
    <div v-show="!panels.leftCollapsed" ref="clipEl" class="clip" data-testid="left-clip" :style="clipStyle"
         @wheel="onTextWheel($event, panels.leftScale, panels.setLeftScale)">
      <div ref="contentEl" class="content" data-testid="left-content"
           :style="contentStyle">
        <!-- 标注块:顶行 symbol、random,下面是找图清单;扫描块:扫描面板与扫描结果列表。两份切块时只藏不拆,
             滚动位置、列表位置、输入框里打了一半的字都留着 -->
        <SymbolRandomRow v-show="!scanView" />
        <FinderList v-show="!scanView" />
        <div v-show="scanView" class="scan-side" data-testid="scan-side">
          <SidebarPatternPanel />
          <SidebarScanPanel />
          <SidebarResultList />
        </div>
      </div>
    </div>
    <ColumnEdge side="left" tid="left-edge" collapsible :collapsed="panels.leftCollapsed"
                :close-tip="CLOSE_TIP" :open-tip="OPEN_TIP"
                @toggle="panels.leftCollapsed = !panels.leftCollapsed"
                @dragstart="onDragStart" @drag="onDrag" />
  </aside>
</template>

<script setup lang="ts">
/**
 * 主视图的左栏,随页头的块页签换内容:
 * - 标注块(annotate / compare / app 三种看法):顶上一行找图的入口 symbol、random(SymbolRandomRow,四个页签共用),
 *   下面是找图清单(FinderList),只列用户自己存下的东西和这次 random 抽到的图,不出现 app 的任何结果(扫描的命中、
 *   收益都不在这里);
 * - 扫描块:扫描的 Patterns 面板、扫描面板(扫描 ⚙、打开历史)和扫描结果列表,按法不变;没有 symbol、random。
 *
 * 收起与拖宽(几何见 columnLayout.ts,状态在 stores/panels.ts,四档、三页共用一份):
 * - 靠图一侧的栏边(ColumnEdge)上有小箭头,点它或按 Shift+L(columnKeys.ts)收起;收起后左栏只剩那条栏边。
 *   收着时 PageUp / PageDown 照样换图(清单还挂着,只是看不见);symbol、random 随左栏收起,要先展开才能用。
 * - 拖栏边改露出多少,像抽屉:没拖过时全开;拖出的宽度超过当前内容的全宽时按全宽露出,
 *   换到内容更宽的页或档就恢复拖出的宽度。
 * - Ctrl+滚轮放大栏里的字(textScale.ts):露出多宽不变。表格的列放大后多出来的在靠图一侧被遮,拖栏边能露出来;
 *   不是表格的(symbol 顶行、页签、答题、扫描的几块按钮与搜索框)照露出的宽度折行,不会被遮:各自在右内边距里加上
 *   --fit-gap(内容宽出多少)。百分比的内边距不算进内容全宽,所以栏宽不因折行变。
 */
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { storeToRefs } from 'pinia'
import FinderList from './FinderList.vue'
import SymbolRandomRow from './SymbolRandomRow.vue'
import SidebarPatternPanel from './SidebarPatternPanel.vue'
import SidebarScanPanel from './SidebarScanPanel.vue'
import SidebarResultList from './SidebarResultList.vue'
import ColumnEdge from './ColumnEdge.vue'
import { bi } from '../i18n/tipText'
const CLOSE_TIP = bi('collapse the left column (Shift+L)', '收起左栏（Shift+L）')
const OPEN_TIP = bi('open the left column (Shift+L)', '打开左栏（Shift+L）')
import { useViewStore } from '../stores/view'
import { usePanelsStore } from '../stores/panels'
import { LEFT_FLOOR, leftDragged, leftExposed, leftWideDragged } from './columnLayout'
import { onTextWheel, textScaleStyle } from './textScale'

const { scanView } = storeToRefs(useViewStore())
const panels = usePanelsStore()

const clipEl = ref<HTMLElement | null>(null)
const contentEl = ref<HTMLElement | null>(null)

// 内容全宽(没放大时的,视口像素)。放大前后同一份内容量出来会差几像素(字宽不是严格按比例),栏宽不能跟着抖:
// 所以比例变了只记下新量到的数,内容真的变宽变窄了(换页、换档、列表换了)才更新
const natural = ref(0)
let seen = 0
const measured = () => (contentEl.value?.getBoundingClientRect().width ?? 0) / panels.leftScale
function measure() {
  const w = measured()
  if (w <= 0 || Math.abs(w - seen) < 0.5) return   // 0:收起着
  seen = w
  natural.value = w
}
watch(() => panels.leftScale, () => { seen = measured() || seen }, { flush: 'post' })
let ro: ResizeObserver | null = null
onMounted(() => {
  measure()
  if (typeof ResizeObserver === 'undefined' || !contentEl.value) return
  ro = new ResizeObserver(measure)
  ro.observe(contentEl.value)
})
onBeforeUnmount(() => ro?.disconnect())

// 露出宽度 = min(拖出的宽度, 内容全宽):clip 的宽度取内容的 max-content,再用 max-width 截到拖出的宽度。
// 放大着时内容比全宽还宽,截到多少由 leftExposed 算
const clipStyle = computed(() => {
  const w = panels.leftScale === 1 ? panels.leftWidth : leftExposed(panels.leftWidth, panels.leftWide, natural.value)
  return w === null ? undefined : { maxWidth: `${w}px` }
})

const contentStyle = computed(() => {
  const s: Record<string, string> = { minWidth: `${LEFT_FLOOR}px`, ...textScaleStyle(panels.leftScale) }
  const fit = panels.leftWide ?? natural.value
  if (panels.leftScale !== 1 && fit > 0) s['--fit-gap'] = `max(0px, 100% - ${fit / panels.leftScale}px)`
  return s
})

// 按下时量一次:露出多少、内容全宽、放大后的内容有多宽(拖动中内容不重排,这几个数不变)、拖之前记下的宽度
let start = { exposed: 0, full: 0, scaledFull: 0, prev: null as number | null }
function onDragStart() {
  const scaledFull = contentEl.value?.getBoundingClientRect().width ?? 0
  start = {
    exposed: clipEl.value?.getBoundingClientRect().width ?? 0,
    full: panels.leftScale === 1 ? scaledFull : natural.value,
    scaledFull,
    prev: panels.leftWidth,
  }
}
function onDrag(dx: number) {
  const w = start.exposed + dx
  panels.leftWidth = leftDragged(w, start.full, start.prev)
  panels.leftWide = panels.leftScale === 1 ? null : leftWideDragged(w, start.full, start.scaledFull)
}
</script>

<style scoped>
.left-panel { display: flex; min-height: 0; }
/* overflow: clip 而不是 hidden:hidden 的盒子仍能被程序滚动(聚焦搜索框、把一行滚进视野时浏览器会横向滚它),
   抽屉里的内容就整体左移、代码列被遮;clip 不让任何滚动 */
.clip { flex: none; width: max-content; min-height: 0; overflow: clip; }
.content {
  display: flex; flex-direction: column; height: 100%;
  /* 最少 LEFT_FLOOR(style 里给);最多半屏,字放大着时按放大后的宽度算 */
  width: max-content; max-width: calc(50vw / var(--text-scale, 1));
}
.scan-side { display: flex; flex-direction: column; flex: 1; min-height: 0; overflow: hidden; }
</style>
