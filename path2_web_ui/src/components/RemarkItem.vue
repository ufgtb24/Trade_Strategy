<template>
  <div class="remark" data-testid="remark-item" :data-remark="remark.id" :data-kind="remark.kind"
       :data-wrong="String(!!rs.wrongOf(remark))">
    <div v-if="withHead" class="head" data-testid="remark-head" :title="tipText(chart ? HEAD_TIP : HEAD_BARE_TIP)"
         @click="rs.open(remark)">
      <template v-if="chart">
        <span class="chip">{{ chart.symbol }}</span>
        <span class="num">{{ chart.date }}</span>
      </template>
      <span class="key" data-testid="remark-pin" :title="tipText(PIN_TIP[pin])">{{ pin }}</span>
      <QuestionId v-if="remark.question" :id="remark.question" data-testid="remark-question-id" />
      <span v-if="topic" class="ann-biz clip" data-testid="remark-topic">{{ topic }}</span>
    </div>
    <template v-if="withHead && asked">
      <div v-if="askedText" class="kv">
        <span class="key" :title="tipText(TEXT_TIP)">text</span>
        <ChartRefText class="ann-biz say" data-testid="remark-question-text" :text="askedText" :pattern="remark.pattern" :context="words" />
      </div>
      <div class="kv">
        <span class="key" :title="tipText(ANSWER_TIP)">answer</span>
        <span v-if="asked.answer?.option" class="ann-biz say" data-testid="remark-answer">{{ asked.answer.option }}</span>
        <span v-else-if="asked.answer" class="key" data-testid="remark-answer">{{ asked.answer.value }}</span>
        <span v-else class="ann-nil" data-testid="remark-answer">null</span>
      </div>
    </template>
    <template v-if="remark.kind === 'read_as'">
      <div class="kv">
        <span class="key" :title="tipText(READ_TIP)">read_as</span>
        <ChartRefText class="ann-biz say" data-testid="remark-read" :text="remark.read" :pattern="remark.pattern" :context="words" />
      </div>
      <div class="kv">
        <span class="key" :title="tipText(CHANGE_TIP)">change</span>
        <ChartRefText class="ann-biz say" data-testid="remark-change" :text="remark.change" :pattern="remark.pattern" :context="words" />
      </div>
    </template>
    <template v-else-if="remark.kind === 'deferred'">
      <div v-if="!withHead" class="kv" data-testid="remark-deferred">
        <span class="key" :title="tipText(NEXT_ROUND_TIP)">next_round</span>
      </div>
    </template>
    <div v-else class="kv">
      <span class="key" :title="tipText(REMARK_TIP)">remark</span>
      <ChartRefText class="ann-biz say" data-testid="remark-text" :text="remark.text" :pattern="remark.pattern" :context="words" />
    </div>
    <div v-if="canBeWrong(remark)" class="row">
      <button type="button" :class="['ann-btn', { on: !!rs.wrongOf(remark) }]" data-testid="remark-wrong"
              :data-on="String(!!rs.wrongOf(remark))" :title="tipText(rs.wrongOf(remark) ? WRONG_ON_TIP : WRONG_TIP)"
              @click.stop="rs.toggleWrong(remark)">wrong</button>
    </div>
  </div>
</template>

<script setup lang="ts">
/**
 * 一条贴在页面上的说明(状态在 stores/remarks.ts,形状在 annotate/remarks.ts):
 * - read_as:「读成 X」(read_as 一格)与「所以改成 Y」(change 一格);remark:其余说明那一句;deferred:挪出去的
 *   旁注(画在题下面时是固定的一格 next_round:这一处这一轮没处理、下一轮处理;单列时小标题已写了,只留行头),没有 wrong;
 * - wrong:点了记一个「不对」(按下的样子),再点撤回;下一轮 annotation-round 照它把这一处改回去,说明就不再贴着;
 * - withHead:说明一览里(答题那一块)带一行头,写它贴着的那张图(股票、日子)、贴在哪(question / feedback / sample /
 *   chart)、那道题的题号(点一下复制)和它关于哪件事,点头落到那张图;贴在题旁的另带题干(text)与他的作答(answer:他点的选项原文,或作答的值;
 *   还没答为 null),他不必记得那道题问的是什么。画在还摆着的那道题下面、侧栏 feedback 页里贴在那条反馈下面的,不带头。
 * 说明与题干里提到的「股票 + 日期」能点,跳到那张图(components/ChartRefText.vue)。
 * 说明的字是会话写的业务话:正常字体、浅灰底;字段名、按钮是程序固定文字:等宽(界面文字风格)。
 */
import { computed } from 'vue'
import { canBeWrong, pinOf, type Remark, type RemarkPin } from '../annotate/remarks'
import { isChoice, isLaid, itemText, filledText, itemsOf } from '../annotate/questions'
import { useQuestionsStore } from '../stores/questions'
import { useRemarksStore } from '../stores/remarks'
import { bi, tipText, type Bi } from '../i18n/tipText'
import ChartRefText from './ChartRefText.vue'
import QuestionId from './QuestionId.vue'

const props = withDefaults(defineProps<{ remark: Remark; withHead?: boolean }>(), { withHead: false })
const rs = useRemarksStore()
const qs = useQuestionsStore()

const READ_TIP = bi('read_as: how annotation-round read your words, one step beyond what you said; click wrong if this is not what you meant',
                    'read_as：annotation-round 把你的话读成了什么（比你说的多推了一步）；不是你的意思就点 wrong')
const CHANGE_TIP = bi('change: what annotation-round changed because of this reading', 'change：因为这样读，annotation-round 改了什么')
const REMARK_TIP = bi('remark: what annotation-round left about this place; click wrong if it is off',
                      'remark：annotation-round 在这一处留的说明；不对就点 wrong')
const NEXT_ROUND_TIP = bi('next_round: not handled in this round; it is handled in the next one', 'next_round：这一轮没处理，下一轮处理')
const WRONG_TIP = bi('wrong: this is not what you meant; next round annotation-round takes this change back',
                     'wrong：不是你的意思；下一轮 annotation-round 撤回这一处')
const WRONG_ON_TIP = bi('wrong is marked: next round annotation-round takes this change back; click again to take the mark back',
                        '已点 wrong：下一轮 annotation-round 撤回这一处；再点一次撤回这个 wrong')
const HEAD_TIP = bi('click to open this chart in compare (the current-day line on that day)', '点开：落到这张图的 compare（当前日竖线停在那天）')
const HEAD_BARE_TIP = bi('this remark is beside a question without a chart', '这条说明贴在一道不带图的题旁')
const PIN_TIP: Record<RemarkPin, Bi> = {
  question: bi('question: beside a question you answered (or that still waits)', 'question：贴在一道题旁（答过的或还摆着的）'),
  feedback: bi('feedback: beside one of your feedback', 'feedback：贴在你的一条 feedback 旁'),
  sample: bi('sample: beside one of your samples', 'sample：贴在你的一张 sample 旁'),
  chart: bi('chart: beside this chart on that day', 'chart：贴在这张图的那一天旁'),
}

const TEXT_TIP = bi('text: what that question asked', 'text：那道题问的是什么')
const ANSWER_TIP = bi('answer: what you answered to that question (the option you picked, or the kind of answer); null: not answered yet',
                      'answer：你对那道题的作答（点的那个选项，或作答的种类）；null：还没答')

const pin = computed(() => pinOf(props.remark))
/** 贴着的那道题与他的作答(不贴在题旁为 null)。 */
const asked = computed(() => rs.questionOf(props.remark))
/** 那道题的题干(选择题、起草题的 text,分了格的后面带上那几条事实;该不该买的题问的毛病 about);没有为 null。 */
const askedText = computed(() => {
  const q = asked.value?.question
  if (q && isLaid(q) && isChoice(q)) {
    return [filledText(q.text, itemsOf(q, qs.outdatedOf(q))), ...(q.items ?? []).map(itemText),
            ...(q.words ?? []).map(x => (x.quote ? `「${x.quote}」` : x.text))].join('\n')
  }
  return (q && 'text' in q && q.text) || (q && 'about' in q && q.about) || null
})
const chart = computed(() => rs.chartOf(props.remark))
/** 说明与它贴着的那道题的字连起来:省了年份的日期照它补(annotate/chartRefs.ts)。 */
const words = computed(() => {
  const r = props.remark
  return [askedText.value, ...(r.kind === 'read_as' ? [r.read, r.change] : 'text' in r ? [r.text] : [])].filter(Boolean).join('\n')
})
/** 贴在题旁的:那道题关于哪件事(选择题、起草题的 topic);其余没有。 */
const topic = computed(() => {
  const q = props.remark.question ? qs.all.find(x => x.pattern === props.remark.pattern && x.id === props.remark.question)
    : undefined
  return q && 'topic' in q ? q.topic : null
})
</script>

<style src="./annotationPanel.css"></style>
<style scoped>
/* 字体与色值见 shared/theme.css 的 :root 变量;按下的 wrong 靠黑边加粗与下划线区分,不靠颜色 */
.remark { display: flex; flex-direction: column; gap: 3px; padding: 4px 8px; border-bottom: 1px solid var(--line-soft); }
.head { display: flex; align-items: center; gap: 6px; cursor: pointer; white-space: nowrap; }
.head:hover { background: var(--hover-bg); }   /* 比行里股票代码的浅灰底深一档 */
.kv { display: flex; align-items: baseline; gap: 6px; }
.row { display: flex; align-items: center; gap: 4px; }
.key { font-family: var(--mono); font-size: 12px; min-width: 5.5em; }
.chip { padding: 0 4px; border-radius: 2px; background: var(--chip-bg); }
.num { font-variant-numeric: tabular-nums; }
.say { white-space: pre-wrap; max-width: 36em; }
.clip { max-width: 16em; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
</style>
