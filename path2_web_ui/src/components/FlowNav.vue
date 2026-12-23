<template>
  <!-- 不挂 data-feedback-keep:点 pattern 下拉、questions N 都是换上下文,开着的作答面板照旧关(有没存的先问)。打开流程面板的部分与
       面板本身不关作答面板,由 keepPress 认领(见下面的说明) -->
  <div class="flow-nav" data-testid="flow-nav">
    <div class="grp" data-testid="pattern-group">
      <PatternPicker :value="ann.currentPattern" tid="top-pattern" :tip="pickerTip" clip
                     @pick="pickPattern" />
    </div>
    <template v-if="prog.nav">
      <!-- 打开流程面板的部分:pattern 下拉之后、连同末尾 ▾ 的一整段;点它的任何地方(questions N 除外)开关面板 -->
      <div ref="openerEl" :class="['opener', { open }]" data-testid="flow-opener" role="button"
           :aria-expanded="open" @click="pop.toggle(KEY)">
        <div class="steps" data-testid="next-group" :data-step="prog.nav.step">
          <div v-for="p in parts" :key="p.kind" :class="['part', p.kind, { off: !p.on }]" data-testid="flow-part"
               :data-kind="p.kind" :data-on="String(p.on)">
            <span v-if="p.kind === 'round'" class="label" data-testid="flow-round"
                  :title="tipText(roundLabelTip(prog.nav))">{{ roundLabel(prog.nav) }}</span>
            <template v-for="(s, i) in p.steps" :key="s.no">
              <span v-if="i > 0" class="arr">→</span>
              <span :class="['step', { cur: s.current }]" data-testid="flow-step" :data-name="s.name"
                    :data-current="String(s.current)" :aria-current="s.current ? 'step' : undefined"
                    :title="tipText(s.tip)">{{ s.name }}(<span data-testid="flow-who">{{ s.who }}</span>)<button
                  v-if="s.name === 'answer'" type="button" class="qbtn" data-testid="next-open" data-flow-jump
                  :title="tipText(QUESTIONS_TIP)" @click.stop="jump">questions {{ prog.nav.open }}</button></span>
            </template>
          </div>
        </div>
        <span v-if="prog.nav.toolWaiting" class="grp" data-testid="flow-waiting"
              :title="tipText(waitingTip(prog.nav.toolWaiting, prog.fixItems.waiting))">
          <span class="key">tool_needs_you</span><span class="val">{{ prog.nav.toolWaiting }}</span>
        </span>
        <span v-if="prog.nav.noted" class="grp" data-testid="flow-noted" :title="tipText(notedTip(prog.fixItems.fixing))">
          <span class="key">tool_noted</span><span class="val">{{ prog.nav.noted }}</span>
        </span>
        <button type="button" class="caret" data-testid="flow-caret" :title="tipText(CARET_TIP)">▾</button>
      </div>
      <!-- mousedown.prevent:点面板里不夺焦点(焦点留在正在打字的输入框里) -->
      <div v-if="open && prog.numbers" ref="panelEl" class="pop" data-testid="flow-pop" @mousedown.prevent>
        <FlowPanel :nav="prog.nav" :numbers="prog.numbers" :fix-items="prog.fixItems" @jump="jump" />
      </div>
    </template>
    <!-- 还没取到进度、取失败:look 与一轮都不画(取失败时那里写 load_failed),questions N 照常(题数不靠进度) -->
    <template v-else>
      <div v-if="prog.status === 'load_failed'" class="steps" data-testid="next-group">
        <span class="status" data-testid="next-status" :title="tipText(NEXT_FAILED_TIP)">load_failed</span>
      </div>
      <button type="button" class="qbtn" data-testid="next-open" :title="tipText(QUESTIONS_TIP)"
              @click="jump">questions {{ prog.open }}</button>
    </template>
  </div>
</template>

<script setup lang="ts">
/**
 * 页头的流程导航(只在标注块,紧跟块页签;页头见 TopBar.vue),一行写全:
 *   [pattern ▾]  [look(you)] ┃ next round N  ask(skill) → answer(you) [questions N] → revise(skill) ┃  tool_needs_you N  tool_noted N  ▾
 * - pattern 下拉在最前,不写键名:当前 pattern,管三样——新放的 sample 归它、导航说它、compare / app 用它的 app。三种
 *   看法下都能切;app、compare 下切到没有 app 的 pattern 就回到 annotate(stores/appLink.ts)。名字长了截短,完整的在悬停。
 * - 分两段:look 是两轮之间(没有轮在走),不是一轮里的步;两道竖线之间是一轮,左边那道就是新一轮开始的地方,紧跟着写第几轮
 *   (在走的 round N,还没开的 next round N)和三步。现在在哪一段,哪一段是黑字,另一段是灰字(questions N 总是黑的,随时
 *   能点)。每步括号里写该谁,当前一步加黑框和底部粗线(同按下的按钮);每步的悬停只一句(步名、该谁、做什么),完整说明在
 *   流程面板里。推导见 annotate/progress.ts 的 flowNav、roundLabel,状态在 stores/progress.ts。
 * - questions N(answer 那步里):当前 pattern 还没答的题数,字和左栏页签同名。在哪一步都显示、都能点:点它展开左栏、
 *   切到 questions 页、滚到这个 pattern 第一道没答的题(stores/finder.ts 的 jumpToQuestions);不自动切页签(走到这一步
 *   就自动翻页,会打断正在 rally 里翻图的人)。
 * - tool_needs_you N:在「修标注工具」窗口里等他看图、等他定的工具毛病几条(排在前面;悬停分开说);
 *   tool_noted N:记下、还没处理的几条。为 0 都不显示。
 * - 末尾 ▾:点 pattern 下拉之后的这一整段(questions N 除外)开关流程面板(FlowPanel.vue):从导航往下展开,非模态,
 *   照弹层共用的开关规矩(stores/popovers.ts,key flow):一个时刻只开一个(开它会关掉显示设置、通知下拉)、Esc 只关它、
 *   点外面收回、再点这一段也收回。面板开着时点 pattern 下拉,照规矩第一下只收起面板。questions N 在这一段里面,照
 *   规矩算按在流程面板的开关上:显示设置、通知下拉开着时点它,这一下不吞,收起那个弹层并照常跳到 questions 页。
 * - 作答面板(feedback、cut 面板)开着时:打开面板的这一段和面板本身只是看说明,不关作答面板;导航上的 questions N 和
 *   面板 answer 那行的 questions 是去答题,照点左栏页签那样关它,并收起流程面板。两个跳转按钮嵌在不关作答面板的地方里
 *   面,所以不用 data-feedback-keep(它按祖先认,里面的按钮也会算进去),改由 keepPress 认领:按在打开面板的那一段或
 *   面板里、又不在带 data-flow-jump 的按钮上。
 * - 还没取到进度:只有 pattern 下拉和 questions N;取失败:这两段的位置写 load_failed(窗口重新拿到焦点时再取),
 *   questions N 照常;这两种时候没有打开面板的那一段。
 * 别的 pattern 有轮在走时导航不改说它,由通知区的 other 一块说(NoticeArea.vue)。
 */
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useAnnotationStore } from '../stores/annotation'
import { useFinderStore } from '../stores/finder'
import { usePopoverStore } from '../stores/popovers'
import { useProgressStore } from '../stores/progress'
import { notedTip, roundLabel, roundLabelTip, waitingTip } from '../annotate/progress'
import { bi, biJoin, tipText, type Bi } from '../i18n/tipText'
import FlowPanel from './FlowPanel.vue'
import PatternPicker from './PatternPicker.vue'
import { mayClosePanel } from '../stores/leaveDraft'
import { keepPress } from './pressKeep'

const PATTERN_TIP = bi('the current pattern; it decides three things: new samples go to it, the round and steps next to it '
                       + 'are about it, compare / app use its app',
                       '当前 pattern，管三样：新放的 sample 归它，旁边的 round 和各步说的是它，compare / app 用它的 app')
const QUESTIONS_TIP = bi('questions of this pattern waiting for your answer; click to open the questions page in the left column',
                         '这个 pattern 还没答的题；点它打开左栏 questions 页')
const NEXT_FAILED_TIP = bi('could not fetch which step the round is at; it is fetched again when the window gets focus',
                           '没取到这一轮走到哪一步；窗口重新拿到焦点时再取')
const CARET_TIP = bi('click anywhere from look to here to open a panel below: each step in full, the numbers of the '
                     + 'round, the tool problems waiting for you and those written down',
                     '点 look 到这里这一段的任何地方，往下打开一个面板：每一步的完整说明、这一轮的数、等你的和记下的工具毛病')

const KEY = 'flow'

const ann = useAnnotationStore()
/** 换当前 pattern;开着的面板里有没存的字先问一声(stores/leaveDraft.ts) */
function pickPattern(name: string | null) { if (name === ann.currentPattern || mayClosePanel()) ann.setCurrentPattern(name) }
const finder = useFinderStore()
const prog = useProgressStore()
const pop = usePopoverStore()

const open = computed(() => pop.current === KEY)

/** 导航的两段:两轮之间(look)与一轮(ask、answer、revise);on 是现在在这一段 */
const parts = computed(() => {
  const nav = prog.nav
  if (!nav) return []
  return [{ kind: 'look', on: !nav.inRound, steps: nav.steps.slice(0, 1) },
          { kind: 'round', on: nav.inRound, steps: nav.steps.slice(1) }]
})

/** pattern 下拉的悬停:完整的名字(下拉上可能截短了)在头一行 */
const pickerTip = computed<Bi>(() =>
  (ann.currentPattern === null ? PATTERN_TIP : biJoin([ann.currentPattern, '\n', PATTERN_TIP])))

/** 跳到答题(导航上的 questions N、面板 answer 那行的 questions):收起流程面板,展开左栏切到 questions 页 */
function jump() {
  pop.close(KEY)
  finder.jumpToQuestions()
}

const openerEl = ref<HTMLElement | null>(null)
const panelEl = ref<HTMLElement | null>(null)
let offs: (() => void)[] = []
onMounted(() => {
  offs = [
    pop.register({ key: KEY, root: () => panelEl.value, opener: () => openerEl.value }),
    keepPress((e) => {
      const t = e.target
      if (!(t instanceof Element) || t.closest('[data-flow-jump]')) return false
      return !!(openerEl.value?.contains(t) || panelEl.value?.contains(t))
    }),
  ]
})
onBeforeUnmount(() => { for (const off of offs) off() })
/** 面板画不出来了(窗口重新拿到焦点时取进度失败,打开面板的那一段和面板一起没了):关上,别让弹层开关还记着它开着
 *  ——不然下一次点哪里都被当成「点外面」吞掉(stores/popovers.ts),白点一下。同 NoticeArea.vue 里那种通知没了就关下拉 */
watch(() => !!(prog.nav && prog.numbers), (shown) => { if (!shown) pop.close(KEY) })
</script>

<style scoped>
/* 字体与色值见 App.vue 的 :root 变量。程序固定文字等宽黑字;当前一步靠黑框和底部粗线认出,别的步留同样宽的透明框,
   换步时宽高不跳 */
.flow-nav { position: relative; display: flex; align-items: center; gap: 6px 8px; flex: none; }
/* 打开面板的那一段:整段可点;面板开着时外沿一道黑线 */
.opener {
  display: flex; align-items: center; gap: 6px 8px; padding: 1px 3px; margin: -1px -3px; border-radius: 4px; cursor: pointer;
}
.opener.open { outline: 1px solid var(--ink); }
.grp { display: flex; align-items: center; gap: 6px; }
.grp + .grp { margin-left: 6px; }
.key, .val, .status, .arr { font-family: var(--mono); font-size: 12px; color: var(--ink); }
.status { padding: 0 6px; border: 1px solid var(--ink); border-radius: 3px; }
.steps { display: flex; align-items: center; gap: 8px; }
.part { display: flex; align-items: center; gap: 3px; }
/* 一轮从左边那道竖线开始、到右边那道结束 */
.part.round { padding: 0 6px; border: solid var(--ink); border-width: 0 2px; }
.label {
  font-family: var(--mono); font-size: 12px; font-weight: 700; line-height: 18px; color: var(--ink); padding: 1px 0;
  border: solid transparent; border-width: 1.5px 0; margin-right: 5px;
}
/* 现在不在的那一段是灰字;竖线与 questions N 照旧黑 */
.part.off .label, .part.off .step, .part.off .arr { color: var(--ink-off); }
.step {
  display: inline-flex; align-items: center; font-family: var(--mono); font-size: 12px; line-height: 18px; color: var(--ink);
  padding: 1px 5px; border: 1.5px solid transparent; border-radius: 3px;
}
.step.cur { border-color: var(--ink); box-shadow: inset 0 -2px 0 var(--ink); }
.qbtn {
  font-family: var(--mono); font-size: 12px; line-height: 16px; color: var(--ink); margin-left: 5px; padding: 0 5px;
  border: 1px solid var(--line-strong); border-radius: 3px; background: #fff; cursor: pointer;
}
.qbtn:focus:not(:focus-visible) { outline: none; }
.caret {
  font-family: var(--mono); font-size: 11px; line-height: 14px; color: var(--ink); padding: 0 3px;
  border: 1px solid var(--line-strong); border-radius: 3px; background: #fff; cursor: pointer;
}
.caret:focus:not(:focus-visible) { outline: none; }
/* 流程面板:从导航往下展开、左沿对齐导航,浮在图上;层级同显示设置弹层(DisplaySettings.vue)、通知下拉 */
.pop {
  position: absolute; top: calc(100% + 5px); left: 0; z-index: 10000005; width: max-content; min-width: 520px;
  max-width: 760px; padding: 6px 10px 8px; background: #fff; border: 1px solid var(--ink); border-radius: 4px;
  box-shadow: 0 6px 18px rgba(0, 0, 0, 0.22); cursor: default;
}
</style>
