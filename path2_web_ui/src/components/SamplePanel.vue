<template>
  <div v-if="sel" class="sample-panel" data-testid="sample-panel">
    <div class="ann-hdr">
      <span class="ann-sym" data-testid="sample-head"
            :title="tipText(letter ? HEAD_LETTER_TIP : HEAD_TIP)">{{ letter ? `${letter} · ` : '' }}{{ sel.sample.date }}</span>
      <span class="ann-sym" :title="rawTip(sel.sample.judgment)">{{ triOf(sel.sample.judgment) }}</span>
      <span class="ann-grow" />
      <button type="button" class="ann-btn" data-testid="sample-delete" :title="tipText(DELETE_TIP)" @click="onDelete">delete</button>
    </div>
    <div v-if="asking && onlyBoxes.length" class="ann-row ask" data-testid="sample-delete-ask" :data-count="onlyBoxes.length"
         :title="tipText(ASK_TIP)">
      <span class="ann-k">also delete {{ onlyBoxes.length }} {{ onlyBoxes.length === 1 ? 'box' : 'boxes' }} only it uses?</span>
      <button type="button" class="ann-btn" data-testid="sample-delete-yes" :title="tipText(ASK_YES_TIP)"
              @click="confirmDelete(true)">yes</button>
      <button type="button" class="ann-btn" data-testid="sample-delete-no" :title="tipText(ASK_NO_TIP)"
              @click="confirmDelete(false)">no</button>
      <button type="button" class="ann-btn" data-testid="sample-delete-cancel" :title="tipText(ASK_CANCEL_TIP)"
              @click="asking = false">cancel</button>
    </div>
    <div class="ann-kv">
      <span class="ann-k" :title="tipText(pending ? PICK_PATTERN_TIP : SAMPLE_PATTERN_ORIGIN)">pattern</span>
      <PatternPicker :value="sel.sample.pattern" :pending="pending" tid="sample-pattern"
                     :tip="SAMPLE_PATTERN_TIP" @pick="pickPattern" />

      <span class="ann-k" :title="tipText(JUDGMENT_TIP)">judgment</span>
      <div class="ann-row">
        <button v-for="j in JUDGMENTS" :key="j" type="button" :class="['ann-btn', { on: sel.sample.judgment === j }]"
                :data-testid="`sample-judgment-${j}`" @click="ann.setJudgment(sel.sample.id, j)">{{ j }}</button>
      </div>

      <!-- note:行首 + 原话(同反馈面板的编辑器);按键只作用于这里,不往页面的全局快捷键传 -->
      <div v-if="sn.draft" ref="noteArea" class="sample-note" data-testid="sample-note-area" data-own-keys @keydown="onNoteKey">
        <span class="ann-k" :title="tipText(NODES_TIP)">nodes</span>
        <div class="ann-row" data-testid="sample-nodes">
          <button v-for="n in nodes" :key="n" type="button"
                  :class="['ann-btn', 'smp-node', { on: sn.curNodes.includes(n), gone: !known.has(n) }]"
                  data-testid="sample-node" :data-node="n"
                  :title="!sn.canAttach && !sn.curNodes.includes(n) ? tipText(noNodesTip) : known.has(n) ? rawTip(nodeNote(n)) : tipText(nodeTip)"
                  :disabled="!sn.canAttach && !sn.curNodes.includes(n)"
                  @mousedown.prevent @click="toggleNode(n)">{{ n }}</button>
          <span v-if="!nodes.length" class="ann-nil" data-testid="sample-nodes-none" :title="tipText(noNodesTip)">none</span>
        </div>

        <span class="ann-k" :title="tipText(NOTE_TIP)">note</span>
        <LinesEditor ref="editor" :lines="sn.draft.lines" :cur="sn.draft.cur" :ops="sn.lineOps" tid="sample"
                     :heads="sn.heads" :head-ops="sn.headOps" :history-key="sn.opens" :hints="sn.hints"
                     :hold-esc="sn.holdEsc" :foreign="sn.foreign" :places="places" :fresh="sn.draft.fresh"
                     :define="ann.writeDefinition" />

        <div v-if="sn.dirty || shownProblems.length" class="ann-hdr smp-foot" data-testid="sample-note-foot">
          <template v-if="shownProblems.length">
            <span class="ann-k" :title="tipText(NEED_TIP)">need</span>
            <span v-for="q in shownProblems" :key="q" class="ann-sym" :data-problem="q" :title="tipText(problemTip(q))">{{ PROBLEM_TEXT[q] }}</span>
          </template>
          <span v-else class="ann-sym" data-testid="sample-note-unsaved" :title="tipText(UNSAVED_TIP)">unsaved</span>
          <span class="ann-grow" />
          <button type="button" class="ann-btn" data-testid="sample-note-save" :disabled="!!saveOff"
                  :title="tipText(saveOff ?? SAVE_TIP)" @mousedown.prevent @click="trySave">save</button>
        </div>
      </div>
    </div>

    <div class="ann-hdr sec">
      <span class="ann-k" :title="tipText(MEMBERS_TIP)">members</span>
    </div>
    <MemberChain :sample="sel.sample" :chart="sel.chart" :editable="true" tid="sample-members" />
    <SampleDiagnose />

    <template v-if="others.length">
      <div class="ann-hdr sec">
        <span class="ann-k" :title="tipText(OTHERS_TIP)">others</span>
      </div>
      <div class="ann-row" data-testid="sample-others">
        <template v-for="o in others" :key="o.box.id">
          <span v-if="o.crosses" class="ann-chip crosses" data-testid="other-chip" :data-box="o.box.id" data-cross="1"
                :title="tipText(crossesTip(o.box))"><BoxName :box="o.box" /></span>
          <button v-else type="button" :class="['ann-chip', { unclaimed: o.unclaimed }]" data-testid="other-chip" :data-box="o.box.id"
                  :title="tipText(addTip(o.box, o.unclaimed))"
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
 *   没有就直接删;删了可撤(页头撤销那一行 deleted … undo);
 * - judgment 与 delete 的悬停写分流口诀(spec 6.14 G4):当天看得出不该买 → neg,样子就不是 → 挪走,数据错了 → 删;
 * - pattern(负样本挂在 unsorted 时显示灰字 pattern?)、judgment(pos / neg);
 * - note:和反馈面板同一个原话编辑器与行首(./LinesEditor.vue;原子反馈 spec 第 8 节),状态在 stores/sampleNote.ts:
 *   · nodes:node 按钮,点一个挂到当前行的行首(写没写字都是当前行,不另起一行),再点拿掉。只在 compare 下、样本的
 *     pattern 是当前 pattern、这只股票的 app 跑完时能挂(块里的日期取这只股票这一次的现算结果,这一处是样本日那一天);
 *     别的时候只列行首上挂着的(点了拿掉),一个都没有写灰字 none,悬停写为什么。没有现象时段按钮(依据在哪几天
 *     由成员框给);
 *   · 原话一行一行写:Shift+Enter 或 `+line` 另起一行、选中自己打的字点 to feature 标成原子(主动引用)、提示列表里挑原子、特征或写过的整行
 *     (整行是复制、不共享:只记从哪一处挑来,不问 all / only this);行首的日期照反馈面板那样拨(先点日期再滚轮或
 *     ↑↓,空格认可、Backspace 回到没动、deny、add),拨出的是同一份切法记录(和反馈里同一个 node、相交的那份);
 *   · 按键(焦点在这一块里):Enter 存(提示列表开着时是挑提示);Esc 逐层退——先收起提示列表、再退出「等你在图上
 *     拖一段」,都退完了丢掉没存的改动、焦点离开这一块。按键都挡在这一块里,不往页面的全局快捷键传(Delete 不删框、
 *     PageUp / PageDown 不换股、Enter 不开反馈面板……),空格在按钮、行首日期上不做浏览器默认的「点一下」;
 *     焦点在这一块里时到别处拖了一下(平移、补认在主图上拖日期),焦点还回原处(同反馈面板),点一下不还;
 *   · 有没存的改动时下面一行写 unsaved 和 save;存不了时(挂了行首或标了原子却一个字都没写、拨出的切法和另一份相交)
 *     试过保存之后写 need 与缺的那一样;一个字都没写的那种 save 当场就是灰的、点不了,悬停写原因,Enter 照旧试存
 *     (规格 `.scratch/def-nearby-gray-disabled/spec.md` D14、D17)。有没存的时点空白、按键走开都还选着它,换选中、换 pattern、删它之前先问一声(stores/leaveDraft.ts);
 * - members:成员链(MemberChain),点成员框拿掉、点画了没收的空槽收进;
 * - others:起点不晚于样本日、不是成员框的框,点一下收进;画了没收的排最前(短虚线、◂),
 *   跨过样本日的排最后(灰、收不进,悬停写 crosses sample date);
 * - compare 下成员链下面多一块 diagnose(SampleDiagnose:match 与样本日那天 app 在场的 event,只给类别)。
 */
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useAnnotationStore } from '../stores/annotation'
import { useSampleNoteStore, type SampleNoteProblem } from '../stores/sampleNote'
import { useViewStore } from '../stores/view'
import { useAppLinkStore } from '../stores/appLink'
import { useAtomPeekStore } from '../stores/atomPeek'
import { nodeChoices } from '../annotate/feedback'
import { draftNodes } from '../annotate/draftLines'
import { isDrag } from '../annotate/boxGeometry'
import { cannotSaveYet, keepsKeyInPanel, panelKeyAction, typesText } from './feedbackPanel'
import LinesEditor from './LinesEditor.vue'
import { bi, biJoin, rawTip, tipText, type Bi } from '../i18n/tipText'
import {
  judgmentOrigin, membersOrigin, SAMPLE_PATTERN_ORIGIN, sampleNodesOrigin, sampleNoteOrigin, sampleOrigin,
} from '../i18n/originTips'
/** pattern 那一格(PatternPicker)的悬停 */
const SAMPLE_PATTERN_TIP = bi('pattern this sample belongs to', '这个 sample 归属的 pattern')
import { emptySlots } from '../annotate/membership'
import { boxesOnlyFor, othersOf, sampleLetters, triOf } from '../annotate/samples'
import type { AnnBox } from '../annotate/model'
import BoxName from './BoxName.vue'
import MemberChain from './MemberChain.vue'
import PatternPicker from './PatternPicker.vue'
import SampleDiagnose from './SampleDiagnose.vue'
import { mayDropNoteOf } from '../stores/leaveDraft'

const JUDGMENTS = ['pos', 'neg'] as const
const TRIAGE = bi('visible that day it should not buy → neg; not this pattern at all → move to unsorted or another pattern; '
  + 'bad data → delete',
'当天就看得出不该买 → neg；根本不是这个 pattern → 挪到 unsorted 或别的 pattern；数据有错 → delete')
const JUDGMENT_TIP = judgmentOrigin(biJoin([bi("pos: the pattern's app should buy on this date; neg: looks like the pattern but should not be bought; "
  + 'judge only by what is visible on or before the sample date; ',
'pos：这个 pattern 的 app 应该在这天买；neg：看着像这个 pattern 但不该买；只按 sample date 当天及之前看得到的来判；'), TRIAGE]))
const DELETE_TIP = biJoin([bi('delete this sample (asks first if some boxes serve only it); ',
                              '删掉这个 sample（有只服务它的框时先问）；'), TRIAGE])
// 页头、删样本那一行、pattern 那一格、members / others 的悬停
const HEAD_TIP = sampleOrigin(null)
const HEAD_LETTER_TIP = sampleOrigin(bi('letter = order among samples of the current pattern on this chart',
                           '字母 = 这张图上当前 pattern 的 sample 里的先后'))
const ASK_TIP = bi('member boxes of this sample and of no other sample; kept, they show up as drawn-but-not-added slots on other samples',
                   '只是这个 sample、不是别的 sample 的 member box；留着的话，它们在别的 sample 上显示成画了没加进来的空槽')
const ASK_YES_TIP = bi('delete the sample and these boxes', '把 sample 和这些框一起删掉')
const ASK_NO_TIP = bi('delete only the sample; the boxes stay on the chart', '只删 sample；框留在图上')
const ASK_CANCEL_TIP = bi('keep the sample', '留着这个 sample')
const PICK_PATTERN_TIP = bi('pick the pattern it looks like', '选它像的那个 pattern')
const MEMBERS_TIP = membersOrigin(bi('In the row below, click a box to remove it, or a dashed one with ◂ to add it', '在下面这一行里点框，把它移出；点带 ◂ 的虚线框，把它加进来'))
const OTHERS_TIP = bi('boxes starting on or before the sample date that are not member boxes; click to add',
                      '起点不晚于 sample date、又不是 member box 的框；点一下加进来')
/** others 里一个框的悬停:起止(数据)+ 一句 */
function crossesTip(b: AnnBox): Bi {
  return biJoin([`${b.start} – ${b.end}\n`, bi('crosses sample date', '跨过 sample date')])
}
function addTip(b: AnnBox, unclaimed: boolean): Bi {
  return biJoin([`${b.start} – ${b.end}\n`,
                 unclaimed ? bi('maybe drawn but not added; ', '可能画了但没加进来；') : null,
                 bi('click to add', '点一下加进来')])
}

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
  else if (mayDropNoteOf([s.sample.id])) ann.deleteSample(s.sample.id)
}

function confirmDelete(withBoxes: boolean): void {
  const s = sel.value
  asking.value = false
  if (s && mayDropNoteOf([s.sample.id])) ann.deleteSample(s.sample.id, withBoxes ? onlyBoxes.value.map(b => b.id) : [])
}

// ── note:行首 + 原话 ──
const sn = useSampleNoteStore()
const view = useViewStore()
const appLink = useAppLinkStore()
const peek = useAtomPeekStore()
/** 编辑器的 places n、提示列表里特征的处数:一处引用的字或特征名指的特征被引用几处、打开它的对照窗(先翻到别处:
 *  这个样本就在主图上) */
const places = { count: (word: string) => peek.countOf(word),
                 open: (word: string) => { peek.open(word, { from: sn.hints?.selfId ?? null }) } }
const editor = ref<InstanceType<typeof LinesEditor> | null>(null)

const NODES_TIP = sampleNodesOrigin(bi("every node of the app, in band order: click one to put it on the current line's 行首 "
  + '(whether or not it already has text; for a new line use Shift+Enter or +line), click again to take it off. '
  + 'Nodes can be put on in compare, on a sample of the current pattern, once the app has run on this symbol',
'app 的全部 node，按 band 的顺序：点一个挂到当前这一行的行首上（写没写字都挂这一行；要另起一行用 Shift+Enter 或 +line），再点一次拿掉。'
  + '只有在 compare 下、当前 pattern 的 sample 上、app 在这只股票上跑完之后才挂得上'))
const NOTE_TIP = sampleNoteOrigin(bi('One line per point; may stay empty. '
  + 'Enter saves; Shift+Enter or +line starts a new line; Esc drops the changes not saved',
'一点一行；可以空着。Enter 保存；Shift+Enter 或 +line 另起一行；Esc 丢掉没存的改动'))
const SAVE_TIP = bi('save (Enter); Shift+Enter starts a new line; Esc drops the changes not saved',
                    '保存（Enter）；Shift+Enter 另起一行；Esc 丢掉没存的改动')
const UNSAVED_TIP = bi('the note or the 行首 here differ from what is saved: clicking elsewhere keeps them; Esc in the note drops them',
  '这里的 note 或行首和存下的不一样：点别处不会丢；在 note 里按 Esc 就不要了')
const NEED_TIP = bi('missing before it can be saved', '存之前还缺这一项')
const PROBLEM_TEXT: Record<SampleNoteProblem, string> = { note: 'text', cut: 'cut' }
const PROBLEM_TIP: Record<SampleNoteProblem, Bi> = {
  note: bi('a line has a 行首 or a 主动引用: write something on at least one line, or clear the note',
           '有一行挂了行首或有主动引用：至少在一行里写点字，或者清空 note'),
  cut: bi('a 切法 on a 行首 now overlaps another 切法记录 of the same node on this symbol; '
    + 'only one may cover a span of days: move it back, or press Backspace on its dates',
  '行首上的一个切法现在和这只股票上同一 node 的另一份切法记录重叠；同一段日子只能有一份：拨回去，或在它的日期上按 Backspace'),
}
/** save 此刻点不了的原因(点得了为 null):要存成一行一行的写法、却还没有一行有字(problems 的 note,和 save 用同一份
 *  判据;规格 `.scratch/def-nearby-gray-disabled/spec.md` D14)。灰着时 Enter 照旧试存、标出缺什么(D17)。 */
const saveOff = computed<Bi | null>(() => (sn.problems.includes('note')
  ? cannotSaveYet(PROBLEM_TIP.note) : null))
function problemTip(q: SampleNoteProblem): Bi {
  // 相交的 node 名是数据,两版原样
  return q === 'cut' ? biJoin([sn.clash.join(', '), bi(': ', '：'), PROBLEM_TIP.cut]) : PROBLEM_TIP[q]
}

/** 当前拓扑里有的 node(挂得上时才用当前拓扑:它是当前 pattern 的 app 的) */
const known = computed(() => new Set(sn.canAttach ? (view.effectivePattern?.topology.nodes ?? []).map(n => n.node_id) : []))
/** node 按钮:挂得上时是拓扑里的全部 node(按拓扑顺序,行首挂着的、拓扑里已没有的排最后);挂不上时只有行首挂着的 */
const nodes = computed(() => nodeChoices(sn.canAttach ? view.effectivePattern?.topology : null,
                                         draftNodes(sn.draft?.lines ?? [])))
/** 拓扑里有的 node:悬停是 mapping notes 里它的用户原话(数据) */
function nodeNote(n: string): string {
  return appLink.mapping?.notes?.[n] ?? ''
}
/** 拓扑里没有的 node(行首上挂着的)的悬停 */
const nodeTip = computed<Bi>(() => (sn.canAttach ? bi('not in the current app', '当前 app 里没有')
  : bi('on a 行首 here; click to take it off', '挂在这里的一个行首上；点一下拿掉')))
/** 为什么挂不上:一个 node 按钮都没有时 none 的悬停,也是挂不上时灰着的 node 按钮的悬停 */
const noNodesTip = computed<Bi>(() => {
  const smp = sel.value?.sample
  if (!view.comparing) return bi('nodes can be put on 行首 in compare', '在 compare 下才能把 node 挂到行首上')
  if (!smp || smp.pattern === null || smp.pattern !== ann.currentPattern) {
    return bi('this sample is not under the current pattern, so its app is not the one shown',
              '这个 sample 不在当前 pattern 下，它的 app 不是现在显示的这个')
  }
  return bi('the app is still running on this symbol, or could not run', 'app 还在这只股票上跑，或者跑不起来')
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
/** 换样本的 pattern:行首各块要按新 pattern 重取,note 里没存的字会丢,先问一声(stores/leaveDraft.ts) */
function pickPattern(name: string | null) {
  if (sel.value && mayDropNoteOf([sel.value.sample.id])) ann.setSamplePattern(sel.value.sample.id, name)
}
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
  if (t instanceof Element && t.closest('[data-feedback-aside]')) return     // 对照窗里拖:焦点留在窗里(← / → 翻)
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
