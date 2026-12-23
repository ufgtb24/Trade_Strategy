<template>
  <div ref="root" class="features-panel" data-testid="features-panel">
    <FeatureNew @created="reveal" />
    <span v-if="!features.length" class="ann-nil">empty</span>
    <div v-else class="ann-hdr">
      <span class="ann-grow" />
      <button type="button" class="ann-btn" data-testid="features-collapse-all" :data-all-collapsed="String(allCollapsed)"
              :title="tipText(allCollapsed ? EXPAND_ALL_TIP : COLLAPSE_ALL_TIP)"
              @click="collapse.setAll('features', '', !allCollapsed)">{{ allCollapsed ? 'expand all' : 'collapse all' }}</button>
    </div>
    <template v-for="seg in segments" :key="seg.key">
      <div class="ann-row seg" data-testid="features-segment" :data-key="seg.key" :title="tipText(seg.tip)">
        <span class="ann-sym">{{ seg.label }}</span><span class="ann-sym">×{{ seg.features.length }}</span>
      </div>
      <div v-for="f in seg.features" :key="f.id" class="ann-blk" :data-testid="`feature-${f.name}`" :data-fid="f.id"
           :data-collapsed="String(isCollapsed(f.id))" :data-segment="seg.key">
        <!-- 名字加定义的那一块(FeatureNameDef.vue):名字、rename(在名字下面开改名的确认)、定义;收起只藏定义不拆,写到
             一半的字还在 -->
        <FeatureNameDef :name="f.name" :feature="f" rename-by="id" :def-hidden="isCollapsed(f.id)" name-tid="feature-name">
          <template #lead>
            <button type="button" class="ann-btn tri" data-testid="feature-collapse"
                    :title="tipText(isCollapsed(f.id) ? EXPAND_TIP : COLLAPSE_TIP)"
                    @click="collapse.toggle('features', '', f.id)">{{ isCollapsed(f.id) ? '▸' : '▾' }}</button>
          </template>
          <select class="ann-btn merge-pick" data-testid="merge-select" :title="tipText(MERGE_PICK_TIP)"
                  :value="pending?.from === f.id ? pending.into : ''" @change="pickMerge(f.id, $event)">
            <option value="">merge</option>
            <option v-for="o in features.filter(x => x.id !== f.id)" :key="o.id" :value="o.id">{{ o.name }}</option>
          </select>
          <ToCurrentName :fid="f.id" tid="feature-to-current" />
          <button v-if="f.auto_match === false" type="button" class="ann-btn" data-testid="feature-auto-match"
                  :title="tipText(AUTO_MATCH_OFF_TIP)" @click="ann.reopenAutoMatch(f.id)">auto_match: false</button>
          <span v-if="isCollapsed(f.id) && !f.definition" class="ann-sym" data-testid="def-null"
                :title="tipText(DEF_NULL_TIP)">def null</span>
          <span class="ann-grow" />
          <button v-if="seg.key === 'empty'" type="button" class="ann-btn" data-testid="feature-delete"
                  :disabled="!deletable(f.id)" :title="tipText(deletable(f.id) ? DELETE_TIP : DELETE_NO_MAPPING_TIP)"
                  @click="ann.deleteFeature(f.id, mapped)">delete</button>
          <span v-else class="ann-sym" data-testid="usage" :title="tipText(USAGE_TIP)">box×{{ uses.get(f.id)?.box ?? 0 }} · attr×{{ uses.get(f.id)?.attr ?? 0 }}</span>
        </FeatureNameDef>
        <!-- 合并的预览(同改名时打了已有名字开的那一块) -->
        <MergePreview v-if="pending?.from === f.id" :from="f.id" :into="pending.into" class="line"
                      @done="ann.pendingMerge = null" @cancel="ann.pendingMerge = null" />
        <template v-for="(m, i) in ann.merges" :key="`m-${i}`">
          <div v-if="m.into === f.id && !isCollapsed(f.id)" class="ann-row line" :data-testid="`merged-${m.from.name}`">
            <span class="ann-biz">{{ m.from.name }}</span><span class="ann-sym">→</span><span class="ann-biz">{{ f.name }}</span>
            <span class="ann-sym" :title="tipText(MERGED_TIP)">box×{{ m.box }} · attr×{{ m.attr }}</span>
            <span class="ann-sym" data-testid="merged-places" :title="tipText(MERGED_PLACES_TIP)">places {{ m.places.length }}</span>
            <span class="ann-grow" />
            <button type="button" class="ann-btn" data-testid="unmerge" :disabled="unmergeOff(m) !== null"
                    :title="tipText(unmergeOff(m) ?? UNMERGE_TIP)" @click="unmergeAt(i, m)">unmerge</button>
          </div>
        </template>
      </div>
    </template>
  </div>
</template>

<script setup lang="ts">
/**
 * features 页:整张词表。每个词一块,名字、改名、定义是名字加定义的那一块(components/FeatureNameDef.vue,和框面板、
 * 原话里 `def` 打开的定义面板同一块;规格 `.scratch/feature-edit-complete/spec.md` 第二节):
 * - `rename` 改名(规格 `.scratch/feature-unification/spec.md` 第 6 节):在名字下面开改名的确认(components/FeatureRename.vue,
 *   和侧栏 feedback 页特征组组头的 `rename` 同一个):先报会换几处原话里的主动引用、另有几处没标的旧名改后不再算,
 *   确认后同一批改特征记录的名字(框和属性跟着显示新名)和原话里主动引用它的字,可撤;和别的特征重名不改,报 name_taken;
 *   再点 `rename` 收起;作答面板开着时也能改(开着的草稿跟着换),`rename` 带 data-feedback-keep,点它面板不关;
 * - 最上面一行新建(./FeatureNew.vue):填名字就建;建好后它那一块展开、滚进来,光标放进定义那一格;
 * - 列出全部特征,含只有名字的(原话里主动引用了、保存时补建出来的,规格 `.scratch/feature-unification/spec.md` 第 5 节);
 * - merge 选一个目标,在下面开合并的预览(components/MergePreview.vue,同改名时打了已有名字开的那一块:两边各几个框、
 *   属性、主动引用),点 merge 才并(框、属性改指目标,原话里主动引用它的字换成目标的名字,它连同定义拿掉;
 *   规格 `.scratch/feature-unification/spec.md` 第 6 节)。合并后目标下面一行可以 unmerge(合并记在标注文件里,刷新、换机器
 *   后照样能拆回,直到拆回为止;框和原话里换掉的字一起改回,annotate/featureMerge.ts),marked×n 是那次换了字的处数;
 *   有面板开着没存、或被并的那个原来的名字已被别的特征叫着时 unmerge 点不了,悬停写明;
 * - feedback、sample、pattern 定义里有写着这个特征旧名的主动引用时(它改过名),名字后面一个 `to current n`(components/ToCurrentName.vue,
 *   同侧栏特征组组头下的那个),点了把这些字换成现名,可撤;
 * - 自动匹配关着的特征(`all to text` 关的)名字后面一个 `auto_match: false`,点了重新打开(同名的几条一起开);开着时
 *   不显示;
 * - box×n · attr×m:跨全部图、全部 pattern 的用量(empty 段的都是 0,那里换成 delete);
 * - 按用在哪分三段(annotate/featureRecords.ts 的 featureSegment),每段前一行段名与个数(悬停写这一段收什么),没有特征
 *   的段不显示:box / attr(有框或属性的)、words(没有框和属性,但有主动引用、定义或对到 node 的)、empty(空着的),
 *   段内照词表的先后;
 * - delete:只在 empty 段(没有框、属性、定义、主动引用,也没对到 node;对到 node 看全部 app 的 mapping,
 *   stores/appLink.ts),删这一条记录,页头撤销那一行 deleted … undo 可撤(stores/annotation.ts 的 deleteFeature);mapping 还没
 *   读到或有一个读不出时点不了,悬停写明。别的段没有 delete,为什么不空看段名的悬停;
 * - 定义:还空着时留一格写,写下后点 ✎ 随时能改(见 DefinitionField.vue);✎ 只管改定义;
 * - 收起与展开(stores/itemCollapse.ts,记在本浏览器里):每块名字前的小三角收起这一块,只留名字这一行(改名、选 merge
 *   目标照常;选了目标后的预览行照常显示,否则没法确认),定义和已合并的那几行藏起来;定义还空着的收起时写 def null。
 *   页头 collapse all / expand all 一次全收、全展,之后新加的特征跟它走。
 */
import { computed, nextTick, ref } from 'vue'
import { useAnnotationStore } from '../stores/annotation'
import { useItemCollapseStore } from '../stores/itemCollapse'
import { canDelete, featureSegment, mappedFeatures, usedBy, type FeatureSegment, type UsedBy } from '../annotate/featureRecords'
import { useAppLinkStore } from '../stores/appLink'
import FeatureNameDef from './FeatureNameDef.vue'
import FeatureNew from './FeatureNew.vue'
import MergePreview from './MergePreview.vue'
import ToCurrentName from './ToCurrentName.vue'
import { unmergeBlocked, type MergeRecord } from '../annotate/featureMerge'
import { openDraftsTip, useOpenDrafts } from '../stores/openDrafts'
import { useSampleNoteStore } from '../stores/sampleNote'
import { bi, tipText, type Bi } from '../i18n/tipText'

const MERGE_PICK_TIP = bi('merge this 特征 into another: preview first, then merge', '把这个特征并进另一个：先预览，再 merge')
const AUTO_MATCH_OFF_TIP = bi('auto_match: false — words equal to the name of this 特征 count only where you marked them by '
  + 'hand. Click to turn its 自动匹配 back on: such words count again without marking',
                              'auto_match: false：和这个特征名字一样的字，只有你亲手标的才算。点一下重新打开自动匹配：没标的同样的字'
  + '又照算')
const USAGE_TIP = bi('boxes using it as feature / as attr (judged true or false); across all charts and patterns',
                     '用到它的框，as feature / as attr（判了 true 或 false 的）；跨全部图和全部 pattern')
const MERGED_TIP = bi('boxes changed by the merge: as feature / as attr', '这次 merge 改动的框：as feature / as attr')
const MERGED_PLACES_TIP = bi('places n: places (feedback, samples and pattern 定义) whose 主动引用 changed to this name in the '
  + 'merge', 'places n：这次 merge 里主动引用的字换成这个名字的处数（feedback、sample 与 pattern 定义）')
const UNMERGE_TIP = bi('split back: the merged 特征 returns with its 定义, the changed boxes revert, and the 主动引用 changed in '
  + 'the merge get their old words back (lines edited since then are left as they are)',
                       '拆回去：被并掉的那个特征连同定义回来，改过的框复原，合并时换掉的主动引用换回原来的字（之后又改过的行不动）')
const UNMERGE_TAKEN_TIP = bi('unmerge: off — another 特征 now has the name of the merged one; splitting back would make two 特征 '
  + 'with the same name', 'unmerge：点不了——现在已有别的特征叫被并掉的那个名字，拆回去就有两个同名的特征')

const EXPAND_TIP = bi('expand: show the 定义 and the merges of this 特征', '展开：显示这个特征的定义和 merge 记录')
const COLLAPSE_TIP = bi('collapse: keep only the name row of this 特征 (remembered in this browser)',
                        '收起：只留这个特征名字的这一行（记在这个浏览器里）')
const COLLAPSE_ALL_TIP = bi('collapse all: collapse every 特征 on this page; ones added later start collapsed too',
                            'collapse all：把这一页的每个特征都收起；以后新加的也先收起')
const EXPAND_ALL_TIP = bi('expand all: expand every 特征 on this page; ones added later start expanded too',
                          'expand all：把这一页的每个特征都展开；以后新加的也先展开')
const DEF_NULL_TIP = bi('def null: this 特征 has no 定义 yet', 'def null：这个特征还没写定义')

/** 特征页的三段,按排的先后:段名与悬停 */
const SEGMENTS: { key: FeatureSegment; label: string; tip: Bi }[] = [
  { key: 'box_attr', label: 'box / attr',
    tip: bi('box / attr: 特征 drawn as a box or recorded as an attribute on a box', 'box / attr：画成了框，或记成了框上属性的特征') },
  { key: 'words', label: 'words',
    tip: bi('words: 特征 on no box, but still used: marked by hand in your own words (主动引用), with a 定义, or written in the '
      + 'mapping of an app', 'words：没在框上，但还用着的特征：原话里亲手标过（主动引用）、写了定义，或写进了某个 app 的 mapping') },
  { key: 'empty', label: 'empty',
    tip: bi('empty: 特征 with no box, attribute, 定义 or 主动引用, and in no mapping; only these can be deleted. Words equal to '
      + 'the name that are not marked (自动匹配, as in the note of a question) do not keep a 特征 here',
            'empty：没有框、属性、定义、主动引用，也没写进 mapping 的特征；只有它们能删。没标、和名字一样的字（自动匹配，如答题的 note 里写到的）'
      + '不算用着') },
]
const DELETE_TIP = bi('delete: remove this 特征 (nothing uses it); undo is in the page header. Words equal to its name '
  + 'that are not marked (自动匹配) no longer count',
                      'delete：删掉这个特征（没有地方用它）；页头有 undo。没标、和它名字一样的字（自动匹配）之后不再算')
const DELETE_NO_MAPPING_TIP = bi('delete: off — the mappings are not read yet (or one of them cannot be read), so it is unknown '
  + 'whether an app uses this 特征',
                                 'delete：点不了——mapping 还没读到（或有一个读不出），不知道有没有 app 用到这个特征')

const ann = useAnnotationStore()
const collapse = useItemCollapseStore()
const appLink = useAppLinkStore()
const features = computed(() => ann.state?.features ?? [])
/** 全部 app 的 mapping 里写了的特征编号(说不清时为 null) */
const mapped = computed(() => mappedFeatures(appLink.mappings))
/** 每个特征被什么用着(框、属性、定义、主动引用、对到 node) */
const uses = computed(() => (ann.view ? usedBy(ann.view, mapped.value) : new Map<string, UsedBy>()))
/** 三段,段内照词表的先后;没有特征的段不列 */
const segments = computed(() => SEGMENTS
  .map(seg => ({ ...seg, features: features.value.filter(f => uses.value.has(f.id) && featureSegment(uses.value.get(f.id)!) === seg.key) }))
  .filter(s => s.features.length))
/** 能不能删(empty 段里 mapping 还没读到的删不了) */
const deletable = (fid: string) => { const u = uses.value.get(fid); return !!u && canDelete(u) }
const pending = computed(() => ann.pendingMerge)
const openDrafts = useOpenDrafts()
const sampleNote = useSampleNoteStore()
/** 拆回第 i 条合并;选中的样本 note 没改动时按存下的重开(草稿跟上换回的原话) */
function unmergeAt(i: number, m: MergeRecord): void {
  if (unmergeOff(m)) return
  ann.unmerge(i)
  if (sampleNote.draft) sampleNote.discard()
}
/** 一条还能拆回的合并点不了的原因(悬停);点得了为 null */
function unmergeOff(m: MergeRecord): Bi | null {
  if (ann.state && unmergeBlocked(ann.state, m)) return UNMERGE_TAKEN_TIP
  return openDraftsTip(openDrafts.value)
}
const isCollapsed = (fid: string) => collapse.isCollapsed('features', '', fid)
/** 这一页的特征是不是都收起了(页头按钮写 expand all 还是 collapse all) */
const allCollapsed = computed(() => features.value.every(f => isCollapsed(f.id)))

const root = ref<HTMLElement | null>(null)
/** 刚建好的那一块:展开、滚进来,光标放进定义那一格。 */
async function reveal(fid: string): Promise<void> {
  if (isCollapsed(fid)) collapse.toggle('features', '', fid)
  await nextTick()
  const block = [...root.value?.querySelectorAll<HTMLElement>('.ann-blk') ?? []].find(x => x.dataset.fid === fid)
  block?.scrollIntoView?.({ block: 'nearest' })
  block?.querySelector<HTMLTextAreaElement>('[data-testid="definition-input"]')?.focus({ preventScroll: true })
}

function pickMerge(from: string, e: Event) {
  const into = (e.target as HTMLSelectElement).value
  ann.pendingMerge = into ? { from, into } : null
}
</script>

<style src="./annotationPanel.css"></style>
<style scoped>
.features-panel { display: flex; flex-direction: column; }
.merge-pick { padding: 0 2px; }
.tri { padding: 0 3px; }
.line { margin-top: 4px; }
.seg { margin: 4px 0 4px; }
</style>
