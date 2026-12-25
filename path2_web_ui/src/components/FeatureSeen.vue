<template>
  <div v-if="items.length || reuse" class="seen" :data-testid="tid">
    <div v-for="it in items" :key="it.key" class="ann-row" :data-testid="`${tid}-row`" :data-seen="it.seen" :data-text="it.text">
      <span class="ann-sym seen-kind" :title="it.seen ? tipText(off?.(it) ?? (pickable ? NAMING_KIND_TIP : SEEN_KIND_TIP)[it.seen]) : undefined"
      >{{ it.seen }}</span>
      <button v-if="pickable" type="button" class="ann-btn word" :data-testid="`${tid}-pick`" :disabled="!!off?.(it)"
              :title="tipText(off?.(it) ?? pickTip(it))"
              @click="emit('pick', it)">{{ it.text }}</button>
      <span v-else class="ann-biz" :data-testid="`${tid}-name`" :title="tipText(defTip(it.definition))">{{ it.text }}</span>
      <SeenCounts :item="it" :tid="tid" />
    </div>
    <div v-if="reuse" class="ann-row" :data-testid="`${tid}-reuse`" :data-text="reuse.name" :title="tipText(reuseTip(reuse.places))">
      <span class="ann-sym seen-kind">reused_name</span>
      <span class="ann-biz">{{ reuse.name }}</span>
      <span class="ann-sym reuse-n" :data-testid="`${tid}-reuse-places`">words×{{ reuse.places }}</span>
    </div>
  </div>
</template>

<script setup lang="ts">
/**
 * 「看得见已有的」(规格 `.scratch/feature-unification/spec.md` 第 7 节,D6;候选由 annotate/hints.ts 的 seenOf
 * 给):敲的字、选中的字和已有特征同名(same_name)、或含着已有特征的名字(contained)时,一条一条列出那个特征,右边写
 * 它在框里、原话里各用过几处(SeenCounts.vue)。只让用户看见,不替他选、不拦。给框起名、加属性时(pickable)点特征名
 * 才是用它(emit pick),回车照旧用敲的字;原话编辑器里选中一段要标的字时(不 pickable)只是信息。former_name 是敲的、选中的
 * 字是这个特征以前的名字(它改过名)。悬停见 seenTips.ts。
 * off 给出现在不能用它的原因(加属性时上面已经列着的):那个名字变灰、点不了,悬停写原因。
 * reuse(名字被再用,规格同上第 6 节;annotate/hints.ts 的 reuseOf):敲的、选中的字是别的特征以前叫过、眼下没人叫的名字,
 * 还有主动引用写着它时,最下面一行 `reused_name <名字> words×n`:用它新建一个特征,这 n 处就算到新的上面。只告知、不拦。
 */
import { biJoin, bi, tipText, type Bi } from '../i18n/tipText'
import type { HintItem } from '../annotate/hints'
import SeenCounts from './SeenCounts.vue'
import { defTip, NAMING_KIND_TIP, reuseTip, SEEN_KIND_TIP } from './seenTips'

withDefaults(defineProps<{ items: readonly HintItem[]; tid: string; pickable?: boolean;
  reuse?: { name: string; places: number } | null; off?: ((it: HintItem) => Bi | null) | null }>(),
{ pickable: true, reuse: null, off: null })
const emit = defineEmits<{ pick: [it: HintItem] }>()

const pickTip = (it: HintItem): Bi => biJoin([defTip(it.definition), '\n', bi('click to use this 特征', '点一下用这个特征')])
</script>

<style src="./annotationPanel.css"></style>
<style scoped>
.seen { display: flex; flex-direction: column; gap: 2px; min-width: 0; }
.seen-kind { min-width: 5.6em; }
.reuse-n { margin-left: auto; }
</style>
