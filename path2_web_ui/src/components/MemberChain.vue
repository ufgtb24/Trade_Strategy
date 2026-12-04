<template>
  <div class="chain" :data-testid="tid">
    <template v-for="(it, i) in items" :key="it.kind === 'node' ? it.node.box : `slot-${it.slot.box}`">
      <span v-if="i" class="ann-sym arr">→</span>
      <span v-if="it.kind === 'node'" class="nest">
        <span class="ann-row nw">
          <component :is="editable ? 'button' : 'span'" :type="editable ? 'button' : undefined"
                     class="ann-chip on" data-testid="member-chip" :data-box="it.node.box"
                     :title="tipText(chipTip(it.node.box))"
                     @click="editable && ann.toggleMember(sample.id, it.node.box)">
            <BoxName :box="box(it.node.box)" />
          </component>
          <span v-if="it.dup" class="tag" data-testid="member-dup"
                :title="tipText(dupTip(it.node.box))">dup</span>
        </span>
        <span v-for="k in flat(it.node.kids)" :key="k.box" class="ann-row nw kid" :style="{ paddingLeft: `${k.depth * 10}px` }">
          <span class="ann-sym" :title="tipText(NESTED_TIP)">⊃</span>
          <component :is="editable ? 'button' : 'span'" :type="editable ? 'button' : undefined"
                     class="ann-chip on" data-testid="member-chip" :data-box="k.box"
                     :title="tipText(chipTip(k.box))"
                     @click="editable && ann.toggleMember(sample.id, k.box)">
            <BoxName :box="box(k.box)" />
          </component>
        </span>
      </span>
      <component :is="editable ? 'button' : 'span'" v-else-if="it.slot.reason === UNCLAIMED" :type="editable ? 'button' : undefined"
                 class="ann-chip unclaimed" data-testid="member-slot" :data-box="it.slot.box" :data-reason="it.slot.reason"
                 :title="tipText(unclaimedTip(it.slot.box))"
                 @click="editable && ann.toggleMember(sample.id, it.slot.box)">
        <BoxName :box="box(it.slot.box)" /><span class="ann-take">◂</span>
      </component>
      <span v-else class="ann-chip crosses" data-testid="member-slot" :data-box="it.slot.box" :data-reason="it.slot.reason"
            :title="tipText(crossesTip(it.slot.box))">
        <BoxName :box="box(it.slot.box)" /><span class="ann-take">⇥</span>
      </span>
    </template>
    <span v-if="items.length" class="ann-sym arr">→</span>
    <span class="ann-sym tri" :title="rawTip(sample.judgment)">{{ triOf(sample.judgment) }}</span>
  </div>
</template>

<script setup lang="ts">
/**
 * 样本的成员链:成员框树的顶层框按先后排,被包住的子框竖着挂在下面(前面写 ⊃);空槽按先后插在中间,
 * 末尾是样本的三角。
 * - 成员框:editable 时点一下拿掉(手动点出);
 * - 画了没收的空槽(unclaimed):短虚线、带 ◂,editable 时点一下收进;
 * - 跨过样本日的空槽(crosses_sample_date):灰、带 ⇥,收不进,悬停写明原因;
 * - 顶层同一特征两段:后面挂 dup。
 * editable 为 false 时只显示(框页顶上那条当前样本的成员链)。
 */
import { computed } from 'vue'
import { useAnnotationStore } from '../stores/annotation'
import { UNCLAIMED, type TreeNode } from '../annotate/membership'
import { memberChain, triOf } from '../annotate/samples'
import type { AnnChart, AnnSample } from '../annotate/model'
import BoxName from './BoxName.vue'
import { bi, biJoin, rawTip, tipText, type Bi } from '../i18n/tipText'

const props = defineProps<{ sample: AnnSample; chart: AnnChart; editable: boolean; tid: string }>()
const ann = useAnnotationStore()

const items = computed(() => {
  if (!ann.state || !ann.membership) return []
  const days = ann.daysBySymbol[props.chart.symbol] ?? []
  return memberChain(props.sample, props.chart, ann.state.charts, days, ann.membership.near)
})
const byId = computed(() => new Map(props.chart.boxes.map(b => [b.id, b])))
const box = (id: string) => byId.value.get(id)!
const spanOf = (id: string) => `${box(id).start} – ${box(id).end}`
const nameOf = (id: string) => ann.nameOf(box(id).feature) ?? 'unnamed'

// 各块的悬停:起止日期(数据)+ 一句(两版);特征名是用户的词,两版原样
const NESTED_TIP = bi('nested in the box above', '嵌在上面那个框里')
const CLICK_TO_ADD = bi('; click to add', '；点一下加进来')
function chipTip(id: string): Bi {
  return biJoin([spanOf(id), props.editable ? bi('\nmember box; click to remove', '\nmember box；点一下移出') : null])
}
function dupTip(id: string): Bi {
  const n = nameOf(id)
  return bi(`two “${n}” segments at the top of this sample; if they are two things, rename one`,
            `这个 sample 顶层有两段「${n}」；如果是两样东西，给其中一个改名`)
}
function unclaimedTip(id: string): Bi {
  return biJoin([spanOf(id), bi('\nmaybe drawn but not added', '\n可能画了但没加进来'), props.editable ? CLICK_TO_ADD : null])
}
function crossesTip(id: string): Bi {
  return biJoin([spanOf(id), bi('\ncrosses sample date: this box ends after the sample date, so it cannot be a member box',
                                '\n跨过 sample date：这个框在 sample date 之后才结束，不能当 member box')])
}

/** 子框一层层摊平成竖排,depth 是缩进的层数(1 起)。 */
function flat(kids: TreeNode[], depth = 1): { box: string; depth: number }[] {
  return kids.flatMap(k => [{ box: k.box, depth }, ...flat(k.kids, depth + 1)])
}
</script>

<style src="./annotationPanel.css"></style>
<style scoped>
/* 文字一律黑;块的样式见 annotationPanel.css 的 .ann-chip */
.chain { display: flex; flex-wrap: wrap; align-items: flex-start; gap: 3px 4px; }
.nest { display: inline-flex; flex-direction: column; gap: 2px; }
.nw { flex-wrap: nowrap; }
.arr, .tri { padding-top: 2px; }
.tag {
  font-family: var(--mono); font-size: 11px; color: var(--ink); padding: 0 3px;
  border: 1px solid var(--ink); border-radius: 3px; background: #fff; cursor: help;
}
</style>
