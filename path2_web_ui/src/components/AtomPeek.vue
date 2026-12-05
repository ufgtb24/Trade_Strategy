<template>
  <div v-if="peek.isOpen" ref="root" class="peek" data-testid="peek" data-feedback-aside tabindex="-1"
       :data-atom="peek.atom" :data-id="peek.id ?? ''" :data-at="peek.at"
       :style="{ left: `${rect.x}px`, top: `${rect.y}px`, width: `${rect.w}px`, height: `${rect.h}px` }" @keydown="onKey">
    <div class="peek-hdr" data-testid="peek-drag" @pointerdown="onDragPointerDown">
      <div class="ann-row">
        <span class="ann-sym" data-testid="peek-kind-label" :title="tipText(PEEK_TIP)">places</span>
        <span class="peek-atom" data-testid="peek-atom" :title="tipText(ATOM_TIP)">{{ peek.atom }}</span>
        <span class="ann-sym" data-testid="peek-count" :title="tipText(COUNT_TIP)">{{ countText }}</span>
        <span class="ann-grow" />
        <button type="button" class="ann-btn" data-testid="peek-prev" :disabled="peek.ids.length < 2" :title="tipText(PREV_TIP)"
                @click="peek.step(-1)">‹</button>
        <button type="button" class="ann-btn" data-testid="peek-next" :disabled="peek.ids.length < 2" :title="tipText(NEXT_TIP)"
                @click="peek.step(1)">›</button>
        <button type="button" class="ann-btn" data-testid="peek-close" :title="tipText(CLOSE_TIP)" @click="peek.close()">×</button>
      </div>
      <div v-if="place" class="ann-row" data-testid="peek-meta">
        <span class="ann-biz" data-testid="peek-symbol" :title="tipText(SYMBOL_TIP)">{{ place.symbol }}</span>
        <span class="ann-sym" data-testid="peek-range" :title="tipText(RANGE_TIP)">{{ rangeText }}</span>
        <span class="ann-k" data-testid="peek-kind" :title="tipText(KIND_TIP[place.kind])">{{ place.kind }}</span>
        <span v-if="place.judgment" class="ann-k" data-testid="peek-judgment"
              :title="tipText(JUDGMENT_TIP[place.judgment])">{{ place.judgment }}</span>
        <template v-if="place.pattern !== ann.currentPattern">
          <span class="ann-k" :title="tipText(PATTERN_TIP)">pattern</span>
          <span v-if="place.pattern !== null" class="ann-biz" data-testid="peek-pattern">{{ place.pattern }}</span>
          <span v-else class="ann-sym" data-testid="peek-pattern">unsorted</span>
        </template>
        <template v-if="showStatus">
          <span class="ann-k" :title="tipText(STATUS_KEY_TIP)">status</span>
          <span :class="status ? 'ann-k' : 'ann-nil'" data-testid="peek-status" :title="tipText(statusTip)">{{ status ?? 'null' }}</span>
        </template>
        <span class="ann-grow" />
        <span class="ann-k peek-tag" data-testid="peek-as-written" :title="tipText(AS_WRITTEN_TIP)">as_written</span>
      </div>
    </div>

    <template v-if="place">
      <div class="peek-lines" data-testid="peek-lines">
        <div v-for="(l, k) in place.lines" :key="k" class="peek-line" data-testid="peek-line" :data-line="k">
          <span v-if="place.lines.length > 1" class="ann-sym peek-no" :title="tipText(LINE_NO_TIP)">{{ k + 1 }}</span>
          <div class="peek-line-body">
            <div v-if="(l.nodes ?? []).length || l.stretch" class="ann-row peek-head" data-testid="peek-head">
              <span v-for="(b, j) in l.nodes ?? []" :key="j" class="ann-sym peek-block" data-testid="peek-head-block"
                    :data-node="b.node" :data-seen="JSON.stringify(b.seen)" :title="tipText(blockTip(b))">
                {{ b.node }} <template v-if="blockDates(b.seen)">{{ blockDates(b.seen) }}</template><span v-else
                  class="ann-nil">none</span>
              </span>
              <span v-if="l.stretch" class="ann-sym peek-block" data-testid="peek-head-stretch" :data-start="l.stretch.start"
                    :data-end="'to_day' in l.stretch ? '' : l.stretch.end" :title="tipText(stretchTip(l.stretch))">stretch
                {{ stretchDates(l.stretch.start, 'to_day' in l.stretch ? null : l.stretch.end) }}</span>
            </div>
            <div class="peek-body" data-testid="peek-body"><template v-for="(e, m) in l.body" :key="m"><span
              v-if="typeof e !== 'string'" class="peek-atom" data-testid="peek-body-atom" :data-atom="e.atom">{{ e.atom }}</span><template
              v-else>{{ e }}</template></template></div>
          </div>
        </div>
      </div>
      <div class="peek-chart-wrap">
        <PeekChart v-if="bars?.status === 'ok'" :bars="bars.bars" :place="place" :spans="spans" />
        <span v-else-if="bars?.status === 'error'" class="ann-k peek-problem" data-testid="peek-problem"
              data-problem="bars_load_failed" :title="tipText(barsErrorTip)">bars load_failed</span>
        <span v-else class="ann-k peek-problem" data-testid="peek-problem" data-problem="loading"
              :title="tipText(LOADING_TIP)">loading</span>
      </div>
    </template>
    <span v-else-if="peek.id" class="ann-k peek-problem" data-testid="peek-problem" data-problem="deleted"
          :title="tipText(DELETED_TIP)">deleted</span>
    <span v-else class="ann-nil peek-problem" data-testid="peek-problem" data-problem="none" :title="tipText(NONE_TIP)">none</span>
    <div class="peek-resize" data-testid="peek-resize" :title="tipText(RESIZE_TIP)" @pointerdown="onResizePointerDown" />
  </div>
</template>

<script setup lang="ts">
/**
 * 同原子的对照窗(原子反馈 spec 第 1 节「对照窗」;状态在 stores/atomPeek.ts,翻哪几处在 annotate/atomPeek.ts,
 * 图在 ./PeekChart.vue):浮在图区上的一个只读小窗,一处一处翻这个原子用过的地方(所有 pattern 的反馈、盲看标记、
 * 样本)。挂在 ./ChartArea.vue(annotate、compare 下)。
 *
 * - 页头(按住拖动窗口,按钮除外):`places`、原子的字(照原话里原子的样子)、第几处 / 共几处、`‹` `›`(到头绕回)、`×`;
 *   下一行:股票、日期范围(样本是样本日)、种类(feedback / blind / sample,样本另写 pos / neg)、不是当前 pattern 时
 *   写它属于哪个 pattern(没归类的写 unsorted)、当前 pattern 的 feedback 写侧栏那一处的状态(没取到写 null),
 *   最后 `as_written`(悬停写明行首和图上的起止是写下这一处时存的切法,不为它跑 app);
 * - 这一处的原话:逐行,行首挂的 node(写下时见到的段)与现象时段,原子照原话里的样子画;
 * - 图:只读的 K 线带成交量(./PeekChart.vue),标出这一处的日期范围、各 node 存下的起止、现象时段;读不到行情时写
 *   `bars load_failed`(悬停写原因),那条记录打开后删掉了写 `deleted`;
 * - 位置与大小:拖页头移动、拖右下角调大小(./useFloatingPanel.ts),记在本浏览器里(存不了只在本页记住),下次打开照旧;
 *   没记过时盖在副图那一带(副图左上角,宽高到默认为止;下面放不下时往上挪),不遮主图的 K 线;
 * - 不离开、不打扰:开着它、在里面翻,不换主图的股票、不让 app 重跑、不碰任何标注。根元素带 data-feedback-aside:
 *   在这里按下鼠标不算「点面板外」,反馈面板、cut 面板不关,样本 note 也不把焦点要回去(./FeedbackPanel.vue、
 *   ./CutPanel.vue、./SamplePanel.vue);
 * - 按键:窗取得焦点时(点一下窗里任何地方)← / → 翻上一处、下一处,别的键挡在窗里、不往页面的全局快捷键传
 *   (同面板,./feedbackPanel.ts 的 keepsKeyInPanel);
 * - Esc:先收提示列表、再关它、最后才是面板原来的那几档。有面板接这一下 Esc 时由面板按逐层退来关它(它是各面板的
 *   peek 层,annotate/escLayers.ts);没有面板接时(焦点不在打字的地方)由这里在 document 的捕获阶段接下、关掉它,
 *   不再往下传(主图的 Esc 退选中不跟着走)。焦点在打字的地方(面板外的输入框、样本 note 的原话)时不接:面板外的
 *   输入框自己管 Esc,样本 note 的原话由它的逐层退来关(先收它的提示)。
 * data-testid:窗 `peek`(data-atom、data-id 是翻到的那条记录的编号、data-at 是第几处,从 0 起)、页头 `peek-drag`、
 * `peek-atom`、`peek-count`、`peek-prev`、`peek-next`、`peek-close`、`peek-symbol`、`peek-range`、`peek-kind`、
 * `peek-judgment`、`peek-pattern`、`peek-status`、`peek-as-written`;原话 `peek-line`(data-line)、`peek-head-block`
 * (data-node、data-seen)、`peek-head-stretch`(data-start、data-end,到当天为空)、`peek-body`、`peek-body-atom`;
 * 图 `peek-chart`;写原因的 `peek-problem`(data-problem 为 loading / bars_load_failed / deleted / none);右下角 `peek-resize`。
 */
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useAtomPeekStore } from '../stores/atomPeek'
import { useAnnotationStore } from '../stores/annotation'
import { useFeedbackStore } from '../stores/feedback'
import { peekSpans, type PeekKind } from '../annotate/atomPeek'
import { blockDates, stretchDates } from '../annotate/lineHeads'
import { feedbackStatusTip } from '../annotate/feedback'
import type { AnnLineNode, AnnStretch } from '../annotate/model'
import { bi, biJoin, tipText, type Bi } from '../i18n/tipText'
import { useFloatingPanel, type PanelRect } from './useFloatingPanel'
import { isComposingKey, keepsKeyInPanel, typesText } from './feedbackPanel'
import PeekChart from './PeekChart.vue'

const peek = useAtomPeekStore()
const ann = useAnnotationStore()
const fb = useFeedbackStore()

// ── 位置与大小 ──
/** 存位置与大小的键、尺寸下限(待验证)、没记过时的默认宽高(待验证)、离副图边与视口边留多少 */
const RECT_KEY = 'p2ann:peek:rect'
const MIN = { w: 360, h: 300 }
const DEF_W = 640
const DEF_H = 420
const GAP = 8
/** 没记过时的位置:盖在副图那一带(副图左上角往里 GAP);下面放不下就往上挪;量不到副图时贴视口左下角 */
function initialRect(vw: number, vh: number): PanelRect {
  const w = Math.min(DEF_W, vw - 2 * GAP)
  const h = Math.min(DEF_H, vh - 2 * GAP)
  const sub = document.querySelector('.kline-wrap-v2 .sub-outer')?.getBoundingClientRect()
  if (!sub || sub.width <= 0) return { x: GAP, y: vh - h - GAP, w, h }
  return { x: sub.left + GAP, y: Math.max(GAP, Math.min(sub.top + GAP, vh - h - GAP)), w: Math.min(w, sub.width - 2 * GAP), h }
}
const { rect, onDragPointerDown, onResizePointerDown, reload } = useFloatingPanel({ key: RECT_KEY, min: MIN, initial: initialRect })

const root = ref<HTMLElement | null>(null)
// 每次打开:按记下的(没记过按副图那一带)重新定位;要焦点的(侧栏打开的)取得焦点
watch(() => peek.opens, () => reload())
watch(() => peek.focusReq, () => { void nextTick(() => root.value?.focus({ preventScroll: true })) })

// ── 这一处 ──
const place = computed(() => peek.place)
const spans = computed(() => (place.value ? peekSpans(place.value) : []))
const bars = computed(() => (place.value ? peek.bars.get(place.value.symbol) ?? null : null))
watch(() => place.value?.symbol, (sym) => { if (sym) peek.load(sym) }, { immediate: true })
const countText = computed(() => (peek.ids.length ? `${peek.at + 1}/${peek.ids.length}` : '0/0'))
const rangeText = computed(() => {
  const p = place.value
  return !p ? '' : p.start === p.end ? p.start : `${p.start} – ${p.end}`
})
/** 状态只写当前 pattern 的 feedback(同侧栏那一处) */
const showStatus = computed(() => place.value?.kind === 'feedback' && place.value.pattern === ann.currentPattern)
const statusOf = computed(() => (place.value && showStatus.value ? fb.statusById[place.value.id] : undefined))
const status = computed(() => statusOf.value?.status ?? null)
const statusTip = computed<Bi>(() => feedbackStatusTip(statusOf.value))
const barsErrorTip = computed<Bi>(() => {
  const b = bars.value
  return biJoin([bi('could not read the bars of this symbol: ', '读不到这只股票的 K 线：'), b?.status === 'error' ? b.error : ''])
})

// ── 悬停 ──
const PEEK_TIP = bi('places: the places that use this 原子 (feedback, blind marks and samples of every pattern), one at a time, '
  + 'read-only. Drag here to move the window, drag its bottom-right corner to resize',
  'places：用到这个原子的各处（所有 pattern 的 feedback、盲看标记和 sample），一处一处翻着看，只读。按住这里拖动窗口，'
  + '拖右下角调大小')
const ATOM_TIP = bi('the 原子 whose places are shown', '在翻的这个原子')
const COUNT_TIP = bi('which place / how many: the current pattern first, then by symbol and date',
  '第几处 / 共几处：当前 pattern 的在前，再按股票、日期')
const PREV_TIP = bi('previous place (←, when this window has the focus; wraps around)', '上一处（窗取得焦点时按 ←；到头绕回）')
const NEXT_TIP = bi('next place (→, when this window has the focus; wraps around)', '下一处（窗取得焦点时按 →；到头绕回）')
const CLOSE_TIP = bi('close (Esc)', '关掉（Esc）')
const SYMBOL_TIP = bi('symbol', '股票代码')
const RANGE_TIP = bi('the dates of this place (a sample: its sample date)', '这一处的日期范围（sample 是它的 sample date）')
const KIND_TIP: Record<PeekKind, Bi> = {
  feedback: bi('feedback: picked by you', 'feedback：你自己挑的'),
  blind: bi('blind: a blind mark (it cannot be changed once made)', 'blind：盲看标记（创建后不能改）'),
  sample: bi('sample: one of your samples, pos or neg after it', 'sample：你放的 sample，后面写 pos 或 neg'),
}
const JUDGMENT_TIP: Record<'pos' | 'neg', Bi> = {
  pos: bi('pos: a positive sample', 'pos：positive sample'),
  neg: bi('neg: a negative sample', 'neg：negative sample'),
}
const PATTERN_TIP = bi('this place belongs to another pattern', '这一处属于别的 pattern')
const STATUS_KEY_TIP = bi('does the current app still buy in this range (as in the sidebar)', '当前 app 在这段里还买不买（同侧栏）')
const AS_WRITTEN_TIP = bi("as_written: the nodes' dates in the 行首 and on the chart are the ones saved when this place was "
  + 'written (its 切法 then), not the current app; the app is not run for this window',
  'as_written：行首和图上各 node 的起止是写下这一处时存下的（那时的切法），不是当前 app 的；不为这个窗跑 app')
const LINE_NO_TIP = bi('line number', '行号')
const LOADING_TIP = bi('reading the bars of this symbol', '正在读这只股票的 K 线')
const DELETED_TIP = bi('this record was deleted after the window opened', '打开这个窗之后，这条记录删掉了')
const NONE_TIP = bi('no place uses this 原子 any more', '已经没有地方用这个原子')
const RESIZE_TIP = bi('drag to resize', '拖动调大小')
/** 行首一块的悬停:写下这一处时见到的各段(一行一段)与取它时的 app 版本 */
function blockTip(b: AnnLineNode): Bi {
  if (!b.seen.length) return bi(`${b.node}: no 事件 of it here when this place was written`, `${b.node}：写下这一处时这里没有它的事件`)
  return biJoin([bi(`${b.node}: segments seen when this place was written (app ${b.ver})`,
                    `${b.node}：写下这一处时见到的各段（app ${b.ver}）`),
                 ...b.seen.map(([a, z]) => (a === z ? a : `${a} – ${z}`))], '\n')
}
function stretchTip(s: AnnStretch): Bi {
  const days = 'to_day' in s ? bi(`${s.start} → each buy point`, `${s.start} → 每个 buy point`) : biJoin([`${s.start} – ${s.end}`])
  return biJoin([bi('stretch: the thing this line describes happened on these days\n', 'stretch：这一行讲的事出在这几天\n'), days])
}

// ── 按键 ──
/** 窗里的按键:← / → 翻;别的挡在窗里(修饰键本身除外),不往页面的全局快捷键传 */
function onKey(e: KeyboardEvent) {
  if (isComposingKey(e)) return
  const plain = !e.ctrlKey && !e.metaKey && !e.altKey && !e.shiftKey
  if (plain && (e.key === 'ArrowLeft' || e.key === 'ArrowRight')) {
    e.preventDefault()
    peek.step(e.key === 'ArrowLeft' ? -1 : 1)
  }
  if (keepsKeyInPanel(e)) e.stopPropagation()
}
/** 没有面板接的 Esc(document 捕获阶段;面板在 window 捕获阶段先接,接了就到不了这里):焦点不在打字的地方时关掉它 */
function onDocKey(e: KeyboardEvent) {
  if (e.key !== 'Escape' || !peek.isOpen || isComposingKey(e)) return
  const t = e.target instanceof HTMLElement ? e.target : null
  if (typesText(t) || t?.tagName === 'SELECT') return
  e.preventDefault()
  e.stopPropagation()
  peek.close()
}
onMounted(() => document.addEventListener('keydown', onDocKey, true))
onBeforeUnmount(() => document.removeEventListener('keydown', onDocKey, true))
</script>

<style src="./annotationPanel.css"></style>
<style scoped>
/* 浮在图区上;z-index 压在主图的悬停提示(ECharts 挂在 body 上,9999999)与作答面板(10000000)之下:
   小图自己的悬停提示要压得住它,写到一半的面板也不被它盖住 */
.peek {
  position: fixed; z-index: 9999990; display: flex; flex-direction: column; box-sizing: border-box;
  background: #fff; border: 1px solid var(--line-strong); border-radius: 4px; box-shadow: 0 2px 8px rgba(0, 0, 0, 0.18);
  color: var(--ink); outline: none; overflow: hidden;
}
/* 窗取得焦点时(← / → 翻)边框加深 */
.peek:focus-within, .peek:focus { border-color: var(--ink); }
.peek-hdr { display: flex; flex-direction: column; gap: 3px; padding: 4px 8px; cursor: move; border-bottom: 1px solid var(--line); }
.peek-hdr button { cursor: pointer; }
.peek-tag { cursor: help; }
/* 原子:照原话编辑器里原子的样子(中灰底、深色细框、左边一道竖条) */
.peek-atom { padding: 0 2px; background: #d6d6d6; border-radius: 2px; box-shadow: 0 0 0 1px #555, inset 2px 0 0 #555; }
.peek-hdr .peek-atom { font-size: 13px; padding: 0 4px; }
/* 原话:几行多了在框里滚,图至少留一截 */
.peek-lines { flex: 0 1 auto; max-height: 34%; overflow-y: auto; padding: 4px 8px; display: flex; flex-direction: column; gap: 4px; }
.peek-line { display: flex; align-items: flex-start; gap: 4px; min-width: 0; }
.peek-no { padding-top: 1px; min-width: 1.4em; text-align: right; }
.peek-line-body { flex: 1; display: flex; flex-direction: column; gap: 2px; min-width: 0; }
.peek-head { gap: 3px; }
/* 行首的块:同编辑器的行首(等宽黑字、白底细框) */
.peek-block { padding: 0 4px; border: 1px solid var(--line-strong); border-radius: 3px; background: #fff; cursor: help; }
/* 原话是用户写的、不在输入框里:正常字体加浅灰底(同侧栏的 ann-biz);原子是更深的灰底,仍分得开 */
.peek-body {
  font: 13px/1.45 system-ui, sans-serif; white-space: pre-wrap; overflow-wrap: anywhere;
  background: var(--chip-bg); padding: 0 4px; border-radius: 3px; align-self: flex-start; max-width: 100%; box-sizing: border-box;
}
.peek-chart-wrap { flex: 1 1 0; min-height: 120px; position: relative; display: flex; align-items: center; justify-content: center; }
.peek-chart-wrap :deep(.peek-chart) { position: absolute; inset: 0; }
.peek-problem { padding: 8px; }
/* 右下角调大小:一个小三角把手 */
.peek-resize {
  position: absolute; right: 0; bottom: 0; width: 14px; height: 14px; cursor: nwse-resize;
  background: linear-gradient(135deg, transparent 50%, var(--line-strong) 50%);
}
</style>
