<template>
  <div class="flow-panel" data-testid="flow-panel">
    <table class="steps">
      <template v-for="s in nav.steps" :key="s.no">
      <tr v-if="s.name === 'look' || s.name === 'ask'">
        <td colspan="2"><div v-if="s.name === 'look'" class="sec" data-testid="flow-panel-between"
                             :title="tipText(BETWEEN_ROUNDS_TIP)">between rounds</div>
          <div v-else class="sec" data-testid="flow-panel-round" :title="tipText(roundLabelTip(nav))">{{ roundLabel(nav) }}</div></td>
      </tr>
      <tr :class="{ cur: s.current }" data-testid="flow-panel-step" :data-name="s.name" :data-current="String(s.current)">
        <td class="key name">{{ s.name }}({{ s.who }})</td>
        <td class="say"><template v-for="(seg, i) in s.text.does" :key="i"><button
            v-if="i > 0" type="button" class="qbtn" data-testid="flow-panel-questions" data-flow-jump
            :title="tipText(QUESTIONS_TIP)" @click="emit('jump')">questions</button>{{ tipText(seg) }}</template><span
            class="done">{{ tipText(DONE_LABEL) }}</span>{{ tipText(s.text.done) }}</td>
      </tr>
      </template>
    </table>
    <div class="say ways" data-testid="flow-panel-ways">{{ tipText(OTHER_WAYS) }}</div>

    <div class="sec" :title="tipText(NUMBERS_TIP)">numbers</div>
    <div v-if="numbers.round" class="prow" data-testid="flow-numbers-round">
      <span class="key lead" :title="tipText(roundTip(numbers.round))">round <span class="val">{{
        numbers.round.ordinal ?? numbers.round.round }}</span></span>
      <span class="key" :title="tipText(ASKED_TIP)">asked</span><span class="val" data-testid="flow-asked">{{ numbers.round.asked }}</span>
      <span class="key" :title="tipText(ANSWERED_TIP)">answered</span><span class="val" data-testid="flow-answered">{{
        numbers.round.answered }}</span>
      <span class="key" :title="tipText(OPEN_TIP)">open</span><span class="val" data-testid="flow-open">{{ numbers.round.open }}</span>
      <span class="key" :title="tipText(changedTip(numbers.round))">changed</span><span class="val" data-testid="flow-changed"
            :title="tipText(changedTip(numbers.round))">{{ numbers.round.changed ?? 'null' }}</span>
    </div>
    <div class="prow" data-testid="flow-numbers-between">
      <span class="key lead" :title="tipText(BETWEEN_TIP)">between</span>
      <span class="key" :title="tipText(BETWEEN_ASKED_TIP)">asked</span><span class="val" data-testid="flow-between-asked">{{
        numbers.between.asked }}</span>
      <span class="key" :title="tipText(OPEN_TIP)">open</span><span class="val" data-testid="flow-between-open">{{
        numbers.between.open }}</span>
    </div>
    <div v-if="numbers.earlier" class="prow" data-testid="flow-numbers-earlier">
      <span class="key lead" :title="tipText(EARLIER_TIP)">earlier</span>
      <span class="key" :title="tipText(EARLIER_TIP)">open</span><span class="val" data-testid="flow-earlier-open">{{
        numbers.earlier }}</span>
    </div>

    <!-- 工具毛病的两节:在等他的,记下、还没修好的 -->
    <div class="tools" data-testid="flow-tools">
      <div class="sec" data-testid="flow-waiting-head"
           :title="tipText(waitingTip(nav.toolWaiting, fixItems.waiting))">tool_needs_you {{ nav.toolWaiting }}</div>
      <div v-for="k in waitsIn(fixItems.waiting)" :key="k" class="say" data-testid="flow-waiting-todo">{{ tipText(waitsTodo(k, fixItems.waiting)) }}</div>
      <table v-if="fixItems.waiting.length" class="fixes" data-testid="flow-waiting-items">
        <tr v-for="(x, i) in fixItems.waiting" :key="i" data-testid="flow-waiting-item" :data-waits="x.waits">
          <td class="key" :title="tipText(waitsTodo(x.waits, [x]))">{{ WAITS_WORD[x.waits] }}</td>
          <td><span class="word" :title="tipText(fixItemTip(x))">{{ x.text }}</span></td>
        </tr>
      </table>
      <div class="sec" data-testid="flow-noted-head" :title="tipText(notedTip(fixItems.fixing))">tool_noted {{ nav.noted }}</div>
      <div v-for="k in heldIn(fixItems.fixing)" :key="k" class="say" data-testid="flow-held-todo">{{ tipText(HELD_TODO[k]) }}</div>
      <div v-if="goingText(fixItems.fixing)" class="say" data-testid="flow-going">{{ tipText(goingText(fixItems.fixing)!) }}</div>
      <table v-if="fixItems.fixing.length" class="fixes" data-testid="flow-noted-items">
        <tr v-for="(x, i) in fixItems.fixing" :key="i" data-testid="flow-noted-item" :data-source="x.source">
          <td class="key" :title="tipText(notedLead(x).tip)">{{ notedLead(x).word }}</td>
          <td><span class="word" :title="tipText(fixItemTip(x))">{{ x.text }}</span></td>
        </tr>
      </table>
    </div>
  </div>
</template>

<script setup lang="ts">
/**
 * 流程面板(点页头流程导航打开,从导航往下展开;开关与弹层规矩在 FlowNav.vue),五节:
 * - between rounds 与 round N(还没开的写 next round N):前一节只有 look,后一节是一轮的三步 ask、answer、revise,分法同导航;
 *   各一行——步名与该谁、做什么、做完怎么告诉会话(annotate/progress.ts 的 STEP_TEXT;
 *   导航上每步的悬停只一句,完整说明在这里);当前一步那行加黑框和底部粗线,同导航;answer 那行的 questions 是跳到左栏 questions
 *   页的按钮,同导航上的 questions N(点它由 FlowNav.vue 关上面板再跳)。末尾是几种别的做法(OTHER_WAYS)。
 * - numbers:numbers_round 那一轮摆了几道、答了几道、还剩几道、改了几处,行首写第几轮(没有开着的轮时是已经交还的
 *   上一轮);两轮之间摆的题另起一行;更早几轮还没答的题有就再起一行(annotate/progress.ts 的 flowNumbers)。三行的
 *   open 加起来就是导航上 questions N 的 N。changed 为 null 时写 null,悬停按开着的这一轮、已经交还的上一轮分开说
 *   为什么没有(changedTip)。
 * - tool_needs_you N:在维修窗口里等他的工具毛病几条(为 0 也写);有就写出要他做什么、去哪个窗口(waitsTodo,有哪种写哪种),
 *   下面一条一行:fixed(改好了等他看图)或 undecided(等他定)、那句话,悬停写原话和让他多花了什么(annotate/progress.ts 的
 *   WaitingItem)。只看不操作:看图、回话在那个窗口里。
 * - tool_noted N:记下、还没处理的几条,一条一行:来源、那句话;没有人在做、要他说了才动的两种,来源的位置写
 *   not_fixing(先不修的)、paused(停着的大件),节里另写一句怎么让它动起来(HELD_TODO,有哪种写哪种);
 *   不用他管的那几条另写一句在修或排着(goingText),不写出来,只看得到来源,不知道有没有人在做。
 *   只看不操作:哪里不对在客服说,在标注对话里说了也会记下。
 *   两节一起在自己里面滚,要他做的那一节在前,面板不出窗口。
 * 说明句(做什么、做完、别的做法)是显示出来的说明句,同悬停说明一样随 tip 的语言切换。程序固定文字等宽黑字;tool_needs_you、
 * tool_noted 两节的那句话是业务内容,正常字体加浅灰底。
 */
import {
  DONE_LABEL, HELD_TODO, OTHER_WAYS, WAITS_WORD, changedTip, fixItemTip, goingText, heldIn, notedLead, notedTip, roundLabel,
  roundLabelTip, waitingTip, waitsIn, waitsTodo,
  type FixItems, type FlowNav, type FlowNumbers, type RoundNumbers,
} from '../annotate/progress'
import { bi, tipText, type Bi } from '../i18n/tipText'

defineProps<{ nav: FlowNav; numbers: FlowNumbers; fixItems: FixItems }>()
const emit = defineEmits<{ jump: [] }>()

const BETWEEN_ROUNDS_TIP = bi('between rounds: no round is in progress', 'between rounds：两轮之间，没有轮在走')
const QUESTIONS_TIP = bi('open the questions page in the left column', '打开左栏 questions 页')
const NUMBERS_TIP = bi('numbers: questions of the round in progress (or of the last round, when none is in progress) and '
                       + 'how many places it changed; questions put between rounds on a line of their own',
                       'numbers：这一轮（没有开着的轮时是上一轮）的题和改了几处；两轮之间摆的题另起一行')
const ASKED_TIP = bi('asked: questions put in this round', 'asked：这一轮摆了几道题')
const ANSWERED_TIP = bi('answered: how many of them are answered, on the page or in the session',
                        'answered：其中答了几道，在页面上答的、在会话里答的都算')
/** round、between 两行的 open 同义:摆的那几道里还剩几道没答 */
const OPEN_TIP = bi('open: how many of them still wait for your answer', 'open：其中还剩几道没答')
const BETWEEN_TIP = bi('between: questions put between two rounds; they belong to no round',
                       'between：两轮之间摆的题，不属于哪一轮')
const BETWEEN_ASKED_TIP = bi('asked: questions put between rounds', 'asked：两轮之间摆了几道题')
const EARLIER_TIP = bi('earlier: questions put in earlier rounds that still wait for your answer; they are counted in '
                       + 'questions N too',
                       'earlier：更早几轮摆的、还没答的题；它们也算在 questions N 里')

/** 行首 round N 的悬停:开着的这一轮,或没有开着的轮时已经交还的上一轮。 */
function roundTip(r: RoundNumbers): Bi {
  return r.handedBack
    ? bi(`round: no round is in progress, so the numbers are about the last round, already handed back (${r.round})`,
         `round：没有开着的轮，说的是已经交还的上一轮（${r.round}）`)
    : bi(`round: the numbers are about the round in progress (${r.round})`, `round：说的是开着的这一轮（${r.round}）`)
}
</script>

<style scoped>
/* 字体与色值见 App.vue 的 :root 变量。程序固定文字等宽黑色,工具毛病两节的那句话正常字体加浅灰底。当前一步靠黑框和底部粗线
   认出,同导航 */
/* 面板最高到窗口下沿(56 是页头、面板的边与内距,加 8 的空),放不下时只有工具毛病那一块压矮、自己滚 */
.flow-panel { display: flex; flex-direction: column; max-height: calc(100vh - 56px); }
.flow-panel > * { flex: none; }
.flow-panel > .tools { flex: 0 1 auto; min-height: 60px; overflow-y: auto; }
.sec, .key, .val, .say, .qbtn { font-family: var(--mono); font-size: 12px; color: var(--ink); }
.sec { font-size: 11px; font-weight: 700; padding: 6px 0 3px; margin-bottom: 4px; border-bottom: 1px solid var(--line); }
.sec:first-child { padding-top: 0; }
.tools > .sec:first-child { padding-top: 6px; }
.steps { border-collapse: collapse; }
.steps td { padding: 2px 4px; vertical-align: top; line-height: 1.55; }
.steps td.name { white-space: nowrap; padding-right: 12px; }
.steps .sec { margin: 0 -4px 2px; }
.steps tr:first-child .sec { padding-top: 0; }
.steps tr.cur { outline: 1.5px solid var(--ink); outline-offset: -1px; }
.steps tr.cur td { box-shadow: inset 0 -2px 0 var(--ink); }
.say { line-height: 1.55; }
.done { font-weight: 700; }
.ways { margin-top: 6px; padding: 0 4px; white-space: pre-line; }
.qbtn {
  line-height: 16px; padding: 0 5px; border: 1px solid var(--line-strong); border-radius: 3px; background: #fff;
  cursor: pointer;
}
.qbtn:focus:not(:focus-visible) { outline: none; }
.prow { display: flex; align-items: center; gap: 6px; margin: 4px 0; white-space: nowrap; }
.lead { min-width: 76px; }
.fixes { border-collapse: collapse; }
.fixes td { padding: 2px 10px 2px 0; vertical-align: baseline; line-height: 1.55; }
.fixes td.key { white-space: nowrap; }
.word {
  font-size: 13px; color: var(--ink); background: var(--chip-bg); padding: 1px 6px; border-radius: 3px;
  white-space: pre-wrap; overflow-wrap: anywhere; box-decoration-break: clone; -webkit-box-decoration-break: clone;
}
</style>
