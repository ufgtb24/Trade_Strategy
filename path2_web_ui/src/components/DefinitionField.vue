<template>
  <span class="ann-k" :title="tipText(TIP)">definition</span>
  <textarea v-if="editing || !feature.definition" ref="area" v-model="draft" class="ann-area def-area"
            data-testid="definition-input" rows="2" :placeholder="PLACEHOLDER" :title="tipText(TIP)"
            @input="fit" @keydown.esc.prevent="cancel" @blur="save" />
  <div v-else class="def-view">
    <div class="ann-biz def-text" data-testid="definition-text">{{ feature.definition }}</div>
    <button type="button" class="ann-btn" data-testid="definition-edit" :title="tipText(EDIT_TIP)" @click="startEdit">✎</button>
  </div>
</template>

<script setup lang="ts">
/**
 * 一个特征的定义(放在 .ann-kv 两列网格里,占一行),selection 页和 features 页共用。
 * - 还空着时留一格写;写下后照原样显示(多行、出处与「会话加」那几行都原样),点 ✎ 改。
 * - 格里 Enter 换行;离开就存(和原来一样的不存,清空就拿掉定义);Esc 放弃这次改动。
 * - 定义的锁(spec 6.14 G3,写之前、改之前就提示):头一句释义意思不改,意思变了另起一个特征;条目可以加减,
 *   单条写下不改字,要改就删旧加新。页面不拦这几条:改了什么由会话下一轮的「上一轮以来的变化」报出。
 */
import { nextTick, ref, watch } from 'vue'
import { useAnnotationStore } from '../stores/annotation'
import type { AnnFeature } from '../annotate/model'
import { bi, tipText } from '../i18n/tipText'

const props = defineProps<{ feature: AnnFeature }>()
const TIP = bi('what it is; shared across charts. First line is the gloss: keep its meaning, or start a new 特征. '
  + 'Items can be added or deleted; to reword one, delete it and add it with a new number. '
  + 'The session sees every change next round',
'它是什么；各张图共用。第一行是释义：意思不改，要改就另起一个特征。'
  + '条目可以加、可以删；要改某一条的字，就删掉它、用新编号再加一条。会话下一轮会看到每一处改动')
const PLACEHOLDER = 'gloss fixed · items add / delete · no reword'
const EDIT_TIP = bi("edit the 定义: keep the gloss's meaning; add or delete items, never reword one",
                   '改定义：释义的意思不变；条目可以加或删，不改某一条的字')
const ann = useAnnotationStore()

const editing = ref(false)
const draft = ref(props.feature.definition ?? '')
const area = ref<HTMLTextAreaElement | null>(null)
let cancelled = false

// 换了一个特征、或定义被别处改了(同步来的、会话代写的):没在改时跟着换。逐项比,同一个特征换成内容相同的新对象
// (别的保存回来、重读)不算变,空格里正在打的字不被清掉
watch([() => props.feature.id, () => props.feature.definition], () => {
  if (!editing.value) draft.value = props.feature.definition ?? ''
})

/** 文本区跟着内容长高,多行定义不用拖。 */
function fit(): void {
  const el = area.value
  if (!el) return
  el.style.height = 'auto'
  el.style.height = `${el.scrollHeight + 2}px`
}

async function startEdit(): Promise<void> {
  draft.value = props.feature.definition ?? ''
  editing.value = true
  await nextTick()
  fit()
  area.value?.focus()
}

function save(): void {
  editing.value = false
  if (cancelled) { cancelled = false; return }
  ann.editDefinition(props.feature.id, draft.value)
}

function cancel(): void {
  cancelled = true
  draft.value = props.feature.definition ?? ''
  area.value?.blur()
}
</script>

<style scoped>
/* 占位提示是程序固定文字:等宽;灰字只留给空着的状态 */
.ann-area::placeholder { font-family: var(--mono); font-size: 12px; color: var(--ink-empty); }
.def-area { overflow: hidden; }
.def-view { display: flex; align-items: flex-start; gap: 4px; min-width: 0; }
/* 定义照原样显示:换行、行首缩进都留着 */
.def-text { flex: 1; min-width: 0; white-space: pre-wrap; }
</style>
