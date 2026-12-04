<template>
  <div class="walk-bar" data-testid="walk-bar">
    <span class="cell c-kind" data-testid="sel-kind" :title="tipText(KIND_TIP)"><span class="lb">{{ L.kind }}</span>
      <span v-if="info" class="kind">{{ info.kind }}</span><span v-else class="na">{{ NA }}</span></span>
    <span class="cell c-node" data-testid="sel-node" :title="tipText(cellTip(NODE_TIP, info?.node))">
      <span class="lb">{{ L.node }}</span><span :class="{ na: !info?.node }">{{ info?.node ?? NA }}</span></span>
    <span class="cell c-date" data-testid="sel-date" :title="tipText(cellTip(DATE_TIP, info?.date))">
      <span class="lb">{{ L.date }}</span><span :class="{ na: !info?.date }">{{ info?.date ?? NA }}</span></span>
    <span class="cell c-name" data-testid="sel-name" :title="tipText(cellTip(NAME_TIP, info?.name))">
      <span class="lb">{{ L.name }}</span><span :class="{ na: !info?.name, user: !!info?.name && userNamed }">{{ info?.name ?? NA }}</span></span>
    <span class="cell c-diff" data-testid="sel-diff"
          :title="tipText(cellTip(DIFF_TIP, info?.diff))">
      <span class="lb">{{ L.diff }}</span><span :class="{ na: !info?.diff }">{{ info?.diff ?? NA }}</span></span>
    <span ref="inEl" class="cell c-in" data-testid="sel-in"
          :title="tipText(cellTip(IN_TIP, inFull))">
      <span class="lb">{{ L.in }}</span><span :class="{ na: !inFull }">{{ inShown ?? NA }}</span></span>
    <span class="cell c-day" data-testid="sel-day" :title="tipText(dayTip)">
      <kbd :class="{ off: !dayText }">{{ KEY.pos }}</kbd><span :class="{ na: !dayText }">{{ dayText ?? NA }}</span></span>
    <span class="cell c-stack" data-testid="sel-stack" :title="tipText(stackTip)">
      <kbd :class="{ off: !stackText }">{{ KEY.stack }}</kbd><span :class="{ na: !stackText }">{{ stackText ?? NA }}</span></span>
    <span v-if="view.shiftPairPending" class="cell c-pair" data-testid="walk-pair"
          :title="tipText(PAIR_TIP)">pair 1/2</span>
    <span class="cell c-esc" data-testid="sel-esc" :title="tipText(escTip)"><kbd :class="{ off: !escActive }">Esc</kbd></span>
    <span v-if="feedback" class="cell c-fb">
      <button type="button" class="fb-open" data-testid="sel-feedback" data-feedback-opener
              :class="{ off: feedback === 'off', on: feedback === 'open' }" :disabled="feedback === 'off'"
              :aria-pressed="feedback === 'open'" :title="tipText(fbTip)"
              @mousedown.prevent @click="emit('feedback')">feedback</button>
    </span>
  </div>
</template>

<script setup lang="ts">
// 副图上方的显示栏:选中的那一个(stores/view.ts 的 selInfo)按维度拆成九格,位置和写法永远不变——
//   kind(选中的是什么)、node、date、name、diff(是哪一个)、in(属于什么,最后一节就是 Esc 退到的地方)、
//   ← / → 与 ↑ / ↓ 两个键槽(按了会去哪:`into buys ×11` 是进去,`buys 1/11` 是在同一层的第几个)、Esc。
// 不适用的格照占位置,写灰色 `—`,键帽画灰;进行到一半的 Shift 配对另占一格 `pair 1/2`。
// compare 下最右多一个 feedback 按钮:对选中的那一个打开反馈面板(同 Enter、同在图上双击它);选中的是副图 band 上的
// 一个事件时打开的是切法记录的 `cut` 面板(stores/bandCut.ts,同 Enter,双击不开)。面板开着时再点是关;
// 选中的东西两样都开不了(或没选中、app 没跑完)时灰、点不了。开关由图表组件(KlineChart.vue)接,悬停照开的是哪一样写。
// 在 compare / app 下常驻(不常驻的话每点一下主图伸缩一次)。窄的时候先省 in 最外面的几节(悬停看全)。
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useViewStore } from '../stores/view'
import { useAnnotationStore } from '../stores/annotation'
import { useFeedbackStore } from '../stores/feedback'
import { useBandCutStore } from '../stores/bandCut'
import { WALK_KEY_LABEL as KEY, type WalkFeedbackState } from './walkKey'
import { ESC_LAYER_TIP } from '../annotate/escLayers'
import { BAR_LABELS as L, PATH_SEP, SEL_NA as NA, SEL_NONE as NONE, slotText } from '../render/selSnapshot'
import type { Slot } from '../render/select'
import { bi, biJoin, tipText, type Bi } from '../i18n/tipText'

const props = defineProps<{ feedback?: WalkFeedbackState }>()
const emit = defineEmits<{ (e: 'feedback'): void }>()
const FB_TIP: Record<WalkFeedbackState, Bi> = {
  on: bi('give feedback on what is selected (Enter, or double-click it on the chart)',
         '对选中的那一个写 feedback（Enter，或在图上双击它）'),
  off: bi('select a buy point, a hit on it, a family of hits, or a feedback to give feedback on it; '
    + 'or a 事件 on a band to say how to cut it',
          '选一个 buy point、它上面的一个 hit、一族 hit 或一条 feedback，才能对它写 feedback；'
    + '或选 band 上的一个事件，说它该怎么切'),
  open: bi('close the feedback panel (Esc)', '关掉 feedback 面板（Esc）'),
}
/** 选中的是副图 band 上的事件(开的是 `cut` 面板)、或 `cut` 面板开着时的悬停;waiting:`cut` 面板正等你在主图上拖一段
 *  (补认的日期),这时按 Esc 只退出等待 */
const CUT_TIP = {
  on: bi('say how to cut the selected 事件 (Enter)', '说选中的事件该怎么切（Enter）'),
  open: bi('close the cut panel (Esc)', '关掉 cut 面板（Esc）'),
  waiting: bi('close the cut panel (Esc twice: the first only stops waiting for a drag on the chart)',
              '关掉 cut 面板（按两次 Esc：第一次只是不再等你在图上拖一段）'),
} as const
/** 九格各自的悬停(值写在冒号后面;不适用时注明) */
const KIND_TIP = bi('what is selected', '选中的是什么')
const NODE_TIP = bi('the node it belongs to', '它所属的 node')
const DATE_TIP = bi('its day, or its start→end', '它的日子，或它的起→止')
const NAME_TIP = bi('its name: sample letter and judgment, or 特征名', '它的名字：sample 字母和 judgment，或特征名')
const DIFF_TIP = bi('how it differs from the others on the same day: the first part that differs, and where it ends',
                    '它和同一天其他几个的区别：第一处不同的地方，以及它到哪结束')
const IN_TIP = bi('what it belongs to, outermost first; the last one is where Esc goes back to',
                  '它属于什么，由外到内；最后一个就是 Esc 退到的地方')
const PAIR_TIP = bi('pair query: 1 of 2 事件 picked; Shift+click a second 事件', 'pair 查询：两个事件已选 1 个；Shift+click 第二个事件')

const view = useViewStore()
const ann = useAnnotationStore()
const fb = useFeedbackStore()
const bandCut = useBandCutStore()
/** feedback 按钮的悬停:开着的、或按下去会开的是 `cut` 面板时照它写(反馈面板优先,同 KlineChart.vue 的开法) */
const fbTip = computed<Bi | null>(() => {
  const st = props.feedback
  if (!st) return null
  if (st === 'open' && !fb.panel && bandCut.draft) return bandCut.escTop === 'await_drag' ? CUT_TIP.waiting : CUT_TIP.open
  if (st === 'on' && !fb.selTarget && bandCut.target) return CUT_TIP.on
  return FB_TIP[st]
})

const info = computed(() => view.selInfo)
/** name 那格是用户起的名字(框的特征名)时,按「用户内容」的样子写;样本的字母与判断、空值 none 是程序固定词 */
const userNamed = computed(() => info.value?.kind === 'box' && info.value.name !== NONE)
const dayText = computed(() => (info.value ? slotText(info.value.day) : null))
const stackText = computed(() => (info.value ? slotText(info.value.stack) : null))

// in:由外到内;放不下时从最外一节起省成 `…›`
const inEl = ref<HTMLElement | null>(null)
const inChars = ref(400)
const widthOf = (s: string): number => [...s].reduce((n, ch) => n + (ch.charCodeAt(0) > 0x2e7f ? 2 : 1), 0)
const inFull = computed(() => (info.value?.in.length ? info.value.in.join(PATH_SEP) : null))
const inShown = computed(() => {
  const segs = info.value?.in ?? []
  if (segs.length === 0) return null
  const avail = inChars.value - (L.in.length + 2)
  let parts = segs
  let text = parts.join(PATH_SEP)
  while (widthOf(text) > avail && parts.length > 1) {
    parts = parts.slice(1)
    text = `…›${PATH_SEP.slice(2)}${parts.join(PATH_SEP)}`
  }
  return text
})
let ro: ResizeObserver | null = null
onMounted(() => {
  const el = inEl.value
  if (!el || typeof ResizeObserver === 'undefined') return
  const probe = document.createElement('span')
  probe.textContent = '0000000000'
  probe.style.cssText = 'position:absolute;visibility:hidden;white-space:pre'
  el.appendChild(probe)
  const cw = probe.getBoundingClientRect().width / 10
  el.removeChild(probe)
  const measure = () => { if (cw > 0) inChars.value = Math.floor(el.clientWidth / cw) }
  ro = new ResizeObserver(measure)
  ro.observe(el)
  measure()
})
onBeforeUnmount(() => { ro?.disconnect(); ro = null })

const cellTip = (what: Bi, value: string | null | undefined): Bi =>
  (value ? biJoin([what, bi(': ', '：'), value]) : biJoin([what, bi(' (not applicable)', '（不适用）')]))
/** 键槽的悬停:按槽的走法(进去 / 同一层前后)写,不解析槽上的字 */
function slotTip(key: string, s: Slot | null, moves: Bi): Bi {
  const text = s ? slotText(s) : null
  if (!s || !text) return bi(`${key}: nothing to go to from here`, `${key}：从这里没有可去的地方`)
  const there = s.mode === 'into'
    ? bi(`${key} goes into them (${s.noun} ×${s.n}); `, `${key} 进到它们里面（${s.noun} ×${s.n}）；`)
    : bi(`${key} goes to the previous / next one on this level (${text}); `, `${key} 去这一层的上一个 / 下一个（${text}）；`)
  return biJoin([there, moves])
}
const dayTip = computed(() => slotTip(KEY.pos, info.value?.day ?? null, bi('the vertical line moves', '竖线跟着动')))
const stackTip = computed(() => slotTip(KEY.stack, info.value?.stack ?? null,
                                        bi('the vertical line stays on the same day', '竖线停在同一天')))
const escActive = computed(() => !!info.value || !!fb.panel || !!bandCut.draft || (view.annotating && !!ann.tool)
  || view.shiftPairPending)
const escTip = computed<Bi>(() => {
  if (fb.escTop) return ESC_LAYER_TIP[fb.escTop]
  if (fb.panel) return bi('Esc: close the feedback panel', 'Esc：关掉 feedback 面板')
  if (bandCut.escTop) return ESC_LAYER_TIP[bandCut.escTop]
  if (bandCut.draft) return bi('Esc: close the cut panel', 'Esc：关掉 cut 面板')
  if (view.annotating && ann.tool) return bi('Esc: turn off the tool', 'Esc：关掉工具')
  if (view.shiftPairPending) return bi('Esc: cancel the pair query', 'Esc：取消 pair 查询')
  if (info.value) {
    const to = info.value.escTo
    return to ? bi(`Esc: up: ${to}`, `Esc：退到 ${to}`) : bi('Esc: clear', 'Esc：清掉选中')
  }
  return bi('Esc: nothing to go back from', 'Esc：没有可退的')
})
</script>

<style scoped>
/* 滚动容器外的独立条件行,位于 divider 与 sub-outer 之间;compare / app 下常驻,高度固定,canvas 内容绝对位置不动。
   九格固定宽度、固定顺序(in 占余下的宽度),格之间一道细竖线。程序固定文字:等宽、黑字;不适用:灰;键名用细边小键帽。 */
.walk-bar {
  display: flex;
  height: 18px;
  line-height: 18px;
  padding: 0 4px;
  font-size: 12px;
  font-family: ui-monospace, "JetBrains Mono", "DejaVu Sans Mono", Consolas, monospace;
  color: #111111;
  background: #eef0f3;
  border-radius: 3px;
  user-select: none;
  flex-shrink: 0;
  white-space: nowrap;
  overflow: hidden;
}
.cell {
  position: relative;
  flex: 0 0 auto;
  box-sizing: content-box;
  padding: 0 6px;
  overflow: hidden;
  text-overflow: ellipsis;
  cursor: default;
}
.cell + .cell { border-left: 1px solid #b9bfc8; }
.c-kind { width: 18ch; }
.c-node { width: 15ch; }
.c-date { width: 28ch; }
.c-name { width: 17ch; }
.c-diff { width: 24ch; }
.c-in { flex: 1 1 20ch; min-width: 20ch; }
.c-day { width: 21ch; }
.c-stack { width: 22ch; }
.c-pair { width: 9ch; }
.c-esc { width: 5ch; }
.c-fb { padding: 0 2px 0 6px; }
.fb-open {
  font: inherit;
  line-height: 14px;
  padding: 0 5px;
  border: 1px solid #9aa1ab;
  border-radius: 3px;
  background: #ffffff;
  color: #111111;
  cursor: pointer;
}
.fb-open.on { border: 1px solid #111111; box-shadow: inset 0 0 0 1px #111111; font-weight: 700; }
.fb-open.off { color: #6b7078; border-color: #c3c8d0; background: #eef0f3; cursor: default; }
.lb { margin-right: 1ch; }
.na { color: #6b7078; }
.kind {
  display: inline-block;
  line-height: 12px;
  padding: 0 4px;
  background: #ffffff;
  border: 2px solid #111111;
  border-radius: 2px;
  font-weight: 700;
}
.user {
  font-family: system-ui, "Noto Sans CJK SC", sans-serif;
  background: #dde1e7;
  padding: 0 3px;
  border-radius: 2px;
}
kbd {
  font-family: inherit;
  font-size: 11px;
  line-height: 13px;
  padding: 0 3px;
  margin-right: 1ch;
  border: 1px solid #9aa1ab;
  border-radius: 3px;
  background: #ffffff;
  color: #111111;
}
kbd.off { color: #6b7078; border-color: #c3c8d0; background: #eef0f3; }
</style>
