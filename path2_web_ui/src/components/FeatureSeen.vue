<template>
  <div v-if="items.length" class="seen" :data-testid="tid">
    <div v-for="it in items" :key="it.key" class="ann-row" :data-testid="`${tid}-row`" :data-seen="it.seen" :data-text="it.text">
      <span class="ann-sym seen-kind" :title="tipText(KIND_TIP[it.seen ?? 'same_name'])">{{ it.seen }}</span>
      <button v-if="pickable" type="button" class="ann-btn word" :data-testid="`${tid}-pick`" :title="tipText(pickTip(it))"
              @click="emit('pick', it)">{{ it.text }}</button>
      <span v-else class="ann-biz" :data-testid="`${tid}-name`" :title="tipText(glossTip(it))">{{ it.text }}</span>
      <span class="counts">
        <span class="ann-sym" :data-testid="`${tid}-boxes`" :title="tipText(SEEN_BOX_TIP)">box×{{ it.box }} · attr×{{ it.attr }}</span>
        <span class="ann-sym">·</span>
        <span class="ann-sym" :data-testid="`${tid}-words`" :title="tipText(SEEN_WORDS_TIP)">words×{{ it.places }}</span>
      </span>
    </div>
  </div>
</template>

<script lang="ts">
import { bi } from '../i18n/tipText'

/** 看得见已有的那几条右边两个数的悬停(原话编辑器的提示列表里同样用) */
export const SEEN_BOX_TIP = bi('box×n · attr×m: boxes drawn as this 特征, and boxes recording it as an attribute (all charts and patterns)',
  'box×n · attr×m：画成这个特征的框数，和把它记成属性的框数（全部图、全部 pattern）')
export const SEEN_WORDS_TIP = bi('words×n: places whose own words have a 引用 of this 特征 (主动引用 or 自动匹配; feedback, blind '
  + 'marks and samples of every pattern)',
  'words×n：原话里引用了这个特征的处数（主动引用和自动匹配都算；所有 pattern 的 feedback、盲看标记和 sample）')
</script>

<script setup lang="ts">
/**
 * 「看得见已有的」(规格 `.scratch/feature-unification/spec.md` 第 7 节,D6;候选由 annotate/hints.ts 的 seenOf
 * 给):敲的字、选中的字和已有特征同名(same_name)、或含着已有特征的名字(contained)时,一条一条列出那个特征,右边写
 * 它在框里、原话里各用过几处。只让用户看见,不替他选、不拦。给框起名、加属性时(pickable)点特征名才是用它
 * (emit pick),回车照旧用敲的字;原话编辑器里选中一段要标的字时(不 pickable)只是信息。
 */
import { biJoin, tipText, type Bi } from '../i18n/tipText'
import type { HintItem } from '../annotate/hints'

withDefaults(defineProps<{ items: readonly HintItem[]; tid: string; pickable?: boolean }>(), { pickable: true })
const emit = defineEmits<{ pick: [it: HintItem] }>()

const KIND_TIP: Record<'same_name' | 'contained', Bi> = {
  same_name: bi('same_name: a 特征 with this very name already exists; using this name uses it (same name, same 特征)',
                'same_name：已经有叫这个名字的特征；用这个名字就是用它（同名就是同一个特征）'),
  contained: bi('contained: these words contain the name of this existing 特征. A different name is a different 特征',
                'contained：这几个字里含着这个已有特征的名字。名字不同就是另一个特征'),
}
const glossTip = (it: HintItem): Bi =>
  (it.definition?.trim() ? bi(`definition: ${it.definition}`, `definition：${it.definition}`) : bi('no 定义 yet', '还没有定义'))
const pickTip = (it: HintItem): Bi => biJoin([glossTip(it), '\n', bi('click to use this 特征', '点一下用这个特征')])
</script>

<style src="./annotationPanel.css"></style>
<style scoped>
.seen { display: flex; flex-direction: column; gap: 2px; min-width: 0; }
.seen-kind { min-width: 5.6em; }
.counts { display: inline-flex; gap: 4px; margin-left: auto; white-space: nowrap; }
</style>
