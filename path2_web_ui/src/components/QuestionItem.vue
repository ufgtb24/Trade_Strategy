<template>
  <div class="item" data-testid="question-item" :data-ref="item.ref" :data-role="item.role" :data-outdated="String(item.outdated)">
    <div class="line">
      <ChartRefText data-testid="item-chart" :text="`${item.symbol} ${item.start}`" :pattern="pattern" :stale="item.outdated ? [item] : []" />
      <span v-if="item.end !== item.start" :class="['num', { gone: item.outdated }]">… {{ item.end }}</span>
      <span v-if="item.was?.judgment" class="key" data-testid="item-judgment" :title="tipText(JUDGMENT_TIP)">{{ item.was.judgment }}</span>
      <span v-if="item.role === 'compare'" class="key need" data-testid="item-compare" :title="tipText(COMPARE_TIP)">compare</span>
      <button v-if="item.outdated" type="button" :class="['ann-btn', { on: open }]" data-testid="item-outdated" :data-open="String(open)"
              :title="tipText(answered ? OUTDATED_ANSWERED_TIP : item.role === 'compare' ? OUTDATED_COMPARE_TIP : OUTDATED_TIP)"
              @click="open = !open">{{ open ? '▾' : '▸' }} outdated</button>
    </div>
    <div v-if="quote" class="kv">
      <span class="key" :title="tipText(QUOTE_TIP)">quote</span>
      <span :class="['ann-biz', 'say', { gone: item.outdated }]" data-testid="item-quote">{{ quote }}</span>
    </div>
    <div v-if="item.text" class="kv">
      <span class="key" :title="tipText(FACT_TIP)">fact</span>
      <ChartRefText :class="['ann-biz', 'say', { gone: item.outdated }]" data-testid="item-text" :text="item.text" :pattern="pattern"
                    :context="`${item.symbol} ${item.start}\n${item.text}`" />
    </div>
    <div v-if="item.outdated && open" class="kv now" data-testid="item-now">
      <span class="key" :title="tipText(NOW_TIP)">now</span>
      <div v-if="item.now">
        <span class="num">{{ spanOf(item.now.start, item.now.end) }}</span>
        <span v-if="item.now.judgment" class="key"> {{ item.now.judgment }}</span>
        <div v-for="(ln, i) in item.now.lines" :key="i" class="line">
          <span class="ann-biz say">{{ ln.body }}</span>
          <span v-if="differs(l => l.nodes ?? [])" class="key" data-testid="item-nodes" :title="tipText(NODES_TIP)">nodes {{ ln.nodes?.join(', ') ?? 'null' }}</span>
          <span v-if="ln.stretch && differs(l => l.stretch ?? null)" class="key" :title="tipText(STRETCH_TIP)">stretch
            <span class="num">{{ stretchOf(ln.stretch) }}</span></span>
          <template v-if="differs(l => l.cuts ?? [])">
            <span v-for="c in ln.cuts ?? []" :key="c[0]" class="key" data-testid="item-cut" :title="tipText(CUT_TIP)">cut {{ cutOf(c) }}</span>
          </template>
        </div>
      </div>
      <span v-else class="ann-nil">null</span>
    </div>
  </div>
</template>

<script setup lang="ts">
/**
 * 题引的一条(一只股票、一条标注;components/QuestionRow.vue 在题干上面一条条列):能点的股票与日子、他的原话(quote)、会话写的
 * 只属于这一条的一句事实(fact);样本带正负,拿来比的标 compare。他后来改过、删过这条标注的(outdated)整条划掉,点 outdated
 * 看现在的样子(now;删掉了为 null):挂的 node、现象时段、拨过的头尾变了的才写出来。没分条的旧题只列过时的,原话取摆题时的。
 */
import { computed, ref } from 'vue'
import type { DayLine, ItemState, RefSide } from '../annotate/questions'
import { bi, tipText } from '../i18n/tipText'
import ChartRefText from './ChartRefText.vue'

const props = withDefaults(defineProps<{ item: ItemState; pattern: string; answered?: boolean }>(), { answered: false })
const open = ref(false)

const JUDGMENT_TIP = bi('pos / neg: the sample you marked on this day', 'pos / neg：你在这天标的 sample')
const COMPARE_TIP = bi('compare: only here to compare with; the question does not ask you to judge it', 'compare：只是拿来比的，这道题不问它')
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
const NOW_TIP = bi('now: what it is now; null: you deleted it', 'now：现在的样子；null：你删掉了')
const NODES_TIP = bi('nodes: the node this line hangs on; the problem is looked for only within it',
                     'nodes：这一行挂的 node；只在这一段里找这个毛病')
const STRETCH_TIP = bi('stretch: the 现象时段 you marked on this line; only an example, it does not limit which days can have the problem',
                       'stretch：这一行你标的现象时段；只是举的例子，不限定哪些日子可能带这个毛病')
const CUT_TIP = bi('cut: where you moved the start or end of this node to; deny / add: you said there is none here, or added one',
                   'cut：你把这个 node 的起点、终点改到了哪天；deny / add：你说这里没有它，或补了一个')

const quote = computed(() => props.item.quote ?? props.item.was?.lines.map(ln => ln.body).join('\n') ?? '')
/** 两头的日期写成一段(同一天只写一个)。 */
const spanOf = (a: string, b: string) => (a === b ? a : `${a} … ${b}`)
/** 现象时段写成一段:标到买点当天的结尾留空。 */
const stretchOf = (s: NonNullable<DayLine['stretch']>) => (s.to_day ? `${s.start} …` : spanOf(s.start, s.end ?? s.start))
const cutOf = ([node, form, start, end]: [string, string, string | null, string | null]) =>
  (start || end ? `${node} ${start ?? ''} … ${end ?? ''}` : `${node} ${form}`)
/** 原话以外的某一样(挂的 node、现象时段、拨过的头尾)两版一不一样:变了的才写出来。 */
const differs = (of: (ln: RefSide['lines'][number]) => unknown): boolean => {
  const all = (s: RefSide) => JSON.stringify(s.lines.map(of))
  return !!props.item.now && !!props.item.was && all(props.item.was) !== all(props.item.now)
}
</script>

<style src="./annotationPanel.css"></style>
<style scoped>
/* 一条一块,左边一道细线把它的几行连在一起;字体与色值见 App.vue 的 :root 变量 */
.item { display: flex; flex-direction: column; gap: 3px; padding: 2px 0 2px 6px; border-left: 2px solid var(--line-strong); }
.line { display: flex; align-items: baseline; gap: 6px; flex-wrap: wrap; }
.kv { display: flex; align-items: baseline; gap: 6px; }
.now { padding: 3px 6px; border: 1px solid var(--line-strong); border-radius: 3px; }
.gone { text-decoration: line-through; }
.num { font-variant-numeric: tabular-nums; }
.say { white-space: pre-wrap; max-width: 36em; }
.key { font-family: var(--mono); font-size: 12px; }
.need { padding: 0 3px; border: 1px solid var(--line-strong); border-radius: 2px; }
</style>
