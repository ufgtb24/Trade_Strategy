<template>
  <section class="question-list" data-testid="question-list">
    <div v-if="qs.lastAnswer" class="last" data-testid="question-last">
      <span class="key" :title="tipText(LAST_TIP)">answered</span>
      <span class="chip">{{ qs.lastAnswer.question.symbol }}</span>
      <span class="num">{{ qs.lastAnswer.question.date }}</span>
      <span class="key">{{ qs.lastAnswer.choice }}</span>
      <button type="button" class="ann-btn" data-testid="question-undo" :title="tipText(UNDO_TIP)" @click="qs.undo()">undo</button>
      <button type="button" class="ann-btn" :title="tipText(OK_TIP)" @click="qs.ackLast()">ok</button>
    </div>

    <span v-if="qs.status !== 'ready'" class="status"
          data-testid="questions-status" :title="tipText(STATUS_TIP[qs.status])">{{ qs.status === 'idle' ? 'loading' : qs.status }}</span>
    <span v-else-if="!qs.shown.length" class="status empty" data-testid="questions-status"
          :title="tipText(EMPTY_TIP)">empty</span>

    <div v-for="q in qs.visible" :key="`${q.pattern}/${q.id}`" :class="['q', { current: isCurrent(q) }]"
         data-testid="question-row" :data-question="q.id" :data-symbol="q.symbol" :data-date="q.date">
      <div class="head" :title="tipText(ROW_TIP)" @click="qs.select(q)">
        <span class="chip">{{ q.symbol }}</span>
        <span class="num">{{ q.date }}</span>
        <PatternNames :patterns="[q.pattern]" />
        <span class="key" :title="tipText(TYPE_TIP)">buy</span>
      </div>

      <div v-if="isCurrent(q)" class="card" data-testid="question-card">
        <div v-if="q.text" class="ann-biz say" data-testid="question-text">{{ q.text }}</div>
        <div v-if="q.about" class="kv">
          <span class="key" :title="tipText(ABOUT_TIP)">about</span>
          <span class="ann-biz say" data-testid="question-about">{{ q.about }}</span>
        </div>

        <div class="row">
          <button v-for="c in choiceOrder(q)" :key="c" type="button" :class="['ann-btn', { on: qs.draft.choice === c }]"
                  :data-testid="`question-choice-${c}`" :disabled="!bought" :title="tipText(choiceTip(c))"
                  @click="qs.choose(c)">{{ c }}<span v-if="shownRecommendation(q) === c" class="rec"
                                                      data-testid="question-rec" :title="tipText(REC_TIP)">rec</span></button>
          <span class="gap" />
          <button v-for="c in LATER_CHOICES" :key="c" type="button" :class="['ann-btn', { on: qs.draft.choice === c }]"
                  :data-testid="`question-choice-${c}`" :title="tipText(CHOICE_TIP[c])"
                  @click="qs.choose(c)">{{ c }}</button>
        </div>

        <div v-if="qs.draft.choice === 'no' || qs.draft.choice === 'other'" class="row" data-testid="question-scope">
          <span class="key" :title="tipText(SCOPE_TIP)">scope</span>
          <button type="button" :class="['ann-btn', { on: qs.draft.scope === 'point' }]" data-testid="question-scope-point"
                  :title="tipText(POINT_TIP)" @click="qs.setScope('point')">point</button>
          <button type="button" :class="['ann-btn', { on: qs.draft.scope === 'family' }]" data-testid="question-scope-family"
                  :disabled="!qs.ranges?.family" :title="tipText(qs.ranges?.family ? FAMILY_TIP : NO_FAMILY_TIP)"
                  @click="qs.setScope('family')">family</button>
        </div>

        <input class="ann-input note" data-testid="question-note" :value="qs.draft.note" placeholder="note"
               :title="tipText(NOTE_TIP)" @input="qs.setNote(($event.target as HTMLInputElement).value)"
               @keydown.enter.prevent="qs.save()" />
        <div v-if="refs.length" class="row" data-testid="question-refs">
          <span class="key" :title="tipText(REFS_TIP)">refs</span>
          <span v-for="n in refs" :key="n" class="chip">{{ n }}</span>
        </div>

        <div class="row">
          <button type="button" class="ann-btn" data-testid="question-save" :disabled="qs.problems.length > 0"
                  :title="tipText(SAVE_TIP)" @click="qs.save()">save</button>
          <span v-for="p in qs.problems" :key="p" class="key need" :data-testid="`question-need-${p}`"
                :title="tipText(PROBLEM_TIP[p])">{{ p === 'not_bought' || p === 'no_family' ? p : `need ${p}` }}</span>
        </div>
        <div v-if="qs.landProblem" class="row">
          <span class="key need" data-testid="question-land-problem" :title="tipText(landTip)">compare_unavailable</span>
        </div>
      </div>
    </div>

    <button v-if="qs.folded" type="button" class="more" data-testid="questions-more" :title="tipText(MORE_TIP)"
            @click="qs.unfolded = true">more {{ qs.folded }}</button>
    <span v-if="qs.fileProblems.length" class="status" data-testid="questions-unreadable"
          :title="tipText(biJoin([UNREADABLE_TIP, biJoin(qs.fileProblems, '\n')]))">unreadable {{ qs.fileProblems.length }}</span>
  </section>
</template>

<script setup lang="ts">
/**
 * 左栏 questions 页:答题那一块(状态在 stores/questions.ts,纯函数在 annotate/questions.ts)。
 * - 一行一道还摆着的题:股票、题问的那天、pattern、题型;按要紧排,前几道摆开、其余折在 more 后面(D3);
 * - 点一行:落到那张图(compare、当前日竖线停在那天),行下面摆开答题的那一格:题干、题问的毛病(about)、答法
 *   (yes / no,带了 about 再加 other;推荐的排第一、标 rec,没标过的买点不标)、drop / later;no、other 再点
 *   point(这一天)/ family(这一族),缺省都不点;一句可附的话(写到特征的名字就算引用它,refs 列出认到的特征);
 *   save 存,缺什么在旁边标出;
 * - 答完那道不再摆,顶上一行 answered … undo 可撤回。
 * 题面的字(text、about)是会话写的业务话:正常字体、浅灰底;按钮、字段名是程序固定文字:等宽(界面文字风格)。
 */
import { computed } from 'vue'
import { counted, mentions } from '../annotate/mentions'
import {
  choiceOrder, shownRecommendation, type AnswerProblem, type Question, type QuestionChoice,
} from '../annotate/questions'
import { useAnnotationStore } from '../stores/annotation'
import { useQuestionsStore, type QuestionsStatus } from '../stores/questions'
import PatternNames from './PatternNames.vue'
import { bi, biJoin, tipText, type Bi } from '../i18n/tipText'

const qs = useQuestionsStore()
const ann = useAnnotationStore()

const LATER_CHOICES = ['drop', 'later'] as const

const LAST_TIP = bi('the question you just answered', '刚答的那道题')
const UNDO_TIP = bi('undo: take this answer back; the question shows here again', 'undo：撤回这个回答，题重新摆回来')
const OK_TIP = bi('ok: hide this line', 'ok：收起这一行')
const STATUS_TIP: Record<QuestionsStatus, Bi | null> = {
  idle: bi('fetching the questions', '正在取题'),
  loading: bi('fetching the questions', '正在取题'),
  load_failed: bi('could not fetch the questions', '没取到题'),
  ready: null,
}
const EMPTY_TIP = bi('no question waiting for you: every question annotation-round put here is answered',
                     '没有等你答的题：annotation-round 摆在这里的题都答了')
const ROW_TIP = bi('click to open this chart in compare (the current-day line on the day asked) and answer here; click again to fold',
                   '点开：落到这张图的 compare（当前日竖线停在题问的那天），在这里答；再点收起')
const TYPE_TIP = bi('buy: should this day be bought? (the app buys on this day)', 'buy：这天该不该买？（app 在这天买了）')
const ABOUT_TIP = bi('about: the problem this question asks about', 'about：这道题问的是哪个毛病')
const REC_TIP = bi('rec: the recommended answer', 'rec：推荐的答法')
const CHOICE_TIP: Record<QuestionChoice, Bi> = {
  yes: bi('yes: this day should be bought', 'yes：这天该买'),
  no: bi('no: this day should not be bought; then pick point or family', 'no：这天不该买；再点 point 或 family'),
  other: bi('other: should not be bought, but not for the problem asked about; write what it is in note',
            'other：不该买，但不是题里问的那个毛病；在 note 里写是什么'),
  drop: bi('drop: do not ask this any more', 'drop：不问了'),
  later: bi('later: put it aside for now (it goes to the to-dos with your note)', 'later：先放着（连同附的话进待办）'),
}
const NOT_BOUGHT_TIP = bi('this version of the app does not buy on this day, or the chart is not open in compare yet: you can only drop or later it',
                          '这一版 app 不在这天买，或这张图还没在 compare 里打开：只能 drop 或 later')
const SCOPE_TIP = bi('scope: is it only this day, or this whole family', 'scope：只是这一天，还是这一族')
const POINT_TIP = bi('point: only this day', 'point：只是这一天')
const FAMILY_TIP = bi('family: every buy day of this family (the hits starting together with the one buying on this day)',
                      'family：这一族的全部买点日（和这天在买的那个 hit 同一起点的那些 hit）')
const NO_FAMILY_TIP = bi('family: no family can be taken on this day', 'family：这天取不出一族')
const NOTE_TIP = bi('note: one line you may add (optional); writing the name of a 特征 refers to it',
                    'note：可附的一句（可不写）；写到特征的名字就算引用它')
const REFS_TIP = bi('refs: the 特征 this line refers to (by name)', 'refs：这句引用到的特征（按名字认）')
const SAVE_TIP = bi('save this answer (Enter in note does the same)', '存这个回答（在 note 里按 Enter 也一样）')
const UNREADABLE_TIP = bi('unreadable: question files this page cannot read (written by newer code on another machine, or broken); they are left out:\n',
                         'unreadable：这个页面读不出的题文件（另一台机器的新代码写的，或写坏了），没摆出来：\n')
const MORE_TIP = bi('more: show the less urgent questions folded here', 'more：展开折起来的、没那么要紧的题')
const PROBLEM_TIP: Record<AnswerProblem, Bi> = {
  choice: bi('pick an answer first', '先点一个答法'),
  scope: bi('pick point or family', '点 point 或 family'),
  note: bi('other needs a line saying what the problem is', 'other 要写一句是什么毛病'),
  not_bought: NOT_BOUGHT_TIP,
  no_family: NO_FAMILY_TIP,
}

const isCurrent = qs.isCurrent
/** yes / no / other 能不能点:当前 app 在题问的那天买(图已落定)。 */
const bought = computed(() => !!qs.ranges?.point)
function choiceTip(c: 'yes' | 'no' | 'other'): Bi {
  return bought.value ? CHOICE_TIP[c] : biJoin([CHOICE_TIP[c], ' · ', NOT_BOUGHT_TIP])
}
const landTip = computed<Bi | null>(() => {
  const p = qs.landProblem
  if (!p) return null
  const head = bi('could not open this chart in compare: ', '没能落到这张图的 compare：')
  if (p.code === 'compare_unavailable') return biJoin([head, p.reason])
  if (p.code === 'not_found') return biJoin([head, bi(`${p.kind} not found: `, `找不到 ${p.kind}：`), p.id])
  return biJoin([head, p.raw])
})
/** 附的那句里按名字认到的特征(自动匹配,同反馈原话的认法)。 */
const refs = computed<string[]>(() => {
  const st = ann.state
  const note = qs.draft.note
  if (!st || !note.trim()) return []
  const byId = new Map(st.features.map(f => [f.id, f.name]))
  const ms = mentions(note, 'feedback', st.features, { history: ann.server?.name_history?.by_name }).filter(counted)
  return [...new Set(ms.flatMap(m => m.fids.map(id => byId.get(id) ?? '')).filter(Boolean))]
})
</script>

<style src="./annotationPanel.css"></style>
<style scoped>
/* 字体与色值见 App.vue 的 :root 变量;按钮、题面的字、输入框用 annotationPanel.css 的共用样式(按下的按钮靠黑边加粗与
   下划线区分,不靠颜色) */
.question-list { display: flex; flex-direction: column; gap: 2px; padding: 4px 0; font-size: 12px; color: var(--ink); }
.status { display: block; padding: 8px 12px; font-family: var(--mono); font-size: 12px; }
.status.empty { color: var(--ink-empty); }
.last { display: flex; align-items: center; gap: 6px; padding: 4px 8px; border-bottom: 1px solid var(--line-soft); }
.q { border-bottom: 1px solid var(--line-soft); }
.q.current { outline: 2px solid var(--ink); outline-offset: -2px; }
.head { display: flex; align-items: center; gap: 6px; padding: 3px 8px; cursor: pointer; white-space: nowrap; }
.head:hover { background: var(--line-soft); }
.card { display: flex; flex-direction: column; gap: 4px; padding: 4px 8px 8px; }
.row { display: flex; align-items: center; gap: 4px; flex-wrap: wrap; }
.kv { display: flex; align-items: baseline; gap: 6px; }
.gap { width: 10px; }
.num { font-variant-numeric: tabular-nums; }
.chip { padding: 0 4px; border-radius: 2px; background: var(--chip-bg); }
.say { white-space: pre-wrap; max-width: 36em; }
.key { font-family: var(--mono); font-size: 12px; }
.need { padding: 0 3px; border: 1px solid var(--line-strong); border-radius: 2px; }
.rec { margin-left: 4px; padding: 0 2px; border: 1px solid currentColor; border-radius: 2px; font-size: 10px; }
.note { min-width: 18em; }
.more {
  align-self: flex-start; margin: 4px 8px; padding: 1px 6px; border: 1px solid var(--line); border-radius: 2px;
  background: #fff; font-family: var(--mono); font-size: 12px; cursor: pointer; color: var(--ink);
}
</style>
