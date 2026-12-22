<template>
  <span class="ann-k" :title="tipText(DEF_TIP)">definition</span>
  <textarea v-if="editing || !feature.definition" ref="area" v-model="draft" class="ann-area def-area"
            data-testid="definition-input" rows="2" :placeholder="DEF_PLACEHOLDER" :title="tipText(DEF_TIP)"
            @input="fit" @keydown.esc.prevent="cancel" @blur="save" />
  <div v-else class="def-view">
    <div class="ann-biz def-text" data-testid="definition-text"><div v-for="(row, i) in shown.rows" :key="i"
      :class="shown.authors ? ['def-line', { drafted: shown.authors[i] }] : 'def-flow'" data-testid="definition-line"
      :data-drafted="String(!!shown.authors?.[i])" :title="tipText(draftedTip(shown.authors?.[i] ?? null))"><span
      v-if="shown.authors?.[i]" class="ann-sym def-drafted" data-testid="definition-drafted">drafted</span><template
      v-for="(g, k) in row" :key="k"><span
      v-if="g.kind !== 'text'" :class="g.kind === 'exit' ? 'ann-exit ann-click' : ['ann-feat', g.defined ? 'is-def' : 'is-nodef', 'ann-click']"
      :data-testid="g.kind === 'exit' ? 'definition-exit' : 'definition-feature'" :data-feature="g.name ?? ''"
      :data-state="g.kind" :title="tipText(segTip(g))" @click.stop="toggle(g)">{{ g.text }}</span><template
      v-else>{{ g.text }}</template></template></div></div>
    <button type="button" class="ann-btn" data-testid="definition-edit" :title="tipText(DEF_EDIT_TIP)" @click="startEdit">✎</button>
  </div>
</template>

<script setup lang="ts">
/**
 * 一个特征的定义(放在 .ann-kv 两列网格里,占一行),selection 页和 features 页共用。
 * - 还空着时留一格写;写下后照原样显示(多行、出处与「会话加」那几行都原样),点 ✎ 改。
 * - 格里 Enter 换行;离开就存(和原来一样的不存,清空就拿掉定义);Esc 放弃这次改动。
 * - 定义的锁(spec 6.14 G3,写之前、改之前就提示):头一句释义意思不改,意思变了另起一个特征;条目可以加减,
 *   单条写下不改字,要改就删旧加新。页面不拦这几条:改了什么由会话下一轮的「上一轮以来的变化」报出。
 * - 只读显示里,定义写到别的特征的名字(自动匹配,认法同原话编辑器与会话,annotate/textMentions.ts)字底下画线:有定义的
 *   实线、没定义的虚线;它自己的名字不画。点画线的字就在这一处 `to text`(退出:字中间一道黑横线,定义的字一个不动、
 *   存在特征的 definition_exits 里,别处同样的字照认),点退出的字恢复(规格 `.scratch/feature-unification/spec.md`
 *   第 4 节末、D35)。只读显示没有光标,点字不和打字抢(同对照窗里盲看标记的逐处退出)。改定义的格里不画线、不能退。
 * - 定义上看得出出处(annotate/lineAuthors.ts):会话照他的原话起草、他点了 approve 写进来的那几行,只读显示时一行一块、
 *   行首带 `drafted`(悬停说是哪道起草题);他写的行不标。没有会话起草的行时照旧整段显示。
 */
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useAnnotationStore } from '../stores/annotation'
import { useUnsavedInput } from '../stores/unsaved'
import type { AnnFeature } from '../annotate/model'
import { definitionRows, draftedTip, lineAuthors } from '../annotate/lineAuthors'
import { definitionSegs, type TextSeg } from '../annotate/textMentions'
import { bi, tipText, type Bi } from '../i18n/tipText'
import { DEF_EDIT_TIP, DEF_PLACEHOLDER, DEF_TIP } from './definitionTips'

const props = defineProps<{ feature: AnnFeature }>()
const ann = useAnnotationStore()

/** 只读显示切成的各段:普通字、自动匹配上的别的特征名、退出 */
const segs = computed(() => definitionSegs(props.feature, ann.state?.features ?? []))
/** 只读显示分块:有会话起草的行时一行一块、带出处(annotate/lineAuthors.ts) */
const shown = computed(() => definitionRows(segs.value,
                                            lineAuthors(ann.server, 'feature', props.feature.id, props.feature.definition)))
/** 画线的字的悬停:它是哪个特征、点了做什么;退出的字:点了恢复 */
function segTip(g: TextSeg): Bi {
  if (g.kind === 'exit') return EXIT_TIP
  return bi(`to text: these words equal the name of the 特征 ${g.name} (自动匹配), so this 定义 counts as writing about it. `
    + 'Click to take this one place out: it no longer counts here, and the words of the 定义 stay as they are; the same '
    + 'words elsewhere still count. Click again to bring it back',
  `to text：这几个字和特征「${g.name}」的名字一样（自动匹配），算这条定义写到了它。点一下让这一处退出、不算，定义的字一个`
    + '不动；别处同样的字照算。再点恢复')
}
const EXIT_TIP = bi('taken out here: these words do not count as the 特征 here (the same words elsewhere still count); the '
  + 'words of the 定义 stay as they are. Click to bring them back',
'在这一处退出了：这几个字在这里不算那个特征（别处同样的字照算），定义的字一个不动。点一下恢复')
/** 点一段:画线的字退出这一处,退出的恢复 */
function toggle(g: TextSeg): void {
  ann.toggleDefinitionExit(props.feature.id, g)
}

const editing = ref(false)
const draft = ref(props.feature.definition ?? '')
const area = ref<HTMLTextAreaElement | null>(null)
let cancelled = false
useUnsavedInput(() => (editing.value || !props.feature.definition)
  && draft.value.trim() !== (props.feature.definition ?? '').trim())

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
// 侧栏里的字放大后(./textScale.ts 发 resize)折行变了,重新长高
onMounted(() => window.addEventListener('resize', fit))
onBeforeUnmount(() => window.removeEventListener('resize', fit))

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
/* 逐行显示(有会话起草的行时,annotate/lineAuthors.ts):一行一块;会话起草的那几行左边一道黑竖线、行首一个 drafted
   (靠字体与竖线区分,字仍是黑的) */
.def-line { display: block; min-height: 1.3em; }
/* 没有会话起草的行时整段一块:这一层不生成框,字照旧连着排 */
.def-flow { display: contents; }
.def-line.drafted { border-left: 2px solid var(--ink); padding-left: 4px; }
.def-drafted {
  margin-right: 6px; padding: 0 2px; border: 1px solid currentColor; border-radius: 2px;
  font-family: var(--mono); font-size: 10px; white-space: nowrap;
}
</style>
