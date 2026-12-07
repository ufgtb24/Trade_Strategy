<template>
  <div class="features-panel" data-testid="features-panel">
    <span v-if="!features.length" class="ann-nil">empty</span>
    <div v-else class="ann-hdr">
      <span class="ann-grow" />
      <button type="button" class="ann-btn" data-testid="features-collapse-all" :data-all-collapsed="String(allCollapsed)"
              :title="tipText(allCollapsed ? EXPAND_ALL_TIP : COLLAPSE_ALL_TIP)"
              @click="collapse.setAll('features', '', !allCollapsed)">{{ allCollapsed ? 'expand all' : 'collapse all' }}</button>
    </div>
    <template v-for="seg in segments" :key="seg.key">
      <div class="ann-row seg" data-testid="features-segment" :data-key="seg.key" :title="tipText(SEGMENT_TIPS[seg.key])">
        <span class="ann-sym">{{ SEGMENT_LABELS[seg.key] }}</span><span class="ann-sym">×{{ seg.features.length }}</span>
      </div>
      <div v-for="f in seg.features" :key="f.id" class="ann-blk" :data-testid="`feature-${f.name}`"
           :data-collapsed="String(isCollapsed(f.id))" :data-segment="seg.key">
        <div class="ann-row">
          <button type="button" class="ann-btn tri" data-testid="feature-collapse"
                  :title="tipText(isCollapsed(f.id) ? EXPAND_TIP : COLLAPSE_TIP)"
                  @click="collapse.toggle('features', '', f.id)">{{ isCollapsed(f.id) ? '▸' : '▾' }}</button>
          <template v-if="editing === f.id">
            <input ref="renameInput" v-model="renameDraft" class="ann-input" data-testid="rename-input"
                   spellcheck="false" autocomplete="off"
                   @keydown.enter.prevent="saveRename(f.id)" @keydown.esc.prevent="editing = null" />
            <button type="button" class="ann-btn" @click="saveRename(f.id)">ok</button>
            <span v-if="renameStatus" class="ann-sym status" data-testid="rename-status"
                  :title="tipText(NAME_TAKEN_TIP)">{{ renameStatus }}</span>
          </template>
          <template v-else>
            <b class="ann-biz">{{ f.name }}</b>
            <button type="button" class="ann-btn" data-testid="rename" :title="tipText(RENAME_TIP)" @click="startRename(f)">✎</button>
          </template>
          <select class="ann-btn merge-pick" data-testid="merge-select" :disabled="marked(f.id) > 0"
                  :title="tipText(marked(f.id) ? mergeOffTip(marked(f.id)) : MERGE_PICK_TIP)"
                  :value="pending?.from === f.id ? pending.into : ''" @change="pickMerge(f.id, $event)">
            <option value="">merge</option>
            <option v-for="o in features.filter(x => x.id !== f.id)" :key="o.id" :value="o.id">{{ o.name }}</option>
          </select>
          <button v-if="f.auto_match === false" type="button" class="ann-btn" data-testid="feature-auto-match"
                  :title="tipText(AUTO_MATCH_OFF_TIP)" @click="ann.reopenAutoMatch(f.id)">auto_match: false</button>
          <span v-if="isCollapsed(f.id) && !f.definition" class="ann-sym" data-testid="def-null"
                :title="tipText(DEF_NULL_TIP)">def null</span>
          <span class="ann-grow" />
          <span class="ann-sym" data-testid="usage" :title="tipText(USAGE_TIP)">box×{{ uses.get(f.id)?.box ?? 0 }} · attr×{{ uses.get(f.id)?.attr ?? 0 }}</span>
          <button type="button" class="ann-btn" data-testid="feature-delete" :disabled="!deletable(f.id)"
                  :title="tipText(deleteTip(f.id))" @click="ann.deleteFeature(f.id, mapped)">delete</button>
        </div>
        <!-- 收起只藏不拆:定义写到一半的字还在 -->
        <div v-show="!isCollapsed(f.id)" class="ann-kv def"><DefinitionField :feature="f" /></div>
        <div v-if="pending?.from === f.id && plan" class="ann-row line" data-testid="merge-preview">
          <span class="ann-biz">{{ f.name }}</span><span class="ann-sym">→</span><span class="ann-biz">{{ ann.nameOf(pending.into) }}</span>
          <span class="ann-sym" :title="tipText(PREVIEW_TIP)">box×{{ plan.box }} · attr×{{ plan.attr }}</span>
          <span class="ann-grow" />
          <button type="button" class="ann-btn" data-testid="merge-apply" :title="tipText(APPLY_TIP)" @click="ann.applyMerge(f.id, pending.into)">merge</button>
          <button type="button" class="ann-btn" @click="ann.pendingMerge = null">cancel</button>
        </div>
        <template v-for="(m, i) in ann.merges" :key="`m-${i}`">
          <div v-if="m.into === f.id && !isCollapsed(f.id)" class="ann-row line" :data-testid="`merged-${m.from.name}`">
            <span class="ann-biz">{{ m.from.name }}</span><span class="ann-sym">→</span><span class="ann-biz">{{ f.name }}</span>
            <span class="ann-sym" :title="tipText(MERGED_TIP)">box×{{ m.box }} · attr×{{ m.attr }}</span>
            <span class="ann-grow" />
            <button type="button" class="ann-btn" data-testid="unmerge" :title="tipText(UNMERGE_TIP)" @click="ann.unmerge(i)">unmerge</button>
          </div>
        </template>
      </div>
    </template>
  </div>
</template>

<script setup lang="ts">
/**
 * features 页:整张词表。每个词一块:
 * - ✎ 改名(改一处,所有用到它的框跟着变;和别的词重名不改,报 name_taken);
 * - 列出全部特征,含只有名字的(原话里主动引用了、保存时补建出来的,规格 `.scratch/feature-unification/spec.md` 第 5 节);
 * - merge 选一个目标词,先预览会改多少个框,点 merge 才改;合并后目标词下面一行可以 unmerge(合并记在标注文件里,
 *   刷新、换机器后照样能拆回,直到拆回为止)。原话里有主动引用它的特征(盲看标记里的、写着旧名照名字历史认上的也算,
 *   annotate/featureRecords.ts 的 markedPlaces)自己的 merge 点不了,悬停写明为什么:合并现在只改框,原话里的字还写着
 *   被并掉的名字,从此接不上、也拆不回;它照样能被别的特征选作并进的目标;
 * - 自动匹配关着的特征(`all to text` 关的)名字后面一个 `auto_match: false`,点了重新打开(同名的几条一起开);开着时
 *   不显示;
 * - box×n · attr×m:跨全部图、全部 pattern 的用量;
 * - 按用在哪分三段(annotate/featureRecords.ts 的 featureSegment),每段前一行段名与个数,没有特征的段不显示:
 *   box / attr(有框或属性的)、words(没有框和属性,但有主动引用、定义或对到 node 的)、empty(空着的),段内照词表的先后;
 * - delete:只有空着的特征(没有框、属性、定义、主动引用,也没对到 node;对到 node 看全部 app 的 mapping,
 *   stores/appLink.ts)点得了,删这一条记录,图上方 deleted … undo 可撤(stores/annotation.ts 的 deleteFeature);别的
 *   点不了,悬停写明还用在哪;mapping 还没读到时都点不了;
 * - 定义:还空着时留一格写,写下后点 ✎ 随时能改(见 DefinitionField.vue);
 * - 收起与展开(stores/itemCollapse.ts,记在本浏览器里):每块名字前的小三角收起这一块,只留名字这一行(改名、选 merge
 *   目标照常;选了目标后的预览行照常显示,否则没法确认),定义和已合并的那几行藏起来;定义还空着的收起时写 def null。
 *   页头 collapse all / expand all 一次全收、全展,之后新加的特征跟它走。
 */
import { computed, nextTick, ref } from 'vue'
import { useAnnotationStore } from '../stores/annotation'
import { useItemCollapseStore } from '../stores/itemCollapse'
import { type AnnFeature } from '../annotate/model'
import {
  canDelete, featureSegment, featureUses, mappedApps, type FeatureSegment, type FeatureUses,
} from '../annotate/featureRecords'
import { useAppLinkStore } from '../stores/appLink'
import DefinitionField from './DefinitionField.vue'
import { bi, tipText, type Bi } from '../i18n/tipText'

const NAME_TAKEN_TIP = bi('another 特征 already has this name; use merge to combine them', '已有别的特征叫这个名字；用 merge 把它们合并')
const RENAME_TIP = bi('rename this 特征 in all charts', '在全部图里给这个特征改名')
const MERGE_PICK_TIP = bi('merge this 特征 into another: preview first, then merge', '把这个特征并进另一个：先预览，再 merge')
/** 有主动引用的特征 merge 点不了的悬停(n 是主动引用了它的处数) */
const mergeOffTip = (n: number): Bi => bi(`merge: off for this 特征 for now. In your own words it is marked by hand (主动引用) at ${n} `
  + `${n === 1 ? 'place' : 'places'}; a merge now only changes boxes, so those words would keep the old name, no longer `
  + 'connect to any 特征 and could not be split back. It comes back when merging can change those words too (ticket 16). '
  + 'Other 特征 can still be merged into this one',
                                          `merge：这个特征暂时不能并进别的。原话里有 ${n} 处亲手把字标成了它（主动引用）；`
  + '合并现在只改框，那几处的字还写着被并掉的名字，从此接不上任何特征，也拆不回。要连原话里的引用一起换，'
  + '等带引用的合并做好（票 16）再开。别的特征照样能并进它')
const AUTO_MATCH_OFF_TIP = bi('auto_match: false — words equal to the name of this 特征 count only where you marked them by '
  + 'hand. Click to turn its 自动匹配 back on: such words count again without marking',
                              'auto_match: false：和这个特征名字一样的字，只有你亲手标的才算。点一下重新打开自动匹配：没标的同样的字'
  + '又照算')
const USAGE_TIP = bi('boxes using it as feature / as attr (judged true or false); across all charts and patterns',
                     '用到它的框，as feature / as attr（判了 true 或 false 的）；跨全部图和全部 pattern')
const PREVIEW_TIP = bi('boxes that will change: as feature / as attr', '会改动的框：as feature / as attr')
const APPLY_TIP = bi('apply everywhere; unmerge to undo', '在所有地方生效；unmerge 可撤回')
const MERGED_TIP = bi('boxes changed by the merge: as feature / as attr', '这次 merge 改动的框：as feature / as attr')
const UNMERGE_TIP = bi('split back: the merged 特征 returns and the changed boxes revert', '拆回去：被并掉的那个特征回来，改过的框复原')

const EXPAND_TIP = bi('expand: show the 定义 and the merges of this 特征', '展开：显示这个特征的定义和 merge 记录')
const COLLAPSE_TIP = bi('collapse: keep only the name row of this 特征 (remembered in this browser)',
                        '收起：只留这个特征名字的这一行（记在这个浏览器里）')
const COLLAPSE_ALL_TIP = bi('collapse all: collapse every 特征 on this page; ones added later start collapsed too',
                            'collapse all：把这一页的每个特征都收起；以后新加的也先收起')
const EXPAND_ALL_TIP = bi('expand all: expand every 特征 on this page; ones added later start expanded too',
                          'expand all：把这一页的每个特征都展开；以后新加的也先展开')
const DEF_NULL_TIP = bi('def null: this 特征 has no 定义 yet', 'def null：这个特征还没写定义')

const SEGMENT_LABELS: Record<FeatureSegment, string> = { box_attr: 'box / attr', words: 'words', empty: 'empty' }
const SEGMENT_TIPS: Record<FeatureSegment, Bi> = {
  box_attr: bi('box / attr: 特征 drawn as a box or recorded as an attr on a box', 'box / attr：画成了框，或记成了框上属性的特征'),
  words: bi('words: 特征 on no box, but still used: marked by hand in your words (主动引用), with a 定义, or written in the '
    + 'mapping of an app', 'words：没在框上，但还用着的特征：原话里亲手标过（主动引用）、写了定义，或写进了某个 app 的 mapping'),
  empty: bi('empty: 特征 with no box, attr, 定义 or 主动引用, and in no mapping; only these can be deleted. Words equal to the '
    + 'name that are not marked (自动匹配) do not keep a 特征 here',
            'empty：没有框、属性、定义、主动引用，也没写进 mapping 的特征；只有它们能删。没标、和名字一样的字（自动匹配）'
    + '不算用着'),
}
const DELETE_TIP = bi('delete: remove this 特征 (nothing uses it); undo is at the top of the chart. Words equal to its name '
  + 'that are not marked (自动匹配) no longer count',
                      'delete：删掉这个特征（没有地方用它）；图上方可以 undo。没标、和它名字一样的字（自动匹配）之后不再算')
const DELETE_NO_MAPPING_TIP = bi('delete: off — the mappings are not read yet, so it is unknown whether an app uses this 特征',
                                 'delete：点不了——mapping 还没读到，不知道有没有 app 用到这个特征')

const ann = useAnnotationStore()
const collapse = useItemCollapseStore()
const appLink = useAppLinkStore()
const features = computed(() => ann.state?.features ?? [])
/** 对到 node 的 app 名(全部 app 的 mapping;还没读到为 null) */
const mapped = computed(() => mappedApps(appLink.mappings))
/** 每个特征用在哪(框、属性、定义、主动引用、对到 node) */
const uses = computed(() => (ann.view ? featureUses(ann.view, mapped.value) : new Map<string, FeatureUses>()))
/** 三段,段内照词表的先后;没有特征的段不列 */
const segments = computed(() => (['box_attr', 'words', 'empty'] as const)
  .map(key => ({ key, features: features.value.filter(f => uses.value.has(f.id) && featureSegment(uses.value.get(f.id)!) === key) }))
  .filter(s => s.features.length))
const deletable = (fid: string) => { const u = uses.value.get(fid); return !!u && canDelete(u) }
/** delete 的悬停:能删的写会怎样;点不了的写还用在哪(mapping 还没读到时写这个) */
function deleteTip(fid: string): Bi | null {
  const u = uses.value.get(fid)
  if (!u) return null
  if (canDelete(u)) return DELETE_TIP
  if (featureSegment(u) === 'empty') return DELETE_NO_MAPPING_TIP
  const en: string[] = [], zh: string[] = []
  if (u.box) { en.push(`box×${u.box}`); zh.push(`box×${u.box}`) }
  if (u.attr) { en.push(`attr×${u.attr}`); zh.push(`attr×${u.attr}`) }
  if (u.marked) { en.push(`主动引用 at ${u.marked} ${u.marked === 1 ? 'place' : 'places'}`); zh.push(`${u.marked} 处主动引用`) }
  if (u.definition) { en.push('a 定义'); zh.push('定义') }
  if (u.mapped?.length) { en.push(`the mapping of ${u.mapped.join(', ')}`); zh.push(`${u.mapped.join('、')} 的 mapping`) }
  return bi(`delete: off — only an empty 特征 can be deleted; this one is still used by: ${en.join(', ')}`,
            `delete：点不了——只有空着的特征能删；它还用在：${zh.join('、')}`)
}
/** 每个特征被主动引用的处数(merge 看它) */
const marked = (fid: string) => uses.value.get(fid)?.marked ?? 0
const pending = computed(() => ann.pendingMerge)
const plan = computed(() => (pending.value ? ann.previewMerge(pending.value.from, pending.value.into) : null))
const isCollapsed = (fid: string) => collapse.isCollapsed('features', '', fid)
/** 这一页的特征是不是都收起了(页头按钮写 expand all 还是 collapse all) */
const allCollapsed = computed(() => features.value.every(f => isCollapsed(f.id)))

const editing = ref<string | null>(null)
const renameDraft = ref('')
const renameStatus = ref<'name_taken' | null>(null)
const renameInput = ref<HTMLInputElement[] | null>(null)

async function startRename(f: AnnFeature) {
  editing.value = f.id
  renameDraft.value = f.name
  renameStatus.value = null
  await nextTick()
  renameInput.value?.[0]?.focus()
}

function saveRename(fid: string) {
  const r = ann.renameFeature(fid, renameDraft.value)
  if (r === 'name_taken') { renameStatus.value = 'name_taken'; return }
  editing.value = null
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
.def { margin-top: 4px; }
.line { margin-top: 4px; }
.seg { margin: 4px 0 4px; }
.status { padding: 0 4px; border: 1px solid var(--ink); border-radius: 3px; }
</style>
