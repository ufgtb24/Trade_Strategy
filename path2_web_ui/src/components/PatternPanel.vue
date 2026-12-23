<template>
  <div v-if="ann.state" class="pattern-panel" :data-testid="unsorted ? 'unsorted-page' : 'pattern-page'">
    <div class="ann-hdr">
      <span class="ann-k" :title="tipText(PATTERN_KEY_TIP)">pattern</span>
      <span v-if="unsorted" class="ann-sym" data-testid="pattern-name"
            :title="tipText(UNSORTED_NAME_TIP)">unsorted</span>
      <span v-else class="ann-biz" data-testid="pattern-name">{{ ann.currentPattern }}</span>
    </div>

    <div class="ann-kv">
      <template v-if="!unsorted">
        <span class="ann-k" :title="tipText(DEFINITION_TIP)">definition</span>
        <!-- 原话编辑器(同 feedback、sample 的 note),没有行首、没有现象时段;焦点离开这一块就存 -->
        <div v-if="pd.draft" class="pat-def" data-testid="pattern-definition" :title="tipText(DEFINITION_TIP)"
             @keydown="onDefKey" @focusout="onDefOut">
          <LinesEditor ref="editor" :lines="pd.draft.lines" :cur="pd.draft.cur" :ops="pd.lineOps" tid="pattern-definition"
                       :history-key="pd.opens" :hints="pd.hints" :fresh="pd.draft.fresh"
                       :define="ann.writeDefinition" />
        </div>
        <template v-if="draftedLines.length">
          <span class="ann-k" :title="tipText(DRAFTED_TIP)">drafted</span>
          <div class="pat-drafted" data-testid="pattern-drafted">
            <span v-for="d in draftedLines" :key="d.no" class="ann-sym" data-testid="pattern-drafted-line"
                  :data-line="d.no" :title="tipText(draftedTip(d.author))">{{ d.no }}</span>
          </div>
        </template>
      </template>
      <span class="ann-k" :title="tipText(unsorted ? UNSORTED_SAMPLES_TIP : PATTERN_SAMPLES_TIP)">samples</span>
      <div class="ann-row" data-testid="samples-count">
        <CountButton :samples="samples" :count-key="POS" :tip="POS_TIP" />
        <span class="ann-sym">·</span>
        <CountButton :samples="samples" :count-key="NEG" :tip="NEG_TIP" />
      </div>
      <CountParts :samples="samples" :count-key="POS" :tips="{ pos: POS_TIP }" />
      <CountParts :samples="samples" :count-key="NEG" :tips="{ neg: NEG_TIP }" />
    </div>

    <!-- unsorted 页:按骨架分行,整行 move -->
    <template v-if="unsorted">
      <div class="ann-hdr sec">
        <span class="ann-k" :title="tipText(UNSORTED_TABLE_TIP)">samples</span>
      </div>
      <div class="grid head">
        <span class="ann-k" :title="tipText(JUDGMENT_TIP)">judgment</span>
        <span class="ann-k" :title="tipText(SKELETON_TIP)">skeleton</span>
        <span />
      </div>
      <div v-for="(r, i) in rows" :key="i" class="ann-blk" data-testid="unsorted-row"
           :data-judgment="r.judgment" :data-skeleton="skeletonText(r)">
        <div class="grid">
          <span class="ann-row nw">
            <span class="ann-sym" :title="tipText(JUDGMENT_TIP)">{{ r.judgment }}</span>
            <span v-if="r.judgment === 'neg'" class="ann-nil" data-testid="row-pending"
                  :title="tipText(PICK_PATTERN_TIP)">pattern?</span>
          </span>
          <span class="ann-row skel">
            <template v-for="(f, j) in r.skeleton" :key="j">
              <span v-if="j" class="ann-sym">→</span>
              <span v-if="f !== null" class="ann-biz" :title="rawTip(ann.definitionOf(f))">{{ ann.nameOf(f) }}</span>
              <span v-else class="ann-sym">unnamed</span>
            </template>
            <span v-if="!r.skeleton.length" class="ann-nil" :title="tipText(NO_MEMBERS_TIP)">∅</span>
          </span>
          <span class="ann-sym" :title="tipText(ROW_COUNT_TIP)">×{{ r.samples.length }}</span>
        </div>
        <!-- move 管整行:单占卡片右边一栏,不落到某张卡正下方 -->
        <div class="cardline">
          <div class="ann-row cards">
            <SampleCard v-for="x in r.samples" :key="x.sample.id" :x="x" />
          </div>
          <PatternPicker :value="null" move tid="row-move" class="move"
                         :tip="moveTip(r.samples.length)"
                         @pick="moveRow(r.samples.map(x => x.sample.id), $event)" />
        </div>
      </div>
      <span v-if="!rows.length" class="ann-nil">empty</span>
    </template>

    <!-- pattern 页:features 区平铺、samples 表按 judgment 折行 -->
    <template v-else>
      <div class="ann-hdr sec">
        <span class="ann-k" :title="tipText(FEATURES_TIP)">features</span>
      </div>
      <template v-for="(b, i) in blocks" :key="b.feature">
        <div v-if="i" class="conn" data-testid="feature-arrow"><span class="ann-sym" :title="tipText(ORDER_TIP)">↓</span></div>
        <FeatureBlockView :block="b" :samples="samples" />
      </template>
      <span v-if="!blocks.length" class="ann-nil">empty</span>

      <div class="ann-hdr sec">
        <span class="ann-k" :title="tipText(PATTERN_TABLE_TIP)">samples</span>
      </div>
      <div class="grid head">
        <span class="ann-k" :title="tipText(JUDGMENT_TIP)">judgment</span>
      </div>
      <!-- 每行的个数就是页头的 pos n、neg m,不在这里再写一遍 -->
      <div v-for="j in JUDGMENTS" :key="j" class="ann-blk" data-testid="samples-row" :data-judgment="j">
        <span class="ann-sym" :title="tipText(JUDGMENT_TIP)">{{ j }}</span>
        <div v-if="rowsByJudgment[j].length" class="ann-row cards">
          <SampleCard v-for="x in rowsByJudgment[j]" :key="x.sample.id" :x="x" />
        </div>
      </div>
    </template>
  </div>
  <span v-else class="ann-nil">empty</span>
</template>

<script setup lang="ts">
/**
 * 侧栏 pattern 页(spec 5.6;还没有 app 时):
 * - 当前 pattern 是 unsorted 时是 unsorted 页:samples 计数一行;未归类的样本按(judgment、骨架)分行,
 *   一整行可以 move 进已有 pattern 或 + new;负样本那一行在 judgment 后面写灰字 pattern?(它的「像」还没有对象,
 *   算没填完);
 * - 否则是 pattern 页:definition(写进这个 pattern)、samples 计数一行、features 区平铺(块之间一律画 ↓)、
 *   samples 表按 judgment 折行(pos、neg 两行,没有样本的那行也在;每行的个数就是页头的数,不另写)。
 * definition 是原话编辑器(./LinesEditor.vue,规格 `.scratch/feature-unification/spec.md` 第 2 节:pattern 定义能主动引用特征,
 * 不挂行首、没有现象时段;状态在 stores/patternDefinition.ts):选中字 `to feature` 标成主动引用、`to text` 逐处退出、
 * 和特征名一样的字画线(自动匹配)、退出的字中间一道黑横线,同 feedback、sample 的 note;Shift+Enter 或 `+line` 另起一行。
 * 存法照这一格原来的:Enter 存、焦点离开这一块就存(换页签、换当前 pattern 时也先存);Esc 先收起提示列表,再丢掉没存的
 * 改动、焦点离开。按键都挡在这一块里,不往页面的全局快捷键传。
 * 计数一律数样本、点开就地分排(CountButton / CountParts,规则见 annotate/grouping.ts)。
 * definition 下面的 drafted 一行(有才出,annotate/lineAuthors.ts):存下的定义里会话照他的原话起草、他点了 approve 写进来
 * 的那几行的行号(同编辑器左边的行号;字在编辑器里,不再列一遍),悬停说是哪道起草题;没列的行都是他写的。
 */
import { computed, onBeforeUnmount, ref } from 'vue'
import { useAnnotationStore } from '../stores/annotation'
import { usePatternDefinitionStore } from '../stores/patternDefinition'
import {
  featureBlocks, featureOrder, patternSamples, unsortedRows, type ChartSample, type CountKey, type SkeletonRow,
} from '../annotate/grouping'
import CountButton from './CountButton.vue'
import CountParts from './CountParts.vue'
import FeatureBlockView from './FeatureBlockView.vue'
import LinesEditor from './LinesEditor.vue'
import { keepsKeyInPanel, panelKeyAction, typesText } from './feedbackPanel'
import { mayDropNoteOf } from '../stores/leaveDraft'
import PatternPicker from './PatternPicker.vue'
import SampleCard from './SampleCard.vue'
import { draftedTip, lineAuthors } from '../annotate/lineAuthors'
import type { LineAuthor } from '../annotate/model'
import { bi, rawTip, tipText, type Bi } from '../i18n/tipText'

const JUDGMENTS = ['pos', 'neg'] as const
const POS: CountKey = { kind: 'samples', judgment: 'pos' }
const NEG: CountKey = { kind: 'samples', judgment: 'neg' }
const POS_TIP = bi('samples judged pos', '判为 pos 的 sample')
const NEG_TIP = bi('samples judged neg', '判为 neg 的 sample')
/** unsorted 页每行 move 的悬停 */
const moveTip = (n: number): Bi => (n === 1 ? bi('move this sample to a pattern', '把这个 sample 挪到一个 pattern')
  : bi(`move these ${n} samples to a pattern`, `把这 ${n} 个 sample 挪到一个 pattern`))
const JUDGMENT_TIP = bi('pos: should buy on the sample date; neg: looks like it but should not',
                       'pos：该在 sample date 买；neg：看着像但不该买')
// 改了会怎样写在改的地方(spec 6.14 G4):定级照这句定义定
const DEFINITION_TIP = bi('one sentence: what this pattern should catch; grading follows this sentence',
                         '一句话：这个 pattern 该抓住什么；定级照这句来')
const ORDER_TIP = bi('order: the one above comes first', '先后：上面的在前')
const DRAFTED_TIP = bi('drafted: line numbers (as on the left of the editor above) of the saved 定义 that annotation-round drafted '
  + 'from your words and you approved; every line not listed here you wrote yourself',
'drafted：存下的定义里，annotation-round 照你的原话起草、你点了 approve 的那几行的行号（同上面编辑器左边的）；没列出的行都是你自己写的')
const PATTERN_KEY_TIP = bi('current pattern; switch it in the top bar', '当前 pattern；在顶栏切换')
const UNSORTED_NAME_TIP = bi('not a pattern: samples not yet assigned to one', '不是一个 pattern：还没归到哪个 pattern 的 sample')
const UNSORTED_SAMPLES_TIP = bi('samples not yet in a pattern', '还没进任何 pattern 的 sample')
const PATTERN_SAMPLES_TIP = bi('all samples of this pattern', '这个 pattern 的全部 sample')
const UNSORTED_TABLE_TIP = bi('samples not yet in a pattern, one row per judgment and skeleton; click a card to open it in the 主图',
                             '还没进任何 pattern 的 sample，judgment 与 skeleton 都相同的排一行；点卡片在主图里打开')
const SKELETON_TIP = bi('top-level 特征 of the member boxes, in order; nested boxes and attrs left out',
                       'member box 的顶层特征，按先后排；嵌套的框和 attrs 不算在内')
const PICK_PATTERN_TIP = bi('pick the pattern it looks like', '选它像的那个 pattern')
const NO_MEMBERS_TIP = bi('no member boxes', '没有 member box')
const ROW_COUNT_TIP = bi('samples in this row (the cards below)', '这一行的 sample（下面的卡片）')
const FEATURES_TIP = bi("top-level 特征 in member boxes of this pattern's samples (pos and neg), in order; 特征 nested in their boxes hang under them (⊃)",
                       '这个 pattern 的 sample（pos 和 neg）的 member box 里的顶层特征，按先后排；嵌在它们框里的特征挂在下面（⊃）')
const PATTERN_TABLE_TIP = bi('all samples of this pattern, one row per judgment; click a card to open it in the 主图',
                            '这个 pattern 的全部 sample，每种 judgment 一行；点卡片在主图里打开')

const ann = useAnnotationStore()
const unsorted = computed(() => ann.currentPattern === null)
const daysOf = (symbol: string) => ann.daysBySymbol[symbol]
const samples = computed<ChartSample[]>(() => (ann.state ? patternSamples(ann.state, ann.currentPattern) : []))
const rows = computed<SkeletonRow[]>(() => (ann.state && unsorted.value ? unsortedRows(ann.state, daysOf, ann.nameOf) : []))
const blocks = computed(() => (unsorted.value ? [] : featureBlocks(samples.value, daysOf, featureOrder(samples.value))))
const rowsByJudgment = computed(() => ({
  pos: samples.value.filter(x => x.sample.judgment === 'pos'),
  neg: samples.value.filter(x => x.sample.judgment === 'neg'),
}))

const skeletonText = (r: SkeletonRow) => r.skeleton.map(f => (f === null ? 'unnamed' : ann.nameOf(f))).join(' → ')

/** move:把一行样本挪到别的 pattern;选中的那个在里面、note 有没存的,先问一声 */
function moveRow(ids: string[], to: string | null): void {
  if (to !== null && mayDropNoteOf(ids)) ann.moveSamples(ids, to)
}

// ── definition:原话编辑器,焦点离开这一块就存 ──
const pd = usePatternDefinitionStore()
/** 存下的定义里会话起草、他点了 approve 的那几行(行号从 1 起、哪道起草题)。 */
const draftedLines = computed<{ no: number; author: LineAuthor }[]>(() => {
  const name = ann.currentPattern
  const text = name === null ? undefined : ann.state?.patterns.find(p => p.name === name)?.definition
  const tags = name === null ? null : lineAuthors(ann.server, 'pattern', name, text)
  return (tags ?? []).flatMap((a, i) => (a ? [{ no: i + 1, author: a }] : []))
})
const editor = ref<InstanceType<typeof LinesEditor> | null>(null)
/**
 * definition 这一块里的按键(冒泡到这里:编辑器里的元素先接到,打字、Shift+Enter、Alt+M 照常)。判法同 sample 的 note
 * (./feedbackPanel.ts 的 panelKeyAction):Enter 存并让焦点离开(提示列表开着时编辑器已挑了提示,这里不再存);Esc 丢掉没存
 * 的改动、焦点离开(提示列表开着时编辑器自己收起它,到不了这里)。按键一律挡在这一块里(修饰键本身除外);空格在不打字
 * 的地方不做浏览器默认的「点一下」。
 */
function onDefKey(e: KeyboardEvent): void {
  if (!keepsKeyInPanel(e)) return
  e.stopPropagation()
  const act = panelKeyAction(e)
  if (act === 'save') {
    if (e.defaultPrevented) return
    e.preventDefault()
    if (editor.value?.takeEnter()) return
    pd.save()
    ;(document.activeElement as HTMLElement | null)?.blur()
  } else if (act === 'back') {
    e.preventDefault()
    pd.discard()
    ;(document.activeElement as HTMLElement | null)?.blur()
  } else if (act === 'ignore') {
    e.preventDefault()
  } else if (e.key === ' ' && !typesText(e.target instanceof HTMLElement ? e.target : null)) e.preventDefault()
}
/** 焦点离开这一块(换到块外,不是块里换行):存 */
function onDefOut(e: FocusEvent): void {
  const to = e.relatedTarget as Node | null
  if (to && (e.currentTarget as HTMLElement).contains(to)) return
  pd.save()
}
// 换页签时这一块直接卸掉,不保证有失焦:卸掉前补存一次
onBeforeUnmount(() => { pd.save() })
</script>

<style src="./annotationPanel.css"></style>
<style scoped>
.pattern-panel { display: flex; flex-direction: column; }
.sec { margin-top: 12px; }
/* unsorted 页的表三列:judgment、skeleton、×n;pattern 页的表只有 judgment 一列,下面是卡 */
.grid { display: grid; grid-template-columns: 96px 1fr 28px; gap: 4px; align-items: start; }
.grid.head { padding: 0 9px 2px; }
.nw { flex-wrap: nowrap; }
.skel { gap: 2px 4px; }
.cards { margin-top: 4px; gap: 3px; }
.cardline { display: flex; align-items: flex-start; gap: 4px; }
.cardline .cards { flex: 1; }
.cardline .move { flex: none; margin-top: 4px; }
.conn { padding: 0 0 2px 10px; }
.pat-def { min-width: 0; }
.pat-drafted { display: flex; flex-wrap: wrap; gap: 8px; min-width: 0; }
</style>
