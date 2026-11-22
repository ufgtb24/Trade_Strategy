<template>
  <div ref="root" class="ln-list" :data-testid="`${tid}-lines`">
    <div v-for="(line, i) in lines" :key="i" :class="['ln', { cur: i === cur }]" :data-testid="`${tid}-line`" :data-line="i">
      <span v-if="lines.length > 1" class="ann-sym ln-no" title="line number (only shown, not saved)">{{ i + 1 }}</span>
      <div class="ln-body">
        <div v-if="line.nodes.length" class="ann-row ln-head" :data-testid="`${tid}-head`" :title="HEAD_HINT">
          <span v-for="(b, j) in line.nodes" :key="j" class="ann-sym ln-block" :data-testid="`${tid}-head-block`"
                :data-node="b.node" :title="blockTitle(b.node, b.seen)">
            <span>{{ b.node }}</span>
            <span v-if="blockDates(b.seen)" class="ln-dates">{{ blockDates(b.seen) }}</span>
            <span v-else class="ann-nil">none</span>
          </span>
        </div>
        <textarea :ref="(el) => setEl(i, el)" class="ann-area ln-text" :data-testid="`${tid}-note`" rows="1"
                  :value="line.text" :placeholder="i === 0 && !anyText ? placeholder : ''"
                  @focus="ops.focus(i)" @input="onInput(i, $event)" @keydown="onKey(i, $event)" />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
/**
 * 一行一行写的原话编辑器(原子反馈 spec 第 1 节「面板的一行」):每行上面是行首(挂的 node,一块一块的表单式
 * 小块:等宽、黑字、白底细框,写 node 名和这一处 app 切的起止,见 annotate/lineHeads.ts 的 blockDates;这一处
 * 没有它的事件写灰字 none;悬停写全每一段),下面是这一行的原话(正常字体,一个多行文本区、不含换行,随内容
 * 长高)。反馈面板用它;正样本 note、盲看作答以后装同一个组件(状态由装它的 store 管,这里只是样子和按键)。
 *
 * 状态不在这里:lines、cur(当前行)由装它的一方给,改动经 ops 回调(规则见 annotate/draftLines.ts)。
 * 按键(都在这一行自己的文本区上接,先于面板的守卫;输入法组字中一概不接,组字时 Enter 上屏、Esc 取消组字):
 * - Shift+Enter:在光标处另起一行(选中了字时先删掉选中的),光标落到新一行开头;
 * - Backspace 在行首(没选中字):这一行没有行首就接到上一行末尾;有行首的不并(先在 nodes 里点掉);
 * - Delete 在行末(没选中字):下一行没有行首就把它接上来;
 * - ↑ 在一行开头、↓ 在一行末尾:换到上一行末尾、下一行开头。
 * 粘贴带换行的字按换行拆成几行(光标落在粘贴的字之后)。Enter、Esc 归面板(在 window 捕获阶段截下)。
 * 行号只是显示、不存,只有一行时不显示。focusLine(i, caret) 把光标放进第 i 行(caret 不给为行末)。
 * data-testid(前缀 tid):每行 `<tid>-line`(data-line 是行号,从 0 起)、行首 `<tid>-head`、一块 `<tid>-head-block`
 * (data-node)、原话的文本区 `<tid>-note`(沿用只有一段 note 时的名字:写字的地方)。
 */
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import type { DraftLine } from '../annotate/draftLines'
import { blockDates, blockTitle } from '../annotate/lineHeads'
import { isComposingKey } from './feedbackPanel'

export interface LinesOps {
  /** 光标进了第 i 行 */
  focus: (i: number) => void
  /** 第 i 行的字改成 text(可能带换行);返回之后的当前行 */
  setText: (i: number, text: string) => number
  /** 第 i 行在第 at 个字处另起一行 */
  split: (i: number, at: number) => void
  /** 第 i 行接到上一行末尾;返回接缝处的光标位置,并不了返回 null */
  mergeUp: (i: number) => number | null
}

const props = withDefaults(defineProps<{
  lines: readonly DraftLine[]
  cur: number
  ops: LinesOps
  /** data-testid 的前缀 */
  tid?: string
  /** 一个字都没写时第一行的占位字 */
  placeholder?: string
  /** 一行文本区最高多高(像素),再多在框里滚动 */
  maxLineH?: number
}>(), { tid: 'lines', placeholder: '', maxLineH: 160 })

const HEAD_HINT = "this line's head: the nodes this line is about, each with the dates the app cuts it at here"

const root = ref<HTMLElement | null>(null)
const els: (HTMLTextAreaElement | null)[] = []
function setEl(i: number, el: unknown) { els[i] = el instanceof HTMLTextAreaElement ? el : null }
const anyText = computed(() => props.lines.some(l => l.text !== ''))

/** 文本区随内容长高(到上限为止);量不出内容高(还没排版)时不动 */
function grow(el: HTMLTextAreaElement) {
  el.style.height = 'auto'
  if (el.scrollHeight > 0) el.style.height = `${Math.min(el.scrollHeight + el.offsetHeight - el.clientHeight, props.maxLineH)}px`
}
function growAll() { for (const el of els.slice(0, props.lines.length)) if (el) grow(el) }

/** 把光标放进第 i 行(caret 不给为行末),等这一轮的重新渲染之后。 */
async function focusLine(i: number, caret?: number) {
  await nextTick()
  const el = els[i]
  if (!el) return
  el.focus({ preventScroll: true })
  const at = Math.min(caret ?? el.value.length, el.value.length)
  el.setSelectionRange(at, at)
}

function onInput(i: number, e: Event) {
  const el = e.target as HTMLTextAreaElement
  const v = el.value
  if (!v.includes('\n')) { props.ops.setText(i, v); grow(el); return }
  // 粘贴进来带换行:拆成几行,光标落在粘贴的字之后
  const before = v.slice(0, el.selectionStart).replace(/\r\n/g, '\n')
  const k = before.split('\n').length - 1
  props.ops.setText(i, v)
  void focusLine(i + k, before.length - before.lastIndexOf('\n') - 1)
}

function onKey(i: number, e: KeyboardEvent) {
  if (isComposingKey(e) || e.ctrlKey || e.metaKey || e.altKey) return
  const el = e.target as HTMLTextAreaElement
  const s = el.selectionStart, t = el.selectionEnd, n = el.value.length
  if (e.key === 'Enter' && e.shiftKey) {
    e.preventDefault()
    if (s !== t) props.ops.setText(i, el.value.slice(0, s) + el.value.slice(t))
    props.ops.split(i, s)
    void focusLine(i + 1, 0)
  } else if (e.key === 'Backspace' && s === 0 && t === 0 && i > 0) {
    const at = props.ops.mergeUp(i)
    if (at !== null) { e.preventDefault(); void focusLine(i - 1, at) }
  } else if (e.key === 'Delete' && s === n && t === n && i < props.lines.length - 1) {
    const at = props.ops.mergeUp(i + 1)
    if (at !== null) { e.preventDefault(); void focusLine(i, at) }
  } else if (e.key === 'ArrowUp' && !e.shiftKey && s === 0 && t === 0 && i > 0) {
    e.preventDefault()
    void focusLine(i - 1)
  } else if (e.key === 'ArrowDown' && !e.shiftKey && s === n && t === n && i < props.lines.length - 1) {
    e.preventDefault()
    void focusLine(i + 1, 0)
  }
}

watch(() => props.lines, () => { void nextTick(growAll) })
onMounted(growAll)

defineExpose({ focusLine, growAll })
</script>

<style scoped>
.ln-list { display: flex; flex-direction: column; gap: 4px; min-width: 0; }
.ln { display: flex; align-items: flex-start; gap: 4px; min-width: 0; }
.ln-no { padding-top: 3px; min-width: 1.4em; text-align: right; }
.ln-body { flex: 1; display: flex; flex-direction: column; gap: 2px; min-width: 0; }
.ln-head { gap: 3px; }
/* 行首的块:表单式小块,等宽黑字、白底细框(不靠颜色) */
.ln-block {
  display: inline-flex; align-items: center; gap: 4px; padding: 0 4px;
  border: 1px solid var(--line-strong); border-radius: 3px; background: #fff; cursor: help;
}
/* 原话:宽度占满这一格(不随文字变宽),高度由脚本随内容调,到上限后滚动 */
.ln-text {
  display: block; box-sizing: border-box; width: 100%; resize: none; overflow-y: auto;
  min-height: 0; white-space: pre-wrap; overflow-wrap: anywhere;
}
.ln.cur .ln-text { border-color: var(--ink); }
</style>
