<template>
  <button type="button" :class="['sample-card', { cur: ann.selectedSampleId === x.sample.id }]" data-testid="sample-card"
          :data-sample="x.sample.id" :title="tipText(cardTip)" @click="open">
    <span class="ann-sym">{{ triOf(x.sample.judgment) }}</span>
    <span class="ann-biz">{{ x.chart.symbol }}</span>
    <span class="ann-sym">{{ x.sample.date }}</span>
  </button>
</template>

<script setup lang="ts">
/**
 * pattern 页、unsorted 页上代表一个样本的卡:三角(正样本 ▲、负样本 △)、股票代码、样本日。
 * 点一下在主图打开那张图(图窗停在样本的跨度上)并选中这个样本,侧栏留在当前页,方便挨个看;compare 下换图仍留在 compare;
 * 主图上选中的那个样本,卡的边加粗。
 */
import { useAnnotationStore } from '../stores/annotation'
import type { ChartSample } from '../annotate/grouping'
import { triOf } from '../annotate/samples'
import { computed } from 'vue'
import { mayLeave } from '../stores/leaveDraft'
import { bi, tipText } from '../i18n/tipText'

const props = defineProps<{ x: ChartSample }>()
const ann = useAnnotationStore()
/** 卡的悬停:judgment 取值(数据)+ 一句 */
const cardTip = computed(() => bi(`${props.x.sample.judgment}; click to open in 主图`, `${props.x.sample.judgment}；点一下在主图里打开`))

function open() {
  if (mayLeave({ symbol: props.x.chart.symbol, sampleId: props.x.sample.id })) void ann.openSample(props.x.sample.id, { keepTab: true })
}
</script>

<style src="./annotationPanel.css"></style>
<style scoped>
.sample-card {
  display: inline-flex; align-items: center; gap: 3px; padding: 1px 4px;
  border: 1px solid var(--line-strong); border-radius: 3px; background: #fff; cursor: pointer; font: inherit;
}
.sample-card:hover { border-color: var(--ink); }
.sample-card.cur { border: 1.5px solid var(--ink); box-shadow: inset 0 -2px 0 var(--ink); }
</style>
