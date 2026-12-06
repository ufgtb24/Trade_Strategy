<template>
  <div ref="el" class="peek-chart" data-testid="peek-chart" :data-shown-from="shown?.from ?? ''" :data-shown-to="shown?.to ?? ''"
       :data-shown-bars="shown?.bars ?? 0" />
</template>

<script setup lang="ts">
/**
 * 对照窗里那张只读小图(原子反馈 spec 第 1 节「对照窗」;option 在 render/peekChart.ts,窗在 ./AtomPeek.vue)。
 * 手感照主图(./KlineChart.vue):滚轮以鼠标处为中心缩放(ECharts 自带),Ctrl+滚轮右端不动地缩放(./klineCtrlZoom.ts),
 * Shift+滚轮吞掉(主图同样不做竖直缩放);缩放、平移后成交量柱与两条 y 轴按看得见的那一段重算(render/chart.ts 的
 * zoomedAxesPatch)。K 线区上按住拖是平移。
 * 换到另一处(place 的编号变了)回到那一处的默认图窗(annotate/atomPeek.ts 的 peekWindow);同一处的内容变了、窗的
 * 大小变了只重画,图窗照旧。
 * 根元素上 data-shown-from / data-shown-to / data-shown-bars 是此刻看得见的第一根、最后一根的日期与根数(e2e 读);
 * 开发构建里 window.__e2ePeek.chart() 是这张图(e2e 读 option)。
 */
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import * as echarts from 'echarts'
import type { Bar } from '../types'
import { peekWindow, type PeekMark, type PeekPlace } from '../annotate/atomPeek'
import { peekOption } from '../render/peekChart'
import { visibleBars, zoomedAxesPatch } from '../render/chart'
import { computeRightAnchoredZoom } from './klineCtrlZoom'

/** marks 是图上要标的范围(annotate/atomPeek.ts 的 peekMarks);numbered 为真时标记的小字带行号(窗里列了几行原话) */
const props = defineProps<{ bars: Bar[]; place: PeekPlace; marks: readonly PeekMark[]; numbered: boolean }>()

const el = ref<HTMLElement | null>(null)
let chart: echarts.EChartsType | null = null
let ro: ResizeObserver | null = null
/** 此刻看得见的那一段 */
const shown = ref<{ from: string; to: string; bars: number } | null>(null)

/** 此刻的图窗(dataZoom 起止百分比) */
function zoomNow(): { start: number; end: number } | null {
  const dz = (chart?.getOption() as any)?.dataZoom?.[0]
  return dz && typeof dz.start === 'number' && typeof dz.end === 'number' ? { start: dz.start, end: dz.end } : null
}
/** 看得见的那一段跟上图窗 */
function updateShown(z: { start: number; end: number } | null) {
  const vis = visibleBars(props.bars.length, z?.start ?? 0, z?.end ?? 100)
  shown.value = vis ? { from: props.bars[vis[0]].date, to: props.bars[vis[1]].date, bars: vis[1] - vis[0] + 1 } : null
}
/** 画一遍:reset 为真时回到这一处的默认图窗,否则图窗照旧 */
function render(reset: boolean) {
  if (!chart) return
  const zoom = reset ? peekWindow(props.bars.map(b => b.date), props.place, props.marks) : zoomNow()
  chart.setOption(peekOption(props.bars, props.place, props.marks, props.numbered, zoom, chart.getHeight()), true)
  updateShown(zoomNow())
}
/** 缩放、平移之后:两条 y 轴与成交量柱跟上看得见的那一段 */
function onZoom() {
  const z = zoomNow()
  if (!chart || !z) return
  const patch = zoomedAxesPatch(props.bars, z.start, z.end)
  if (patch) chart.setOption(patch)
  updateShown(z)
}
/** 滚轮(捕获阶段,先于 ECharts):Ctrl 右端不动地缩放;Shift 吞掉;别的交给 ECharts 以鼠标处为中心缩放 */
function onWheel(e: WheelEvent) {
  if (!e.ctrlKey && !e.shiftKey) return
  e.preventDefault()
  e.stopPropagation()
  if (e.shiftKey) return
  const z = zoomNow()
  const next = z ? computeRightAnchoredZoom(z.start, z.end, e.deltaY, props.bars.length) : null
  if (next) chart?.dispatchAction({ type: 'dataZoom', start: next.start, end: next.end })
}

watch(() => props.place.id, () => render(true))
watch(() => [props.bars, props.place, props.marks, props.numbered], () => render(false))

onMounted(() => {
  if (!el.value) return
  chart = echarts.init(el.value)
  chart.on('datazoom', onZoom)
  // dev-only e2e hook:读小图的 option(标记、样本三角)
  if ((import.meta as any).env?.DEV) (window as any).__e2ePeek = { chart: () => chart }
  render(true)
  el.value.addEventListener('wheel', onWheel, { capture: true, passive: false })
  if (typeof ResizeObserver !== 'undefined') {
    ro = new ResizeObserver(() => { chart?.resize(); render(false) })
    ro.observe(el.value)
  }
})
onBeforeUnmount(() => {
  ro?.disconnect()
  ro = null
  el.value?.removeEventListener('wheel', onWheel, { capture: true })
  chart?.dispose()
  chart = null
})

</script>

<style scoped>
.peek-chart { width: 100%; height: 100%; min-height: 0; }
</style>
