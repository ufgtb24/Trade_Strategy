<template>
  <div class="feature-new" data-testid="feature-new">
    <div class="ann-row">
      <span class="ann-k" :title="tipText(NEW_TIP)">new</span>
      <input ref="nameEl" v-model="name" class="ann-input new-name" data-testid="feature-new-name" placeholder="name" spellcheck="false"
             autocomplete="off" :title="tipText(NEW_TIP)" @keydown.enter="onEnter" />
      <button type="button" class="ann-btn" data-testid="feature-new-create" :disabled="off !== null" :title="tipText(off ?? CREATE_TIP)"
              @click="create">create</button>
    </div>
    <template v-if="name.trim()">
      <div class="ann-kv">
        <span class="ann-k" :title="tipText(DEF_TIP)">definition</span>
        <textarea v-model="definition" class="ann-area new-def" data-testid="feature-new-definition" rows="2" :placeholder="DEF_PLACEHOLDER"
                  :title="tipText(DEF_TIP)" />
      </div>
      <FeatureSeen :items="seen" :reuse="reuse" tid="feature-new-seen" :pickable="false" />
    </template>
  </div>
</template>

<script setup lang="ts">
/**
 * features 页顶上新建特征的一行(他 2026-12-23 说这一页找不到地方建):填名字,按 Enter 或点 create 就建;开始填名字以后下面多一格
 * 定义,可以当场写,也可以建好以后在它自己那一块里写(建好发出 created,装它的一方把那一块滚进来、光标放进定义那一格)。
 * 已有特征叫这个名字的建不了;名字被敲的字包含的、以前叫过这个名字的列在下面,只告知、不拦(同给框起名,./FeatureSeen.vue)。
 */
import { computed, ref } from 'vue'
import { reuseOf, seenOf } from '../annotate/hints'
import { featureByName } from '../annotate/model'
import { useAnnotationStore } from '../stores/annotation'
import { useHintPoolStore } from '../stores/hintPool'
import { useUnsavedInput } from '../stores/unsaved'
import { bi, tipText, type Bi } from '../i18n/tipText'
import { DEF_PLACEHOLDER, DEF_TIP } from './definitionTips'
import FeatureSeen from './FeatureSeen.vue'
import { isComposingKey } from './feedbackPanel'

const NEW_TIP = bi('new: make a 特征 that is on no chart yet; type its name', 'new：建一个还没用在任何图上的特征；填它的名字')
const CREATE_TIP = bi('create: make this 特征 (Enter in the name does the same)', 'create：建这个特征（在名字里按 Enter 也一样）')
const NO_NAME_TIP = bi('create: type a name first', 'create：先填名字')
const TAKEN_TIP = bi('create: off — a 特征 already has this name; it is in the list below', 'create：点不了——已有特征叫这个名字，就在下面的列表里')

const emit = defineEmits<{ created: [fid: string] }>()
const ann = useAnnotationStore()
const pools = useHintPoolStore()
const name = ref('')
const definition = ref('')
const nameEl = ref<HTMLInputElement | null>(null)
useUnsavedInput(() => !!name.value.trim())

const off = computed<Bi | null>(() => (!name.value.trim() ? NO_NAME_TIP : ann.state && featureByName(ann.state, name.value) ? TAKEN_TIP : null))
const seen = computed(() => seenOf(pools.pool, { pattern: ann.currentPattern, nodes: [], selfId: null, naming: true,
                                                mapped: pools.mappedOf(ann.currentPattern) }, name.value))
const reuse = computed(() => reuseOf(pools.pool, name.value))

function create(): void {
  if (off.value) return
  const fid = ann.createFeature(name.value, definition.value)
  if (!fid) return
  name.value = ''
  definition.value = ''
  emit('created', fid)
}
function onEnter(e: KeyboardEvent): void {
  if (isComposingKey(e)) return
  e.preventDefault()
  create()
}
</script>

<style src="./annotationPanel.css"></style>
<style scoped>
.feature-new { display: flex; flex-direction: column; gap: 4px; padding-bottom: 6px; margin-bottom: 4px; border-bottom: 1px solid var(--line); }
.new-name { flex: 1; min-width: 8em; }
/* 占位提示是程序固定文字:等宽;灰字只留给空着的状态 */
.new-name::placeholder, .new-def::placeholder { font-family: var(--mono); font-size: 12px; color: var(--ink-empty); }
</style>
