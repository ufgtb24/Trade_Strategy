<template>
  <div ref="root" class="ln-list" :data-testid="`${tid}-lines`">
    <div v-for="(line, i) in lines" :key="i" :class="['ln', { cur: i === cur }]" :data-testid="`${tid}-line`" :data-line="i">
      <span v-if="lines.length > 1" class="ann-sym ln-no" title="line number (only shown, not saved)">{{ i + 1 }}</span>
      <div class="ln-body">
        <div v-if="line.nodes.length" class="ann-row ln-head" :data-testid="`${tid}-head`" :title="HEAD_HINT">
          <template v-for="(b, j) in line.nodes" :key="j">
            <span class="ann-sym ln-block" :data-testid="`${tid}-head-block`" :data-node="b.node"
                  :data-from="b.seen_from ?? ''" :title="blockHint(b, headOf(i, j))">
              <span>{{ b.node }}</span>
              <span v-if="headOf(i, j)?.start" :class="['ln-dates', { 'is-denied': headOf(i, j)!.deny }]">
                <template v-for="which in endsOf(i, j)" :key="which">
                  <span v-if="which === 'end'" class="ln-arrow">→</span>
                  <span class="ln-date" :class="`is-${headOf(i, j)![which]!.state}`" :tabindex="headOf(i, j)!.dialable ? 0 : -1"
                        :data-testid="`${tid}-head-date`" :data-node="b.node" :data-end="headOf(i, j)!.point ? 'day' : which"
                        :data-state="headOf(i, j)![which]!.state" :data-day="headOf(i, j)![which]!.day ?? ''"
                        :title="dateTitle(headOf(i, j)!, which)"
                        @focus="ops.focus(i)" @keydown="onDateKey(i, j, which, $event)" @wheel="onDateWheel(i, j, which, $event)"
                  >{{ dayText(headOf(i, j)![which]!.day) }}<span v-if="headOf(i, j)![which]!.state === 'agree'"
                                                                class="ln-agree">agree</span></span>
                </template>
              </span>
              <span v-else-if="blockDates(b.seen)" class="ln-dates">{{ blockDates(b.seen) }}</span>
              <span v-else class="ann-nil">none</span>
              <span v-if="b.seen_from === 'old'" class="ln-old" :data-testid="`${tid}-head-old`" :data-node="b.node"
                    :title="oldTitle(b)">old</span>
              <button v-if="(headOf(i, j)?.groups ?? 0) > 1" type="button" class="ln-groups" :data-testid="`${tid}-head-groups`"
                      :data-node="b.node" :data-group="headOf(i, j)!.group" :title="groupsTitle(b.node, headOf(i, j)!)"
                      :disabled="!headOps" @mousedown.prevent @click="headOps?.cycle(i, j)">×{{ headOf(i, j)!.groups }}</button>
              <button v-if="headOf(i, j)?.deny !== null && headOf(i, j)?.deny !== undefined && headOps?.deny" type="button"
                      :class="['ln-ctl', { on: headOf(i, j)!.deny }]" :data-testid="`${tid}-head-deny`" :data-node="b.node"
                      :data-on="String(headOf(i, j)!.deny)" :title="DENY_HINT" :disabled="!headOf(i, j)!.editable"
                      @mousedown.prevent @click="headOps.deny(i, j)">deny</button>
              <template v-if="headOf(i, j)?.add && headOps?.add">
                <button type="button" :class="['ln-ctl', { on: headOf(i, j)!.add!.on, waiting: headOf(i, j)!.add!.waiting }]"
                        :data-testid="`${tid}-head-add`" :data-node="b.node" :data-on="String(headOf(i, j)!.add!.on)"
                        :data-waiting="String(headOf(i, j)!.add!.waiting)" :title="addTitle(b.node, headOf(i, j)!.add!)"
                        :disabled="!headOf(i, j)!.editable" @mousedown.prevent @click="headOps.add(i, j)">add</button>
                <button v-if="headOf(i, j)!.add!.start" type="button" class="ln-ctl ln-add-dates"
                        :data-testid="`${tid}-head-add-dates`" :data-node="b.node" :data-start="headOf(i, j)!.add!.start"
                        :data-end="headOf(i, j)!.add!.end" :title="ADD_DATES_HINT" :disabled="!headOf(i, j)!.editable"
                        @mousedown.prevent @click="headOps.addDates?.(i, j)">{{ spanText(headOf(i, j)!.add!.start!,
                                                                                         headOf(i, j)!.add!.end!) }}</button>
              </template>
            </span>
            <span v-if="headOf(i, j)?.tag" class="ann-sym ln-tag" :data-testid="`${tid}-head-tag`" :data-node="b.node"
                  :title="headOf(i, j)!.tag!">≠app</span>
          </template>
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
 * 长高)。反馈面板用它(状态由装它的 store 管,这里只是样子和按键)。
 *
 * 状态不在这里:lines、cur(当前行)由装它的一方给,改动经 ops 回调(规则见 annotate/draftLines.ts)。
 * 按键(都在这一行自己的文本区上接,先于面板的守卫;输入法组字中一概不接,组字时 Enter 上屏、Esc 取消组字):
 * - Shift+Enter:在光标处另起一行(选中了字时先删掉选中的),光标落到新一行开头;
 * - Backspace 在行首(没选中字):这一行没有行首就接到上一行末尾;有行首的不并(先在 nodes 里点掉);
 * - Delete 在行末(没选中字):下一行没有行首就把它接上来;
 * - ↑ 在一行开头、↓ 在一行末尾:换到上一行末尾、下一行开头。
 * 粘贴带换行的字按换行拆成几行(光标落在粘贴的字之后)。Enter、Esc 归面板(在 window 捕获阶段截下)。
 * 行号只是显示、不存,只有一行时不显示。focusLine(i, caret) 把光标放进第 i 行(caret 不给为行末)。
 *
 * 行首的日期能拨(装它的一方给了 heads 与 headOps 时;规则见 annotate/headCuts.ts,状态在装它的 store):
 * - 每一头的日期是一个能取得焦点的小块(点事件 node 只有一个日子,起止一起挪);先点它取得焦点,再滚轮或 ↑↓
 *   挪一格一根 K 线(往上、↑ 是往后),按住 Shift 一格 SHIFT_STEP 根;没取得焦点时滚轮不动它;←/→ 不走动;
 *   空格认可这一头(写 agree),Backspace 回到没动。拨过的那一头加粗;开口又没动的那一头写 `…`;
 * - 这一处这个 node 有几组事件时块上多一个 `×n`,点它换绑下一组;
 * - 拨过(含认可)的那一头和 app 现在的切法不同时,块后面挂 `≠app`,悬停写差几根;
 * - 拨不动(这只股票的 app 还没跑完、买点 node、否认着)时日期照样显示,不取焦点;买点 node 的悬停指向正样本;
 * - `deny`(有事件的块,买点 node 没有):否认这一块,日期划掉,再点就点掉;悬停写明「不该单独算一次」怎么说;
 * - `add`(买点 node 没有):补认,点了等你在主图上拖一段(按钮虚线框),拖了日期写在它后面(点日期重新拖),再点就点掉;
 * - 见到的段是写反馈那一版存下的(seen_from old)时块上写 `old`;候选来的只在悬停里写。
 * 焦点一直留在同一个日期元素上(拨的时候只换里面的字),所以连着滚不会落空。
 * data-testid(前缀 tid):每行 `<tid>-line`(data-line 是行号,从 0 起)、行首 `<tid>-head`、一块 `<tid>-head-block`
 * (data-node)、一头的日期 `<tid>-head-date`(data-node、data-end 为 start / end,点事件为 day;data-state 为
 * app / agree / moved;data-day 是这一头写的日子,开口又没动为空)、`<tid>-head-groups`(×n,data-group 是绑的第几组)、
 * `<tid>-head-tag`(≠app)、`<tid>-head-deny`(data-on)、`<tid>-head-add`(data-on、data-waiting)、
 * `<tid>-head-add-dates`(data-start、data-end)、`<tid>-head-old`;块上 data-from 是见到的段从哪来(空白为空);
 * 原话的文本区 `<tid>-note`(写字的地方)。
 */
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import type { DraftLine } from '../annotate/draftLines'
import { blockDates, blockTitle } from '../annotate/lineHeads'
import { SHIFT_STEP, type AddView, type HeadEnd, type HeadView } from '../annotate/headCuts'
import type { AnnLineNode } from '../annotate/model'
import { isComposingKey, NOTE_MAX_H, noteHeight } from './feedbackPanel'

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

/** 行首日期的改动(都按第 i 行第 j 块): */
export interface HeadOps {
  /** 拨一头 steps 根(正数往后) */
  dial: (i: number, j: number, which: HeadEnd, steps: number) => void
  /** 认可一头(空格) */
  agree: (i: number, j: number, which: HeadEnd) => void
  /** 一头回到没动(Backspace) */
  reset: (i: number, j: number, which: HeadEnd) => void
  /** ×n:换绑下一组 */
  cycle: (i: number, j: number) => void
  /** deny:否认这一块 / 点掉否认(不给时不出这个按钮) */
  deny?: (i: number, j: number) => void
  /** add:补认 / 点掉补认(不给时不出这个按钮) */
  add?: (i: number, j: number) => void
  /** 点补认的日期:重新等你在主图上拖一段 */
  addDates?: (i: number, j: number) => void
}

const props = withDefaults(defineProps<{
  lines: readonly DraftLine[]
  cur: number
  ops: LinesOps
  /** 行首各块的样子(按行、按块);不给时日期只显示、不能拨 */
  heads?: readonly (readonly HeadView[])[]
  headOps?: HeadOps
  /** data-testid 的前缀 */
  tid?: string
  /** 一个字都没写时第一行的占位字 */
  placeholder?: string
  /** 一行文本区最高多高(像素),再多在框里滚动 */
  maxLineH?: number
}>(), { tid: 'lines', placeholder: '', maxLineH: NOTE_MAX_H })

const HEAD_HINT = "this line's head: the nodes this line is about, each with the dates the app cuts it at here"
const DIAL_HINT = `click a date, then wheel or ↑ / ↓ to move it one bar (Shift: ${SHIFT_STEP}); `
  + "Space: the app cuts this end right (agree); Backspace: back to the app's day"

const BUY_HINT = 'the buy node can be put on a line but not moved: to say which days it should buy, put a pos sample on them'
const DENY_HINT = 'deny: this event should not be here at all (only that; its dates stay as the app cuts them). '
  + 'To say it should not count on its own but belong to the one before, move the end of the block before it over this '
  + 'one instead. Click again to take the deny back'
const ADD_DATES_HINT = 'the dates of this add; click, then drag a new span on the main chart (a click is one day)'
/** add 按钮的悬停:补认是什么、怎么给日期;正在等时写等什么 */
function addTitle(node: string, a: AddView): string {
  if (a.waiting) return 'waiting for a drag on the main chart (a click is one day) for the dates of this add; '
    + 'Esc stops waiting and keeps the add without dates. Click add again to take it back'
  const what = `add: one more ${node} should be here (or one at all, where the app has none). `
  return a.on ? `${what}Click again to take it back`
    : `${what}Click, then drag a span on the main chart for its dates (a click is one day), or press Esc to leave it without dates`
}
/** 块的悬停:各段与从哪来(./lineHeads.ts 的 blockTitle);买点 node 另写只能挂 */
function blockHint(b: AnnLineNode, h: HeadView | null): string {
  const t = blockTitle(b.node, b.seen, b.seen_from)
  return h?.buy ? `${t}\n${BUY_HINT}` : t
}
function oldTitle(b: AnnLineNode): string {
  return `old: the current app does not buy here and has no candidate with ${b.node}; `
    + `these are the segments saved with this feedback (app ${b.ver})`
}
const spanText = (a: string, b: string): string => (a === b ? a.slice(5) : `${a.slice(5)}→${b.slice(5)}`)

const headOf = (i: number, j: number): HeadView | null => props.heads?.[i]?.[j] ?? null
/** 一块要画的头:点事件只有一个日子 */
const endsOf = (i: number, j: number): HeadEnd[] => (headOf(i, j)?.point ? ['start'] : ['start', 'end'])
const dayText = (d: string | null): string => (d ? d.slice(5) : '…')
/** 一头日期的悬停:这一头现在怎样、app 那天,和怎么拨 */
function dateTitle(h: HeadView, which: HeadEnd): string {
  const e = h[which]!
  const name = h.point ? 'day' : which
  const now = e.state === 'moved' ? `${name}: yours ${e.day}; the app's day here ${e.app}`
    : e.state === 'agree' ? `${name}: agree, the app cuts it right here (${e.app})`
      : e.day === null ? `${name}: the app cuts this end differently across the hits here; the first move starts from ${e.app}`
        : `${name}: the app's day here, ${e.app}`
  const how = h.buy ? BUY_HINT : h.deny ? 'denied: take the deny back to move it'
    : h.dialable ? DIAL_HINT : 'can be moved once the app has run on this symbol'
  return `${now}\n${how}`
}
/** ×n 的悬停 */
function groupsTitle(node: string, h: HeadView): string {
  const on = h.group >= 0 ? `bound to group ${h.group + 1}` : 'bound to none of them (taken from an earlier app)'
  return `${h.groups} event groups of ${node} here; ${on}. Click to bind the next one`
}

/** 日期上的按键:↑↓ 拨(Shift 加速)、空格认可、Backspace 回到没动、←/→ 什么都不做;别的照常(Enter 存、Esc 归面板)。 */
function onDateKey(i: number, j: number, which: HeadEnd, e: KeyboardEvent) {
  if (isComposingKey(e) || e.ctrlKey || e.metaKey || e.altKey || !props.headOps) return
  if (e.key === 'ArrowUp' || e.key === 'ArrowDown') {
    e.preventDefault()
    props.headOps.dial(i, j, which, (e.key === 'ArrowUp' ? 1 : -1) * (e.shiftKey ? SHIFT_STEP : 1))
  } else if (e.key === ' ') {
    e.preventDefault()
    props.headOps.agree(i, j, which)
  } else if (e.key === 'Backspace') {
    e.preventDefault()
    props.headOps.reset(i, j, which)
  } else if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
    e.preventDefault()
  }
}
/** 日期上的滚轮:只在它取得焦点时拨(往上滚是往后);按住 Shift 时有的浏览器把它当横向滚动,取 deltaX。 */
function onDateWheel(i: number, j: number, which: HeadEnd, e: WheelEvent) {
  if (!props.headOps || document.activeElement !== e.currentTarget) return
  const d = e.deltaY !== 0 ? e.deltaY : e.deltaX
  if (!d) return
  e.preventDefault()
  props.headOps.dial(i, j, which, (d < 0 ? 1 : -1) * (e.shiftKey ? SHIFT_STEP : 1))
}

const root = ref<HTMLElement | null>(null)
const els: (HTMLTextAreaElement | null)[] = []
function setEl(i: number, el: unknown) { els[i] = el instanceof HTMLTextAreaElement ? el : null }
const anyText = computed(() => props.lines.some(l => l.text !== ''))

/** 文本区随内容长高(到上限为止);量不出内容高(还没排版)时不动 */
function grow(el: HTMLTextAreaElement) {
  el.style.height = 'auto'
  if (el.scrollHeight > 0) el.style.height = `${noteHeight(el.scrollHeight, el.offsetHeight - el.clientHeight, props.maxLineH)}px`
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
/* 一头的日期:能取得焦点的小块;拨过的加粗,取得焦点时黑框(不靠颜色) */
.ln-dates { display: inline-flex; align-items: center; gap: 1px; }
.ln-date { padding: 0 1px; border-radius: 2px; outline: none; }
.ln-date[tabindex="0"] { cursor: ns-resize; }
.ln-date:focus { box-shadow: 0 0 0 1.5px var(--ink); }
/* 状态类名带前缀:裸的 app 会撞上页面根的 .app 布局 */
.ln-date.is-moved { font-weight: 700; }
.ln-agree { margin-left: 3px; font-size: 0.85em; text-decoration: underline; }
.ln-groups {
  padding: 0 3px; border: 1px solid var(--line-strong); border-radius: 3px; background: #fff; color: var(--ink);
  font: inherit; cursor: pointer;
}
/* deny / add / 补认的日期:和 ×n 同样的白底细框小按钮;点上的加粗、框加粗(不靠颜色),等你拖一段时虚线框 */
.ln-ctl {
  padding: 0 3px; border: 1px solid var(--line-strong); border-radius: 3px; background: #fff; color: var(--ink);
  font: inherit; cursor: pointer;
}
.ln-ctl.on { font-weight: 700; border: 1.5px solid var(--ink); }
.ln-ctl.waiting { border: 1.5px dashed var(--ink); }
.ln-ctl:disabled { cursor: default; }
/* 否认着:日期划掉 */
.ln-dates.is-denied { text-decoration: line-through; }
/* old:见到的段是写反馈那一版存下的 */
.ln-old { font-size: 0.85em; text-decoration: underline dotted; cursor: help; }
/* ≠app:和 app 现在的切法不同,白底黑框的小标签(悬停写差几根) */
.ln-tag { padding: 0 3px; border: 1.5px solid var(--ink); border-radius: 3px; background: #fff; cursor: help; }
/* 原话:宽度占满这一格(不随文字变宽),高度由脚本随内容调,到上限后滚动 */
.ln-text {
  display: block; box-sizing: border-box; width: 100%; resize: none; overflow-y: auto;
  min-height: 0; white-space: pre-wrap; overflow-wrap: anywhere;
}
.ln.cur .ln-text { border-color: var(--ink); }
</style>
