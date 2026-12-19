<template>
  <section class="question-list" data-testid="question-list">
    <div v-if="qs.lastAnswer" class="last" data-testid="question-last">
      <span class="key" :title="tipText(LAST_TIP)">answered</span>
      <QuestionId :id="qs.lastAnswer.question.id" data-testid="question-last-id" />
      <template v-if="lastChart">
        <span class="chip">{{ lastChart.symbol }}</span>
        <span class="num">{{ lastChart.date }}</span>
      </template>
      <span v-else class="key">{{ qs.lastAnswer.question.type }}</span>
      <span v-if="lastOption !== null" class="ann-biz clip">{{ lastOption }}</span>
      <span v-else class="key">{{ qs.lastAnswer.choice }}</span>
      <button type="button" class="ann-btn" data-testid="question-undo" :title="tipText(UNDO_TIP)" @click="qs.undo()">undo</button>
      <button type="button" class="ann-btn" :title="tipText(OK_TIP)" @click="qs.ackLast()">ok</button>
    </div>

    <span v-if="qs.status !== 'ready'" class="status"
          data-testid="questions-status" :title="tipText(STATUS_TIP[qs.status])">{{ qs.status === 'idle' ? 'loading' : qs.status }}</span>
    <span v-else-if="!qs.shown.length" class="status empty" data-testid="questions-status"
          :title="tipText(EMPTY_TIP)">empty</span>

    <div v-for="q in qs.visible" :key="`${q.pattern}/${q.id}`" :class="['q', { current: isCurrent(q) }]"
         data-testid="question-row" :data-question="q.id" :data-symbol="chartOf(q)?.symbol" :data-date="chartOf(q)?.date">
      <div class="head" :title="tipText(headTip(q))" @click="onHead(q)">
        <QuestionId :id="q.id" data-testid="question-id" />
        <button v-if="chartOf(q) && isCurrent(q)" type="button" class="back" data-testid="question-chart" :title="tipText(BACK_TIP)"
                @click.stop="backTo(q)">{{ chartOf(q)!.symbol }} <span class="num">{{ chartOf(q)!.date }}</span></button>
        <template v-else-if="chartOf(q)">
          <span class="chip">{{ chartOf(q)!.symbol }}</span>
          <span class="num">{{ chartOf(q)!.date }}</span>
        </template>
        <PatternNames :patterns="[q.pattern]" />
        <span class="key" data-testid="question-type" :title="tipText(TYPE_TIP[q.type])">{{ q.type }}</span>
        <span v-if="'topic' in q && !isCurrent(q)" class="ann-biz clip" data-testid="question-head-topic">{{ q.topic }}</span>
      </div>

      <div v-if="isCurrent(q)" class="card" data-testid="question-card">
        <template v-if="isChoice(q)">
          <div class="kv">
            <span class="key" :title="tipText(TOPIC_TIP)">topic</span>
            <ChartRefText class="ann-biz say" data-testid="question-topic" :text="q.topic" :pattern="q.pattern" :context="wordsOf(q)" />
          </div>
          <ChartRefText class="ann-biz say" data-testid="question-text" :text="q.text" :pattern="q.pattern" :context="wordsOf(q)" />
          <div class="opts">
            <button v-for="o in optionOrder(q)" :key="o.key" type="button"
                    :class="['ann-btn', 'word', 'opt', { on: qs.draft.choice === 'option' && qs.draft.option === o.key }]"
                    :data-testid="`question-option-${o.key}`" :title="tipText(OPTION_TIP)"
                    @click="qs.chooseOption(o.key)">{{ o.text }}<span v-if="o.key === q.recommendation" class="rec"
                                                                     data-testid="question-rec" :title="tipText(REC_TIP)">rec</span></button>
          </div>
          <div class="row">
            <button v-for="c in LATER_CHOICES" :key="c" type="button" :class="['ann-btn', { on: qs.draft.choice === c }]"
                    :data-testid="`question-choice-${c}`" :title="tipText(CHOICE_TIP[c])"
                    @click="qs.choose(c)">{{ c }}</button>
          </div>
        </template>

        <template v-else-if="isDraft(q)">
          <div class="kv">
            <span class="key" :title="tipText(TOPIC_TIP)">topic</span>
            <span class="ann-biz say" data-testid="question-topic">{{ q.topic }}</span>
          </div>
          <div v-if="q.text" class="ann-biz say" data-testid="question-text">{{ q.text }}</div>
          <div v-for="(part, i) in q.parts" :key="i" class="part" data-testid="draft-part" :data-target="part.target"
               :data-name="part.name">
            <div class="kv">
              <span class="key" data-testid="draft-target" :title="tipText(targetTip(part))">{{ targetKey(part) }}</span>
              <span class="chip">{{ part.name }}</span>
            </div>
            <template v-for="(r, k) in draftRows(part)" :key="k">
              <div v-if="'kept' in r" class="piece">
                <div class="kv">
                  <span class="key" :title="tipText(KEPT_TIP)">kept</span>
                  <span class="ann-biz say" data-testid="draft-kept">{{ r.kept }}</span>
                </div>
              </div>
              <div v-else class="piece" data-testid="draft-piece">
                <span v-if="r.piece.at" class="ann-biz chip at" data-testid="draft-at" :title="tipText(AT_TIP)">{{ r.piece.at }}</span>
                <div v-if="r.piece.old !== undefined" class="kv">
                  <span class="key" :title="tipText(OLD_TIP)">old</span>
                  <span class="ann-biz say" data-testid="draft-old">{{ r.piece.old }}</span>
                </div>
                <div v-if="r.piece.new !== undefined" class="kv">
                  <span class="key" :title="tipText(NEW_TIP)">new</span>
                  <span class="ann-biz say fresh" data-testid="draft-new-text"><template v-for="(g, j) in addedSegs(r.piece.new, r.piece.added ?? part.added)"
                    :key="j"><span v-if="g.added" class="added" data-testid="draft-added"
                                   :title="tipText(ADDED_TIP)">{{ g.text }}</span><template v-else>{{ g.text }}</template></template></span>
                </div>
                <div v-for="(src, m) in r.piece.sources ?? []" :key="`s${m}`" class="kv">
                  <span class="key" :title="tipText(SOURCE_TIP)">source</span>
                  <span class="ann-biz say" data-testid="draft-source">{{ src }}</span>
                </div>
              </div>
            </template>
            <div v-for="(src, m) in part.sources ?? []" :key="`p${m}`" class="kv">
              <span class="key" :title="tipText(SOURCE_TIP)">source</span>
              <span class="ann-biz say" data-testid="draft-source">{{ src }}</span>
            </div>
          </div>
          <div class="row">
            <button v-for="c in DRAFT_CHOICES" :key="c" type="button" :class="['ann-btn', { on: qs.draft.choice === c }]"
                    :data-testid="`question-choice-${c}`" :title="tipText(CHOICE_TIP[c])"
                    @click="qs.choose(c)">{{ c }}<span v-if="c === 'approve'" class="rec"
                                                       data-testid="question-rec" :title="tipText(REC_TIP)">rec</span></button>
            <span class="gap" />
            <button v-for="c in LATER_CHOICES" :key="c" type="button" :class="['ann-btn', { on: qs.draft.choice === c }]"
                    :data-testid="`question-choice-${c}`" :title="tipText(CHOICE_TIP[c])"
                    @click="qs.choose(c)">{{ c }}</button>
          </div>
        </template>

        <template v-else-if="isDay(q)">
          <ChartRefText v-if="q.text" class="ann-biz say" data-testid="question-text" :text="q.text" :pattern="q.pattern" :context="wordsOf(q)" />
          <div class="kv">
            <span class="key" :title="tipText(FEEDBACK_TIP)">feedback</span>
            <span class="num" data-testid="day-marked" :title="tipText(MARKED_TIP)">{{ spanOf(q.marked[0], q.marked[1]) }}</span>
          </div>
          <div v-for="(ln, i) in q.lines" :key="`l${i}`" class="line" data-testid="day-line">
            <span class="ann-biz say" data-testid="day-line-body">{{ ln.body }}</span>
            <span v-if="ln.nodes?.length" class="key" data-testid="day-line-nodes" :title="tipText(NODES_TIP)">nodes {{ ln.nodes.join(', ') }}</span>
            <span v-if="ln.stretch" class="key" data-testid="day-line-stretch" :title="tipText(STRETCH_TIP)">stretch
              <span class="num">{{ ln.stretch.to_day ? `${ln.stretch.start} …` : spanOf(ln.stretch.start, ln.stretch.end ?? ln.stretch.start) }}</span></span>
          </div>
          <div v-for="w in q.features ?? []" :key="w.id" class="kv" data-testid="day-feature">
            <span class="chip" :title="tipText(FEATURE_TIP)">{{ w.name }}</span>
            <ChartRefText class="ann-biz say" data-testid="day-feature-definition" :text="w.definition || '—'" :pattern="q.pattern" />
          </div>
          <div class="row">
            <button v-for="c in DAY_CHOICES" :key="c" type="button" :class="['ann-btn', { on: qs.draft.choice === c }]"
                    :data-testid="`question-choice-${c}`" :title="tipText(CHOICE_TIP[c])"
                    @click="qs.choose(c)">{{ c }}</button>
            <span class="gap" />
            <button v-for="c in LATER_CHOICES" :key="c" type="button" :class="['ann-btn', { on: qs.draft.choice === c }]"
                    :data-testid="`question-choice-${c}`" :title="tipText(CHOICE_TIP[c])"
                    @click="qs.choose(c)">{{ c }}</button>
          </div>
        </template>

        <template v-else>
          <ChartRefText v-if="q.text" class="ann-biz say" data-testid="question-text" :text="q.text" :pattern="q.pattern" :context="wordsOf(q)" />
          <div v-if="q.about" class="kv">
            <span class="key" :title="tipText(ABOUT_TIP)">about</span>
            <ChartRefText class="ann-biz say" data-testid="question-about" :text="q.about" :pattern="q.pattern" :context="wordsOf(q)" />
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
        </template>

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
          <span class="key need" data-testid="question-land-problem" :title="tipText(landTip(qs.landProblem))">compare_unavailable</span>
        </div>
      </div>
      <RemarkItem v-for="r in rs.onQuestion(q)" :key="`${r.pattern}/${r.id}`" :remark="r" />
    </div>

    <button v-if="qs.folded" type="button" class="more" data-testid="questions-more" :title="tipText(MORE_TIP)"
            @click="qs.unfolded = true">more {{ qs.folded }}</button>
    <span v-if="qs.fileProblems.length" class="status" data-testid="questions-unreadable"
          :title="tipText(biJoin([UNREADABLE_TIP, biJoin(qs.fileProblems, '\n')]))">unreadable {{ qs.fileProblems.length }}</span>

    <div v-if="rs.nextRound.length" class="remarks" data-testid="next-round">
      <div class="rhead">
        <span class="key" :title="tipText(NEXT_ROUND_TIP)">next_round</span>
        <span class="num" data-testid="next-round-count">{{ rs.nextRound.length }}</span>
      </div>
      <RemarkItem v-for="r in rs.nextRound" :key="`${r.pattern}/${r.id}`" :remark="r" with-head />
    </div>
    <div v-if="rs.listed.length" class="remarks" data-testid="remarks">
      <div class="rhead">
        <span class="key" :title="tipText(REMARKS_TIP)">remarks</span>
        <span class="num" data-testid="remarks-count">{{ rs.listed.length }}</span>
      </div>
      <RemarkItem v-for="r in rs.listed" :key="`${r.pattern}/${r.id}`" :remark="r" with-head />
    </div>
    <span v-if="rs.fileProblems.length" class="status" data-testid="remarks-unreadable"
          :title="tipText(biJoin([REMARKS_UNREADABLE_TIP, biJoin(rs.fileProblems, '\n')]))">unreadable {{ rs.fileProblems.length }}</span>
  </section>
</template>

<script setup lang="ts">
/**
 * 左栏 questions 页:答题那一块(状态在 stores/questions.ts,纯函数在 annotate/questions.ts)。
 * - 一行一道还摆着的题:题号(点一下复制,components/QuestionId.vue)、股票、题问的那天(不带图的选择题没有这两样)、pattern、题型,选择题再跟一句关于哪件事
 *   (题开着时这句只在答题那一格里显示整句,行头不重复);
 *   按要紧排,前几道摆开、其余折在 more 后面(D3);
 * - 点一行:贴着图的落到那张图(compare、当前日竖线停在那天),行下面摆开答题的那一格。
 *   · 该不该买:题干、题问的毛病(about)、答法(yes / no,带了 about 再加 other;推荐的排第一、标 rec,没标过的买点
 *     不标)、drop / later;no、other 再点 point(这一天)/ family(这一族),缺省都不点;
 *   · 选择题:关于哪件事(topic)、题干、两三个选项(会话写的白话,推荐的排第一、标 rec)、drop / later;不看图,
 *     落不了图也答得了;
 *   · 起草题:关于哪件事、每一处改哪个定义(pattern / feature 加名字,要新建的特征是 new_feature)、定义里不动的字(kept)
 *     和每条改动按先后排(annotate/questions.ts 的 draftRows):旧句(old)、新句(new,左边一道黑线,会话加的字加底线)、出处
 *     原话(source);approve(推荐、排第一,标 rec)/ reject、drop / later;不看图;
 *   · 逐天题:他标的那几天(feedback)、他的原话一行一个(行首挂的阶段 nodes、现象时段 stretch)、引到的特征与定义原文;
 *     upheld(这天还带着这个毛病)/ cleared(不带),不标推荐(读不出的日子问的是他自己看图的判断)、drop / later;
 *     不看当前 app 买不买;
 *   两种都有一句可附的话(写到特征的名字就算引用它,refs 列出认到的特征);save 存,缺什么在旁边标出;
 * - 答完那道不再摆,顶上一行 answered … undo 可撤回;
 * - annotation-round 改版时贴在页面上的说明(components/RemarkItem.vue):贴在还摆着的题旁的,画在那道题下面;其余的在题
 *   下面的 remarks 一览(新写的在前),每条带它贴着的那张图与贴在哪,贴在答过的题旁的另带题干与他的作答;读错了点 wrong。
 *   这一轮没处理、下一轮处理的几处(答过的题、样本、图上的某一天)单列成 next_round,不进 remarks;反馈的不列(stores/remarks.ts)。
 * 题面里提到的「股票 + 日期」能点(components/ChartRefText.vue;起草题不做):跳到那张图,题照开着、已填的不变;开着的题行头的
 * 股票、日期也能点,回到这道题自己的图。
 * 题面的字(text、about)是会话写的业务话:正常字体、浅灰底;按钮、字段名是程序固定文字:等宽(界面文字风格)。
 */
import { computed } from 'vue'
import { counted, mentions } from '../annotate/mentions'
import {
  DAY_CHOICES, DRAFT_CHOICES, addedSegs, chartOf, choiceOrder, draftRows, isChoice, isDay, isDraft, optionOrder, optionText,
  shownRecommendation, type AnswerProblem, type DraftPart, type Question, type QuestionChoice,
} from '../annotate/questions'
import { useAnnotationStore } from '../stores/annotation'
import { useQuestionsStore, type QuestionsStatus } from '../stores/questions'
import { useRemarksStore } from '../stores/remarks'
import { useDirectLinkStore } from '../stores/directLinks'
import { useViewStore } from '../stores/view'
import ChartRefText from './ChartRefText.vue'
import { landTip } from './landTip'
import PatternNames from './PatternNames.vue'
import QuestionId from './QuestionId.vue'
import RemarkItem from './RemarkItem.vue'
import { bi, biJoin, tipText, type Bi } from '../i18n/tipText'

const qs = useQuestionsStore()
const ann = useAnnotationStore()
const rs = useRemarksStore()
const view = useViewStore()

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
const ROW_BARE_TIP = bi('click to answer here (this question has no chart); click again to fold', '点开：在这里答（这道题不带图）；再点收起')
const BACK_TIP = bi('click to go back to the chart of this question; what you filled in here stays', '点开：回到这道题的图；这里已填的不变')
const TYPE_TIP: Record<Question['type'], Bi> = {
  buy: bi('buy: should this day be bought? (the app buys on this day)', 'buy：这天该不该买？（app 在这天买了）'),
  reading: bi('reading: your words can be read two ways with different results, or do not cover this case: which way should it go?',
              'reading：你的原话有两种读法、结果不同，或没说到眼前这种情形：该怎样？'),
  supersession: bi('supersession: does your new line replace an earlier one, or should both stay?',
                   'supersession：你的新话是盖掉以前那句，还是两句都留？'),
  granularity: bi('granularity: is your line only about one 特征 here, or a verdict on the whole day?',
                  'granularity：你这句只是说某个特征在这里算，还是对整天下判断？'),
  placement: bi('placement: which 特征 a line of yours goes under (or the pattern itself, or a new 特征)',
                'placement：你的一句话挂在哪个特征下（或挂 pattern，或新起一个特征）'),
  cap: bi('cap: a number annotation-round set (such as how many days to look at): once past it, should this time stop buying?',
          'cap：annotation-round 定的数值上限（比如最多看几天）：过了这个数，这一次是不是就不再买？'),
  collision: bi('collision: a new condition or cap blocks one of your positive samples',
                'collision：新条件或 annotation-round 定的上限挡掉了你的一个 positive sample'),
  orphan: bi('orphan: a feedback still bought with nothing done about it this round (no change, no question, no plan you set for it, not put off)',
             'orphan：还在买的 feedback，这一轮什么都没做（没改、没题、你没定过它以后怎么办、没挪到下一轮）'),
  escalation: bi('escalation: a feedback still bought after two rounds of changes: what is still off?',
                 'escalation：改了两轮还在买的 feedback：还差在哪？'),
  deferral: bi('deferral: this place was put off to the next round twice; instead of a third time, you decide',
               'deferral：这一处已经两次挪到下一轮，不再挪第三次，请你定'),
  fix: bi('fix: a change to the tool that would change what it does for you, or whose mistakes would not show: make it or not?',
          'fix：一处工具修改会改变工具替你做的事，或改错了平时看不出：做不做？'),
  chat: bi('chat: asked in the conversation and not answered there', 'chat：会话里问过你、你没答的'),
  draft: bi('draft: annotation-round drafted a change to a 定义 from your words; it is written only after you approve',
            'draft：annotation-round 照你的原话起草了定义的改动；你点 approve 才写进定义'),
  day: bi('day: the app buys this day on the same shape as one of your feedback, and annotation-round could not tell by '
          + 'comparing it with the day you marked: does this day still have the problem you wrote? (no recommendation)',
          'day：app 在你一条 feedback 的同一次形状上买了这天，annotation-round 拿你标的那天比着判不出：这天还带不带你说的'
          + '毛病？（不给推荐）'),
}
const FEEDBACK_TIP = bi('feedback: the days you marked and your words, which this question asks about', 'feedback：这道题问的那条 feedback：你标的那几天和你的原话')
const MARKED_TIP = bi('the days you marked this feedback on', '这条 feedback 你标的那几天')
const NODES_TIP = bi('nodes: the node this line hangs on; the problem is looked for only within it',
                     'nodes：这一行挂的 node；只在这一段里找这个毛病')
const STRETCH_TIP = bi('stretch: the 现象时段 you marked on this line; only an example, it does not limit which days can have the problem',
                       'stretch：这一行你标的现象时段；只是举的例子，不限定哪些日子可能带这个毛病')
const FEATURE_TIP = bi('a 特征 your words refer to; its 定义 as it was when this question was put here',
                       '你原话引用到的特征；后面是摆题时它的定义原文')
/** 两头的日期写成一段(同一天只写一个)。 */
const spanOf = (a: string, b: string) => (a === b ? a : `${a} … ${b}`)
const DRAFT_PATTERN_TIP = bi('pattern: this change goes into the 定义 of this pattern', 'pattern：这一处改的是这个 pattern 的定义')
const DRAFT_FEATURE_TIP = bi('feature: this change goes into the 定义 of this 特征', 'feature：这一处改的是这个特征的定义')
const DRAFT_NEW_TIP = bi('new_feature: this 特征 does not exist yet; approving creates it under a name you said',
                         'new_feature：还没有这个特征；点 approve 就用你说过的这个名字新建')
/** 一处改的是哪种定义:pattern / feature,要新建的特征是 new_feature(和下面旧句、新句的 old / new 不是一回事)。 */
const targetKey = (p: DraftPart) => (p.target === 'pattern' ? 'pattern' : p.feature ? 'feature' : 'new_feature')
const targetTip = (p: DraftPart) => ({ pattern: DRAFT_PATTERN_TIP, feature: DRAFT_FEATURE_TIP, new_feature: DRAFT_NEW_TIP })[targetKey(p)]
const AT_TIP = bi('which entry of the 定义 this change is at', '这条改动在定义里的哪一条')
const KEPT_TIP = bi('kept: already in the 定义 and not changed by this question', 'kept：定义里原有的字，这道题不动它')
const OLD_TIP = bi('old: the words being replaced or removed', 'old：被换掉、删掉的旧句')
const NEW_TIP = bi('new: the words that will be written; underlined words are ones annotation-round added (not in your words)',
                   'new：要写进去的新句；加底线的是 annotation-round 加的字（你原话里没有）')
const ADDED_TIP = bi('added by annotation-round: these words are not in your words', 'annotation-round 加的字：你原话里没有')
const SOURCE_TIP = bi('source: where your words for this come from (a record on this page, or the conversation on that day)',
                      'source：这句出自你的哪句原话（页面上的某条记录，或那天对话里说的）')
const TOPIC_TIP = bi('topic: what this question is about', 'topic：这道题关于哪件事')
const OPTION_TIP = bi('an option: click to pick it', '一个选项：点它就是选它')
const ABOUT_TIP = bi('about: the problem this question asks about', 'about：这道题问的是哪个毛病')
const REC_TIP = bi('rec: the recommended answer', 'rec：推荐的答法')
const CHOICE_TIP: Record<Exclude<QuestionChoice, 'option'>, Bi> = {
  yes: bi('yes: this day should be bought', 'yes：这天该买'),
  no: bi('no: this day should not be bought; then pick point or family', 'no：这天不该买；再点 point 或 family'),
  other: bi('other: should not be bought, but not for the problem asked about; write what it is in note',
            'other：不该买，但不是题里问的那个毛病；在 note 里写是什么'),
  approve: bi('approve: write it into the 定义 as drafted', 'approve：照这稿写进定义'),
  upheld: bi('upheld: this day still has the problem you wrote (it still counts against this feedback)',
             'upheld：这天还带着你说的毛病（还算这条 feedback 的错）'),
  cleared: bi('cleared: this day does not have the problem you wrote (it does not count against this feedback)',
              'cleared：这天不带你说的毛病（不算这条 feedback 的错）'),
  reject: bi('reject: do not write it; say what is off in note and annotation-round drafts again',
               'reject：不写；在 note 里说哪里不对，annotation-round 照你的话重新起草'),
  drop: bi('drop: do not ask this any more', 'drop：不问了'),
  later: bi('later: put it aside for now: the question leaves this page; annotation-round keeps it with your note and comes back to it later',
           'later：先放着：这道题不再摆，annotation-round 连同你在 note 里附的话记下，以后再看'),
}
const NOT_BOUGHT_TIP = bi('this version of the app does not buy on this day, or the chart is not open in compare yet: you can only drop or later it',
                          '这一版 app 不在这天买，或这张图还没在 compare 里打开：只能 drop 或 later')
const SCOPE_TIP = bi('scope: is it only this day, or this whole family', 'scope：只是这一天，还是这一族')
const POINT_TIP = bi('point: only this day', 'point：只是这一天')
const FAMILY_TIP = bi('family: every buy point of this family (the hits starting together with the one buying on this day)',
                      'family：这一族的全部 buy point（和这天在买的那个 hit 同一起点的那些 hit）')
const NO_FAMILY_TIP = bi('family: no family can be taken on this day', 'family：这天取不出一族')
const NOTE_TIP = bi('note: one line you may add (optional); writing the name of a 特征 refers to it',
                    'note：可附的一句（可不写）；写到特征的名字就算引用它')
const REFS_TIP = bi('refs: the 特征 this line refers to (by name)', 'refs：这句引用到的特征（按名字认）')
const SAVE_TIP = bi('save this answer (Enter in note does the same)', '存这个回答（在 note 里按 Enter 也一样）')
const UNREADABLE_TIP = bi('unreadable: question files this page cannot read (written by newer code on another machine, or broken); they are left out:\n',
                         'unreadable：这个页面读不出的题文件（另一台机器的新代码写的，或写坏了），没摆出来：\n')
const MORE_TIP = bi('more: show the less urgent questions folded here', 'more：展开折起来的、没那么要紧的题')
const REMARKS_TIP = bi('remarks: what annotation-round left on the page while revising, newest first: how it read your words one step further '
                       + '(read_as) and other remarks (remark); those beside a question still waiting sit under that question instead. '
                       + 'Click wrong on any reading or remark that is off and it is taken back next round',
                       'remarks：annotation-round 改版时贴的说明，新写的在前：它把你的话多推一步读成了什么（read_as），'
                       + '以及其余说明（remark）；贴在还摆着的题旁的画在那道题下面，'
                       + '不在这里。读法或说明哪条不对就点 wrong，下一轮撤回')
const NEXT_ROUND_TIP = bi('next_round: places not handled in this round; they are handled in the next one',
                          'next_round：这一轮没处理的几处，下一轮处理')
const REMARKS_UNREADABLE_TIP = bi('unreadable: remark files this page cannot read (written by newer code on another machine, or broken); they are left out:\n',
                                  'unreadable：这个页面读不出的说明文件（另一台机器的新代码写的，或写坏了），没贴出来：\n')
const PROBLEM_TIP: Record<AnswerProblem, Bi> = {
  choice: bi('pick an answer first', '先点一个答法'),
  scope: bi('pick point or family', '点 point 或 family'),
  note: bi('other needs a line saying what the problem is', 'other 要写一句是什么毛病'),
  not_bought: NOT_BOUGHT_TIP,
  no_family: NO_FAMILY_TIP,
}

const isCurrent = qs.isCurrent
/** 刚答的那道贴着的图(不带图的为 null)与它点的选项原文(不是选择题的选项为 null)。 */
const lastChart = computed(() => (qs.lastAnswer ? chartOf(qs.lastAnswer.question) : null))
const lastOption = computed(() => {
  const a = qs.lastAnswer
  return a && a.choice === 'option' && isChoice(a.question) ? optionText(a.question, a.option) : null
})
/** yes / no / other 能不能点:当前 app 在题问的那天买(图已落定)。 */
const bought = computed(() => !!qs.ranges?.point)
function choiceTip(c: 'yes' | 'no' | 'other'): Bi {
  return bought.value ? CHOICE_TIP[c] : biJoin([CHOICE_TIP[c], ' · ', NOT_BOUGHT_TIP])
}
/** 一道题的字连起来:题面里省了年份的日期照它补(annotate/chartRefs.ts)。 */
const wordsOf = (q: Question): string => ['topic', 'text', 'about'].map(k => (q as unknown as Record<string, unknown>)[k] ?? '').join('\n')
/** 回到开着的那道题自己的图(点题面里的股票日期会换图):题不收起,已填的不变。 */
async function backTo(q: Question): Promise<void> {
  const c = chartOf(q)
  if (!c) return
  const problem = await useDirectLinkStore().openCompare({ kind: 'compare', symbol: c.symbol, date: c.date, pattern: q.pattern })
  if (isCurrent(q)) qs.landProblem = problem
}
/** 题开着,图却停在别的股票上(落不成的不算)。 */
const away = (q: Question): boolean => isCurrent(q) && !qs.landProblem && !!chartOf(q) && view.symbol !== chartOf(q)!.symbol
/** 点题头:没开的打开,开着的收起;开着、但图在别的股票上时先回到它的图(收起会丢掉已填的)。 */
function onHead(q: Question): void {
  if (away(q)) void backTo(q)
  else void qs.select(q)
}
const headTip = (q: Question): Bi => (!chartOf(q) ? ROW_BARE_TIP : away(q) ? BACK_TIP : ROW_TIP)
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
.question-list { display: flex; flex-direction: column; gap: 2px; padding: 4px var(--fit-gap, 0px) 4px 0; font-size: 12px; color: var(--ink); }   /* --fit-gap 见 LeftPanel.vue */
.status { display: block; padding: 8px 12px; font-family: var(--mono); font-size: 12px; }
.status.empty { color: var(--ink-empty); }
.last { display: flex; align-items: center; gap: 6px; padding: 4px 8px; border-bottom: 1px solid var(--line-soft); }
.q { border-bottom: 1px solid var(--line-soft); }
.q.current { outline: 2px solid var(--ink); outline-offset: -2px; }
.head { display: flex; align-items: center; gap: 6px; padding: 3px 8px; cursor: pointer; white-space: nowrap; }
.head:hover { background: var(--hover-bg); }   /* 比行里股票代码、pattern 名的浅灰底深一档 */
.card { display: flex; flex-direction: column; gap: 4px; padding: 4px 8px 8px; }
.row { display: flex; align-items: center; gap: 4px; flex-wrap: wrap; }
.kv { display: flex; align-items: baseline; gap: 6px; }
.gap { width: 10px; }
/* 开着的题行头的股票、日期:和题面里能点的股票日期一个样子(白底带边) */
.back { padding: 0 4px; border: 1px solid var(--line-strong); border-radius: 3px; background: #fff; font: inherit; color: var(--ink); cursor: pointer; }
.back:hover { border-color: var(--ink); }
.num { font-variant-numeric: tabular-nums; }
.chip { padding: 0 4px; border-radius: 2px; background: var(--chip-bg); }
.say { white-space: pre-wrap; max-width: 36em; }
.key { font-family: var(--mono); font-size: 12px; }
.need { padding: 0 3px; border: 1px solid var(--line-strong); border-radius: 2px; }
.rec {
  margin-left: 4px; padding: 0 2px; border: 1px solid currentColor; border-radius: 2px;
  font-family: var(--mono); font-size: 10px;
}
/* 选择题的选项:会话写的白话(.ann-btn.word:正常字体、浅灰底),一行一个,长的折行 */
.opts { display: flex; flex-direction: column; align-items: flex-start; gap: 3px; }
.opt { max-width: 36em; text-align: left; white-space: normal; }
/* 起草题:每一处一块,每条改动之间留一点空;会话加的字加底线(字仍是黑的,不靠颜色) */
.part { display: flex; flex-direction: column; gap: 3px; padding: 3px 0; border-top: 1px solid var(--line-soft); }
.piece { display: flex; flex-direction: column; gap: 2px; padding-left: 8px; }
.at { align-self: flex-start; }
.fresh { padding-left: 6px; border-left: 3px solid var(--ink); }   /* 新句和不动的字挨着排,靠这道黑线分开 */
.added { text-decoration: underline; text-decoration-style: double; text-underline-offset: 3px; }
/* 行头、刚答那一行里的业务字只露一截,整句在答题那一格里 */
.clip { max-width: 16em; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.note { min-width: 18em; }
/* 逐天题的一行原话:他的字(浅灰底)后面跟行首挂的阶段与现象时段(等宽) */
.line { display: flex; align-items: baseline; gap: 6px; flex-wrap: wrap; }
.remarks { display: flex; flex-direction: column; margin-top: 8px; border-top: 1px solid var(--line); }
.rhead { display: flex; align-items: center; gap: 6px; padding: 4px 8px; }
.more {
  align-self: flex-start; margin: 4px 8px; padding: 1px 6px; border: 1px solid var(--line); border-radius: 2px;
  background: #fff; font-family: var(--mono); font-size: 12px; cursor: pointer; color: var(--ink);
}
</style>
