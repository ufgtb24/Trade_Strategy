<template>
  <button v-if="places.editable" type="button" class="ann-btn" :data-testid="tid" :data-n="places.editable" :disabled="held"
          :title="tipText(heldTip ?? tip)" @click="apply">to current {{ places.editable }}</button>
</template>

<script setup lang="ts">
/**
 * 写着旧名的主动引用一键换成现名(规格 `.scratch/feature-unification/spec.md` 第 6 节「写着旧名的残留主动引用照改名记录认」,
 * D14):侧栏 feedback 页特征组的组头下(components/FeedbackPage.vue)、特征页特征名那一行(components/FeaturesPanel.vue)各一个,
 * 同一个动作(stores/annotation.ts 的 toCurrentName;换哪几处见 annotate/featureRename.ts 的 currentNameOps)。
 * - 只在能换的有几处时显示:`to current n`,n 是 feedback、sample、pattern 定义里写着这个特征旧名的主动引用的处数(一处 = 一条
 *   记录,一个 pattern 的定义算一处;
 *   annotate/featureRename.ts 的 formerPlaces)。盲看标记改不了,不算在 n 里,悬停另写几处;
 * - 点了一批存完,图上方一行 to current … undo 可撤(components/AnnotationNotices.vue);有面板开着没存时点不了(换的是原话,
 *   开着的草稿不跟着换;只有改名会跟着换,stores/openDrafts.ts),悬停写先存或关掉哪一样;选中的样本 note 没改动时存完按
 *   存下的重开。
 */
import { computed } from 'vue'
import { useAnnotationStore } from '../stores/annotation'
import { useSampleNoteStore } from '../stores/sampleNote'
import { openDraftsTip, useOpenDrafts } from '../stores/openDrafts'
import { formerPlaces } from '../annotate/featureRename'
import { bi, tipText, type Bi } from '../i18n/tipText'

const props = defineProps<{ fid: string; tid: string }>()

const ann = useAnnotationStore()
const sampleNote = useSampleNoteStore()
const openDrafts = useOpenDrafts()
const held = computed(() => openDrafts.value.length > 0)
const heldTip = computed<Bi | null>(() => openDraftsTip(openDrafts.value))
const places = computed(() => (ann.view ? formerPlaces(ann.view, props.fid) : { editable: 0, blind: 0 }))
const tip = computed<Bi>(() => {
  const { editable: n, blind: b } = places.value
  return bi(`to current: in ${n} ${n === 1 ? 'place' : 'places'} of feedback, samples and pattern 定义 this 特征 is marked by hand under an `
    + 'earlier name of it (主动引用 written in an old name; they already count as this 特征). Change those words to its current '
    + `name, saved in one batch (undo is at the top of the chart)${b ? `; ${b} in blind marks cannot be changed and keep the old name` : ''}`,
            `to current：feedback、sample、pattern 定义里有 ${n} 处亲手标这个特征时写的是它以前的名字（写着旧名的主动引用，已经算作这个特征）。`
    + `把这些字换成它现在的名字，一批存完（图上方有 undo）${b ? `；盲看标记里还有 ${b} 处，改不了，照原样留着旧名` : ''}`)
})

function apply(): void {
  if (held.value) return
  ann.toCurrentName(props.fid)
  if (sampleNote.draft) sampleNote.discard()
}
</script>

<style src="./annotationPanel.css"></style>
