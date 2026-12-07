<template>
  <span class="seen-counts">
    <span class="ann-sym" :data-testid="`${tid}-boxes`" :title="tipText(BOX_TIP)">box×{{ item.box }} · attr×{{ item.attr }}</span>
    <span class="ann-sym">·</span>
    <span class="ann-sym" :data-testid="`${tid}-words`" :title="tipText(WORDS_TIP)">words×{{ item.places }}</span>
  </span>
</template>

<script setup lang="ts">
/**
 * 看得见已有的一条右边的两个数(规格 `.scratch/feature-unification/spec.md` D6):框里(`box×n · attr×m`,同特征页,跨全部
 * 图与 pattern)、原话里(`words×n`,认引用的规则数的处数)。原话编辑器的提示列表与 FeatureSeen.vue 共用;testid 是
 * `<tid>-boxes`、`<tid>-words`。
 */
import { bi, tipText } from '../i18n/tipText'
import type { HintItem } from '../annotate/hints'

defineProps<{ item: HintItem; tid: string }>()

const BOX_TIP = bi('box×n · attr×m: boxes drawn as this 特征, and boxes recording it as an attribute (all charts and patterns)',
  'box×n · attr×m：画成这个特征的框数，和把它记成属性的框数（全部图、全部 pattern）')
const WORDS_TIP = bi('words×n: places whose own words have a 引用 of this 特征 (主动引用 or 自动匹配; feedback, blind marks and '
  + 'samples of every pattern)',
  'words×n：原话里引用了这个特征的处数（主动引用和自动匹配都算；所有 pattern 的 feedback、盲看标记和 sample）')
</script>

<style src="./annotationPanel.css"></style>
<style scoped>
/* 窄的时候整组折到下一行、靠右 */
.seen-counts { display: inline-flex; gap: 4px; margin-left: auto; white-space: nowrap; }
</style>
