<template>
  <section class="question-list" data-testid="question-list">
    <div v-if="qs.lastAnswer && !qs.isCurrent(qs.lastAnswer.question)" class="last" data-testid="question-last"
         :title="tipText(qs.known(qs.lastAnswer.question) ? LAST_TIP : LAST_ENDED_TIP)" @click="openLast()">
      <span class="key">answered</span>
      <QuestionId :id="qs.lastAnswer.question.id" data-testid="question-last-id" />
      <template v-if="lastChart">
        <span class="chip">{{ lastChart.symbol }}</span>
        <span v-if="qs.lastAnswer.ids.length === 1" class="num">{{ lastChart.date }}</span>
      </template>
      <span v-else class="key">{{ qs.lastAnswer.question.type }}</span>
      <span v-if="lastOption !== null" class="picked clip">{{ lastOption }}</span>
      <span v-else class="key picked" data-testid="question-last-said">{{ qs.lastAnswer.said ?? qs.lastAnswer.choice }}</span>
      <button type="button" class="ann-btn" data-testid="question-undo" :title="tipText(UNDO_TIP)" @click.stop="qs.undo()">undo</button>
      <button type="button" class="ann-btn" :title="tipText(OK_TIP)" @click.stop="qs.ackLast()">ok</button>
    </div>

    <span v-if="qs.status !== 'ready'" class="status"
          data-testid="questions-status" :title="tipText(STATUS_TIP[qs.status])">{{ qs.status === 'idle' ? 'loading' : qs.status }}</span>
    <span v-else-if="!qs.shown.length" class="status empty" data-testid="questions-status"
          :title="tipText(EMPTY_TIP)">empty</span>

    <QuestionRow v-for="r in qs.visible" :key="r.key" :question="r.question" :days="r.days" />

    <button v-if="qs.folded" type="button" class="more" data-testid="questions-more" :title="tipText(MORE_TIP)"
            @click="qs.unfolded = true">more {{ qs.folded }}</button>
    <span v-if="qs.fileProblems.length" class="status" data-testid="questions-unreadable"
          :title="tipText(biJoin([UNREADABLE_TIP, biJoin(qs.fileProblems, '\n')]))">unreadable {{ qs.fileProblems.length }}</span>

    <template v-if="qs.withdrawnRows.length">
      <button type="button" class="more" data-testid="withdrawn-toggle" :data-open="String(qs.withdrawnOpen)"
              :title="tipText(WITHDRAWN_TIP)" @click="qs.toggleWithdrawn()">{{ qs.withdrawnOpen ? '▾' : '▸' }} outdated {{ qs.withdrawnRows.length }}</button>
      <div v-if="qs.withdrawnOpen" data-testid="withdrawn-list">
        <QuestionRow v-for="r in qs.withdrawnRows" :key="r.key" :question="r.question" :days="r.days" />
      </div>
    </template>

    <template v-if="qs.answered.length">
      <button type="button" class="more" data-testid="answered-toggle" :data-open="String(qs.answeredOpen)"
              :title="tipText(ANSWERED_TIP)" @click="qs.toggleAnswered()">{{ qs.answeredOpen ? '▾' : '▸' }} answered {{ qs.answered.length }}</button>
      <div v-if="qs.answeredOpen" ref="answeredEl" data-testid="answered-list">
        <QuestionRow v-for="x in qs.answered" :key="`${x.question.pattern}/${x.question.id}`" :question="x.question" :saved="x.saved" />
      </div>
    </template>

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
 * 左栏 questions 页:答题那一块(状态在 stores/questions.ts,纯函数在 annotate/questions.ts;一道题的行头与答题的那一格见
 * components/QuestionRow.vue)。
 * - 还摆着的题一行一道(逐天题一条反馈一行),按要紧排,前几道摆开、其余折在 more 后面(D3);
 * - 刚答完那道在顶上一行 answered … undo 可撤回,点这一行就在下面答过的题里打开它;
 * - 要他判的几条他后来全改了的题收在 outdated N 后面(缺省收起):不用答,下一轮定格时会话那边正式结束它;
 * - 答过的题收在 answered N 后面(缺省收起,各轮的都在,后答的在前):点开看他答的,点别的答法就改;
 * - annotation-round 改版时贴在页面上的说明(components/RemarkItem.vue):贴在还摆着的题旁的,画在那道题下面;其余的在题
 *   下面的 remarks 一览(新写的在前),每条带它贴着的那张图与贴在哪,贴在答过的题旁的另带题干与他的作答;读错了点 wrong。
 *   这一轮没处理、下一轮处理的几处(答过的题、样本、图上的某一天)单列成 next_round,不进 remarks;反馈的不列(stores/remarks.ts)。
 */
import { computed, nextTick, ref } from 'vue'
import { chartOf, isChoice, optionText } from '../annotate/questions'
import { useQuestionsStore, type QuestionsStatus } from '../stores/questions'
import { useRemarksStore } from '../stores/remarks'
import QuestionId from './QuestionId.vue'
import QuestionRow from './QuestionRow.vue'
import RemarkItem from './RemarkItem.vue'
import { bi, biJoin, tipText, type Bi } from '../i18n/tipText'

const qs = useQuestionsStore()
const rs = useRemarksStore()
const answeredEl = ref<HTMLElement | null>(null)

const LAST_TIP = bi('the question you just answered; click to open it, see your answer and change it',
                    '刚答的那道题；点开能看、能改你的回答')
const LAST_ENDED_TIP = bi('the question you just answered; it had already been taken down, so it does not open any more. annotation-round reads your answer all the same',
                          '刚答的那道题；它已经撤下，点不开了。你的回答 annotation-round 照样读得到')
const UNDO_TIP = bi('undo: take this answer back (all the days answered together); a question answered for the first time shows here again, a changed one goes back to the answer before',
                    'undo：撤回这个回答（一起答的几天一起撤）；第一次答的，题重新摆回来；改过答案的，回到改之前那个')
const OK_TIP = bi('ok: hide this line', 'ok：收起这一行')
const STATUS_TIP: Record<QuestionsStatus, Bi | null> = {
  idle: bi('fetching the questions', '正在取题'),
  loading: bi('fetching the questions', '正在取题'),
  load_failed: bi('could not fetch the questions', '没取到题'),
  ready: null,
}
const EMPTY_TIP = bi('no question waiting for you: every question annotation-round put here is answered',
                     '没有等你答的题：annotation-round 摆在这里的题都答了')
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
const WITHDRAWN_TIP = bi('outdated: you changed every feedback or sample these questions ask about (or all of one side of VS), so there is nothing to answer here; '
                         + 'annotation-round goes by what they say now and closes the questions when the next round starts. '
                         + 'Change one back and its question returns',
                         'outdated：这些题问的 feedback 或 sample 你后来全改过了（或 VS 的一边全改过了），不用答；annotation-round 照你改后的办，下一轮开始时结束它们。'
                         + '改回原样，题就回来')
const ANSWERED_TIP = bi('answered: the questions you answered, in every round, newest first; open one to see your answer, click another to change it',
                        'answered：你答过的题，各轮的都在，后答的在前；点开一道看你答的，点别的答法就改')

/** 刚答的那道贴着的图(不带图的为 null)与它点的选项原文(不是选择题的选项为 null)。 */
const lastChart = computed(() => (qs.lastAnswer ? chartOf(qs.lastAnswer.question) : null))
const lastOption = computed(() => {
  const a = qs.lastAnswer
  return a && a.choice === 'option' && isChoice(a.question) ? optionText(a.question, a.option) : null
})
/** 点刚答的那一行:在答过的题里打开它,滚到看得见。 */
async function openLast(): Promise<void> {
  void qs.openAnswered(qs.lastAnswer!.question)
  await nextTick()
  answeredEl.value?.querySelector('.q.current')?.scrollIntoView?.({ block: 'nearest' })
}
</script>

<style src="./annotationPanel.css"></style>
<style scoped>
/* 字体与色值见 shared/theme.css 的 :root 变量;按钮用 annotationPanel.css 的共用样式 */
.question-list { display: flex; flex-direction: column; gap: 2px; padding: 4px var(--fit-gap, 0px) 4px 0; font-size: 12px; color: var(--ink); }   /* --fit-gap 见 LeftPanel.vue */
.status { display: block; padding: 8px 12px; font-family: var(--mono); font-size: 12px; }
.status.empty { color: var(--ink-empty); }
.last { display: flex; align-items: center; gap: 6px; padding: 4px 8px; border-bottom: 1px solid var(--line-soft); cursor: pointer; }
.last:hover { background: var(--hover-bg); }
.remarks { display: flex; flex-direction: column; margin-top: 8px; border-top: 1px solid var(--line); }
.rhead { display: flex; align-items: center; gap: 6px; padding: 4px 8px; }
.more {
  align-self: flex-start; margin: 4px 8px; padding: 1px 6px; border: 1px solid var(--line); border-radius: 2px;
  background: #fff; font-family: var(--mono); font-size: 12px; cursor: pointer; color: var(--ink);
}
.num { font-variant-numeric: tabular-nums; }
.chip { padding: 0 4px; border-radius: 2px; background: var(--chip-bg); }
.key { font-family: var(--mono); font-size: 12px; }
/* 刚答那一行里的业务字只露一截,整句在答题那一格里 */
.clip { max-width: 16em; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.picked { padding: 0 4px; border-radius: 3px; background: #333; color: #fff; }   /* 他答的:深底白字,同 QuestionRow.vue */
</style>
