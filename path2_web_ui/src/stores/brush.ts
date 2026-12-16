/**
 * 图头 tool 的 brush(标注块的 app 看法与扫描块):点亮后在主图上拖过一段,列出这段里在闸上失败的 attempt
 * (漏检入口,查询由 KlineChart.vue 发)。
 *
 * 规矩和 box、point、feedback 不同:那几个点亮一次只用一次;brush 点亮后一直亮着,直到再点、Shift+, 或换股票才熄
 * (Esc、换 active pattern、关掉时段卡片、换到 annotate / compare 也熄,见 KlineChart.vue)。
 * 这里只记亮没亮;主图的光标态(拖动是框选还是平移)由 KlineChart 照它切。
 */
import { defineStore } from 'pinia'
import { ref } from 'vue'

export const useBrushStore = defineStore('brush', () => {
  const on = ref(false)
  function toggle() { on.value = !on.value }
  function off() { on.value = false }
  return { on, toggle, off }
})
