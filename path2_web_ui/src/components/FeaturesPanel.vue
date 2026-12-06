<template>
  <div class="features-panel" data-testid="features-panel">
    <span v-if="!features.length" class="ann-nil">empty</span>
    <div v-else class="ann-hdr">
      <span class="ann-grow" />
      <button type="button" class="ann-btn" data-testid="features-collapse-all" :data-all-collapsed="String(allCollapsed)"
              :title="tipText(allCollapsed ? EXPAND_ALL_TIP : COLLAPSE_ALL_TIP)"
              @click="collapse.setAll('features', '', !allCollapsed)">{{ allCollapsed ? 'expand all' : 'collapse all' }}</button>
    </div>
    <div v-for="f in features" :key="f.id" class="ann-blk" :data-testid="`feature-${f.name}`"
         :data-collapsed="String(isCollapsed(f.id))">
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
        <select class="ann-btn merge-pick" data-testid="merge-select" :title="tipText(MERGE_PICK_TIP)"
                :value="pending?.from === f.id ? pending.into : ''" @change="pickMerge(f.id, $event)">
          <option value="">merge</option>
          <option v-for="o in features.filter(x => x.id !== f.id)" :key="o.id" :value="o.id">{{ o.name }}</option>
        </select>
        <span v-if="isCollapsed(f.id) && !f.definition" class="ann-sym" data-testid="def-null"
              :title="tipText(DEF_NULL_TIP)">def null</span>
        <span class="ann-grow" />
        <span class="ann-sym" data-testid="usage" :title="tipText(USAGE_TIP)">box×{{ usage.get(f.id)?.box ?? 0 }} · attr×{{ usage.get(f.id)?.attr ?? 0 }}</span>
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
  </div>
</template>

<script setup lang="ts">
/**
 * features 页:整张词表。每个词一块:
 * - ✎ 改名(改一处,所有用到它的框跟着变;和别的词重名不改,报 name_taken);
 * - merge 选一个目标词,先预览会改多少个框,点 merge 才改;合并后目标词下面一行可以 unmerge(合并记在标注文件里,
 *   刷新、换机器后照样能拆回,直到拆回为止);
 * - box×n · attr×m:跨全部图、全部 pattern 的用量;
 * - 定义:还空着时留一格写,写下后点 ✎ 随时能改(见 DefinitionField.vue);
 * - 收起与展开(stores/itemCollapse.ts,记在本浏览器里):每块名字前的小三角收起这一块,只留名字这一行(改名、选 merge
 *   目标照常;选了目标后的预览行照常显示,否则没法确认),定义和已合并的那几行藏起来;定义还空着的收起时写 def null。
 *   页头 collapse all / expand all 一次全收、全展,之后新加的特征跟它走。
 */
import { computed, nextTick, ref } from 'vue'
import { useAnnotationStore } from '../stores/annotation'
import { useItemCollapseStore } from '../stores/itemCollapse'
import { featureUsage, type AnnFeature } from '../annotate/model'
import DefinitionField from './DefinitionField.vue'
import { bi, tipText } from '../i18n/tipText'

const NAME_TAKEN_TIP = bi('another 特征 already has this name; use merge to combine them', '已有别的特征叫这个名字；用 merge 把它们合并')
const RENAME_TIP = bi('rename this 特征 in all charts', '在全部图里给这个特征改名')
const MERGE_PICK_TIP = bi('merge this 特征 into another: preview first, then merge', '把这个特征并进另一个：先预览，再 merge')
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

const ann = useAnnotationStore()
const collapse = useItemCollapseStore()
const features = computed(() => ann.state?.features ?? [])
const usage = computed(() => (ann.state ? featureUsage(ann.state) : new Map()))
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
.status { padding: 0 4px; border: 1px solid var(--ink); border-radius: 3px; }
</style>
