<template>
  <div ref="root" class="pattern-picker" :data-testid="tid" :data-own-keys="open || undefined">
    <button type="button" class="cur" :data-testid="`${tid}-button`" :aria-expanded="open"
            :title="tipText(pending ? PICK_TIP : tip)" @click="toggle">
      <span v-if="move" class="ann-sym">move</span>
      <span v-else-if="pending" class="ann-nil">pattern?</span>
      <span v-else-if="value === null" class="ann-sym">unsorted</span>
      <span v-else :class="['ann-biz', { clip }]" :data-testid="`${tid}-name`">{{ value }}</span>
      <span class="ann-sym caret">▾</span>
    </button>
    <div v-if="open" :class="['menu', { end: move }]" :data-testid="`${tid}-menu`">
      <button v-for="p in names" :key="p" type="button" :class="['opt', { on: !move && p === value }]"
              :data-testid="`${tid}-option`" :data-name="p" @click="pick(p)"><span class="ann-biz">{{ p }}</span></button>
      <button v-if="!move" type="button" :class="['opt', { on: value === null && !pending }]" :data-testid="`${tid}-unsorted`"
              :title="tipText(UNSORTED_TIP)" @click="pick(null)">
        <span class="ann-sym">unsorted · {{ unsorted }}</span>
      </button>
      <div v-if="adding" class="opt">
        <input ref="input" v-model="draft" class="ann-input" :data-testid="`${tid}-new-input`"
               spellcheck="false" autocomplete="off"
               @keydown.enter.prevent="addNew" @keydown.esc.stop.prevent="adding = false" />
      </div>
      <button v-else type="button" class="opt" :data-testid="`${tid}-new`" :title="tipText(NEW_TIP)" @click="startAdd">
        <span class="ann-sym">+ new</span>
      </button>
    </div>
  </div>
</template>

<script setup lang="ts">
/**
 * 选 pattern 的下拉:顶栏的当前 pattern、样本页的 pattern 一格、unsorted 页每行的 move 共用。
 * - 列出已有的 pattern(名字是用户写的内容:正常字体、浅灰底)、unsorted · n(全部图上 unsorted 的样本数)、+ new;
 * - + new 变成一个输入框,回车用这个名字(已有同名的就是选它);
 * - pending:负样本挂在 unsorted 时显示灰字 pattern?(它的「像」还没有对象,算没填完);
 * - move:按钮写 move,下拉里列已有的 pattern 和 + new(挪去哪),不列 unsorted(unsorted 页上的行本来就在那里)。
 * 选中后发出 pick(名字,unsorted 为 null)。tip 是按钮的悬停说明(两版;pending 时换成「选它像的那个 pattern」)。
 * clip:按钮上的名字有最长宽度,超出截成省略号(页头;完整的名字由调用处写进 tip)。
 */
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import { useAnnotationStore } from '../stores/annotation'
import { useUnsavedInput } from '../stores/unsaved'
import { unsortedCount } from '../annotate/samples'
import { bi, tipText, type Bi } from '../i18n/tipText'

const props = defineProps<{ value: string | null; tid: string; tip: Bi; pending?: boolean; move?: boolean; clip?: boolean }>()
const PICK_TIP = bi('pick the pattern it looks like', '选它像的那个 pattern')
const UNSORTED_TIP = bi('unsorted: pattern not chosen yet; n = unsorted samples on all charts',
                        'unsorted：还没选 pattern；n = 全部图上 unsorted 的 sample 数')
const NEW_TIP = bi('new pattern', '新建 pattern')
const emit = defineEmits<{ pick: [name: string | null] }>()

const ann = useAnnotationStore()
const names = computed(() => (ann.state?.patterns ?? []).map(p => p.name))
const unsorted = computed(() => (ann.state ? unsortedCount(ann.state.charts) : 0))

const root = ref<HTMLElement | null>(null)
const input = ref<HTMLInputElement | null>(null)
const open = ref(false)
const adding = ref(false)
const draft = ref('')
useUnsavedInput(() => open.value && adding.value && !!draft.value.trim())

function toggle() {
  open.value = !open.value
  adding.value = false
}

function pick(name: string | null) {
  open.value = false
  adding.value = false
  if (name !== props.value || props.pending) emit('pick', name)
}

async function startAdd() {
  adding.value = true
  draft.value = ''
  await nextTick()
  input.value?.focus()
}

function addNew() {
  const t = draft.value.trim()
  if (t) pick(t)
}

function onDocDown(e: MouseEvent) {
  if (open.value && root.value && !root.value.contains(e.target as Node)) { open.value = false; adding.value = false }
}
onMounted(() => document.addEventListener('mousedown', onDocDown, true))
onBeforeUnmount(() => document.removeEventListener('mousedown', onDocDown, true))
</script>

<style src="./annotationPanel.css"></style>
<style scoped>
/* 字体与色值见 shared/theme.css 的 :root 变量;程序固定文字等宽,pattern 名是用户的内容(正常字体、浅灰底) */
.pattern-picker { position: relative; display: inline-block; }
.cur {
  display: inline-flex; align-items: center; gap: 4px; padding: 1px 6px;
  border: 1px solid var(--line-strong); border-radius: 3px; background: #fff; cursor: pointer;
}
.caret { font-size: 10px; }
/* 页头上名字的最长宽度,超出截短 */
.cur .clip { display: inline-block; max-width: var(--name-max); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; vertical-align: bottom; }
.menu {
  position: absolute; top: 100%; left: 0; z-index: 60; margin-top: 2px; min-width: 140px;
  display: flex; flex-direction: column; gap: 2px; padding: 4px;
  background: #fff; border: 1px solid var(--ink); border-radius: 4px;
}
/* move 按钮在侧栏右边:下拉向左展开,不出侧栏 */
.menu.end { left: auto; right: 0; }
.opt {
  display: flex; align-items: center; padding: 1px 4px; border: 1px solid transparent; border-radius: 3px;
  background: #fff; cursor: pointer; text-align: left;
}
.opt.on { border-color: var(--ink); }
.opt:hover { border-color: var(--line-strong); }
.opt .ann-input { width: 130px; }
</style>
