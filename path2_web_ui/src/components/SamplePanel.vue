<template>
  <div v-if="sel" class="sample-panel" data-testid="sample-panel">
    <div class="ann-hdr">
      <span class="ann-sym" data-testid="sample-head"
            :title="`sample date${letter ? '; letter = order among samples of the current pattern on this chart' : ''}`">{{ letter ? `${letter} · ` : '' }}{{ sel.sample.date }}</span>
      <span class="ann-sym" :title="sel.sample.judgment">{{ triOf(sel.sample.judgment) }}</span>
      <span class="ann-grow" />
      <button type="button" class="ann-btn" data-testid="sample-delete" :title="DELETE_TIP" @click="onDelete">delete</button>
    </div>
    <div v-if="asking && onlyBoxes.length" class="ann-row ask" data-testid="sample-delete-ask" :data-count="onlyBoxes.length"
         title="member boxes of this sample and of no other sample; kept, they show up as drawn-but-not-added slots on other samples">
      <span class="ann-k">also delete {{ onlyBoxes.length }} {{ onlyBoxes.length === 1 ? 'box' : 'boxes' }} only it uses?</span>
      <button type="button" class="ann-btn" data-testid="sample-delete-yes" title="delete the sample and these boxes"
              @click="confirmDelete(true)">yes</button>
      <button type="button" class="ann-btn" data-testid="sample-delete-no" title="delete only the sample; the boxes stay on the chart"
              @click="confirmDelete(false)">no</button>
      <button type="button" class="ann-btn" data-testid="sample-delete-cancel" title="keep the sample"
              @click="asking = false">cancel</button>
    </div>
    <div class="ann-kv">
      <span class="ann-k" :title="pending ? 'pick the pattern it looks like' : 'pattern this sample belongs to'">pattern</span>
      <PatternPicker :value="sel.sample.pattern" :pending="pending" tid="sample-pattern"
                     title="pattern this sample belongs to" @pick="ann.setSamplePattern(sel.sample.id, $event)" />

      <span class="ann-k" :title="JUDGMENT_TIP">judgment</span>
      <div class="ann-row">
        <button v-for="j in JUDGMENTS" :key="j" type="button" :class="['ann-btn', { on: sel.sample.judgment === j }]"
                :data-testid="`sample-judgment-${j}`" @click="ann.setJudgment(sel.sample.id, j)">{{ j }}</button>
      </div>

      <!-- note:行首 + 原话(同反馈面板的编辑器);按键只作用于这里,不往页面的全局快捷键传 -->
      <div v-if="sn.draft" ref="noteArea" class="sample-note" data-testid="sample-note-area" @keydown="onNoteKey">
        <span class="ann-k" :title="NODES_TIP">nodes</span>
        <div class="ann-row" data-testid="sample-nodes">
          <button v-for="n in nodes" :key="n" type="button"
                  :class="['ann-btn', 'smp-node', { on: sn.curNodes.includes(n), gone: !known.has(n) }]"
                  data-testid="sample-node" :data-node="n" :title="nodeTitle(n)"
                  :disabled="!sn.canAttach && !sn.curNodes.includes(n)"
                  @mousedown.prevent @click="toggleNode(n)">{{ n }}</button>
          <span v-if="!nodes.length" class="ann-nil" data-testid="sample-nodes-none" :title="noNodesTip">none</span>
        </div>

        <span class="ann-k" :title="NOTE_TIP">note</span>
        <LinesEditor ref="editor" :lines="sn.draft.lines" :cur="sn.draft.cur" :ops="sn.lineOps" tid="sample"
                     :heads="sn.heads" :head-ops="sn.headOps" :history-key="sn.opens" :hints="sn.hints"
                     :hold-esc="sn.holdEsc" :foreign="sn.foreign" />

        <div v-if="sn.dirty || shownProblems.length" class="ann-hdr smp-foot" data-testid="sample-note-foot">
          <template v-if="shownProblems.length">
            <span class="ann-k" title="missing before it can be saved">need</span>
            <span v-for="q in shownProblems" :key="q" class="ann-sym" :data-problem="q" :title="problemTip(q)">{{ PROBLEM_TEXT[q] }}</span>
          </template>
          <span v-else class="ann-sym" data-testid="sample-note-unsaved" :title="UNSAVED_TIP">unsaved</span>
          <span class="ann-grow" />
          <button type="button" class="ann-btn" data-testid="sample-note-save" :title="SAVE_TIP"
                  @mousedown.prevent @click="trySave">save</button>
        </div>
      </div>
    </div>

    <div class="ann-hdr sec">
      <span class="ann-k" title="member boxes: the basis of this judgment; click a box to remove it, a dashed slot to add it">members</span>
    </div>
    <MemberChain :sample="sel.sample" :chart="sel.chart" :editable="true" tid="sample-members" />
    <SampleDiagnose />

    <template v-if="others.length">
      <div class="ann-hdr sec">
        <span class="ann-k" title="boxes starting on or before the sample date that are not member boxes; click to add">others</span>
      </div>
      <div class="ann-row" data-testid="sample-others">
        <template v-for="o in others" :key="o.box.id">
          <span v-if="o.crosses" class="ann-chip crosses" data-testid="other-chip" :data-box="o.box.id" data-cross="1"
                :title="`${o.box.start} – ${o.box.end}\ncrosses sample date`"><BoxName :box="o.box" /></span>
          <button v-else type="button" :class="['ann-chip', { unclaimed: o.unclaimed }]" data-testid="other-chip" :data-box="o.box.id"
                  :title="`${o.box.start} – ${o.box.end}\n${o.unclaimed ? 'maybe drawn but not added; ' : ''}click to add`"
                  @click="ann.toggleMember(sel.sample.id, o.box.id)">
            <BoxName :box="o.box" /><span v-if="o.unclaimed" class="ann-take">◂</span>
          </button>
        </template>
      </div>
    </template>
  </div>
</template>

<script setup lang="ts">
/**
 * selection 页里选中一个样本时的内容:
 * - 页头:字母(当前 pattern 的样本才有)· 样本日、三角、delete:有只服务它的框(annotate/samples.ts 的
 *   boxesOnlyFor,点下时现算)就在页头下展开一行问要不要一并删(yes 一起删 / no 只删样本 / cancel 不删),
 *   没有就直接删;删了可撤(提示条 deleted … undo);
 * - judgment 与 delete 的悬停写分流口诀(spec 6.14 G4):当天看得出不该买 → neg,样子就不是 → 挪走,数据错了 → 删;
 * - pattern(负样本挂在 unsorted 时显示灰字 pattern?)、judgment(pos / neg);
 * - note:和反馈面板同一个原话编辑器与行首(./LinesEditor.vue;原子反馈 spec 第 8 节),状态在 stores/sampleNote.ts:
 *   · nodes:node 按钮,点一个挂到当前行的行首(当前行已写了字就在下面另起一行),再点拿掉。只在 compare 下、样本的
 *     pattern 是当前 pattern、这只股票的 app 跑完时能挂(块里的日期取这只股票这一次的现算结果,这一处是样本日那一天);
 *     别的时候只列行首上挂着的(点了拿掉),一个都没有写灰字 none,悬停写为什么。没有现象时段按钮(依据在哪几天
 *     由成员框给);
 *   · 原话一行一行写:Shift+Enter 另起一行、选中自己打的字点 to atom 标成原子、提示列表里挑原子、特征或写过的整行
 *     (整行是复制、不共享:只记从哪一处挑来,不问 all / only this);行首的日期照反馈面板那样拨(先点日期再滚轮或
 *     ↑↓,空格认可、Backspace 回到没动、deny、add),拨出的是同一份切法记录(和反馈里同一个 node、相交的那份);
 *   · 按键(焦点在这一块里):Enter 存(提示列表开着时是挑提示);Esc 逐层退——先收起提示列表、再退出「等你在图上
 *     拖一段」,都退完了丢掉没存的改动、焦点离开这一块。按键都挡在这一块里,不往页面的全局快捷键传(Delete 不删框、
 *     PageUp / PageDown 不换股、Enter 不开反馈面板……),空格在按钮、行首日期上不做浏览器默认的「点一下」;
 *     焦点在这一块里时到别处拖了一下(平移、补认在主图上拖日期),焦点还回原处(同反馈面板),点一下不还;
 *   · 有没存的改动时下面一行写 unsaved 和 save;存不了时(挂了行首或标了原子却一个字都没写、拨出的切法和另一份相交)
 *     试过保存之后写 need 与缺的那一样。换了选中的样本,没存的改动丢掉(同反馈面板关掉不存);
 * - members:成员链(MemberChain),点成员框拿掉、点画了没收的空槽收进;
 * - others:起点不晚于样本日、不是成员框的框,点一下收进;画了没收的排最前(短虚线、◂),
 *   跨过样本日的排最后(变淡、收不进,悬停写 crosses sample date);
 * - compare 下成员链下面多一块 diagnose(SampleDiagnose:match 与样本日那天 app 在场的 event,只给类别)。
 */
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useAnnotationStore } from '../stores/annotation'
import { useSampleNoteStore, type SampleNoteProblem } from '../stores/sampleNote'
import { useViewStore } from '../stores/view'
import { useAppLinkStore } from '../stores/appLink'
import { nodeChoices } from '../annotate/feedback'
import { draftNodes } from '../annotate/draftLines'
import { isDrag } from '../annotate/boxGeometry'
import { keepsKeyInPanel, panelKeyAction, typesText } from './feedbackPanel'
import LinesEditor from './LinesEditor.vue'
import { emptySlots } from '../annotate/membership'
import { boxesOnlyFor, othersOf, sampleLetters, triOf } from '../annotate/samples'
import BoxName from './BoxName.vue'
import MemberChain from './MemberChain.vue'
import PatternPicker from './PatternPicker.vue'
import SampleDiagnose from './SampleDiagnose.vue'

const JUDGMENTS = ['pos', 'neg'] as const
const TRIAGE = 'visible that day it should not buy → neg; not this pattern at all → move to unsorted or another pattern; '
  + 'bad data → delete'
const JUDGMENT_TIP = "pos: the pattern's app should buy on this date; neg: looks like the pattern but should not be bought; "
  + `judge only by what is visible on or before the sample date; ${TRIAGE}`
const DELETE_TIP = `delete this sample (asks first if some boxes serve only it); ${TRIAGE}`

const ann = useAnnotationStore()
const sel = computed(() => ann.selectedSample)
const letter = computed(() => (sel.value ? sampleLetters(sel.value.chart, ann.currentPattern).get(sel.value.sample.id) ?? null : null))
const pending = computed(() => !!sel.value && sel.value.sample.judgment === 'neg' && sel.value.sample.pattern === null)
const others = computed(() => {
  const s = sel.value
  if (!s || !ann.state || !ann.membership) return []
  const slots = emptySlots(ann.state.charts, s.chart.symbol, s.sample.id, ann.daysBySymbol[s.chart.symbol] ?? [],
                           ann.membership.near)
  return othersOf(s.sample, s.chart, slots)
})

// 删样本的提示一行:点 delete 时展开(有只服务它的框才展开);框数随显示的状态现算,换了样本就收起
const asking = ref(false)
const onlyBoxes = computed(() => (sel.value ? boxesOnlyFor(sel.value.sample, sel.value.chart) : []))
watch(() => sel.value?.sample.id, () => { asking.value = false })
// 展开期间只服务它的框变成 0(比如别处把框收进了别的样本):收起,免得之后又自己冒出来
watch(() => onlyBoxes.value.length, (n) => { if (!n) asking.value = false })

function onDelete(): void {
  const s = sel.value
  if (!s) return
  if (onlyBoxes.value.length) asking.value = true
  else ann.deleteSample(s.sample.id)
}

function confirmDelete(withBoxes: boolean): void {
  const s = sel.value
  asking.value = false
  if (s) ann.deleteSample(s.sample.id, withBoxes ? onlyBoxes.value.map(b => b.id) : [])
}

// ── note:行首 + 原话 ──
const sn = useSampleNoteStore()
const view = useViewStore()
const appLink = useAppLinkStore()
const editor = ref<InstanceType<typeof LinesEditor> | null>(null)

const NODES_TIP = "every node of the app, in band order: click one to put it on the current line's head "
  + '(on a new line below if the current one already has text), click again to take it off. '
  + 'Nodes can be put on in compare, on a sample of the current pattern, once the app has run on this symbol'
const NOTE_TIP = 'note on this sample, in your own words, one line per point; may stay empty. '
  + 'Enter saves; Shift+Enter starts a new line; Esc drops the changes not saved'
const SAVE_TIP = 'save (Enter); Shift+Enter starts a new line; Esc drops the changes not saved'
const UNSAVED_TIP = 'the note or the line heads here differ from what is saved'
const PROBLEM_TEXT: Record<SampleNoteProblem, string> = { note: 'text', cut: 'cut' }
const PROBLEM_TIP: Record<SampleNoteProblem, string> = {
  note: 'a line has a head or an atom: write something on at least one line, or clear the note',
  cut: 'a cut on a line head now overlaps another annotated cut of the same node on this symbol; '
    + 'only one may cover a stretch: move it back, or press Backspace on its dates',
}
function problemTip(q: SampleNoteProblem): string {
  return q === 'cut' ? `${sn.clash.join(', ')}: ${PROBLEM_TIP.cut}` : PROBLEM_TIP[q]
}

/** 当前拓扑里有的 node(挂得上时才用当前拓扑:它是当前 pattern 的 app 的) */
const known = computed(() => new Set(sn.canAttach ? (view.effectivePattern?.topology.nodes ?? []).map(n => n.node_id) : []))
/** node 按钮:挂得上时是拓扑里的全部 node(按拓扑顺序,行首挂着的、拓扑里已没有的排最后);挂不上时只有行首挂着的 */
const nodes = computed(() => nodeChoices(sn.canAttach ? view.effectivePattern?.topology : null,
                                         draftNodes(sn.draft?.lines ?? [])))
function nodeTitle(n: string): string {
  if (!known.value.has(n)) return sn.canAttach ? 'not in the current app' : 'on a line head here; click to take it off'
  return appLink.mapping?.notes?.[n] ?? ''
}
/** 一个 node 按钮都没有时 none 的悬停:为什么挂不上 */
const noNodesTip = computed(() => {
  const smp = sel.value?.sample
  if (!view.comparing) return 'nodes can be put on line heads in compare'
  if (!smp || smp.pattern === null || smp.pattern !== ann.currentPattern) {
    return 'this sample is not under the current pattern, so its app is not the one shown'
  }
  return 'the app is still running on this symbol, or could not run'
})

/** 点一个 node 按钮(挂到行首或拿掉),随后把光标放进那一行的原话里(按钮按下不夺焦点) */
function toggleNode(n: string) {
  const i = sn.toggleNode(n)
  if (i >= 0) void editor.value?.focusLine(i)
}
// 试过保存之后才标缺什么;换了一份草稿清掉
const tried = ref(false)
const shownProblems = computed<SampleNoteProblem[]>(() => (tried.value ? sn.problems : []))
watch(() => sn.opens, () => { tried.value = false })
function trySave() {
  tried.value = true
  sn.save()
}

/**
 * note 这一块里的按键(冒泡到这里:编辑器里的元素先接到,原话里打字、Shift+Enter、行首日期上的拨都照常)。
 * 归不归这一块、做什么照反馈面板同一个判法(./feedbackPanel.ts 的 panelKeyAction:输入法组字中、Shift+Enter 不接,
 * 按住 Enter 的自动重复截下不存):Enter 存(提示列表开着时编辑器已挑了提示,这里不再存);Esc 逐层退,都退完了丢掉
 * 没存的改动、焦点离开这一块。按键一律挡在这一块里(修饰键本身除外),不往页面的全局快捷键传;空格在不打字的地方
 * 不做浏览器默认的「点一下」。
 */
function onNoteKey(e: KeyboardEvent) {
  if (!keepsKeyInPanel(e)) return
  e.stopPropagation()
  const act = panelKeyAction(e)
  if (act === 'save') {
    if (e.defaultPrevented) return                        // 提示列表开着:编辑器已挑了提示
    e.preventDefault()
    if (!editor.value?.takeEnter()) trySave()
  } else if (act === 'back') {
    e.preventDefault()
    if (sn.escape()) return
    sn.discard()
    ;(document.activeElement as HTMLElement | null)?.blur()
  } else if (act === 'ignore') {
    e.preventDefault()
  } else if (e.key === ' ' && !typesText(e.target instanceof HTMLElement ? e.target : null)) e.preventDefault()
}

// ── 拖完还焦点(同反馈面板):焦点在 note 这一块里时,到别处拖了一下(平移、拖副图滚动条、补认等你在主图上拖的那一段)、
//    焦点落到了不打字的地方(图上按下会让出输入框的焦点),还给这一块里原来那一处,接着打字、按 Enter 存。点一下(没拖开)
//    不还:那是去点别的东西了 ──
const noteArea = ref<HTMLElement | null>(null)
let press: { x: number; y: number; focus: HTMLElement; awaitDrag: boolean } | null = null
function onDocDown(e: MouseEvent) {
  press = null
  const area = noteArea.value, a = document.activeElement, t = e.target as Node | null
  if (!area || !(a instanceof HTMLElement) || !area.contains(a) || (t && area.contains(t))) return
  const awaitDrag = !!sn.awaiting && t instanceof Element && !!t.closest('[data-feedback-await]')
  press = { x: e.clientX, y: e.clientY, focus: a, awaitDrag }
}
function onDocUp(e: MouseEvent) {
  const pr = press
  press = null
  if (!pr || (!pr.awaitDrag && !isDrag(pr.x, pr.y, e.clientX, e.clientY))) return
  const a = document.activeElement
  if (pr.focus.isConnected && !(noteArea.value?.contains(a) ?? false) && !typesText(a as HTMLElement | null)) {
    pr.focus.focus({ preventScroll: true })
  }
}
onMounted(() => {
  document.addEventListener('mousedown', onDocDown, true)
  document.addEventListener('mouseup', onDocUp, true)
})
onBeforeUnmount(() => {
  document.removeEventListener('mousedown', onDocDown, true)
  document.removeEventListener('mouseup', onDocUp, true)
})
</script>

<style src="./annotationPanel.css"></style>
<style scoped>
.sec { margin-top: 10px; }
.ask { margin: -2px 0 8px; }
/* note 这一块:键值两列照外面的格子排(不另起一层盒子),页脚占满两列 */
.sample-note { display: contents; }
.smp-foot { grid-column: 1 / -1; margin: 0; }
.smp-node.gone { border-style: dashed; }
</style>
