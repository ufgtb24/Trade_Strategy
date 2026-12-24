<template>
  <div class="item" data-testid="question-item" :data-ref="item.ref" :data-role="item.role" :data-outdated="String(item.outdated)">
    <div class="line">
      <ChartRefText data-testid="item-chart" :text="`${item.symbol} ${item.start}`" :pattern="pattern" :stale="item.outdated ? [item] : []" />
      <span v-if="item.end !== item.start" :class="['num', { gone: item.outdated }]">… {{ item.end }}</span>
      <span v-if="mark" class="key" data-testid="item-judgment" :title="tipText(JUDGMENT_TIP)">{{ mark }}</span>
      <span v-else-if="item.was && !under" class="key" data-testid="item-feedback" :title="tipText(FEEDBACK_TIP)">feedback</span>
      <button v-if="item.outdated" type="button" :class="['ann-btn', { on: open }]" data-testid="item-outdated" :data-open="String(open)"
              :title="tipText(outdatedTip)"
              @click="open = !open">{{ open ? '▾' : '▸' }} outdated</button>
    </div>
    <div v-if="quote" class="kv">
      <span v-if="under !== 'you'" class="key" :title="tipText(QUOTE_TIP)">quote</span>
      <span :class="['ann-biz', 'say', { gone: item.outdated }]" data-testid="item-quote">{{ quote }}</span>
    </div>
    <div v-if="item.text" class="kv">
      <span class="key" :title="tipText(FACT_TIP)">fact</span>
      <ChartRefText :class="['ann-biz', 'say', { gone: item.outdated }]" data-testid="item-text" :text="item.text" :pattern="pattern"
                    :context="`${item.symbol} ${item.start}\n${item.text}`" />
    </div>
    <div v-if="item.outdated && open" class="kv now" data-testid="item-now">
      <span class="key" :title="tipText(NOW_TIP)">now</span>
      <div v-if="item.now" class="rows">
        <span class="num">{{ spanOf(item.now.start, item.now.end) }}</span>
        <div v-if="wordsOf(item.now)" class="line">
          <span class="key" :title="tipText(QUOTE_TIP)">quote</span>
          <span class="ann-biz say">{{ wordsOf(item.now) }}</span>
        </div>
        <span v-for="x in moved" :key="x.key" class="key" :data-testid="`item-${x.key}`"
              :title="tipText(MOVED_TIP[x.key])">{{ x.key }} {{ x.was }} → {{ x.now }}</span>
      </div>
      <span v-else class="ann-nil">null</span>
    </div>
  </div>
</template>

<script setup lang="ts">
/**
 * 题引的一条(一只股票、一条标注):能点的股票与日子、他的原话(quote)、会话写的只属于这一条的一句事实(fact);样本带正负。选择题里
 * 由 components/QuestionFacts.vue 分格摆,under 是这一格左边的标签,标签说过的(该买 / 不该买、是他的原话)这里不再写;别的题由
 * components/QuestionRow.vue 直接列。他后来改过、删过这条标注的(outdated)整条划掉,点 outdated
 * 看现在的样子(now;删掉了为 null):日子、原话,字以外变了的几样(挂的 node、现象时段、拨过的头尾、正负、范围……)写成
 * 「原来 → 现在」。没分条的旧题只列过时的,原话取摆题时的。
 */
import { computed, ref } from 'vue'
import { markOf, type DayLine, type FactGroup, type ItemState, type RefSide } from '../annotate/questions'
import { bi, tipText } from '../i18n/tipText'
import ChartRefText from './ChartRefText.vue'

/** answered:这道题答过了;allOutdated:要他判的几条全过时了(还答的话,回答照用)。 */
const props = withDefaults(defineProps<{ item: ItemState; pattern: string; under?: FactGroup['label']; answered?: boolean; allOutdated?: boolean }>(),
                           { answered: false, allOutdated: false })
const open = ref(false)

const JUDGMENT_TIP = bi('pos / neg: you marked this day as one to buy / not to buy', 'pos / neg：你在这天标了该买 / 不该买')
const FEEDBACK_TIP = bi('feedback: one of your feedback; quote is what you wrote on it', 'feedback：你的一条 feedback；quote 是你在上面写的话')
const QUOTE_TIP = bi('quote: your own words', 'quote：你的原话')
const FACT_TIP = bi('fact: what annotation-round says about this one only', 'fact：annotation-round 只对这一条说的一句')
const OUTDATED_TIP = bi('outdated: you changed or deleted this after the question was put here, so your answer will not be used for it; '
                        + 'annotation-round goes by what it says now. Click to see what it is now',
                        'outdated：这道题摆出来以后，你改过或删过这一条，所以你的回答不会用在它上；annotation-round 照你改后的办。点开看现在是什么')
const OUTDATED_COMPARE_TIP = bi('outdated: you changed or deleted this after the question was put here; it is only here to compare with. '
                                + 'Click to see what it is now',
                                'outdated：这道题摆出来以后，你改过或删过这一条；它只是拿来比的。点开看现在是什么')
const OUTDATED_ANSWERED_TIP = bi('outdated: you changed or deleted this after the question was put here; click to see what it is now',
                                 'outdated：这道题摆出来以后，你改过或删过这一条；点开看现在是什么')
const OUTDATED_ALL_TIP = bi('outdated: you changed or deleted this after the question was put here. You do not have to answer; if you do, '
                            + 'annotation-round uses your answer unless it disagrees with what you say now. Click to see what it is now',
                            'outdated：这道题摆出来以后，你改过或删过这一条。可以不答；答了的话，回答照用，和你改后的对不上时以改后的为准。'
                            + '点开看现在是什么')
const NOW_TIP = bi('now: what it is now; null: you deleted it', 'now：现在的样子；null：你删掉了')
const NODES_TIP = bi('nodes: the node this line hangs on; the problem is looked for only within it',
                     'nodes：这一行挂的 node；只在这一段里找这个毛病')
const STRETCH_TIP = bi('stretch: the 现象时段 you marked on this line; only an example, it does not limit which days can have the problem',
                       'stretch：这一行你标的现象时段；只是举的例子，不限定哪些日子可能带这个毛病')
const CUT_TIP = bi('cut: where you moved the start or end of this node to; deny / add: you said there is none here, or added one',
                   'cut：你把这个 node 的起点、终点改到了哪天；deny / add：你说这里没有它，或补了一个')
const TARGET_TIP = bi('target: this feedback is on one day (point), a whole family, or the days you dragged (range)',
                      'target：这条 feedback 说的是这一天（point）、这一族（family），还是你拖出的一段（range）')
const ANSWER_TIP = bi('answer: pos = this day should be bought, neg = it should not', 'answer：pos 是这天该买，neg 是不该买')
const OTHER_TIP = bi('other: should not be bought, but not for the problem asked about', 'other：不该买，但不是题里问的那个毛病')

const outdatedTip = computed(() => (props.answered ? OUTDATED_ANSWERED_TIP : props.item.role === 'compare' ? OUTDATED_COMPARE_TIP
  : props.allOutdated ? OUTDATED_ALL_TIP : OUTDATED_TIP))
const wordsOf = (s?: RefSide): string => s?.lines.map(ln => ln.body).filter(Boolean).join('\n') ?? ''
const quote = computed(() => props.item.quote ?? wordsOf(props.item.was))
/** 该买 / 不该买:左边标签没写的样本,和没写字的反馈(光有股票和日子看不出他标的是什么)。 */
const mark = computed(() => (props.under && props.under !== 'you' ? null
  : props.item.was?.judgment ?? (props.under && !quote.value ? markOf(props.item) : null)))
/** 两头的日期写成一段(同一天只写一个)。 */
const spanOf = (a: string, b: string) => (a === b ? a : `${a} … ${b}`)
/** 现象时段写成一段:标到买点当天的结尾留空。 */
const stretchOf = (s: NonNullable<DayLine['stretch']>) => (s.to_day ? `${s.start} …` : spanOf(s.start, s.end ?? s.start))
const cutOf = ([node, form, start, end]: [string, string, string | null, string | null]) =>
  (start || end ? `${node} ${start ?? ''} … ${end ?? ''}` : `${node} ${form}`)
const MOVED_TIP = { judgment: JUDGMENT_TIP, target: TARGET_TIP, answer: ANSWER_TIP, other: OTHER_TIP, nodes: NODES_TIP, stretch: STRETCH_TIP, cut: CUT_TIP }
/** 字和日子以外的几样各写成一截,没有的写 null。 */
const partsOf = (s: RefSide): Record<keyof typeof MOVED_TIP, string> => {
  const list = (xs: string[]) => xs.join(', ') || 'null'
  return { judgment: s.judgment ?? 'null', target: s.target ?? 'null', answer: s.answer ?? 'null', other: String(!!s.other),
           nodes: list(s.lines.flatMap(ln => ln.nodes ?? [])), stretch: list(s.lines.flatMap(ln => (ln.stretch ? [stretchOf(ln.stretch)] : []))),
           cut: list(s.lines.flatMap(ln => (ln.cuts ?? []).map(cutOf))) }
}
/** 其中变了的几样:原来 → 现在。日子变了的不另写范围(日子就写在上面)。 */
const moved = computed(() => {
  const { was, now } = props.item
  if (!was || !now) return []
  const [a, b] = [partsOf(was), partsOf(now)]
  const redated = was.start !== now.start || was.end !== now.end
  return (Object.keys(a) as (keyof typeof a)[]).filter(k => a[k] !== b[k] && !(k === 'target' && redated)).map(key => ({ key, was: a[key], now: b[key] }))
})
</script>

<style src="./annotationPanel.css"></style>
<style scoped>
/* 一条一块,左边一道细线把它的几行连在一起;字体与色值见 shared/theme.css 的 :root 变量 */
.item { display: flex; flex-direction: column; gap: 3px; padding: 2px 0 2px 6px; border-left: 2px solid var(--line-strong); }
.line { display: flex; align-items: baseline; gap: 6px; flex-wrap: wrap; }
.kv { display: flex; align-items: baseline; gap: 6px; }
.rows { display: flex; flex-direction: column; align-items: flex-start; gap: 3px; }
.now { padding: 3px 6px; border: 1px solid var(--line-strong); border-radius: 3px; }
.gone { text-decoration: line-through; }
.num { font-variant-numeric: tabular-nums; }
.say { white-space: pre-wrap; max-width: 36em; }
.key { font-family: var(--mono); font-size: 12px; }
</style>
