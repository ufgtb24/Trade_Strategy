<template>
  <div v-if="peek.isOpen" ref="root" class="peek" data-testid="peek" data-feedback-aside tabindex="-1"
       :data-feature="peek.name" :data-id="peek.id ?? ''" :data-at="peek.at"
       :style="{ left: `${rect.x}px`, top: `${rect.y}px`, width: `${rect.w}px`, height: `${rect.h}px` }" @keydown="onKey">
    <div class="peek-hdr" data-testid="peek-drag" @pointerdown="onDragPointerDown">
      <span class="ann-biz peek-name" data-testid="peek-feature" :title="tipText(PEEK_TIP)">{{ peek.name }}</span>
      <span class="ann-sym" data-testid="peek-count" :title="tipText(COUNT_TIP)">{{ countText }}</span>
      <span v-if="place" class="peek-meta" data-testid="peek-meta" :data-kind="place.kind" :data-judgment="place.judgment ?? ''"
            :data-answer="place.answer ?? ''" :data-pattern="place.pattern ?? ''" :data-status="showStatus ? status ?? 'null' : ''" :title="tipText(metaTip)">
        <span class="ann-biz" data-testid="peek-symbol">{{ place.symbol }}</span>
        <span class="ann-sym" data-testid="peek-range">{{ rangeText }}</span>
      </span>
      <span class="ann-grow" />
      <button type="button" class="ann-btn" data-testid="peek-prev" :disabled="peek.ids.length < 2"
              :title="tipText(peek.ids.length < 2 ? ONE_PLACE_TIP : PREV_TIP)"
              @click="peek.step(-1)">‹</button>
      <button type="button" class="ann-btn" data-testid="peek-next" :disabled="peek.ids.length < 2"
              :title="tipText(peek.ids.length < 2 ? ONE_PLACE_TIP : NEXT_TIP)"
              @click="peek.step(1)">›</button>
      <button type="button" class="ann-btn" data-testid="peek-close" :title="tipText(CLOSE_TIP)" @click="peek.close()">×</button>
    </div>

    <template v-if="place">
      <div v-if="lineNos.length" class="peek-lines" data-testid="peek-lines">
        <div v-for="k in lineNos" :key="k" class="peek-line" data-testid="peek-line" :data-line="k"
             :title="rawTip(lineText(place.lines[k]))">
          <span v-if="numbered" class="ann-sym peek-no">{{ pageLineNo(lineText(place.lines[k]), k) }}</span>
          <div class="peek-body" data-testid="peek-body"><template v-for="(g, m) in segsOf(k)" :key="m"><span
            v-if="g.kind !== 'text'" :class="segClass(g)" :data-testid="`peek-body-${g.kind}`" :data-atom="g.kind === 'atom' ? g.text : undefined"
            :data-text="g.text" :data-click="String(g.click)" :data-link="g.link ?? ''" :title="tipText(segTitle(g))"
            @click="g.click && toggleBlindExit(g)">{{ g.text }}</span><template v-else>{{ g.text }}</template></template></div>
        </div>
      </div>
      <div class="peek-chart-wrap">
        <PeekChart v-if="bars?.status === 'ok'" :bars="bars.bars" :place="place" :marks="marks" :numbered="numbered" />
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
 * 对照窗(规格 `.scratch/feature-unification/spec.md` 第 8 节「对照窗、`places`、`locate`」;状态在 stores/atomPeek.ts,
 * 翻哪几处在 annotate/atomPeek.ts,图在 ./PeekChart.vue):浮在图区上的一个小窗(除了盲看标记上的逐处退出与恢复,只读),
 * 一处一处翻原话引用了这个特征的地方(主动引用和自动匹配都算;所有 pattern 的反馈、盲看标记、样本;盲看标记里它的引用
 * 全退了的也列着,好在这里恢复)。挂在 ./ChartArea.vue(annotate、compare 下)。
 *
 * 窗是拿来看走势的:文字压到最少,其余全是 K 线。
 * - 页头一行(按住拖动窗口,按钮除外):特征名(用户起的名字,浅灰底)、第几处 / 共几处、股票与日期范围(样本是样本日)、
 *   `‹` `›`(到头绕回)、`×`。种类(feedback 他自己挑的 / asked 来自答题,答了 yes 还是 no / blind / sample,样本的
 *   pos / neg)、不是当前 pattern 时它属于哪个 pattern、当前 pattern 里他的反馈(feedback,与答 no 的 asked)在侧栏那一处的
 *   状态、图上的框是什么,都写在股票与日期的悬停里;
 * - 原话:只列引用了这个特征的那几行(盲看标记另加它的引用退在那里的行),每行占一行(放不下截断,悬停出全文),照认引用
 *   的规则画(annotate/atomPeek.ts 的 peekLineSegs,哪个特征的都画,同原话编辑器):主动引用灰底,自动匹配上的字(特征名)
 *   字底下画线(有定义实线、没定义虚线),退出字中间一道黑横线,写着旧名的主动引用(照名字历史认到现在那个特征)框换成
 *   虚线框,悬停写它现在叫什么;没接上任何特征的主动引用只有灰底,悬停写没接上(规格 `.scratch/feature-unification/spec.md`
 *   第 6 节;盲看标记里的这两种只在这里看得到);列了几行时左边写行号。这条记录别的行、行首挂的 node 都不列;
 * - 盲看标记那几处(这是页面上唯一看得到盲看标记原话的地方):主动引用、自动匹配上的字、退出都能点:点前两种,这一处
 *   退出;点退出,恢复。只改盲看标记的 note_exits,原话和别的一个字不动(stores/annotation.ts 的 setBlindExits);别的
 *   几处只读;
 * - 图:只读的 K 线带成交量(./PeekChart.vue),只标列出的那几行里的引用指的范围(annotate/atomPeek.ts 的 peekMarks:
 *   那一行的现象时段 → 行首 node 写下时存的范围 → 这条记录的日期范围),这个特征的框不画;读不到行情时写
 *   `bars load_failed`(悬停写原因),那条记录打开后删掉了写 `deleted`;
 * - 层级:在最上层,压过作答面板、cut 面板和主图的悬停提示;
 * - 位置与大小:拖页头移动、拖右下角调大小(./useFloatingPanel.ts),记在本浏览器里(存不了只在本页记住),下次打开照旧;
 *   没记过时盖在副图那一带(副图左上角,宽高到默认为止;下面放不下时往上挪),不遮主图的 K 线;
 * - 不离开、不打扰:开着它、在里面翻,不换主图的股票、不让 app 重跑,除了盲看标记上的逐处退出与恢复不碰任何标注。
 *   根元素带 data-feedback-aside:
 *   在这里按下鼠标不算「点面板外」,反馈面板、cut 面板不关,样本 note 也不把焦点要回去(./FeedbackPanel.vue、
 *   ./CutPanel.vue、./SamplePanel.vue);
 * - 按键:窗取得焦点时(点一下窗里任何地方)← / → 翻上一处、下一处,别的键挡在窗里、不往页面的全局快捷键传
 *   (同面板,./feedbackPanel.ts 的 keepsKeyInPanel);
 * - Esc:先收提示列表、再关它、最后才是面板原来的那几档。有面板接这一下 Esc 时由面板按逐层退来关它(它是各面板的
 *   peek 层,annotate/escLayers.ts);没有面板接时(焦点不在打字的地方)由这里在 document 的捕获阶段接下、关掉它,
 *   不再往下传(主图的 Esc 退选中不跟着走)。焦点在打字的地方(面板外的输入框、样本 note 的原话)时不接:面板外的
 *   输入框自己管 Esc,样本 note 的原话由它的逐层退来关(先收它的提示)。
 * data-testid:窗 `peek`(data-feature 是特征名、data-id 是翻到的那条记录的编号、data-at 是第几处,从 0 起)、页头
 * `peek-drag`、`peek-feature`、`peek-count`、`peek-prev`、`peek-next`、`peek-close`、`peek-meta`(data-kind 为 feedback / asked / blind /
 * sample、data-judgment、data-answer(asked 的 pos / neg,别的为空)、data-pattern(unsorted 为空)、data-status(不写状态的
 * 为空))、`peek-symbol`、`peek-range`;原话 `peek-line`(data-line 是原来的行号,
 * 从 0 起)、`peek-body`,里面一段一个:`peek-body-atom`(主动引用,data-atom)、`peek-body-auto_matched`、`peek-body-exit`(都带 data-text、
 * data-click:能不能点);图 `peek-chart`;写原因的 `peek-problem`(data-problem 为 loading /
 * bars_load_failed / deleted / none);右下角 `peek-resize`。
 */
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useAtomPeekStore } from '../stores/atomPeek'
import { useAnnotationStore } from '../stores/annotation'
import { useFeedbackStore } from '../stores/feedback'
import { blindExitsToggled, peekLineNos, peekLineSegs, peekMarks, type PeekKind, type PeekSeg } from '../annotate/atomPeek'
import { feedbackStatusTip } from '../annotate/feedback'
import { pageLineNo } from '../annotate/draftLines'
import { lineText } from '../annotate/model'
import { bi, biJoin, rawTip, tipText, type Bi } from '../i18n/tipText'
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
/** 列出的那几行的行号(引用了这个特征的行;盲看标记另加它的引用退在那里的行);列了几行时原话左边、图上标记的小字
 *  都带行号 */
const lineNos = computed(() => (place.value && peek.name !== null ? peekLineNos(place.value, peek.name, peek.refs) : []))
const numbered = computed(() => lineNos.value.length > 1)
const marks = computed(() => (place.value ? peekMarks(place.value, lineNos.value) : []))
const bars = computed(() => (place.value ? peek.bars.get(place.value.symbol) ?? null : null))
/** 第 k 行原话切成的各段(盲看标记那几处能点) */
function segsOf(k: number): PeekSeg[] {
  return place.value ? peekLineSegs(place.value, k, peek.refs) : []
}
/** 一段的样子:主动引用灰底、退出字中间一道横线、自动匹配上的字底下画线(有定义实线、没定义虚线);能点的悬停时描虚线框 */
function segClass(g: PeekSeg): (string | Record<string, boolean>)[] {
  const kind = g.kind === 'atom' ? 'peek-atom' : g.kind === 'exit' ? 'peek-exit' : g.defined ? 'peek-feat is-def' : 'peek-feat is-nodef'
  return [kind, { 'is-click': g.click, 'is-former': g.link === 'former' }]
}
/** 盲看标记上点一段:主动引用、自动匹配上的字退出,退出恢复(只换这条盲看标记的 note_exits) */
function toggleBlindExit(g: PeekSeg): void {
  const p = place.value
  if (!p || p.kind !== 'blind') return
  ann.setBlindExits(p.id, blindExitsToggled(p, g))
}
const SEG_TAKE_OUT_TIP = bi('click: take this place out here, it stops counting (only this blind mark; its words stay as they '
  + 'are); click again to bring it back',
  '点一下：这一处在这里退出、不算（只动这条盲看标记，它的字一个不动）；再点恢复')
const SEG_RESTORE_TIP = bi('taken out here: these words do not count here. Click to bring them back',
  '在这一处退出了：这几个字在这里不算。点一下恢复')
const segTip = (g: PeekSeg): Bi => (g.kind === 'exit' ? SEG_RESTORE_TIP : SEG_TAKE_OUT_TIP)
/** 主动引用写着旧名(照名字历史认到现在那个特征)、没接上任何特征时的悬停 */
const formerTip = (g: PeekSeg): Bi => bi(`old name: these words are an earlier name of a 特征 that is now called ${g.name}; they `
  + 'count as it', `旧名：这几个字是一个特征以前的名字，它现在叫 ${g.name}；这几个字照样算它`)
const UNLINKED_TIP = bi('not connected: no 特征 has these words as its name now, and they cannot be read as an earlier name of '
  + 'exactly one 特征 that still exists, so they count as no 特征', '没接上：现在没有特征叫这几个字，也认不成恰好一个还在的特征'
  + '以前的名字，所以不算任何特征')
/** 一段的悬停:主动引用写着旧名、没接上时说明;能点的另写点了做什么;都没有为 null */
function segTitle(g: PeekSeg): Bi | null {
  const what = g.link === 'former' ? formerTip(g) : g.link === 'unlinked' ? UNLINKED_TIP : null
  const click = g.click ? segTip(g) : null
  return what && click ? biJoin([what, '\n', click]) : what ?? click
}
watch(() => place.value?.symbol, (sym) => { if (sym) peek.load(sym) }, { immediate: true })
const countText = computed(() => (peek.ids.length ? `${peek.at + 1}/${peek.ids.length}` : '0/0'))
const rangeText = computed(() => {
  const p = place.value
  return !p ? '' : p.start === p.end ? p.start : `${p.start} – ${p.end}`
})
/** 状态只写当前 pattern 里他的反馈(同侧栏那一处):他自己挑的,与答 no 的作答;答 yes 的作答不在侧栏、没有状态 */
const showStatus = computed(() => !!place.value?.own && place.value.pattern === ann.currentPattern)
const statusOf = computed(() => (place.value && showStatus.value ? fb.statusById[place.value.id] : undefined))
const status = computed(() => statusOf.value?.status ?? null)
const statusTip = computed<Bi>(() => feedbackStatusTip(statusOf.value))
const barsErrorTip = computed<Bi>(() => {
  const b = bars.value
  return biJoin([bi('could not read the bars of this symbol: ', '读不到这只股票的 K 线：'), b?.status === 'error' ? b.error : ''])
})

// ── 悬停 ──
const PEEK_TIP = bi('the places whose own words have a 引用 of this 特征 (主动引用 or 自动匹配; feedback, blind marks and '
  + 'samples of every pattern), one at a time, read-only (on a blind mark, a 引用 can be taken out or brought back one place '
  + 'at a time). Drag this bar to move the window, drag its bottom-right corner to resize',
  '原话里引用了这个特征的各处（主动引用和自动匹配都算；所有 pattern 的 feedback、盲看标记和 sample），一处一处翻着看，'
  + '只读（盲看标记上的引用可以逐处退出、恢复）。按住这一条拖动窗口，拖右下角调大小')
const COUNT_TIP = bi('which place / how many: the current pattern first, then by symbol and date. A blind mark whose 引用 '
  + 'of this 特征 were all taken out is listed too, so it can be brought back here; it is not counted in places n',
  '第几处 / 共几处：当前 pattern 的在前，再按股票、日期。盲看标记上这个特征的引用全退了的也列着，好在这里恢复；它不算进 '
  + 'places n')
const PREV_TIP = bi('previous place (←, when this window has the focus; wraps around)', '上一处（窗取得焦点时按 ←；到头绕回）')
const NEXT_TIP = bi('next place (→, when this window has the focus; wraps around)', '下一处（窗取得焦点时按 →；到头绕回）')
const CLOSE_TIP = bi('close (Esc)', '关掉（Esc）')
/** ‹ › 灰着时的悬停 */
const ONE_PLACE_TIP = bi('only one place; nothing to page through', '只有一处，没有可翻的')
const KIND_TIP: Record<Exclude<PeekKind, 'asked'>, Bi> = {
  feedback: bi('feedback: picked by you', 'feedback：你自己挑的'),
  blind: bi('blind: a blind mark (it cannot be changed once made)', 'blind：盲看标记（创建后不能改）'),
  sample: bi('sample: one of your samples', 'sample：你放的 sample'),
}
/** 题带出的作答(kind asked)按答案的悬停;no 那句同侧栏反馈页的 asked */
const ASKED_TIP: Record<'pos' | 'neg', Bi> = {
  pos: bi('asked: this one came from a question you answered yes to in the questions page',
          'asked：来自答题——你在 questions 页答了 yes 的那道题'),
  neg: bi('asked: this one came from a question you answered no to in the questions page',
          'asked：来自答题——你在 questions 页答了 no 的那道题'),
}
const JUDGMENT_TIP: Record<'pos' | 'neg', Bi> = {
  pos: bi('pos: a positive sample (solid triangle on its sample date)', 'pos：positive sample（sample date 上的实心三角）'),
  neg: bi('neg: a negative sample (hollow triangle on its sample date)', 'neg：negative sample（sample date 上的空心三角）'),
}
const MARK_TIP = bi('the frame on the chart is the range the 引用 on the lines shown point at (boxes of this 特征 are not '
  + 'drawn). stretch: the 现象时段 declared on its line (solid). '
  + "A node name: that node of the line's 行首, as saved when this place was written; wider than the 引用 itself (dashed). "
  + 'range: the dates of this place, used when the line has neither (dashed). The app is not run for this window',
  '图上的框是列出的那几行里的引用指的范围（这个特征的框不画）。stretch：它那一行声明的现象时段（实线）。node 名：那一行'
  + '行首的这个 node，写下这一处时存的范围，比引用本身指的宽（虚线）。range：这一处的日期范围，那一行两样都没有时才用'
  + '（虚线）。不为这个窗跑 app')
const LOADING_TIP = bi('reading the bars of this symbol', '正在读这只股票的 K 线')
const DELETED_TIP = bi('this record was deleted after the window opened', '打开这个窗之后，这条记录删掉了')
const NONE_TIP = bi('no place has a 引用 of this 特征 any more', '已经没有地方引用这个特征')
const RESIZE_TIP = bi('drag to resize', '拖动调大小')
/** 股票与日期的悬停:页头没写出来的几样(种类、样本正负、别的 pattern、状态),一行一样,最后是图上的框是什么 */
const metaTip = computed<Bi>(() => {
  const p = place.value
  if (!p) return MARK_TIP
  const other = p.pattern === ann.currentPattern ? null
    : biJoin([bi('pattern ', 'pattern '), p.pattern ?? 'unsorted',
              bi(': this place belongs to another pattern', '：这一处属于别的 pattern')])
  const st = showStatus.value ? biJoin(['status ', status.value ?? 'null', bi(': ', '：'), statusTip.value]) : null
  const kind = p.kind === 'asked' ? ASKED_TIP[p.answer ?? 'neg'] : KIND_TIP[p.kind]
  return biJoin([kind, p.judgment ? JUDGMENT_TIP[p.judgment] : null, other, st, MARK_TIP], '\n')
})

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
/* 最上层:压过主图的悬停提示(ECharts 挂在 body 上,9999999)和作答面板、cut 面板(10000000)——它是拿来看图的,
   不让面板挡住(挡了面板就拖开它)。小图自己的悬停提示因此不挂 body,留在窗里(render/peekChart.ts) */
.peek {
  position: fixed; z-index: 10000010; display: flex; flex-direction: column; box-sizing: border-box;
  background: #fff; border: 1px solid var(--line-strong); border-radius: 4px; box-shadow: 0 2px 8px rgba(0, 0, 0, 0.18);
  color: var(--ink); outline: none; overflow: hidden;
}
/* 窗取得焦点时(← / → 翻)边框加深 */
.peek:focus-within, .peek:focus { border-color: var(--ink); }
.peek-hdr { display: flex; align-items: center; gap: 6px; padding: 3px 8px; cursor: move; border-bottom: 1px solid var(--line); }
.peek-hdr button { cursor: pointer; }
/* 股票与日期:窗窄时让它截断,特征名、处数、按钮不挤掉 */
.peek-meta { display: flex; align-items: center; gap: 4px; min-width: 0; overflow: hidden; white-space: nowrap; cursor: help; }
.peek-hdr > .peek-name, .peek-hdr > .ann-sym, .peek-hdr > button { flex: none; }
.peek-hdr .peek-name { cursor: help; }
/* 原话里的主动引用:照原话编辑器里的样子(中灰底、深色细框、左边一道竖条) */
.peek-atom { padding: 0 2px; background: #d6d6d6; border-radius: 2px; box-shadow: 0 0 0 1px #555, inset 2px 0 0 #555; }
/* 原话:只列引用了这个特征的那几行,一行占一行(放不下截断,悬停出全文);行多了在框里滚,不挤图 */
.peek-lines { flex: none; max-height: 64px; overflow-y: auto; padding: 3px 8px; display: flex; flex-direction: column; gap: 2px; }
.peek-line { display: flex; align-items: baseline; gap: 4px; min-width: 0; }
.peek-no { min-width: 1.4em; text-align: right; flex: none; }
/* 退出:字中间一道黑横线(同原话编辑器);自动匹配上的字(特征名):字底下一道黑线,有定义的实线、没定义的虚线 */
.peek-exit { text-decoration: line-through; text-decoration-color: var(--ink); text-decoration-thickness: 1.5px; }
.peek-feat { text-decoration-line: underline; text-decoration-color: var(--ink); text-decoration-thickness: 1.5px; text-underline-offset: 3px; }
.peek-feat.is-def { text-decoration-style: solid; }
.peek-feat.is-nodef { text-decoration-style: dashed; }
/* 写着旧名的主动引用:框换成虚线框(左边深色竖条照留;同原话编辑器,不靠颜色);能点的悬停时框描成实线加粗 */
.peek-atom.is-former { box-shadow: inset 2px 0 0 #555; outline: 1px dashed var(--ink); outline-offset: 0; }
.peek-atom.is-former.is-click:hover { outline: 2px solid var(--ink); }
/* 能点的(盲看标记上的):手形,悬停时描一圈黑虚线 */
.is-click { cursor: pointer; }
.is-click:hover { outline: 1px dashed var(--ink); outline-offset: 0; }
/* 原话是用户写的、不在输入框里:正常字体加浅灰底(同侧栏的 ann-biz);主动引用是更深的灰底,靠深色细框和左边竖条分开 */
.peek-body {
  font: 13px/1.45 system-ui, sans-serif; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  background: var(--chip-bg); padding: 0 4px; border-radius: 3px; min-width: 0; max-width: 100%; box-sizing: border-box;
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
