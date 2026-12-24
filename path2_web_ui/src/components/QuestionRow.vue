<template>
  <div :lang="isLaid(q) ? 'zh-CN' : undefined" :class="['q', { current: isCurrent(q), done: !!saved }]" :data-testid="saved ? 'answered-row' : 'question-row'" :data-question="q.id"
       :data-symbol="chart?.symbol" :data-date="chart?.date">
    <div class="head" :title="tipText(headTip(q))" @click="onHead(q)">
      <QuestionId :id="q.id" data-testid="question-id" />
      <button v-if="chart && isCurrent(q)" type="button" class="back" data-testid="question-chart" :title="tipText(BACK_TIP)"
              @click.stop="backTo(q)">{{ chart.symbol }} <span v-if="many" class="key">days {{ days.length }}</span><span v-else class="num">{{ chart.date }}</span></button>
      <template v-else-if="chart">
        <span class="chip">{{ chart.symbol }}</span>
        <span v-if="many" class="key" data-testid="question-days-count" :title="tipText(DAYS_TIP)">days {{ days.length }}</span>
        <span v-if="many && marked" class="key" data-testid="question-head-left" :title="tipText(HEAD_LEFT_TIP)">left {{ days.length - marked }}</span>
        <span v-if="!many" class="num">{{ chart.date }}</span>
      </template>
      <PatternNames :patterns="[q.pattern]" />
      <span v-if="!(isLaid(q) && isCurrent(q))" class="key" data-testid="question-type" :title="tipText(TYPE_TIP[q.type])">{{ q.type }}</span>
      <span v-if="outdatedMark" class="key need" data-testid="question-outdated" :title="tipText(allOutdated ? OUTDATED_ALL_TIP : OUTDATED_TIP)">{{ outdatedMark }}</span>
      <span v-if="ending" class="key need" data-testid="question-ended"
            :title="tipText(ending.by ? replacedTip(ending.by) : ENDED_TIP)">{{ ending.by ? `replaced_by ${ending.by}` : 'ended' }}</span>
      <span v-if="'topic' in q && !isCurrent(q)" class="ann-biz clip" data-testid="question-head-topic">{{ q.topic }}</span>
      <span v-if="saved && !isCurrent(q)" :class="['picked', 'clip', { key: !optionSaid }]" data-testid="question-head-answer"
            :title="tipText(HEAD_ANSWER_TIP)">{{ optionSaid ?? saved.choice }}</span>
    </div>

    <div v-if="isCurrent(q)" class="card" data-testid="question-card">
      <template v-if="isChoice(q)">
        <div v-if="isLaid(q)" class="laid">
          <span class="key" :title="tipText(KIND_TIP)">kind</span>
          <span class="key" data-testid="question-kind">{{ kindText(q) }}</span>
        </div>
        <div :class="isLaid(q) ? 'laid' : 'kv'">
          <span class="key" :title="tipText(TOPIC_TIP)">topic</span>
          <ChartRefText class="ann-biz say" data-testid="question-topic" :text="q.topic" :pattern="q.pattern" :context="wordsOf(q)" :stale="stale" />
        </div>
        <QuestionFacts v-if="isLaid(q)" :question="q" :items="items" :context="wordsOf(q)" :stale="stale" :answered="!!saved" :all-outdated="allOutdated" />
        <div v-if="isLaid(q) && q.app" class="laid ruled">
          <span class="key" :title="tipText(APP_TIP)">app</span>
          <ChartRefText class="ann-biz say" data-testid="question-app" :text="filledText(q.app, items)" :pattern="q.pattern" :context="wordsOf(q)" />
        </div>
        <div :class="isLaid(q) ? 'laid ruled' : 'kv'">
          <span v-if="isLaid(q)" class="key" :title="tipText(ASK_TIP)">ask</span>
          <ChartRefText class="ann-biz say" data-testid="question-text" :text="filledText(q.text, items)" :pattern="q.pattern" :context="wordsOf(q)" :stale="isLaid(q) ? [] : stale" />
        </div>
        <div v-if="!isLaid(q) && items.length" class="items" data-testid="question-items">
          <QuestionItem v-for="x in items" :key="`${x.role}/${x.ref}/${x.symbol}/${x.start}`" :item="x" :pattern="q.pattern" :answered="!!saved" :all-outdated="allOutdated" />
        </div>
        <div class="opts">
          <button v-for="o in optionOrder(q)" :key="o.key" type="button"
                  :class="['ann-btn', 'word', 'opt', { on: qs.draft.choice === 'option' && qs.draft.option === o.key }]"
                  :data-testid="`question-option-${o.key}`" :title="tipText(OPTION_TIP)"
                  @click="qs.chooseOption(o.key)">{{ o.text }}<span v-if="o.key === q.recommendation" class="rec"
                                                                   data-testid="question-rec" :title="tipText(REC_TIP)">rec</span></button>
        </div>
        <div class="row">
          <button v-for="c in LATER_CHOICES" :key="c" type="button" :class="['ann-btn', { on: qs.draft.choice === c }]"
                  :data-testid="`question-choice-${c}`" :disabled="blocked(c)" :title="tipText(choiceTip(c))"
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
                  :data-testid="`question-choice-${c}`" :disabled="blocked(c)" :title="tipText(choiceTip(c))"
                  @click="qs.choose(c)">{{ c }}<span v-if="c === 'approve'" class="rec"
                                                     data-testid="question-rec" :title="tipText(REC_TIP)">rec</span></button>
          <span class="gap" />
          <button v-for="c in LATER_CHOICES" :key="c" type="button" :class="['ann-btn', { on: qs.draft.choice === c }]"
                  :data-testid="`question-choice-${c}`" :disabled="blocked(c)" :title="tipText(choiceTip(c))"
                  @click="qs.choose(c)">{{ c }}</button>
        </div>
      </template>

      <template v-else-if="isDay(q)">
        <ChartRefText v-if="q.text && !many" class="ann-biz say" data-testid="question-text" :text="q.text" :pattern="q.pattern" :context="wordsOf(q)" />
        <div class="kv">
          <span class="key" :title="tipText(FEEDBACK_TIP)">feedback</span>
          <span class="num" data-testid="day-marked" :title="tipText(MARKED_TIP)">{{ spanOf(q.marked[0], q.marked[1]) }}</span>
        </div>
        <div v-for="(ln, i) in q.lines" :key="`l${i}`" class="line" data-testid="day-line">
          <span class="ann-biz say" data-testid="day-line-body">{{ ln.body }}</span>
          <span v-if="ln.nodes?.length" class="key" data-testid="day-line-nodes" :title="tipText(NODES_TIP)">nodes {{ ln.nodes.join(', ') }}</span>
          <span v-if="ln.stretch" class="key" data-testid="day-line-stretch" :title="tipText(STRETCH_TIP)">stretch
            <span class="num">{{ stretchOf(ln.stretch) }}</span></span>
        </div>
        <div v-if="items.length" class="items" data-testid="question-items">
          <QuestionItem v-for="x in items" :key="`${x.role}/${x.ref}/${x.symbol}/${x.start}`" :item="x" :pattern="q.pattern" :answered="!!saved" :all-outdated="allOutdated" />
        </div>
        <div v-if="many" class="days" data-testid="question-days">
          <div v-for="(d, i) in days" :key="d.id" class="row" data-testid="question-day" :data-question="d.id" :data-date="d.date">
            <span class="no" :data-say="qs.answers.get(d.id) ?? 'null'" :title="tipText(NO_TIP)">{{ i + 1 }}</span>
            <button type="button" class="back num" data-testid="question-day-date" :title="tipText(DAY_TIP)" @click="lineTo(d)">{{ d.date }}</button>
            <button v-for="v in DAY_CHOICES" :key="v" type="button" :class="['ann-btn', { on: qs.answers.get(d.id) === v }]"
                    :data-testid="`question-day-${v}`" :title="tipText(CHOICE_TIP[v])" @click="qs.markDay(d, v)">{{ v }}</button>
            <span v-if="!ending && qs.endedOf(d)" class="key need" data-testid="question-day-ended" :title="tipText(DAY_ENDED_TIP)">ended</span>
            <ChartRefText v-if="d.text" class="ann-biz say" data-testid="question-text" :text="d.text" :pattern="d.pattern" :context="wordsOf(d)" />
          </div>
        </div>
        <div class="row">
          <span v-if="many" class="key" :title="tipText(REST_TIP)">rest</span>
          <button v-for="c in DAY_CHOICES" :key="c" type="button" :class="['ann-btn', { on: qs.draft.choice === c }]"
                  :data-testid="`question-choice-${c}`" :disabled="blocked(c)" :title="tipText(choiceTip(c))"
                  @click="qs.choose(c)">{{ c }}</button>
          <span v-if="!many" class="gap" />
          <button v-for="c in LATER_CHOICES" :key="c" type="button" :class="['ann-btn', { on: qs.draft.choice === c }]"
                  :data-testid="`question-choice-${c}`" :disabled="blocked(c)" :title="tipText(choiceTip(c))"
                  @click="qs.choose(c)">{{ c }}</button>
        </div>
      </template>

      <template v-else>
        <ChartRefText v-if="q.text" class="ann-biz say" data-testid="question-text" :text="q.text" :pattern="q.pattern" :context="wordsOf(q)" :stale="stale" />
        <div v-if="q.about" class="kv">
          <span class="key" :title="tipText(ABOUT_TIP)">about</span>
          <ChartRefText class="ann-biz say" data-testid="question-about" :text="q.about" :pattern="q.pattern" :context="wordsOf(q)" :stale="stale" />
        </div>

        <div v-if="items.length" class="items" data-testid="question-items">
          <QuestionItem v-for="x in items" :key="`${x.role}/${x.ref}/${x.symbol}/${x.start}`" :item="x" :pattern="q.pattern" :answered="!!saved" :all-outdated="allOutdated" />
        </div>
        <div class="row">
          <button v-for="c in choiceOrder(q)" :key="c" type="button" :class="['ann-btn', { on: qs.draft.choice === c }]"
                  :data-testid="`question-choice-${c}`" :disabled="blocked(c)" :title="tipText(choiceTip(c))"
                  @click="qs.choose(c)">{{ c }}<span v-if="shownRecommendation(q) === c" class="rec"
                                                      data-testid="question-rec" :title="tipText(REC_TIP)">rec</span></button>
          <span class="gap" />
          <button v-for="c in LATER_CHOICES" :key="c" type="button" :class="['ann-btn', { on: qs.draft.choice === c }]"
                  :data-testid="`question-choice-${c}`" :disabled="blocked(c)" :title="tipText(choiceTip(c))"
                  @click="qs.choose(c)">{{ c }}</button>
        </div>

        <div v-if="qs.draft.choice === 'no' || qs.draft.choice === 'other'" class="row" data-testid="question-scope">
          <span class="key" :title="tipText(SCOPE_TIP)">scope</span>
          <button type="button" :class="['ann-btn', { on: qs.draft.scope === 'point' }]" data-testid="question-scope-point" :disabled="!bought"
                  :title="tipText(POINT_TIP)" @click="qs.setScope('point')">point</button>
          <button type="button" :class="['ann-btn', { on: qs.draft.scope === 'family' }]" data-testid="question-scope-family"
                  :disabled="!qs.ranges?.family" :title="tipText(qs.ranges?.family ? FAMILY_TIP : NO_FAMILY_TIP)"
                  @click="qs.setScope('family')">family</button>
          <span v-if="saved?.scope === 'range' && qs.draft.scope === null && qs.draft.choice === saved.choice" class="key picked"
                data-testid="question-scope-range" :title="tipText(RANGE_TIP)">range</span>
        </div>
      </template>

      <div v-if="saved?.said" class="kv">
        <span class="key" :title="tipText(SAID_TIP)">said</span>
        <span class="ann-biz say" data-testid="question-said">{{ saved.said }}</span>
      </div>
      <div v-if="noteLocked" class="kv" data-testid="question-note-locked">
        <span class="key" :title="tipText(noteTip)">note</span>
        <span v-if="qs.draft.note" class="ann-biz say">{{ qs.draft.note }}</span>
        <span v-else class="ann-nil">null</span>
      </div>
      <div v-else :class="isLaid(q) ? 'laid ruled' : 'kv'">
        <span class="key" :title="tipText(noteTip)">note</span>
        <div class="note" @keydown="onNoteKey">
          <LinesEditor :lines="qs.note.lines" :cur="qs.note.cur" :ops="qs.noteOps" tid="question" :history-key="qs.noteOpens"
                       :hints="qs.noteHints" :fresh="qs.note.fresh" :define="ann.writeDefinition" text-only />
        </div>
      </div>

      <div class="row">
        <span v-if="qs.written" class="key need" data-testid="question-written" :title="tipText(WRITTEN_TIP)">written</span>
        <span v-else-if="!qs.revised" class="key" data-testid="question-saved" :title="tipText(SAVED_TIP)">saved</span>
        <button v-else type="button" class="ann-btn" data-testid="question-save" :disabled="qs.problems.length > 0"
                :title="tipText(saved ? RESAVE_TIP : SAVE_TIP)" @click="qs.save()">save</button>
        <span v-if="many && qs.answers.size && qs.answers.size < days.length" class="key" data-testid="question-days-left"
              :title="tipText(LEFT_TIP)">left {{ days.length - qs.answers.size }}</span>
        <span v-if="qs.loses" class="key need" data-testid="question-need-save" :title="tipText(LOSES_TIP)">need save</span>
        <span v-for="p in qs.problems" :key="p" class="key need" :data-testid="`question-need-${p}`"
              :title="tipText(PROBLEM_TIP[p])">{{ p === 'not_bought' || p === 'no_family' ? p : `need ${p}` }}</span>
      </div>
      <div v-if="saved && changed" class="row" data-testid="question-was">
        <span class="key" :title="tipText(WAS_TIP)">was</span>
        <span v-if="!changed.was" class="ann-nil">null</span>
        <span v-else-if="saidOption(changed.was)" class="ann-biz say">{{ saidOption(changed.was) }}</span>
        <span v-else class="key">{{ changed.was.choice }}{{ changed.was.scope ? ` ${changed.was.scope}` : '' }}</span>
        <button type="button" class="ann-btn" data-testid="question-undo" :title="tipText(UNDO_TIP)" @click="qs.undo()">undo</button>
      </div>
      <div v-for="w in isDay(q) ? q.features ?? [] : []" :key="w.id" class="kv" data-testid="day-feature">
        <span class="chip" :title="tipText(FEATURE_TIP)">{{ w.name }}</span>
        <ChartRefText class="ann-biz say" data-testid="day-feature-definition" :text="w.definition || '—'" :pattern="q.pattern" />
      </div>
      <div v-if="qs.landProblem" class="row">
        <span class="key need" data-testid="question-land-problem" :title="tipText(landTip(qs.landProblem))">compare_unavailable</span>
      </div>
    </div>
    <RemarkItem v-for="r in saved ? [] : (days.length ? days : [q]).flatMap(rs.onQuestion)" :key="`${r.pattern}/${r.id}`" :remark="r" />
  </div>
</template>

<script setup lang="ts">
/**
 * 左栏 questions 页里的一道题(components/QuestionList.vue 用它画还摆着的题和答过的题;状态在 stores/questions.ts,纯函数在
 * annotate/questions.ts)。
 * - 行头:题号(点一下复制,components/QuestionId.vue)、股票、题问的那天(不带图的没有这两样)、pattern、题型,选择题再跟一句
 *   关于哪件事(题开着时这句、分了格的连题型,只在答题那一格里写,行头不重复);答过的题另跟他答的(选项原文或答法);
 * - 选择题的题面分格(用户 2026-12-22 定),自上而下:哪类题(kind,照题面自动写)、关于哪件事(topic)、几条事实(components/
 *   QuestionFacts.vue:他说的、标的,两边之间隔一行 VS)、app 现在怎样(app)、最后那一句问话(ask)、选项;早先摆的是一整段题干。
 *   他后来改过、删过引的标注的:那一条划掉(没分条的只列过时的那几条,题干里指到它们的日期也划掉),行头标 outdated
 *   (问到不止一条的带过时几条;答过的题不标);贴着的图过时了、还有别的有效的,点开落到第一条有效的;
 * - 点行头:贴着图的落到那张图(compare、当前日竖线停在那天),行下面摆开答题的那一格。
 *   · 该不该买:题干、题问的毛病(about)、答法(yes / no,带了 about 再加 other;推荐的排第一、标 rec,没标过的买点
 *     不标)、drop / later;no、other 再点 point(这一天)/ family(这一族),缺省都不点;
 *   · 选择题:分格的题面、两三个选项(会话写的白话,推荐的排第一、标 rec)、drop / later;不看图,
 *     落不了图也答得了;
 *   · 起草题:关于哪件事、每一处改哪个定义(pattern / feature 加名字,要新建的特征是 new_feature)、定义里不动的字(kept)
 *     和每条改动按先后排(annotate/questions.ts 的 draftRows):旧句(old)、新句(new,左边一道黑线,会话加的字加底线)、出处
 *     原话(source);approve(推荐、排第一,标 rec)/ reject、drop / later;不看图;
 *   · 逐天题:他标的那几天(feedback)、他的原话一行一个(行首挂的阶段 nodes、现象时段 stretch),引到的特征与定义原文在最底下
 *     (长,不把答法挤下去);
 *     upheld(这天还带着这个毛病)/ cleared(不带),不标推荐(读不出的日子问的是他自己看图的判断)、drop / later;
 *     不看当前 app 买不买。同一条反馈的几天并成一行(days):一天一排,编号同图上的(render/askedDays.ts),点日期竖线挪过去、图窗
 *     不动,点 upheld / cleared 定这一天;rest 那一排给没点的几天一起定;存时没定的几天照旧摆着(left);
 *   都有可附的话:原话编辑器(./LinesEditor.vue,同写反馈的那个,没有行首;多行、提示已有特征、选中字标成特征),存下的只有字,
 *     标的字还没有特征叫它的,存的时候建一个;在 feedback 页里写过的只显示、不能在这里改;save 存,缺什么在旁边标出;
 * - 选中的那个答法深底白字(用户 2026-12-20 定,是「文字一律黑」的例外)。答过的题点开就是存着的答案,点别的答法当场存,
 *   下面一行写改之前答的(was)、可 undo;没有没存的改动时标 saved;改附的话要点 save,会丢掉他在侧栏里写的话的改法也要(标 need save);在对话里答的,原话列在 said;起草题
 *   已经写进定义的标 written、不让改;
 * - 还摆着的题下面画贴在它旁边的说明(components/RemarkItem.vue);答过的题的说明在 remarks 一览里。
 * 题面里提到的「股票 + 日期」能点(components/ChartRefText.vue;起草题不做):跳到那张图,题照开着、已填的不变;开着的题行头的
 * 股票、日期也能点,回到这道题自己的图。
 * 题面的字(text、about)是会话写的业务话:正常字体、浅灰底;按钮、字段名是程序固定文字:等宽(界面文字风格)。
 */
import { computed, toRef } from 'vue'
import {
  DAY_CHOICES, DRAFT_CHOICES, addedSegs, choiceOrder, draftRows, filledText, isChoice, isDay, isDraft, isJudged, isLaid, itemText, itemsOf, kindText, landingOf, optionOrder,
  optionText, shownRecommendation, type AnswerProblem, type DayLine, type DayQuestion, type DraftPart, type Question,
  type QuestionChoice, type SavedAnswer,
} from '../annotate/questions'
import { useAnnotationStore } from '../stores/annotation'
import { useQuestionsStore } from '../stores/questions'
import { useRemarksStore } from '../stores/remarks'
import { useDirectLinkStore } from '../stores/directLinks'
import { dayIndexOnOrAfter } from '../stores/landing'
import { useViewStore } from '../stores/view'
import ChartRefText from './ChartRefText.vue'
import { isComposingKey } from './feedbackPanel'
import { landTip } from './landTip'
import LinesEditor from './LinesEditor.vue'
import { noteLineOf } from './noteFocus'
import PatternNames from './PatternNames.vue'
import QuestionFacts from './QuestionFacts.vue'
import QuestionId from './QuestionId.vue'
import QuestionItem from './QuestionItem.vue'
import RemarkItem from './RemarkItem.vue'
import { bi, biJoin, tipText, type Bi } from '../i18n/tipText'

/** saved:答过的题现在的作答;还摆着的题不给。days:这一行是逐天题时要他答的几天(答过的、别的题不给)。 */
const props = withDefaults(defineProps<{ question: Question; days?: DayQuestion[] | null; saved?: SavedAnswer | null }>(), { days: null, saved: null })
const q = toRef(props, 'question')
const days = computed(() => props.days ?? [])
const many = computed(() => days.value.length > 1)
/** 整行撤下了:接替它的是哪道;并成一行的几天只撤了其中几天的,标在那几天上。 */
const ending = computed(() => {
  const all = (days.value.length ? days.value : [q.value]).map(qs.endedOf)
  return all.every(Boolean) ? all.find(e => e?.by) ?? all[0] : null
})
const qs = useQuestionsStore()
const ann = useAnnotationStore()
const rs = useRemarksStore()
const view = useViewStore()

const LATER_CHOICES = ['drop', 'later'] as const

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
  escalation: bi('escalation: a feedback the app was changed for in two rounds: what is still off?',
                 'escalation：为它改过两轮 app 的 feedback：还差在哪？'),
  deferral: bi('deferral: this place was put off to the next round twice; instead of a third time, you decide',
               'deferral：这一处已经两次挪到下一轮，不再挪第三次，请你定'),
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
const DAYS_TIP = bi('days: how many days of this feedback are asked about; answer them here on one chart', 'days：这条 feedback 要问几天；在一张图上一起答')
const NO_TIP = bi('the number of this day on the 主图; white = not answered yet, black = upheld, crossed out = cleared (or drop, later)',
                  '这天在主图上的编号；白底是还没答，黑底是 upheld，划掉的是 cleared（或 drop、later）')
const DAY_TIP = bi('click to move the current-day line to this day', '点一下，当前日竖线挪到这天')
const REST_TIP = bi('rest: one answer for all the days above you have not answered one by one; click it again to take it off',
                    'rest：上面没有逐天点的那几天，一起用这个答法；再点一次取消')
const REST_NONE_TIP = bi('every day above has its own answer', '上面每一天都点过了')
const LEFT_TIP = bi('left: days with no answer yet; save keeps them here', 'left：还没答的天数；save 之后它们照旧摆在这里')
const HEAD_LEFT_TIP = bi('left: the other days are answered but not saved yet; open it and click save', 'left：还没答的天数；其余的点过了、还没存，点开按 save')
const FEATURE_TIP = bi('a 特征 your words refer to; its 定义 as it was when this question was put here',
                       '你原话引用到的特征；后面是摆题时它的定义原文')
/** 两头的日期写成一段(同一天只写一个)。 */
const spanOf = (a: string, b: string) => (a === b ? a : `${a} … ${b}`)
/** 现象时段写成一段:标到买点当天的结尾留空。 */
const stretchOf = (s: NonNullable<DayLine['stretch']>) => (s.to_day ? `${s.start} …` : spanOf(s.start, s.end ?? s.start))
const replacedTip = (by: string) => bi(
  `replaced_by: while you were writing, annotation-round replaced this question with ${by}, which asks about the same thing. `
  + `What you save here counts, so leave ${by} alone for now: once annotation-round has read your answer, it only asks again what your answer does not settle. `
  + 'If you click the row head to close this one without saving, what you wrote is dropped (you are asked first)',
  `replaced_by：你写着的时候，annotation-round 把这道题换成了 ${by}，问的是同一件事。在这里存的照样算数，${by} 先不用答：annotation-round 读到你的回答以后，还定不下来的才再问你。不存、点题头收起这道题，写的字就不要了（会先问你一声）`)
const DAY_ENDED_TIP = bi('ended: this day no longer needs an answer. What you clicked or wrote stays until you save or close; if you save it, annotation-round still reads it',
                         'ended：这一天不用再答了。你点的、写的留到你存或收起为止；存了的话，annotation-round 照样读得到')
const ENDED_TIP = bi('ended: while you were writing, annotation-round took this question down: it no longer needs an answer. If you still save it, '
                     + 'annotation-round reads it. If you click the row head to close it without saving, what you wrote is dropped (you are asked first)',
                     'ended：你写着的时候，annotation-round 撤下了这道题：不用再答了。你还是存了的话，annotation-round 照样读得到。不存、点题头收起这道题，写的字就不要了（会先问你一声）')
const OUTDATED_TIP = bi('outdated: after this question was put here you changed some of the feedback or samples it asks about; they are crossed '
                        + 'out below, and your answer is used only for the rest. 1/2: it asks about 2, 1 of them is outdated',
                        'outdated：这道题摆出来以后，你改过它问的 feedback 或 sample；改过的在下面划掉了，你的回答只用在其余的上。1/2：问到 2 条，'
                        + '1 条过时')
const OUTDATED_ALL_TIP = bi('outdated: after this question was put here you changed every feedback or sample it asks about (or all of one side of '
                            + 'VS). You do not have to answer; if you do, annotation-round uses your answer unless it disagrees with what you say now',
                            'outdated：这道题摆出来以后，它问的 feedback 或 sample 你全改过了（或 VS 的一边全改过了）。可以不答；答了的话，回答照用，'
                            + '和你改后的对不上时以改后的为准')
const KIND_TIP = bi('kind: what sort of question this is', 'kind：这是哪类题')
const APP_TIP = bi('app: what the app did here when this question was put here', 'app：摆这道题时，app 在这几处怎样')
const ASK_TIP = bi('ask: what you are asked to decide', 'ask：要你定的事')
/** 题引的标注里他后来改过的(没有为 null),与卡片上摆的几条。 */
const seen = computed(() => qs.outdatedOf(q.value))
const items = computed(() => itemsOf(q.value, seen.value))
/** 问的事不在了:分了格的由后端判(gone),别的题看问到的几条是不是全过时了。 */
const allOutdated = computed(() => !!seen.value && (isLaid(q.value) ? seen.value.gone : seen.value.items.every(x => x.outdated)))
const stale = computed(() => seen.value?.items.filter(x => x.outdated) ?? [])
/** 行头标的过时:他的回答管得到的几条里过时几条,不止一条时写「1/2」;没有、答过的题为 null。 */
const outdatedMark = computed(() => {
  const asked = seen.value?.items.filter(isJudged) ?? []
  const old = asked.filter(x => x.outdated).length
  return props.saved || !old ? null : asked.length > 1 ? `outdated ${old}/${asked.length}` : 'outdated'
})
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
const NOTE_TIP = bi('note: what you want to add (optional). Shift+Enter starts a new line, Enter saves the answer. Writing the name of a 特征 '
                    + 'refers to it; to name something new, select the words and click to feature',
                    'note：想补的话（可不写）。Shift+Enter 换行，Enter 存回答。写到特征的名字就算引用它；要起一个新的，选中那几个字点 to feature')
const RESAVE_TIP = bi('save: save the note you changed here (Enter in note does the same); picking another answer saves at once',
                      'save：存下这里改了的 note（在 note 里按 Enter 也一样）；点别的答法当场就存')
const SAVED_TIP = bi('saved: what is dark here is your saved answer; click another answer to change it',
                     'saved：这里深色的就是存着的回答；点别的答法就改')
const WAS_TIP = bi('was: your answer before this change; null: not answered before', 'was：这次改之前你答的；null：之前没答过')
const UNDO_TIP = bi('undo: go back to the answer shown as was (null: the question waits for an answer again)',
                    'undo：回到 was 那个回答（null：这道题又变成没答）')
const HEAD_ANSWER_TIP = bi('what you answered; click to open the question and change it', '你答的；点开这道题就能改')
const SAID_TIP = bi('said: what you said in the conversation; annotation-round recorded it as your answer',
                    'said：你在对话里说的话，annotation-round 照它替你记下了这个回答')
const RANGE_TIP = bi('range: you dragged this feedback to these days on the feedback page', 'range：你在 feedback 页里把这条 feedback 拖成了一段')
const NOTE_LOCKED_TIP = bi('note: you wrote more on this feedback on the feedback page; change the words there',
                           'note：这条 feedback 你在 feedback 页里写过，要改字到那里改')
const LOSES_TIP = bi('not saved yet: with this answer your feedback on this day goes away, with the lines you wrote on the feedback page; click save to go ahead',
                     '还没存：这样改，你这条 feedback 连同在 feedback 页里写的几行话就没了；确定要改就点 save')
const WRITTEN_TIP = bi('written: this draft is already in the 定义; changing the answer would not take it out. To change it, edit the 定义',
                       'written：这一稿已经写进定义，改答案撤不掉写进去的字；要改就直接改定义')
const DAY_ELSEWHERE_TIP = bi('you said this about the day in the conversation or on the feedback page; here it can only be changed to upheld or cleared',
                             '这是你在对话里或 feedback 页里对这一天说的，这里只能改成 upheld 或 cleared')
const SAVE_TIP = bi('save this answer (Enter in note does the same)', '存这个回答（在 note 里按 Enter 也一样）')
const PROBLEM_TIP: Record<AnswerProblem, Bi> = {
  choice: bi('pick an answer first', '先点一个答法'),
  scope: bi('pick point or family', '点 point 或 family'),
  note: bi('other needs a line saying what the problem is', 'other 要写一句是什么毛病'),
  not_bought: NOT_BOUGHT_TIP,
  no_family: NO_FAMILY_TIP,
}

const isCurrent = qs.isCurrent
/** 逐天点过、还没存的几天。 */
const marked = computed(() => days.value.filter(d => !!qs.markOf(d)).length)
/** 几天都逐天点过了,rest 那一排没有可定的。 */
const noRest = computed(() => many.value && marked.value === days.value.length)
/** yes / no / other 能不能点:当前 app 在题问的那天买(图已落定)。 */
const bought = computed(() => !!qs.ranges?.point)
const isBuyChoice = (c: QuestionChoice): boolean => c === 'yes' || c === 'no' || c === 'other'
/** 这个答法现在点不了:已经写进定义的都点不了;yes / no / other 要 app 在那天买;在对话里答的逐天题没有 drop / later。 */
const blocked = (c: Exclude<QuestionChoice, 'option'>): boolean =>
  qs.written || noRest.value || (isBuyChoice(c) ? !bought.value : qs.dayElsewhere && (c === 'drop' || c === 'later'))
function choiceTip(c: Exclude<QuestionChoice, 'option'>): Bi {
  if (!blocked(c)) return many.value ? biJoin([CHOICE_TIP[c], ' · ', REST_TIP]) : CHOICE_TIP[c]
  return biJoin([CHOICE_TIP[c], ' · ', qs.written ? WRITTEN_TIP : noRest.value ? REST_NONE_TIP : isBuyChoice(c) ? NOT_BOUGHT_TIP : DAY_ELSEWHERE_TIP])
}
/** 附的话在这里改不了:已经写进定义的,和在 feedback 页里一行一行写过的。 */
const noteLocked = computed(() => qs.written || props.saved?.ownNote === false)
const noteTip = computed(() => (qs.written ? WRITTEN_TIP : noteLocked.value ? NOTE_LOCKED_TIP : NOTE_TIP))
/** 一个作答点的选项的原文;不是选择题的选项为 null。 */
const saidOption = (a: SavedAnswer): string | null => (isChoice(q.value) ? optionText(q.value, a.option) : null)
const optionSaid = computed(() => (props.saved ? saidOption(props.saved) : null))
/** 刚才答的、改的就是这一道(几天一起答的不算:撤回是一起撤,在清单顶上):那次之前的作答摆在这里,旁边是 undo。 */
const changed = computed(() => {
  const x = qs.lastAnswer
  return x && x.ids.length === 1 && x.question.pattern === q.value.pattern && x.question.id === q.value.id ? x : null
})
/** 一道题的字连起来:题面里省了年份的日期照它补(annotate/chartRefs.ts)。 */
const wordsOf = (q: Question): string => [...['topic', 'app', 'text', 'about'].map(k => (q as unknown as Record<string, unknown>)[k] ?? ''),
                                          ...('items' in q ? q.items ?? [] : []).map(itemText),
                                          ...('words' in q ? q.words ?? [] : []).map(x => x.quote ?? x.text ?? '')].join('\n')
/** 点开落到的那张图(不带图的为 null)。 */
const chart = computed(() => landingOf(days.value[0] ?? q.value, seen.value))
/** 回到开着的那道题自己的图(点题面里的股票日期会换图):题不收起,已填的不变。 */
async function backTo(q: Question): Promise<void> {
  const c = chart.value
  if (!c) return
  const problem = await useDirectLinkStore().openCompare({ kind: 'compare', symbol: c.symbol, date: c.date, pattern: q.pattern })
  if (isCurrent(q)) qs.landProblem = problem
}
/** 当前日竖线挪到这一天:图就在这只股票上时图窗不动。 */
function lineTo(d: DayQuestion): void {
  if (view.comparing && view.symbol === d.symbol && view.barDates.length) view.setCurrentDay(dayIndexOnOrAfter(view.barDates, d.date))
  else void useDirectLinkStore().openCompare({ kind: 'compare', symbol: d.symbol, date: d.date, pattern: d.pattern })
    .then((p) => { if (isCurrent(d)) qs.landProblem = p })
}
/** 题开着,图却停在别的股票上(落不成的不算)。 */
const away = (q: Question): boolean => isCurrent(q) && !qs.landProblem && !!chart.value && view.symbol !== chart.value.symbol
/** 点题头:没开的打开,开着的收起;开着、但图在别的股票上时先回到它的图(收起时有没存的,先问一声)。 */
function onHead(q: Question): void {
  if (away(q)) void backTo(q)
  else void qs.select(q)
}
const headTip = (q: Question): Bi => (!chart.value ? ROW_BARE_TIP : away(q) ? BACK_TIP : ROW_TIP)
/** 附的话里按 Enter 存这个回答(提示列表开着时编辑器先挑了提示;定义面板里的 Enter 不归这里)。 */
function onNoteKey(e: KeyboardEvent): void {
  if (e.key !== 'Enter' || e.shiftKey || e.defaultPrevented || isComposingKey(e) || !noteLineOf(e.target as Element)) return
  e.preventDefault()
  qs.save()
}
</script>

<style src="./annotationPanel.css"></style>
<style scoped>
/* 字体与色值见 shared/theme.css 的 :root 变量;按钮、题面的字、输入框用 annotationPanel.css 的共用样式 */
.q { border-bottom: 1px solid var(--line-soft); }
.q.current { outline: 2px solid var(--ink); outline-offset: -2px; }
.head { display: flex; align-items: center; gap: 6px; padding: 3px 8px; cursor: pointer; white-space: nowrap; }
.head:hover { background: var(--hover-bg); }   /* 比行里股票代码、pattern 名的浅灰底深一档 */
.card { display: flex; flex-direction: column; gap: 4px; padding: 4px 8px 8px; }
.row { display: flex; align-items: center; gap: 4px; flex-wrap: wrap; }
.kv { display: flex; align-items: baseline; gap: 6px; }
/* 选择题的一格:左一列标签,同 QuestionFacts.vue 的列宽 */
.laid { display: grid; grid-template-columns: 78px minmax(0, 1fr); gap: 6px; align-items: baseline; justify-items: start; }
.laid .say { max-width: 30em; }   /* 左边多一列标签,字窄些 */
.ruled { padding-top: 5px; border-top: 1px solid var(--line); }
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
/* 选择题的选项:会话写的白话(正常字体),一行一个,长的折行;白底带边,和别的能点的一样,不和浅灰底的题面混在一起
   (用户 2026-12-20 定) */
.opts { display: flex; flex-direction: column; align-items: flex-start; gap: 3px; }
.opt { max-width: 36em; text-align: left; white-space: normal; }
.card .opt { background: #fff; }
/* 起草题:每一处一块,每条改动之间留一点空;会话加的字加底线(字仍是黑的,不靠颜色) */
.part { display: flex; flex-direction: column; gap: 3px; padding: 3px 0; border-top: 1px solid var(--line-soft); }
.piece { display: flex; flex-direction: column; gap: 2px; padding-left: 8px; }
.at { align-self: flex-start; }
.fresh { padding-left: 6px; border-left: 3px solid var(--ink); }   /* 新句和不动的字挨着排,靠这道黑线分开 */
.items { display: flex; flex-direction: column; gap: 6px; padding: 2px 0; }
.added { text-decoration: underline; text-decoration-style: double; text-underline-offset: 3px; }
/* 行头里的业务字只露一截,整句在答题那一格里 */
.clip { max-width: 16em; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.note { flex: 1; width: 100%; min-width: 18em; max-width: 36em; }
/* 逐天题的一行原话:他的字(浅灰底)后面跟行首挂的阶段与现象时段(等宽) */
.line { display: flex; align-items: baseline; gap: 6px; flex-wrap: wrap; }
.done .head .clip { max-width: 11em; }   /* 答过的题行头多一截他答的:各露短些,左栏不因展开它们宽出太多 */
/* 并成一行的几天:一天一排;编号的底色同图上的(render/askedDays.ts) */
.days { display: flex; flex-direction: column; gap: 2px; }
.no { min-width: 18px; padding: 0 2px; border: 1px solid #333; border-radius: 2px; background: #fff; text-align: center; font-family: var(--mono); font-size: 11px; }
.no:not([data-say='null']) { background: #ccc; text-decoration: line-through; }
.no[data-say='upheld'] { background: #333; color: #fff; text-decoration: none; }
/* 选中的答法、行头里他答的:深底白字(色值同 .ann-tag);点不了时(如 app 这一版不在那天买)也照样看得出选的是哪个 */
.picked { padding: 0 4px; border-radius: 3px; background: #333; color: #fff; }
.card .ann-btn.on { border-color: #333; background: #333; color: #fff; box-shadow: none; }
.card .ann-btn.on:disabled { border-color: #333 !important; background: #333 !important; color: #fff !important; }
.card .ann-btn.on:disabled * { color: #fff !important; }
</style>
