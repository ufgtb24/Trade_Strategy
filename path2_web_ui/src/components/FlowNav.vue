<template>
  <!-- 不挂 data-feedback-keep:点 pattern 下拉、questions N 都是换上下文,开着的作答面板照旧关 -->
  <div class="flow-nav" data-testid="flow-nav">
    <div class="grp" data-testid="pattern-group">
      <PatternPicker :value="ann.currentPattern" tid="top-pattern" :tip="pickerTip" clip
                     @pick="ann.setCurrentPattern($event)" />
    </div>
    <template v-if="prog.nav">
      <span v-if="prog.nav.ordinal !== null" class="grp" data-testid="flow-round" :title="tipText(ROUND_TIP)">
        <span class="key">round</span><span class="val">{{ prog.nav.ordinal }}</span>
      </span>
      <div class="steps" data-testid="next-group" :data-step="prog.nav.step">
        <template v-for="s in prog.nav.steps" :key="s.no">
          <span :class="['step', { cur: s.current }]" data-testid="flow-step" :data-name="s.name"
                :data-current="String(s.current)" :aria-current="s.current ? 'step' : undefined"
                :title="tipText(s.tip)">{{ s.name }}<span class="who" data-testid="flow-who">{{ s.who }}</span><button
              v-if="s.name === 'answer'" type="button" class="qbtn" data-testid="next-open"
              :title="tipText(QUESTIONS_TIP)" @click="finder.jumpToQuestions()">questions {{ prog.nav.open }}</button></span>
          <span class="arr">{{ s.no < TOTAL_STEPS ? '→' : '↻' }}</span>
        </template>
      </div>
      <span v-if="prog.nav.fixing" class="grp" data-testid="flow-fixing" :title="tipText(FIXING_TIP)">
        <span class="key">fixing</span><span class="val">{{ prog.nav.fixing }}</span>
      </span>
      <span v-if="prog.nav.toMerge" class="grp" data-testid="flow-to-merge" :title="tipText(TO_MERGE_TIP)">
        <span class="key">to_merge</span><span class="val">{{ prog.nav.toMerge }}</span>
      </span>
    </template>
    <!-- 还没取到进度、取失败:四步不画(取失败时那里写 load_failed),questions N 照常(题数不靠进度) -->
    <template v-else>
      <div v-if="prog.status === 'load_failed'" class="steps" data-testid="next-group">
        <span class="status" data-testid="next-status" :title="tipText(NEXT_FAILED_TIP)">load_failed</span>
      </div>
      <button type="button" class="qbtn" data-testid="next-open" :title="tipText(QUESTIONS_TIP)"
              @click="finder.jumpToQuestions()">questions {{ prog.open }}</button>
    </template>
  </div>
</template>

<script setup lang="ts">
/**
 * 页头的流程导航(只在标注块,紧跟块页签;页头见 TopBar.vue),一行写全:
 *   [pattern ▾]  round N  [look you] → ask skill → answer you [questions N] → revise skill ↻  fixing N  to_merge N
 * - pattern 下拉在最前,不写键名:当前 pattern,管三样——新放的 sample 归它、导航说它、compare / app 用它的 app。三种
 *   看法下都能切;app、compare 下切到没有 app 的 pattern 就回到 annotate(stores/appLink.ts)。名字长了截短,完整的在悬停。
 * - round N:第几轮;四步横排,每步写该谁,当前一步加黑框和底部粗线(同按下的按钮,不靠颜色);每步的悬停写这一步
 *   做什么、做完怎么告诉会话、还能做什么。推导见 annotate/progress.ts 的 flowNav,状态在 stores/progress.ts。
 * - questions N(answer 那步里):当前 pattern 还没答的题数,字和左栏页签同名。在哪一步都显示、都能点:点它展开左栏、
 *   切到 questions 页、滚到这个 pattern 第一道没答的题(stores/finder.ts 的 jumpToQuestions);不自动切页签。
 * - fixing N、to_merge N:修工具的两个数,为 0 不显示。
 * - 还没取到进度:只有 pattern 下拉和 questions N;取失败:四步的位置写 load_failed(窗口重新拿到焦点时再取),
 *   questions N 照常。
 * 别的 pattern 有轮在走时导航不改说它,由通知区的 other 一块说(NoticeArea.vue)。
 */
import { computed } from 'vue'
import { useAnnotationStore } from '../stores/annotation'
import { useFinderStore } from '../stores/finder'
import { useProgressStore } from '../stores/progress'
import { TOTAL_STEPS } from '../annotate/progress'
import { bi, biJoin, tipText, type Bi } from '../i18n/tipText'
import PatternPicker from './PatternPicker.vue'

const PATTERN_TIP = bi('the current pattern; it decides three things: new samples go to it, the round and steps next to it '
                       + 'are about it, compare / app use its app',
                       '当前 pattern，管三样：新放的 sample 归它，旁边的 round 和四步说的是它，compare / app 用它的 app')
const ROUND_TIP = bi('round: which round of this pattern, counted from 1 (rounds of the old flow count too); at look it is '
                     + 'the round about to open',
                     'round：这个 pattern 的第几轮，从 1 数（旧流程走完的轮也算）；停在 look 时是即将开的那一轮')
const QUESTIONS_TIP = bi('questions of this pattern waiting for your answer; click to open the questions page in the left column',
                         '这个 pattern 还没答的题；点它打开左栏 questions 页')
const FIXING_TIP = bi('fixing: tool problems you pointed out that are still being fixed (the same count the session gives '
                      + 'when a round opens)',
                      'fixing：你指出的工具毛病里还在修的条数（和开轮时会话说的「还在修」同数）')
const TO_MERGE_TIP = bi('to_merge: tool problems already fixed; the session lists them when the next round opens and '
                        + 'merges the fixes after you reply "ok"',
                        'to_merge：已经修好的工具毛病；下一次开轮时会话列给你，你回「好」才合进来')
const NEXT_FAILED_TIP = bi('could not fetch which step the round is at; it is fetched again when the window gets focus',
                           '没取到这一轮走到哪一步；窗口重新拿到焦点时再取')

const ann = useAnnotationStore()
const finder = useFinderStore()
const prog = useProgressStore()

/** pattern 下拉的悬停:完整的名字(下拉上可能截短了)在头一行 */
const pickerTip = computed<Bi>(() =>
  (ann.currentPattern === null ? PATTERN_TIP : biJoin([ann.currentPattern, '\n', PATTERN_TIP])))
</script>

<style scoped>
/* 字体与色值见 App.vue 的 :root 变量。程序固定文字等宽黑字;当前一步靠黑框和底部粗线认出,别的步留同样宽的透明框,
   换步时宽高不跳 */
.flow-nav { display: flex; align-items: center; gap: 6px 8px; flex: none; }
.grp { display: flex; align-items: center; gap: 6px; }
.key, .val, .status, .arr { font-family: var(--mono); font-size: 12px; color: var(--ink); }
.status { padding: 0 6px; border: 1px solid var(--ink); border-radius: 3px; }
.steps { display: flex; align-items: center; gap: 3px; }
.step {
  display: inline-flex; align-items: center; font-family: var(--mono); font-size: 12px; line-height: 18px; color: var(--ink);
  padding: 1px 5px; border: 1.5px solid transparent; border-radius: 3px; cursor: help;
}
.step.cur { border-color: var(--ink); box-shadow: inset 0 -2px 0 var(--ink); }
.who { margin-left: 4px; }
.qbtn {
  font-family: var(--mono); font-size: 12px; line-height: 16px; color: var(--ink); margin-left: 5px; padding: 0 5px;
  border: 1px solid var(--line-strong); border-radius: 3px; background: #fff; cursor: pointer;
}
.qbtn:focus:not(:focus-visible) { outline: none; }
</style>
