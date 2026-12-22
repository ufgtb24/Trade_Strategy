<template>
  <!-- data-feedback-keep:作答面板开着时在这一块里按下(打字、点 confirm、cancel、mark_first)不算点面板外,面板不关 -->
  <div class="feature-rename" data-testid="rename-row" data-feedback-keep :data-unrecorded="String(!fid)">
    <div class="ann-row">
      <span class="ann-k" :title="tipText(TO_TIP)">to</span>
      <input ref="input" v-model="typed" class="ann-input rename-input" data-testid="rename-input"
             spellcheck="false" autocomplete="off"
             @keydown.enter.prevent.stop="confirm" @keydown.esc.prevent.stop="close">
    </div>
    <!-- 还没有特征记录的说法:只换开着的草稿里的字,不报处数、没有合并 -->
    <div v-if="!fid" class="ann-row">
      <span class="ann-k" data-testid="rename-draft-only" :title="tipText(DRAFT_ONLY_TIP)">draft_only</span>
      <span v-if="joins" class="ann-k" data-testid="rename-existing" :title="tipText(EXISTING_TIP)">existing</span>
      <span v-if="uProblem === 'recorded' || uProblem === 'stored' || uProblem === 'absent'" class="ann-sym status"
            data-testid="rename-status" :title="tipText(U_PROBLEM_TIP[uProblem])">{{ uProblem }}</span>
      <span class="ann-grow" />
      <button type="button" class="ann-btn" data-testid="rename-confirm" :disabled="uProblem !== null"
              :title="tipText(uProblem ? U_PROBLEM_TIP[uProblem] : U_CONFIRM_TIP)" @click="confirm">confirm</button>
      <button type="button" class="ann-btn" data-testid="rename-cancel" :title="tipText(CANCEL_TIP)"
              @click="close">cancel</button>
    </div>
    <!-- 打了一个别的特征现在的名字:改成它就是合并,换成合并的预览(Enter 不并,要点 merge) -->
    <MergePreview v-else-if="mergeInto" :from="fid!" :into="mergeInto" from-rename @done="close" @cancel="close" />
    <template v-else>
    <div class="ann-row">
      <span class="ann-k" data-testid="rename-feedback" :title="tipText(FEEDBACK_TIP)">feedback {{ counts.feedback }}</span>
      <span class="ann-k" data-testid="rename-samples" :title="tipText(SAMPLES_TIP)">samples {{ counts.samples }}</span>
      <span class="ann-k" data-testid="rename-pattern-definition"
            :title="tipText(PATTERN_TIP)">pattern_definition {{ counts.pattern_definition }}</span>
      <span class="ann-k" data-testid="rename-blind-kept" :title="tipText(BLIND_TIP)">blind_kept {{ counts.blind_kept }}</span>
    </div>
    <div class="ann-row">
      <span class="ann-k" data-testid="rename-unmarked" :title="tipText(UNMARKED_TIP)">unmarked {{ counts.unmarked }}</span>
      <span class="ann-k" data-testid="rename-fixed" :title="tipText(FIXED_TIP)">fixed {{ counts.fixed }}</span>
      <button v-if="counts.markable" type="button" :class="['ann-btn', { on: markFirst }]" data-testid="rename-mark-first"
              :data-on="String(markFirst)" :title="tipText(markFirst ? MARK_FIRST_ON_TIP : MARK_FIRST_TIP)"
              @click="markFirst = !markFirst">mark_first {{ counts.markable }}</button>
    </div>
    <div v-if="reuse" class="ann-row">
      <span class="ann-k" data-testid="rename-reuse" :title="tipText(reuseTip(reuse))">reused_name {{ reuse }}</span>
    </div>
    <div class="ann-row">
      <span v-if="problem === 'name_taken'" class="ann-sym status" data-testid="rename-status"
            :title="tipText(NAME_TAKEN_TIP)">name_taken</span>
      <span class="ann-grow" />
      <button type="button" class="ann-btn" data-testid="rename-confirm" :disabled="problem !== null"
              :title="tipText(problem ? PROBLEM_TIP[problem] : CONFIRM_TIP)" @click="confirm">confirm</button>
      <button type="button" class="ann-btn" data-testid="rename-cancel" :title="tipText(CANCEL_TIP)"
              @click="close">cancel</button>
    </div>
    </template>
  </div>
</template>

<script setup lang="ts">
/**
 * 特征改名的确认(规格 `.scratch/feature-unification/spec.md` 第 6 节「改名一次改全」「改名前报两个数」,agent 默认 D12):
 * 名字加定义的那一块的 `rename`(./FeatureNameDef.vue:features 页、框面板、原话里 `def` 打开的定义面板)和侧栏 feedback 页
 * 特征组组头的 `rename`(./FeedbackPage.vue)打开的都是它,确认后走同一个动作、同一批(stores/annotation.ts 的
 * renameFeature;改哪几处、数怎么数见 annotate/featureRename.ts)。
 * - 给 fid(有特征记录)是特征改名,下面几条都是它;给 name 不给 fid(还没有特征记录的说法:草稿里刚标、还没存,规格
 *   `.scratch/feature-edit-complete/spec.md` D6)只换开着的草稿里写着它的字(renameUnrecorded):不报处数、没有合并、
 *   没有 undo,写 draft_only;新名字是别的特征现在的名字时多写 existing(改完这几处就算那个特征);改不了时
 *   (unrecordedRenameProblem)confirm 点不了,原因写在悬停里(现在已有特征叫它、早先存下却没建上记录、草稿里已没有它的,
 *   另写一个状态)。
 * - to:新名字的输入框,先填着现在的名字、全选;Enter 同 confirm,Esc 同 cancel。
 * - 会换的,按 feedback 原话、sample 原话、pattern 定义分开数(feedback、samples、pattern_definition);盲看标记里主动引用它的
 *   不动,单独数(blind_kept)。
 * - 没标、写着现在名字的(unmarked:改名后不再算引用它),其中标不了的单独数(fixed)。能标的有几处时多一个
 *   `mark_first n`:按下后这几处同一批先标成主动引用、跟着换,上面几个数随之变(feedback / samples / pattern_definition 加上,
 *   unmarked 只剩 fixed)。一处 = 一处引用,同一条记录里写了几次算几处。
 * - 新名字和别的特征现在的名字一样:改成已有的名字就是合并(规格 `.scratch/feature-unification/spec.md` 第 6 节),
 *   下面换成合并的预览(components/MergePreview.vue,同特征页的 merge:两边各几个框、属性、主动引用),点 merge 才并,
 *   Enter 不并(防的是手滑打了个已有的名字);叫这个名字的别的特征不止一条时写 name_taken,confirm 点不了。空的、和原来
 *   一样的,confirm 也点不了。有面板开着没存时照样能改名(规格 `.scratch/feature-edit-complete/spec.md` 第一节):开着的草稿
 *   里主动引用它的字跟着换(stores/annotation.ts 的「开着的草稿跟着改名」),上面几个数把它们算进去(renameCountsOf);合并
 *   的预览照旧被它们挡(./MergePreview.vue)。
 * - 新名字是别的特征以前叫过、眼下没人叫的名字,还有主动引用写着它时(名字被再用,同一 spec 第 6 节):多一行 `reused_name n`,
 *   改名后这 n 处就算到这个特征上(现在的名字优先;annotate/featureRecords.ts 的 reusedNames)。只告知、不拦;新名字是它
 *   自己以前的名字时不列(那几处本来就算它)。
 * - confirm 存完:开着的对照窗认的是这个特征时跟上新名字;发出 done(新名字),再发 close。可撤:页头撤销那一行
 *   rename … undo(components/UndoRow.vue)。
 * - 按键只管改名(D6c):Enter、Esc 在输入框上截下,不传到反馈面板与页面的快捷键(不存反馈、不逐层退)。打开时焦点在
 *   原话里的一行上(从写着的原话里点过来的)时,做完、取消后焦点还回那一行,光标在原处(./noteFocus.ts);装它的一方给了
 *   returnTo 时还给它(定义面板里正写着定义时点的 `rename`:焦点在定义那一格上,要还的是进那一格之前的那一行原话)。
 * - 根上带 data-feedback-keep:作答面板开着时在这一块里按下不算点面板外,面板不关。
 */
import { computed, nextTick, onMounted, ref } from 'vue'
import { useAnnotationStore } from '../stores/annotation'
import { useAtomPeekStore } from '../stores/atomPeek'
import { useUnsavedInput } from '../stores/unsaved'
import { renameProblem, type RenameCounts, type RenameProblem } from '../annotate/featureRename'
import type { UnrecordedProblem } from '../annotate/draftRename'
import { trimName } from '../annotate/mentions'
import MergePreview from './MergePreview.vue'
import { reusedNames } from '../annotate/featureRecords'
import { reuseTip } from './seenTips'
import { bi, tipText, type Bi } from '../i18n/tipText'
import { noteLineOf, returnToNote } from './noteFocus'

const props = defineProps<{
  /** 改名的特征(有特征记录时) */
  fid?: string
  /** 还没有特征记录的说法的字(不给 fid 时) */
  name?: string
  /** 做完、取消后焦点还给它(原话里的一行);不给时取打开时焦点所在的那一行 */
  returnTo?: HTMLElement | null
}>()
const emit = defineEmits<{ close: []; done: [name: string] }>()

const ann = useAnnotationStore()
const peek = useAtomPeekStore()
/** 做完、取消后焦点还给的那一行原话(装它的一方给的,或打开这一块时焦点所在的那一行;都不是为 null) */
const noteLine = noteLineOf(props.returnTo ?? document.activeElement)

const nameNow = computed(() => (props.fid ? trimName(ann.state?.features.find(f => f.id === props.fid)?.name ?? '')
  : props.name ?? ''))
const typed = ref(nameNow.value)
useUnsavedInput(() => !!trimName(typed.value) && trimName(typed.value) !== nameNow.value)
const markFirst = ref(false)
const input = ref<HTMLInputElement | null>(null)
const counts = computed<RenameCounts>(() => ann.renameCountsOf(props.fid ?? '', markFirst.value))
const problem = computed<RenameProblem | null>(() =>
  (ann.state && props.fid ? renameProblem(ann.state, props.fid, typed.value) : 'empty'))
/** 还没有特征记录的说法改成 typed 行不行(不给 fid 时);行为 null */
const uProblem = computed<UnrecordedProblem | null>(() => (props.fid ? null : ann.unrecordedRenameProblem(nameNow.value, typed.value)))
/** 还没有特征记录的说法:新名字是别的特征现在的名字(改完这几处就算那个特征) */
const joins = computed(() => !props.fid && uProblem.value === null
  && (ann.state?.features ?? []).some(f => trimName(f.name) === trimName(typed.value)))
/** 新名字被再用:别的特征以前叫过、眼下没人叫,写着它的主动引用的处数(没有、或是它自己以前的名字时为 0) */
const reuse = computed(() => {
  const to = trimName(typed.value)
  const r = ann.view
  if (!r || !props.fid || problem.value !== null) return 0
  const mine = r.name_history?.features.find(h => h.id === props.fid)?.former_names.map(trimName) ?? []
  return mine.includes(to) ? 0 : reusedNames(r).get(to) ?? 0
})
/** 新名字是另一个特征现在的名字(恰好一条)时,那个特征的编号:改名就是并进它;否则为 null */
const mergeInto = computed<string | null>(() => {
  if (!props.fid || problem.value !== 'name_taken' || !ann.state) return null
  const to = trimName(typed.value)
  const hit = ann.state.features.filter(f => f.id !== props.fid && trimName(f.name) === to)
  return hit.length === 1 ? hit[0].id : null
})

onMounted(() => {
  void nextTick(() => { input.value?.focus(); input.value?.select() })
})

function confirm(): void {
  const from = nameNow.value
  const to = trimName(typed.value)
  if (!props.fid) {
    if (uProblem.value !== null || ann.renameUnrecorded(from, typed.value) !== 'ok') return
  } else {
    if (problem.value !== null || ann.renameFeature(props.fid, typed.value, markFirst.value) !== 'ok') return
    peek.renamed(from, to)
  }
  emit('done', to)
  close()
}

/** 改完、取消后焦点还给的那一行原话(装它的一方收起它、焦点另有去处时接着用) */
defineExpose({ noteLine })

/** 收起(cancel、Esc、做完):焦点还回打开时的那一行原话。 */
function close(): void {
  emit('close')
  returnToNote(noteLine)
}

const TO_TIP = bi('to: the new 特征名 (Enter confirms, Esc cancels)', 'to：新的特征名（Enter 确认，Esc 不改）')
const FEEDBACK_TIP = bi('feedback: 主动引用 of this 特征 in feedback (every pattern) whose words change to the new name; '
  + 'each 引用 counts once', 'feedback：feedback（不分 pattern）里会换成新名字的主动引用处数；一处引用算一处')
const SAMPLES_TIP = bi('samples: 主动引用 of this 特征 in sample notes whose words change to the new name; each 引用 counts once',
                       'samples：sample 的 note 里会换成新名字的主动引用处数；一处引用算一处')
const PATTERN_TIP = bi('pattern_definition: 主动引用 of this 特征 in pattern 定义 (every pattern) whose words change to the new '
  + 'name, and the plain text of the 定义 with them; each 引用 counts once',
                       'pattern_definition：pattern 定义（不分 pattern）里会换成新名字的主动引用处数，定义的纯文字跟着变；一处引用'
  + '算一处')
const BLIND_TIP = bi('blind_kept: 主动引用 of this 特征 in blind marks; they cannot be changed once made, so they keep the old '
  + 'name and still count as this 特征 (read by its earlier names)',
                     'blind_kept：盲看标记里主动引用这个特征的处数；盲看标记创建后不能改，照原样留着旧名，照以前的名字仍认作这个特征')
const UNMARKED_TIP = bi('unmarked: words equal to the current name that are not marked by hand (自动匹配, in feedback, '
  + 'samples, blind marks, 定义, pattern 定义 and box notes); after the rename they no longer count as this 特征, and nothing '
  + 'reminds you later',
                        'unmarked：没亲手标、和现在的名字一样的字的处数（自动匹配；feedback、sample、盲看标记、定义、'
  + 'pattern 定义、框的 note 里的都算）；改名后它们不再算这个特征，之后也不再提醒')
const FIXED_TIP = bi('fixed: of the unmarked, those that cannot be marked here (blind marks, 定义 of other 特征, box notes, '
  + 'old feedback without lines); their words stay as they are',
                     'fixed：unmarked 里在这里标不了的处数（盲看标记、别的特征的定义、框的 note、没分行的旧 feedback）；'
  + '字照原样留着')
const MARK_FIRST_TIP = bi('mark_first: before renaming, mark these unmarked places in feedback, samples and pattern 定义 as '
  + '主动引用 of this 特征, so they change to the new name too (same batch)',
                          'mark_first：改名前先把 feedback、sample、pattern 定义里这几处没标的字标成这个特征的主动引用，'
  + '让它们也跟着换成新名字（同一批）')
const MARK_FIRST_ON_TIP = bi('mark_first (on): these places are marked first and change too; click to leave them unmarked',
                             'mark_first（已按下）：这几处先标上、跟着换；再点一下就不标')
const NAME_TAKEN_TIP = bi('more than one other 特征 has this name; merge this one into one of them on the features page',
                         '叫这个名字的别的特征不止一条；到 features 页把它并进其中一条')
const PROBLEM_TIP: Record<RenameProblem, Bi> = {
  empty: bi('the new name must not be empty', '新名字不能为空'),
  same: bi('the new name is the same as the current one', '新名字和现在的一样'),
  name_taken: NAME_TAKEN_TIP,
}
const CONFIRM_TIP = bi('rename this 特征 and change its 主动引用 in these places, saved in one batch (undo is in the page '
  + 'header); boxes and attributes show the new name',
                       '给这个特征改名，并在这些地方换掉它的主动引用的字，一批存完（页头有 undo）；框和属性跟着显示新名字')
const CANCEL_TIP = bi('do nothing', '不改')
const DRAFT_ONLY_TIP = bi('draft_only: no 特征 has these words yet (marked in an open draft, not saved): only these words in the '
  + 'open drafts change; no 特征 is made, and there is no undo (rename again to change back). Saving the draft makes the 特征 '
  + 'with the new name',
'draft_only：还没有叫这几个字的特征（在开着的草稿里刚标、还没存）：只换开着的草稿里的这几处字，不建特征，也没有 undo'
  + '（要改回就再改一次）。存草稿时建出的是新名字的特征')
const EXISTING_TIP = bi('existing: a 特征 already has this name; after the change these words count as that 特征 (there is '
  + 'nothing to merge)', 'existing：已有叫这个名字的特征；改完这几处就算那个特征（没有东西可并）')
const U_CONFIRM_TIP = bi('change these words in the open drafts to the new name', '把开着的草稿里的这几处字换成新名字')
/** 还没有特征记录的说法改不了的原因 */
const U_PROBLEM_TIP: Record<UnrecordedProblem, Bi> = {
  empty: PROBLEM_TIP.empty,
  same: PROBLEM_TIP.same,
  recorded: bi('recorded: a 特征 now has these words as its name; cancel and click rename again',
               'recorded：现在已有叫这几个字的特征；cancel 后再点一次 rename'),
  stored: bi('stored: these words are marked in a saved record, but no 特征 was made for them; save that record once more '
    + 'to make the 特征, then rename it',
             'stored：存下的记录里标着这几个字，却还没建出特征；把那条记录再存一次、建出特征后再改名'),
  absent: bi('absent: no open draft has these words marked without a 特征', 'absent：开着的草稿里没有标着这几个字、又没接上特征的地方'),
}
</script>

<style src="./annotationPanel.css"></style>
<style scoped>
.feature-rename { display: flex; flex-direction: column; gap: 3px; padding-top: 3px; border-top: 1px dashed var(--line-strong); }
.feature-rename .ann-row { column-gap: 8px; }
.rename-input { flex: 1; min-width: 0; }
.status { padding: 0 4px; border: 1px solid var(--ink); border-radius: 3px; }
</style>
