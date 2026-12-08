<template>
  <div ref="root" class="def-panel" :data-testid="tid" :data-feature="name" :data-defined="String(defined)"
       :data-dragged="String(!!dragged)" :style="{ left: `${pos.x}px`, top: `${pos.y}px` }" @mousedown.prevent>
    <div class="def-hdr" :data-testid="`${tid}-drag`" :title="tipText(DRAG_TIP)" @mousedown="onHdrDown">
      <span class="ann-biz def-name" :data-testid="`${tid}-name`">{{ name }}</span>
    </div>
    <div class="def-body" :data-testid="`${tid}-body`">
      <div v-if="defined" class="ann-biz def-text" :data-testid="`${tid}-text`"><template v-for="(g, k) in segs" :key="k"><span
        v-if="g.kind !== 'text'" :class="g.kind === 'exit' ? 'ann-exit' : ['ann-feat', g.defined ? 'is-def' : 'is-nodef']"
        :data-testid="g.kind === 'exit' ? `${tid}-exit` : `${tid}-feature`" :data-feature="g.name ?? ''"
        :data-defined="String(g.defined)">{{ g.text }}</span><template v-else>{{ g.text }}</template></template></div>
      <span v-else class="ann-nil" :data-testid="`${tid}-none`" :title="tipText(NONE_TIP)">no def</span>
    </div>
  </div>
</template>

<script setup lang="ts">
/**
 * 定义面板(规格 `.scratch/def-nearby-gray-disabled/spec.md` 第一节,D1～D3):一个独立的小面板,写一个特征的名字和
 * 定义全文。「[」特征列表(./LinesEditor.vue)用它显示选中那一条的定义;原话里的引用(票 01)也用它。
 *
 * - 显示哪个特征由用它的一方给(name、feature、features),面板不读列表、不读 store,自己不决定显示谁:
 *   name 是特征名(用户起的字,写在页头);feature 是它的特征记录(同名几条取写了定义的那条;还没有特征记录的说法
 *   为 null);features 是全部特征,用来认定义里写到的别的特征名。
 * - 定义照原样显示(多行、行首缩进都留着),和 selection 页那一格的只读显示同一种画法(./DefinitionField.vue):写到别的
 *   特征的名字(自动匹配,annotate/textMentions.ts 的 definitionSegs)字底下画线,有定义的实线、没定义的虚线;逐处退出的
 *   字中间一道黑横线。这里只看不点:点字退出那一下是写操作,只在 selection 页、features 页那一格里做。
 * - 没定义(没有特征记录,或记录上没写定义)写 `no def`。
 * - 比面板高时在面板里滚动(滚到头不带着后面的侧栏、页面滚)。
 * - 位置:默认贴在 anchor(用它的一方给的一块,视口坐标)的右边、上沿对齐,右边放不下到左边(./definitionPanel.ts 的
 *   placeBeside);按住页头拖动,整块留在窗口里(./feedbackPanel.ts 的 clampToViewport)。拖过之后留在放下的地方,
 *   anchor 再变也不跟,只换内容;面板关掉(用它的一方不再渲染它)再开回到默认位置——位置只记在这一个面板实例上。
 * - 不抢输入焦点(D3):整块按下都不取得焦点(mousedown 阻止默认),原话里的光标、正在打的字都不动;没有 tabindex。
 * - writable 是留给票 01 的口子:能不能在面板里写定义由用它的一方给。现在的使用方(「[」特征列表,D7 只读)不给,
 *   面板也只有只读的样子;写的样子与它的规矩由票 01 接上。
 * - 层级:position fixed,压过作答面板与图上的悬停提示,在对照窗(./AtomPeek.vue)之下。
 * data-testid(前缀 tid):面板 `<tid>`(data-feature 是特征名、data-defined 是有没有定义、data-dragged 是拖过没有)、
 * 页头 `<tid>-drag`、名字 `<tid>-name`、正文 `<tid>-body`、定义 `<tid>-text`(里面写到的别的特征名 `<tid>-feature`,带
 * data-feature、data-defined;退出的字 `<tid>-exit`)、没定义时的 `<tid>-none`。
 */
import { computed, onBeforeUnmount, onMounted, onUpdated, ref } from 'vue'
import type { AnnFeature } from '../annotate/model'
import { definitionSegs } from '../annotate/textMentions'
import { bi, tipText } from '../i18n/tipText'
import { placeBeside, type DefAnchor } from './definitionPanel'
import { clampToViewport, type Pt, type Size } from './feedbackPanel'

const props = withDefaults(defineProps<{
  name: string
  feature: AnnFeature | null
  features: readonly AnnFeature[]
  anchor: DefAnchor
  writable?: boolean
  tid: string
}>(), { writable: false })

const DRAG_TIP = bi('the 定义 of this 特征, in full. Drag here to move the panel; it stays where you drop it until it closes',
                   '这个特征的定义全文。按住这里拖动面板；放下后留在那里，直到面板关掉')
const NONE_TIP = bi('this 特征 has no 定义 yet', '这个特征还没有定义')

const defined = computed(() => !!props.feature?.definition?.trim())
const segs = computed(() => (props.feature && defined.value ? definitionSegs(props.feature, props.features) : []))

// ── 位置 ──
const root = ref<HTMLElement | null>(null)
/** 面板自己的大小(渲染后量;内容一换就重量,定义长短不一) */
const size = ref<Size>({ w: 0, h: 0 })
const viewport = ref<Size>({ w: window.innerWidth, h: window.innerHeight })
/** 拖到的左上角;没拖过为 null(跟着 anchor) */
const dragged = ref<Pt | null>(null)
const pos = computed<Pt>(() => (dragged.value ? clampToViewport(dragged.value, size.value, viewport.value)
  : placeBeside(props.anchor, size.value, viewport.value)))

function measure() {
  const el = root.value
  if (!el) return
  if (el.offsetWidth !== size.value.w || el.offsetHeight !== size.value.h) size.value = { w: el.offsetWidth, h: el.offsetHeight }
}
function onResize() {
  viewport.value = { w: window.innerWidth, h: window.innerHeight }
}

/** 按住页头拖:跟着鼠标走,整块留在窗口里 */
let grab: { dx: number; dy: number } | null = null
function onHdrDown(e: MouseEvent) {
  if (e.button !== 0) return
  grab = { dx: e.clientX - pos.value.x, dy: e.clientY - pos.value.y }
  window.addEventListener('mousemove', onDragMove)
  window.addEventListener('mouseup', endDrag)
}
function onDragMove(e: MouseEvent) {
  if (grab) dragged.value = clampToViewport({ x: e.clientX - grab.dx, y: e.clientY - grab.dy }, size.value, viewport.value)
}
function endDrag() {
  grab = null
  window.removeEventListener('mousemove', onDragMove)
  window.removeEventListener('mouseup', endDrag)
}

onMounted(() => {
  measure()
  window.addEventListener('resize', onResize)
})
onUpdated(measure)
onBeforeUnmount(() => {
  endDrag()
  window.removeEventListener('resize', onResize)
})
</script>

<style scoped>
/* 白底黑框(同提示列表),浮在最上面:压过作答面板(10000000)与图上的悬停提示,在对照窗(10000010)之下。宽 320px、
   正文最高 260px(待验证) */
.def-panel {
  position: fixed; z-index: 10000005; box-sizing: border-box; width: 320px; display: flex; flex-direction: column;
  background: #fff; border: 1px solid var(--ink); border-radius: 3px; box-shadow: 0 2px 6px rgba(0, 0, 0, 0.18);
}
/* 页头:按住拖动;和正文隔一道线 */
.def-hdr { display: flex; align-items: center; padding: 3px 6px; border-bottom: 1px solid var(--line-strong); cursor: move; }
.def-name { min-width: 0; }
/* 正文:比面板高时在这里滚,滚到头不带着外面滚 */
.def-body { max-height: 260px; overflow-y: auto; overscroll-behavior: contain; padding: 4px 6px; }
/* 定义照原样显示:换行、行首缩进都留着(同 selection 页那一格) */
.def-text { display: block; white-space: pre-wrap; }
</style>
