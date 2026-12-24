<template>
  <aside class="annotation-sidebar" data-testid="annotation-sidebar" :style="{ '--tabs-h': `${tabsH}px` }">
    <!-- data-feedback-keep:作答面板开着时翻页签不算「点面板外」,面板不关(写着反馈时去 features 页改名) -->
    <nav ref="tabsEl" class="tabs" role="tablist">
      <button v-for="t in TABS" :key="t" type="button" role="tab" data-feedback-keep
              :class="['tab', { on: ann.tab === t }]"
              :aria-selected="ann.tab === t"
              :data-testid="`annotation-tab-${t}`"
              @click="ann.tab = t">{{ t }}</button>
    </nav>
    <section class="body" :data-testid="`annotation-page-${ann.tab}`">
      <SelectionCard v-if="ann.tab === 'selection' && view.comparing && view.selInfo" />
      <BoxPanel v-if="ann.tab === 'selection' && ann.selectedBox" />
      <SamplePanel v-else-if="ann.tab === 'selection' && ann.selectedSample" />
      <FocusedSamplePanel v-else-if="ann.tab === 'selection' && cmp.focusedSample" />
      <FeaturesPanel v-else-if="ann.tab === 'features' && ann.state" />
      <PatternPanel v-else-if="ann.tab === 'pattern' && ann.state" />
      <FeedbackPage v-else-if="ann.tab === 'feedback'" />
      <span v-else-if="!(ann.tab === 'selection' && view.comparing && view.selInfo)" class="empty">empty</span>
    </section>
  </aside>
</template>

<script setup lang="ts">
/**
 * annotate / compare 的右侧栏。四页:selection(选中的框或样本)、features(词表)、pattern(当前 pattern 总览;
 * 当前 pattern 是 unsorted 时是 unsorted 页)、feedback(当前 pattern 的全部反馈,FeedbackPage;列表跨股票、
 * 不看开着哪只,所以 annotate 下也有,点一行再落到 compare)。
 * 页签由标注 store 管:在图上选中框或样本时自动翻到 selection;刷新后停在上次那页(stores/lastView.ts)。
 * compare 下 selection 页什么都没选中时,显示进 compare 时默认聚焦的那个样本(FocusedSamplePanel,只读)。
 * 页签带 data-feedback-keep:作答面板开着时翻页签面板不关、草稿留着(写着反馈时可以翻到 features 页改名,开着的草稿跟着换,
 * 规格 `.scratch/feature-edit-complete/spec.md` 第一节)。
 */
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { useAnnotationStore, type SidebarTab } from '../stores/annotation'
import { useCompareStore } from '../stores/compare'
import { useViewStore } from '../stores/view'
import BoxPanel from './BoxPanel.vue'
import FeaturesPanel from './FeaturesPanel.vue'
import FeedbackPage from './FeedbackPage.vue'
import FocusedSamplePanel from './FocusedSamplePanel.vue'
import PatternPanel from './PatternPanel.vue'
import SamplePanel from './SamplePanel.vue'
import SelectionCard from './SelectionCard.vue'
import { zoomOf } from './textScale'

const ann = useAnnotationStore()
const cmp = useCompareStore()
const view = useViewStore()
const TABS: readonly SidebarTab[] = ['selection', 'features', 'pattern', 'feedback']

// 页签那一行的高(--tabs-h):平时一行;栏里的字放大到四个页签一行排不下时(textScale.ts)折成两行,feedback 页停在它下面的
// 那一行跟着往下
const TABS_H = 30
const tabsEl = ref<HTMLElement | null>(null)
const tabsH = ref(TABS_H)
let ro: ResizeObserver | null = null
onMounted(() => {
  if (typeof ResizeObserver === 'undefined' || !tabsEl.value) return
  ro = new ResizeObserver(() => {
    const el = tabsEl.value
    const h = (el?.getBoundingClientRect().height ?? 0) / zoomOf(el)   // 不取整:取整会在两行之间露一条缝
    if (h > 0) tabsH.value = h   // 0:收起着
  })
  ro.observe(tabsEl.value)
})
onBeforeUnmount(() => ro?.disconnect())
</script>

<style scoped>
/* 字体与色值见 shared/theme.css 的 :root 变量 */
.annotation-sidebar {
  display: flex; flex-direction: column; min-height: 0; overflow: auto;
  background: #fff; color: var(--ink);   /* 和图之间的分隔线由 ColumnEdge 画 */
}
.tabs {
  position: sticky; top: 0; z-index: 1; display: flex; flex-wrap: wrap; gap: 0 12px; padding: 6px 8px 0;
  flex: none; min-height: 30px; align-items: flex-end; align-content: flex-end;   /* 一行时高 30,同 TABS_H */
  background: #fff; border-bottom: 1px solid var(--line-soft);
}
.tab, .empty { font-family: var(--mono); font-size: 12px; }
/* 文字一律黑;没选上的页签按「没选上的状态」用灰字,选中的加黑色下划线 */
.tab {
  padding: 2px 2px 4px; border: none; border-bottom: 2px solid transparent;
  background: none; color: var(--ink-off); cursor: pointer;
}
.tab.on { color: var(--ink); border-bottom-color: var(--ink); }
.body { padding: 8px; }
.empty { color: var(--ink-empty); }
</style>
