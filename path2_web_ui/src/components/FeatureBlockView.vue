<template>
  <div class="ann-blk feature-block" data-testid="feature-block" :data-feature="name">
    <div class="ann-row">
      <template v-if="parent">
        <span class="ann-biz" :title="rawTip(ann.definitionOf(parent))">{{ ann.nameOf(parent) }}</span>
        <span class="ann-sym" data-testid="feature-kid-mark" :title="tipText(nestTip(parent))">⊃</span>
      </template>
      <span class="ann-biz" data-testid="feature-name" :title="rawTip(ann.definitionOf(block.feature))">{{ name }}</span>
      <span class="ann-grow" />
      <CountButton :samples="samples" :count-key="inKey" :tip="inTip" />
    </div>
    <CountParts :samples="samples" :count-key="inKey"
                :tips="inTips" />
    <template v-for="w in attrs" :key="w">
      <div class="ann-row attr" data-testid="feature-attr" :data-attr="ann.nameOf(w)">
        <span class="ann-biz" :title="rawTip(ann.definitionOf(w))">{{ ann.nameOf(w) }}</span>
        <span class="ann-grow" />
        <CountButton :samples="samples" :count-key="attrKey(w)"
                   :tip="attrTip(w)" />
      </div>
      <CountParts :samples="samples" :count-key="attrKey(w)"
                  :tips="attrTips(w)" />
    </template>
    <FeatureBlockView v-for="k in block.kids" :key="k.feature" :block="k" :samples="samples" :parent="block.feature" />
  </div>
</template>

<script setup lang="ts">
/**
 * pattern 页 features 区的一块(决策票 15、spec 5.6):
 * - 特征名(用户的词:正常字体、浅灰底),悬停只放定义;右边是 in 计数;
 * - 这个特征的框判过的属性,一个一行:属性名(悬停只放定义)和 true 计数;
 * - 在这个特征的框里当过子框的特征,挂在这一块里面,写成「横盘 ⊃ 缩量」(开口朝着父块,和成员链、
 *   轨标题「缩量 ⊂ 横盘」同一个读向);
 * 每个计数点开后的几排紧跟在它那一行下面。
 */
import { computed } from 'vue'
import { useAnnotationStore } from '../stores/annotation'
import { attrsUsed, type CountKey, type FeatureBlock, type ChartSample } from '../annotate/grouping'
import CountButton from './CountButton.vue'
import CountParts from './CountParts.vue'
import { bi, rawTip, tipText, type Bi } from '../i18n/tipText'

const props = defineProps<{ block: FeatureBlock; samples: readonly ChartSample[]; parent?: string | null }>()
const ann = useAnnotationStore()
const name = computed(() => ann.nameOf(props.block.feature) ?? props.block.feature)
const inKey = computed<CountKey>(() => ({ kind: 'in', feature: props.block.feature }))
const attrs = computed(() => attrsUsed(props.samples, props.block.feature))
const attrKey = (w: string): CountKey => ({ kind: 'attr', feature: props.block.feature, attr: w })
// 计数与 ⊃ 的悬停(两版;特征名是用户的词,两版原样)
const nestTip = (parent: string): Bi => bi(`“${name.value}” boxes nested in “${ann.nameOf(parent)}” boxes`,
                                           `嵌在「${ann.nameOf(parent)}」框里的「${name.value}」框`)
const inTip = computed(() => bi(`has a “${name.value}” box / all samples`, `有「${name.value}」框的 / 全部 sample`))
const inTips = computed(() => ({ in: bi(`has a “${name.value}” box`, `有「${name.value}」框`),
                                 not_in: bi(`has no “${name.value}” box`, `没有「${name.value}」框`) }))
const attrTip = (w: string): Bi => {
  const a = ann.nameOf(w)
  return bi(`“${a}” true on a “${name.value}” box (any one counts) / has a “${name.value}” box`,
            `「${a}」在「${name.value}」框上为 true（有一个就算）/ 有「${name.value}」框`)
}
const attrTips = (w: string) => {
  const a = ann.nameOf(w)
  return { true: bi(`“${a}” true on a “${name.value}” box`, `「${a}」在「${name.value}」框上为 true`),
           false: bi(`“${a}” false, none true`, `「${a}」为 false，没有一个为 true`),
           null: bi(`“${a}” not judged`, `「${a}」没判过`) }
}
</script>

<style src="./annotationPanel.css"></style>
<style scoped>
.feature-block { display: flex; flex-direction: column; gap: 3px; margin: 0; }
.feature-block .feature-block { margin-top: 2px; }
.attr { padding-left: 12px; }
</style>
