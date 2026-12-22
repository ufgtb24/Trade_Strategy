<template>
  <div ref="root" class="def-panel" data-def-panel :data-testid="tid" :data-feature="name" :data-defined="String(defined)"
       :data-dragged="String(!!dragged)" :data-writable="String(!!writable)"
       :style="{ left: fixedPx(pos.x), top: fixedPx(pos.y) }" @mousedown="onRootDown">
    <!-- 名字加定义的那一块(./FeatureNameDef.vue):名字那一行就是页头(按住拖动),定义是正文 -->
    <FeatureNameDef ref="block" :name="name" :feature="feature" :rename-by="writable && renamable ? 'name' : undefined" :settle="settle"
                    :row-tid="`${tid}-drag`" :name-tid="`${tid}-name`" :row-tip="DRAG_TIP"
                    @mousedown="onHdrDown" @renamed="emit('renamed', $event)">
      <template v-if="writable">
        <span class="ann-grow" />
        <button v-if="defined && !editing" type="button" class="ann-btn" :data-testid="`${tid}-edit`"
                :title="tipText(DEF_EDIT_TIP)" @click="startEdit">✎</button>
        <button type="button" class="ann-btn" :data-testid="`${tid}-close`" :title="tipText(CLOSE_TIP)"
                @click="emit('close')">×</button>
      </template>
      <template #definition>
        <div class="def-body" :data-testid="`${tid}-body`">
          <textarea v-if="writable && (editing || !defined)" ref="area" v-model="draft" class="ann-area def-area"
                    :data-testid="`${tid}-input`" rows="2" :placeholder="DEF_PLACEHOLDER" :title="tipText(areaTip)"
                    @focus="onAreaFocus" @input="fit" @keydown="onAreaKey" @blur="flush" />
          <div v-else-if="defined" class="ann-biz def-text" :data-testid="`${tid}-text`"><template v-for="(g, k) in segs" :key="k"><span
            v-if="g.kind !== 'text'" :class="g.kind === 'exit' ? 'ann-exit' : ['ann-feat', g.defined ? 'is-def' : 'is-nodef']"
            :data-testid="g.kind === 'exit' ? `${tid}-exit` : `${tid}-feature`" :data-feature="g.name ?? ''"
            :data-defined="String(g.defined)">{{ g.text }}</span><template v-else>{{ g.text }}</template></template></div>
          <span v-else class="ann-nil" :data-testid="`${tid}-none`" :title="tipText(NONE_TIP)">no def</span>
        </div>
      </template>
    </FeatureNameDef>
  </div>
</template>

<script setup lang="ts">
/**
 * 定义面板(规格 `.scratch/def-nearby-gray-disabled/spec.md` 第一节,D1～D3):一个独立的小面板,写一个特征的名字和
 * 定义全文。原话编辑器(./LinesEditor.vue)里两处用它:「[」特征列表显示选中那一条的定义(只读);工具行的 `def` 显示光标
 * 挨着的那处引用指的特征的定义,在面板里写、改(writable,第三节),还能改名(renamable)。侧栏 feedback 页特征组组头的
 * `def` 也用它(./FeedbackPage.vue;可写,改名照旧是组头的 `rename`,面板里不放)。
 *
 * - 面板里是名字加定义的那一块(./FeatureNameDef.vue,规格 `.scratch/feature-edit-complete/spec.md` 第二节,和 features 页、
 *   框面板同一块):名字那一行是页头,定义那一格是正文。
 * - 显示哪个特征由用它的一方给(name、feature、features),面板不读列表,自己不决定显示谁:
 *   name 是特征名(用户起的字,写在页头);feature 是它的特征记录(同名几条取写了定义的那条;还没有特征记录的说法
 *   为 null);features 是全部特征,用来认定义里写到的别的特征名。
 * - 定义照原样显示(多行、行首缩进都留着),和 selection 页那一格的只读显示同一种画法(./DefinitionField.vue):写到别的
 *   特征的名字(自动匹配,annotate/textMentions.ts 的 definitionSegs)字底下画线,有定义的实线、没定义的虚线;逐处退出的
 *   字中间一道黑横线。这里只看不点:点字退出那一下只在 selection 页、features 页那一格里做。
 * - 没定义:只读的写 `no def`;可写的是一格空着的(占位提示同 features 页那一格)。
 * - 比面板高时在面板里滚动(滚到头不带着后面的侧栏、页面滚)。
 * - 位置:默认贴在 anchor(用它的一方给的一块,视口坐标)的右边、上沿对齐,右边放不下到左边(./definitionPanel.ts 的
 *   placeBeside);按住页头拖动,整块留在窗口里(./feedbackPanel.ts 的 clampToViewport)。拖过之后留在放下的地方,
 *   anchor 再变也不跟,只换内容;面板关掉(用它的一方不再渲染它)再开回到默认位置——位置只记在这一个面板实例上。
 * - 不抢输入焦点(D3):按下面板不取得焦点(mousedown 阻止默认;写定义的那一格、改名的输入框除外),原话里的光标、正在打的
 *   字都不动;面板根上没有 tabindex。
 * - 可写(writable;规格第三节、D12,行为照 features 页那一格 ./DefinitionField.vue):
 *   - 已有定义的只读显示,页头有 ✎,点了才变成一格可改的(带着原来的定义);还没有定义的(有特征记录没写定义,或还没有
 *     特征记录)直接是一格可写的;
 *   - 格里 Enter 换行;离开这一格就存(emit write:写到取得焦点时显示的那个特征——name 与它的编号,还没有记录为 null;
 *     去掉首尾空白后和原来一样的不发),和用它的一方那条记录存不存无关;Esc 放弃这次改动(格里的字回到原来的,不发;焦点还给
 *     进这一格之前的地方,即原话里的那一行);格里的按键不往外传(不走到作答面板、页面的快捷键;修饰键本身照常);
 *   - 正写着时换了一个特征(用它的一方换了 name、feature):先照「离开就存」写给原来那个,再换;面板关掉时正写着的同样先存;
 *   - 页头另有 ×(emit close),关不关由用它的一方定。
 *   只读的(列表里的面板,D7)没有这些。
 * - 改名(renamable,只在可写时;规格 `.scratch/feature-edit-complete/spec.md` D8～D13):页头名字后面一个 `rename`(✎ 只管
 *   改定义),在页头下开改名的确认(./FeatureRename.vue):有特征记录的走特征改名(同名的有几条时点不了),还没有特征记录的
 *   说法只换开着的草稿里的字,早先存下却没建上记录的点不了(悬停说先存一次那条记录)。定义那一格正写着时点 `rename`
 *   (D12b):先照「离开就存」写给原来那个特征(还没有记录的这时建出,名字是原来的),焦点还给原话里那一行,再定改谁,
 *   所以定义跟着特征走,不落在旧名上;反过来,改名的确认开着时点进定义那一格,先收起改名的确认(免得改完名后那一格才
 *   按改名前的字存下、另建一个旧名的特征)。改名输入框里 Enter、Esc 只管改名,做完、取消后焦点回原话里原来那一行。改完发
 *   renamed(新名字),用它的一方据此跟上。
 * - 层级:position fixed,压过作答面板与图上的悬停提示,在对照窗(./AtomPeek.vue)之下。
 * 根上带 data-def-panel(作答面板据此让格里的 Enter、Esc 归这一格,./FeedbackPanel.vue)。
 * data-testid(前缀 tid):面板 `<tid>`(data-feature 是特征名、data-defined 是有没有定义、data-dragged 是拖过没有、
 * data-writable 是能不能写)、页头 `<tid>-drag`、名字 `<tid>-name`、正文 `<tid>-body`、定义 `<tid>-text`(里面写到的别的
 * 特征名 `<tid>-feature`,带 data-feature、data-defined;退出的字 `<tid>-exit`)、没定义时的 `<tid>-none`;可写时 ✎
 * `<tid>-edit`、× `<tid>-close`、写定义的那一格 `<tid>-input`;能改名时 `rename` 与改名的确认 `rename-row`(见
 * ./FeatureNameDef.vue)。
 */
import { computed, nextTick, onBeforeUnmount, onMounted, onUpdated, ref, watch } from 'vue'
import type { AnnFeature } from '../annotate/model'
import { definitionSegs } from '../annotate/textMentions'
import { bi, biJoin, tipText } from '../i18n/tipText'
import { DEF_EDIT_TIP, DEF_PLACEHOLDER, DEF_TIP } from './definitionTips'
import { placeBeside, type DefAnchor } from './definitionPanel'
import FeatureNameDef from './FeatureNameDef.vue'
import { clampToViewport, isComposingKey, keepsKeyInPanel, type Pt, type Size } from './feedbackPanel'
import { fixedPx, zoomOf } from './textScale'
import { useUnsavedInput } from '../stores/unsaved'

const props = defineProps<{
  name: string
  feature: AnnFeature | null
  features: readonly AnnFeature[]
  anchor: DefAnchor
  tid: string
  /** 能在面板里写、改定义(原话里的引用打开的面板、侧栏组头打开的面板);不给为只读 */
  writable?: boolean
  /** 可写时页头有 `rename`(原话里的引用打开的面板);不给时没有 */
  renamable?: boolean
}>()
const emit = defineEmits<{
  /** 离开写定义的那一格:写给 name 这个特征(fid 是它的编号,还没有特征记录为 null),text 是格里的字 */
  write: [name: string, fid: string | null, text: string]
  /** 点了页头的 × */
  close: []
  /** 在页头的 `rename` 改完名(新名字) */
  renamed: [name: string]
}>()

const DRAG_TIP = bi('the 定义 of this 特征, in full. Drag here to move the panel; it stays where you drop it until it closes',
                   '这个特征的定义全文。按住这里拖动面板；放下后留在那里，直到面板关掉')
const NONE_TIP = bi('this 特征 has no 定义 yet', '这个特征还没写定义')
const CLOSE_TIP = bi('close the panel (Esc, or def again)', '关掉面板（Esc，或再点 def）')
const SAVE_TIP = bi('saved when you leave this box, whether or not the record is saved; Esc drops the change',
                   '离开这一格就存，和这条记录存不存无关；Esc 放弃这次改动')
const NEW_TIP = bi('no 特征 has this name yet: leaving this box with a 定义 written makes it, with this name and 定义, '
  + 'whether or not the record is saved; Esc drops the change',
'还没有叫这个名字的特征：写下定义、离开这一格就建出它（带名字和定义），和这条记录存不存无关；Esc 放弃这次改动')

const defined = computed(() => !!props.feature?.definition?.trim())
const segs = computed(() => (props.feature && defined.value ? definitionSegs(props.feature, props.features) : []))
const areaTip = computed(() => biJoin([DEF_TIP, '\n', props.feature ? SAVE_TIP : NEW_TIP]))

// ── 写定义的那一格 ──
/** 已有定义时点了 ✎(在改) */
const editing = ref(false)
const draft = ref(props.feature?.definition ?? '')
const area = ref<HTMLTextAreaElement | null>(null)
/** 那一格取得焦点时显示的是谁、原来的定义:离开时写给它 */
let writing: { name: string; fid: string | null; was: string } | null = null
/** 名字加定义的那一块(收起它的改名确认用) */
const block = ref<InstanceType<typeof FeatureNameDef> | null>(null)
/** 那一格取得焦点之前焦点在哪(原话里的那一行):Esc 放弃后还给它 */
let back: HTMLElement | null = null
let cancelled = false
useUnsavedInput(() => writing !== null && draft.value.trim() !== writing.was.trim())

function onAreaFocus(e: FocusEvent): void {
  writing = { name: props.name, fid: props.feature?.id ?? null, was: props.feature?.definition ?? '' }
  // 改名的确认开着时开始写定义:先收起它(D12b:要改名就写完再点 rename,定义先存给原来那个特征,不按改名前的字存);
  // 焦点是从它的输入框来的,之后该还的是它本要还的那一行原话
  const kept = block.value?.closeRename() ?? null
  back = kept ?? (e.relatedTarget instanceof HTMLElement ? e.relatedTarget : null)
}

/** 文本区跟着内容长高(比正文高时正文里滚)。 */
function fit(): void {
  const el = area.value
  if (!el) return
  el.style.height = 'auto'
  el.style.height = `${el.scrollHeight + 2}px`
}

async function startEdit(): Promise<void> {
  draft.value = props.feature?.definition ?? ''
  editing.value = true
  await nextTick()
  fit()
  area.value?.focus()
}

/** 离开这一格(失焦、面板关掉、换了特征):和原来一样的、Esc 放弃的不写,别的写给取得焦点时的那个特征 */
function flush(): void {
  const w = writing
  writing = null
  editing.value = false
  if (!w) return
  if (cancelled) {
    cancelled = false
    draft.value = w.was
    return
  }
  if (draft.value.trim() !== w.was.trim()) emit('write', w.name, w.fid, draft.value)
}

/** 正写着的这次改动不要了:接下来面板关掉时不写(作答面板的 cancel;没在写时什么都不做) */
function drop(): void { if (writing) cancelled = true }

/**
 * 点页头的 `rename` 时先叫(D12b):正写着定义的,照「离开就存」写给原来那个特征(还没有记录的这时建出),焦点还给进这一格
 * 之前的那一行原话,并把那一行交给改名的确认(改完、取消后还给它);没在写时什么都不做、返回 null(焦点本来就在原话里,
 * 按下面板不夺焦点)。
 */
function settle(): HTMLElement | null {
  if (!writing) return null
  const b = back
  flush()
  if (b?.isConnected) b.focus({ preventScroll: true })
  else area.value?.blur()
  return b
}

/**
 * 格里的按键不往外传(修饰键本身除外);Esc 放弃这次改动,焦点还给进这一格之前的地方(原话里的那一行;它已不在就只离开
 * 这一格),不让焦点落空(pattern 定义那一块失焦就存)。输入法组字中的 Esc 是取消组字,不接。
 */
function onAreaKey(e: KeyboardEvent): void {
  if (!keepsKeyInPanel(e)) return
  e.stopPropagation()
  if (e.key !== 'Escape' || isComposingKey(e)) return
  e.preventDefault()
  cancelled = true
  if (back?.isConnected) back.focus({ preventScroll: true })
  if (document.activeElement === area.value) area.value?.blur()
}

// 换了一个特征(逐项比:同一个特征换成内容相同的新对象不算):正写着的先写给原来那个(离开这一格),再换成新的那个的定义
watch([() => props.name, () => props.feature?.id ?? null], () => {
  if (writing) {
    flush()
    area.value?.blur()
  }
  editing.value = false
  draft.value = props.feature?.definition ?? ''
})
// 同一个特征的定义被别处改了(写下后回来的、同步来的):没在写时跟着换
watch(() => props.feature?.definition, (d) => { if (!writing) draft.value = d ?? '' })

// ── 位置 ──
const root = ref<HTMLElement | null>(null)
/** 面板自己的大小(视口像素,在放大的栏里要乘比例,见 ./textScale.ts;渲染后量;内容一换就重量,定义长短不一) */
const size = ref<Size>({ w: 0, h: 0 })
const viewport = ref<Size>({ w: window.innerWidth, h: window.innerHeight })
/** 拖到的左上角;没拖过为 null(跟着 anchor) */
const dragged = ref<Pt | null>(null)
const pos = computed<Pt>(() => (dragged.value ? clampToViewport(dragged.value, size.value, viewport.value)
  : placeBeside(props.anchor, size.value, viewport.value)))

function measure() {
  const el = root.value
  if (!el) return
  const z = zoomOf(el), w = el.offsetWidth * z, h = el.offsetHeight * z
  if (w !== size.value.w || h !== size.value.h) size.value = { w, h }
}
function onResize() {
  viewport.value = { w: window.innerWidth, h: window.innerHeight }
  fit()   // 栏里的字放大后也发 resize(./textScale.ts),折行变了
}

/** 按下面板不取得焦点(D3),写定义的那一格、改名的输入框除外 */
function onRootDown(e: MouseEvent) {
  if (!(e.target instanceof Element && e.target.closest('textarea, input'))) e.preventDefault()
}

/** 按住页头(名字那一行)拖,页头上的按钮除外:跟着鼠标走,整块留在窗口里 */
let grab: { dx: number; dy: number } | null = null
function onHdrDown(e: MouseEvent) {
  const t = e.target instanceof Element ? e.target : null
  if (e.button !== 0 || !t?.closest('.fnd-row') || t.closest('button')) return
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
  fit()
  window.addEventListener('resize', onResize)
})
onUpdated(measure)
defineExpose({ drop })
onBeforeUnmount(() => {
  flush()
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
/* 名字加定义的那一块铺满面板;名字那一行是页头:按住拖动,和正文隔一道线;改名的确认在页头下、正文上 */
.def-panel :deep(.feature-name-def) { display: flex; flex-direction: column; min-height: 0; }
.def-panel :deep(.fnd-row) { flex-wrap: nowrap; padding: 3px 6px; border-bottom: 1px solid var(--line-strong); cursor: move; }
.def-panel :deep(.fnd-row .ann-btn) { cursor: pointer; }
.def-panel :deep(.feature-rename) { margin: 0; padding: 3px 6px; border-top: 0; border-bottom: 1px solid var(--line-strong); }
/* 正文:比面板高时在这里滚,滚到头不带着外面滚 */
.def-body { max-height: 260px; overflow-y: auto; overscroll-behavior: contain; padding: 4px 6px; }
/* 定义照原样显示:换行、行首缩进都留着(同 selection 页那一格) */
.def-text { display: block; white-space: pre-wrap; }
/* 写定义的那一格:跟着内容长高(正文里滚);占位提示是程序固定文字,等宽、灰字只留给空着的状态 */
.def-area { display: block; box-sizing: border-box; overflow: hidden; resize: none; }
.def-area::placeholder { font-family: var(--mono); font-size: 12px; color: var(--ink-empty); }
</style>
