<template>
  <div v-if="items.length" class="seen" :data-testid="tid">
    <div v-for="it in items" :key="it.key" class="ann-row" :data-testid="`${tid}-row`" :data-seen="it.seen" :data-text="it.text">
      <span class="ann-sym seen-kind" :title="it.seen ? tipText((pickable ? NAMING_KIND_TIP : SEEN_KIND_TIP)[it.seen]) : undefined"
      >{{ it.seen }}</span>
      <button v-if="pickable" type="button" class="ann-btn word" :data-testid="`${tid}-pick`" :title="tipText(pickTip(it))"
              @click="emit('pick', it)">{{ it.text }}</button>
      <span v-else class="ann-biz" :data-testid="`${tid}-name`" :title="tipText(defTip(it.definition))">{{ it.text }}</span>
      <SeenCounts :item="it" :tid="tid" />
    </div>
  </div>
</template>

<script setup lang="ts">
/**
 * 「看得见已有的」(规格 `.scratch/feature-unification/spec.md` 第 7 节,D6;候选由 annotate/hints.ts 的 seenOf
 * 给):敲的字、选中的字和已有特征同名(same_name)、或含着已有特征的名字(contained)时,一条一条列出那个特征,右边写
 * 它在框里、原话里各用过几处(SeenCounts.vue)。只让用户看见,不替他选、不拦。给框起名、加属性时(pickable)点特征名
 * 才是用它(emit pick),回车照旧用敲的字;原话编辑器里选中一段要标的字时(不 pickable)只是信息。悬停见 seenTips.ts。
 */
import { biJoin, bi, tipText, type Bi } from '../i18n/tipText'
import type { HintItem } from '../annotate/hints'
import SeenCounts from './SeenCounts.vue'
import { defTip, NAMING_KIND_TIP, SEEN_KIND_TIP } from './seenTips'

withDefaults(defineProps<{ items: readonly HintItem[]; tid: string; pickable?: boolean }>(), { pickable: true })
const emit = defineEmits<{ pick: [it: HintItem] }>()

const pickTip = (it: HintItem): Bi => biJoin([defTip(it.definition), '\n', bi('click to use this 特征', '点一下用这个特征')])
</script>

<style src="./annotationPanel.css"></style>
<style scoped>
.seen { display: flex; flex-direction: column; gap: 2px; min-width: 0; }
.seen-kind { min-width: 5.6em; }
</style>
