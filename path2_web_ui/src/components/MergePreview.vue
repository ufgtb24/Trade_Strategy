<template>
  <div class="merge-preview" data-testid="merge-preview">
    <div class="ann-row" data-testid="merge-from">
      <span class="ann-biz">{{ nameOf(from) }}</span>
      <span class="ann-grow" />
      <span class="ann-sym" data-testid="merge-from-boxes" :title="tipText(BOXES_TIP)">box×{{ sides.from.box }} · attr×{{ sides.from.attr }}</span>
      <span class="ann-sym" data-testid="merge-from-marked" :title="tipText(FROM_MARKED_TIP)">marked×{{ sides.from.marked }}</span>
      <span v-if="sides.from.blind" class="ann-sym" data-testid="merge-from-blind"
            :title="tipText(FROM_BLIND_TIP)">blind_kept×{{ sides.from.blind }}</span>
      <span v-if="sides.from.pattern" class="ann-sym" data-testid="merge-from-pattern"
            :title="tipText(FROM_PATTERN_TIP)">pattern_definition×{{ sides.from.pattern }}</span>
    </div>
    <div class="ann-row" data-testid="merge-into">
      <span class="ann-sym">→</span><span class="ann-biz">{{ nameOf(into) }}</span>
      <span class="ann-grow" />
      <span class="ann-sym" data-testid="merge-into-boxes" :title="tipText(BOXES_TIP)">box×{{ sides.into.box }} · attr×{{ sides.into.attr }}</span>
      <span class="ann-sym" data-testid="merge-into-marked" :title="tipText(INTO_MARKED_TIP)">marked×{{ sides.into.marked }}</span>
    </div>
    <div class="ann-row">
      <span class="ann-grow" />
      <button type="button" class="ann-btn" data-testid="merge-apply" :disabled="off"
              :title="tipText(heldTip ?? (sides.from.pattern ? PATTERN_OFF_TIP : fromRename ? RENAME_APPLY_TIP : APPLY_TIP))"
              @click="apply">merge</button>
      <button type="button" class="ann-btn" data-testid="merge-cancel" :title="tipText(CANCEL_TIP)"
              @click="emit('cancel')">cancel</button>
    </div>
  </div>
</template>

<script setup lang="ts">
/**
 * 合并的预览(规格 `.scratch/feature-unification/spec.md` 第 6 节「改成已有的名字就是合并」,D13):特征页选了 merge 目标
 * (components/FeaturesPanel.vue)、改名时打了一个别的特征现在的名字(components/FeatureRename.vue)都开这一块,点 merge
 * 走同一个动作(stores/annotation.ts 的 applyMerge;一批改什么见 annotate/featureMerge.ts)。
 * - 两行:被并的那个(from)和留下的那个(into,前面一个 →),各写 box×n · attr×m(用它的框、把它记成属性的框)和
 *   marked×n(原话里主动引用它的处数,盲看标记里的、写着旧名的也算;一处 = 一条记录);被并的那个盲看标记里还有时
 *   另写 blind_kept×n(合并后照原样留着、从此没接上);被并的那个在 pattern 定义里有主动引用时另写
 *   pattern_definition×n,merge 点不了(合并还不换 pattern 定义里的字,并了那几处就悄悄断开)。数照当前显示的状态现算
 *   (annotate/featureMerge.ts 的 mergeSides)。
 * - merge:并,发出 done;有面板开着没存时点不了(合并要换原话里的字,同改名),悬停写先存或关掉哪一样。合并后选中的
 *   样本 note 没改动时按存下的重开,开着的对照窗认的是被并的那个时换成留下的那个。cancel 发出 cancel。
 * - fromRename:从改名打开时悬停多写一句「这个名字是别的特征的」。
 */
import { computed } from 'vue'
import { useAnnotationStore } from '../stores/annotation'
import { useSampleNoteStore } from '../stores/sampleNote'
import { useAtomPeekStore } from '../stores/atomPeek'
import { openDraftsTip, useOpenDrafts } from '../stores/openDrafts'
import { mergeSides, type MergeSide } from '../annotate/featureMerge'
import { trimName } from '../annotate/mentions'
import { bi, biJoin, tipText, type Bi } from '../i18n/tipText'

const props = defineProps<{ from: string; into: string; fromRename?: boolean }>()
const emit = defineEmits<{ done: []; cancel: [] }>()

const ann = useAnnotationStore()
const sampleNote = useSampleNoteStore()
const peek = useAtomPeekStore()
const openDrafts = useOpenDrafts()
const held = computed(() => openDrafts.value.length > 0)
/** merge 点不了:有面板开着没存,或被并的那个在 pattern 定义里有主动引用 */
const off = computed(() => held.value || sides.value.from.pattern > 0)
const heldTip = computed<Bi | null>(() => openDraftsTip(openDrafts.value))

const EMPTY: MergeSide = { box: 0, attr: 0, marked: 0, blind: 0, pattern: 0 }
const sides = computed(() => (ann.view ? mergeSides(ann.view, props.from, props.into) : { from: EMPTY, into: EMPTY }))
const nameOf = (fid: string) => trimName(ann.state?.features.find(f => f.id === fid)?.name ?? fid)

function apply(): void {
  if (off.value) return
  const from = nameOf(props.from)
  const to = nameOf(props.into)
  ann.applyMerge(props.from, props.into)
  if (sampleNote.draft) sampleNote.discard()
  peek.renamed(from, to)
  emit('done')
}

const BOXES_TIP = bi('box×n · attr×m: boxes drawn as this 特征, and boxes recording it as an attribute (all charts and patterns)',
                     'box×n · attr×m：画成这个特征的框数，和把它记成属性的框数（全部图、全部 pattern）')
const FROM_MARKED_TIP = bi('marked×n: places whose own words mark this 特征 by hand (主动引用; feedback, samples and blind marks '
  + 'of every pattern; ones written in an earlier name count too). After the merge those in feedback and samples change to the '
  + 'name of the other 特征',
                           'marked×n：原话里亲手标了这个特征的处数（主动引用；所有 pattern 的 feedback、sample、盲看标记；写着'
  + '以前名字的也算）。合并后 feedback、sample 里的字换成另一个特征的名字')
const FROM_BLIND_TIP = bi('blind_kept×n: of these, blind marks. They cannot be changed once made, so they keep this name; after '
  + 'the merge they connect to no 特征 (not counted as the other one, no new 特征 made for them) until the merge is split back',
                          'blind_kept×n：其中盲看标记的处数。盲看标记创建后不能改，照原样留着这个名字；合并后它们不接上任何特征'
  + '（不算成另一个，也不为它们另建），拆回合并才接回来')
const INTO_MARKED_TIP = bi('marked×n: places whose own words mark this 特征 by hand (主动引用; feedback, samples and blind marks of '
  + 'every pattern); they stay as they are',
                           'marked×n：原话里亲手标了这个特征的处数（主动引用；所有 pattern 的 feedback、sample、盲看标记）；'
  + '它们不变')
const APPLY_TIP = bi('merge: the first 特征 goes into the second. Its boxes and attributes switch to the second, its 主动引用 in '
  + 'feedback and samples change to the name of the second, and it is removed together with its 定义; the 定义 of the second '
  + 'stays. Saved in one batch; undo is at the top of the chart, unmerge stays below the second on the features page',
                     'merge：把前一个特征并进后一个。它的框和属性改指后一个，feedback、sample 里主动引用它的字换成后一个的名字，'
  + '它连同定义拿掉；后一个的定义不变。一批存完；图上方有 undo，features 页后一个的下面留着 unmerge')
const RENAME_APPLY_TIP = biJoin([bi('this name belongs to another 特征, so the rename is a merge. ',
                                     '这个名字是另一个特征的，改成它就是合并。'), APPLY_TIP])
const FROM_PATTERN_TIP = bi('pattern_definition×n: pattern 定义 that mark this 特征 by hand (主动引用)',
                            'pattern_definition×n：亲手标了这个特征的 pattern 定义（主动引用）的条数')
const PATTERN_OFF_TIP = bi('merge: off for now — a pattern 定义 marks the first 特征 by hand, and merging does not yet change '
  + 'the words in pattern 定义 (a later change will), so that mark would quietly lose its 特征',
                           'merge：暂时点不了——有 pattern 定义亲手标了前一个特征，合并还不换 pattern 定义里的字，并了那一处就'
  + '悄悄没接上（以后的改动会管到 pattern 定义）')
const CANCEL_TIP = bi('do nothing', '不改')
</script>

<style src="./annotationPanel.css"></style>
<style scoped>
.merge-preview { display: flex; flex-direction: column; gap: 3px; padding-top: 3px; border-top: 1px dashed var(--line-strong); }
.merge-preview .ann-row { column-gap: 6px; }
</style>
