<template>
  <div class="feature-name-def" data-feature-name-def :data-feature="name">
    <div class="ann-row fnd-row" :data-testid="rowTid" :title="rowTip ? tipText(rowTip) : undefined">
      <slot name="lead" />
      <b class="ann-biz fnd-name" :data-testid="nameTid">{{ name }}</b>
      <!-- data-feedback-keep:作答面板开着时也能改名,点它不算「点面板外」,面板不关 -->
      <button v-if="renameBy" type="button" :class="['ann-btn', { on: open }]" data-testid="rename" data-feedback-keep
              :data-on="String(open)" :disabled="off !== null" :title="tipText(off ?? (feature ? RENAME_TIP : RENAME_UNRECORDED_TIP))"
              @click="toggle">rename</button>
      <slot />
    </div>
    <!-- 改名的确认:有特征记录的走特征改名,还没有的只换草稿里的字(./FeatureRename.vue) -->
    <FeatureRename v-if="open && target" ref="confirmRef" v-bind="target" :return-to="returnTo" class="fnd-line"
                   @close="open = false" @done="emit('renamed', $event)" />
    <slot name="definition">
      <div v-if="feature" v-show="!defHidden" class="ann-kv fnd-def"><DefinitionField :feature="feature" /></div>
    </slot>
  </div>
</template>

<script setup lang="ts">
/**
 * 名字加定义的那一块(规格 `.scratch/feature-edit-complete/spec.md` 第二节,D8～D13):一个特征的名字、`rename`、定义。
 * 改名和改定义都是改特征,用户在哪里看到一个特征,就在哪里两样都能改,所以四处用的是同一块,不是各处各加按钮——features 页每个特征一块(./FeaturesPanel.vue)、selection 页框面板里这个框的特征(./BoxPanel.vue)、
 * 原话里 `def` 打开的定义面板(./DefinitionPanel.vue,经 ./LinesEditor.vue)、侧栏 feedback 页特征组组头打开的定义面板
 * (./FeedbackPage.vue;那里改名照旧是组头的 `rename`,面板里不放)。
 * - 名字那一行:lead 插槽(名字前,如 features 页的小三角)、名字、`rename`、默认插槽(名字后各处自己的按钮,如 merge、⇄、
 *   定义面板的 ✎ 与 ×)。✎ 只留给改定义(D9)。
 * - `rename` 在名字下面开改名的确认(./FeatureRename.vue),再点收起;按钮带 data-feedback-keep(作答面板开着时点它面板不关)。
 *   renameBy(按什么认改谁)决定有没有这个按钮、点得了点不了(D13:点不了时变灰,悬停说原因):
 *   - 'id':这一块就是这个特征记录(features 页、框面板),总能改;
 *   - 'name':这一块是一处引用的字指的特征(定义面板),同名的特征有几条时点不了;还没有特征记录的说法改名只换开着的草稿
 *     里的字(D6,stores/annotation.ts 的 renameUnrecorded);早先存下、却没建上特征记录的(D6b)和开着的草稿里已没有它的,
 *     点不了(unrecordedRenameOff);
 *   - 不给:没有 `rename`。「[」列表里的只读面板(D12):那一条还没挑进原话,不在它上面改东西;侧栏组头打开的面板:组头上
 *     就有 `rename`,面板里再放一个是同一件事的两个入口。
 * - 点 `rename` 时先叫 settle(装它的一方给):把正写着的定义照「离开就存」存给原来那个特征(D12b;还没有记录的这时建出,
 *   名字是原来的名字),返回改完、取消后焦点该还给的那一行原话。之后按 store 里此刻的特征定走哪条:有记录(含刚建出的,
 *   按名字认)走特征改名,没有的只换草稿——所以定义跟着特征走,不落在旧名上、不另建旧名的特征。
 * - 定义:definition 插槽;不给时是 selection 页、features 页那一格(./DefinitionField.vue,放在两列网格里,前面写
 *   definition),要有特征记录;defHidden 时藏起来(只藏不拆,写到一半的字还在)。定义面板给的是它自己那一格。
 * - 改名的确认整页同时只开一个(各块共用 renameOwner;开一个,别处开着的收起)。开着时这一块换成另一个特征(名字变了,
 *   或特征记录换成另一条)就收起,同一个说法刚建出记录不算换;装它的一方也可以叫 closeRename 收起(定义面板:定义那一格
 *   取得焦点时,免得改名确认开着时写下的定义按旧名存;它交回改名确认本要还焦点的那一行原话)。
 * 发出 renamed(新名字):改名做完(装它的一方据此跟上新名字)。
 * data-testid:名字那一行 rowTid、名字 nameTid(装它的一方给)、`rename`、改名的确认 `rename-row`(见
 * ./FeatureRename.vue)。
 */
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import type { AnnFeature } from '../annotate/model'
import { trimName } from '../annotate/mentions'
import { useAnnotationStore } from '../stores/annotation'
import { tipText, type Bi } from '../i18n/tipText'
import DefinitionField from './DefinitionField.vue'
import FeatureRename from './FeatureRename.vue'
import { RENAME_ABSENT_TIP, RENAME_STORED_TIP, RENAME_TIP, RENAME_TWO_TIP, RENAME_UNRECORDED_TIP } from './renameTips'

const props = defineProps<{
  /** 写在名字那一行的名字(特征现在的名字;还没有特征记录的说法是那几个字) */
  name: string
  /** 它的特征记录;还没有为 null */
  feature: AnnFeature | null
  /** 有没有 `rename`、按什么认改谁(见模块说明);不给时没有 */
  renameBy?: 'id' | 'name'
  /** 点 `rename` 时先叫它:存下正写着的定义,返回焦点该还给的那一行原话(见模块说明) */
  settle?: () => HTMLElement | null
  /** 藏起定义(features 页收起时) */
  defHidden?: boolean
  /** 名字那一行的悬停(定义面板:怎么拖);不给时没有 */
  rowTip?: Bi
  rowTid?: string
  nameTid?: string
}>()
const emit = defineEmits<{ renamed: [name: string] }>()

/** 这一块(renameOwner 里认它) */
const me = Symbol('feature-name-def')
/** 改名的确认开在这一块 */
const open = computed({
  get: () => renameOwner.value === me,
  set: (on: boolean) => { if (on) renameOwner.value = me; else if (renameOwner.value === me) renameOwner.value = null },
})
/** 打开时定下的改谁:特征记录的编号,或还没有记录的说法的字 */
const target = ref<{ fid: string } | { name: string } | null>(null)
/** 改完、取消后焦点还给谁(settle 给的;没有为 null,由 FeatureRename 自己取打开时的焦点) */
const returnTo = ref<HTMLElement | null>(null)

/** 这几个字现在是哪些特征的名字(按 store 里此刻的) */
const sameName = (name: string): AnnFeature[] =>
  (useAnnotationStore().state?.features ?? []).filter(f => trimName(f.name) === name)

/** `rename` 点不了的原因(悬停);点得了为 null */
const off = computed<Bi | null>(() => {
  if (props.renameBy !== 'name') return null
  if (props.feature) return sameName(trimName(props.feature.name)).length > 1 ? RENAME_TWO_TIP : null
  const why = useAnnotationStore().unrecordedRenameOff(props.name)
  return why === 'stored' ? RENAME_STORED_TIP : why === 'absent' ? RENAME_ABSENT_TIP : null
})

function toggle(): void {
  if (open.value) { open.value = false; return }
  if (off.value || !props.renameBy) return
  returnTo.value = props.settle?.() ?? null
  // settle 之后再定:刚写下定义建出的特征此刻已在 store 里(props 要等下一次渲染才跟上)
  const same = props.feature ? [] : sameName(props.name)
  const fid = props.feature?.id ?? (same.length === 1 ? same[0].id : null)
  target.value = fid ? { fid } : { name: props.name }
  open.value = true
}

// 换成另一个特征就收起(同一个说法刚建出记录不算换)
watch(() => [props.name, props.feature?.id ?? null] as const, ([n, id], [was, wasId]) => {
  if (n !== was || (wasId !== null && id !== wasId)) open.value = false
})
onBeforeUnmount(() => { open.value = false })

const confirmRef = ref<InstanceType<typeof FeatureRename> | null>(null)
/** 收起改名的确认(没开着时不做事;不动焦点)。返回它本要把焦点还给的那一行原话(没开着、没有为 null)。 */
function closeRename(): HTMLTextAreaElement | null {
  const line = open.value ? confirmRef.value?.noteLine ?? null : null
  open.value = false
  return line
}
defineExpose({ closeRename })
</script>

<script lang="ts">
import { ref as moduleRef } from 'vue'
/** 整页开着改名确认的那一块(各块共用,同时只开一个);没开为 null */
const renameOwner = moduleRef<symbol | null>(null)
</script>

<style scoped>
.fnd-name { min-width: 0; }
.fnd-line, .fnd-def { margin-top: 4px; }
</style>
