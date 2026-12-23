<template>
  <div class="facts" data-testid="question-facts">
    <template v-for="(side, i) in sides" :key="i">
      <div v-if="i" class="versus key" data-testid="question-vs" :title="tipText(VS_TIP)">VS</div>
      <div v-for="(g, k) in side" :key="k" :class="['fact', { first: !i && !k }]" data-testid="fact-group" :data-label="g.label">
        <span class="key label" :title="tipText(LABEL_TIP[g.label])">{{ g.label }}<template v-if="g.said"><br><span
          class="num" data-testid="fact-said">{{ g.said }}</span></template></span>
        <div class="rows">
          <template v-for="(x, n) in g.rows" :key="n">
            <QuestionItem v-if="isItem(x)" :item="x" :pattern="question.pattern" :under="g.label" :answered="answered"
                          :all-outdated="allOutdated" />
            <div v-else class="one"><ChartRefText class="ann-biz say" data-testid="fact-words" :text="x.quote ?? x.text ?? ''"
                                                  :pattern="question.pattern" :context="context" :stale="stale" /></div>
          </template>
        </div>
      </div>
    </template>
  </div>
</template>

<script setup lang="ts">
/**
 * 选择题题面里的几条事实(components/QuestionRow.vue 用):一条一格,左边一列写这几条是什么——you 他说的(下面是哪天说的)、pos / neg
 * 他标的该买 / 不该买、chart 他没标过的图、fact 会话写的一句事实;要他判的那边在前,和它相对的那边(拿来比的例子,或他另一处
 * 对不上的说法)在后,中间隔一行 VS(用户 2026-12-22 定)。怎么分边见 annotate/questions.ts 的 sidesOf。
 */
import { computed } from 'vue'
import { isItem, sidesOf, type ChoiceQuestion, type FactGroup, type ItemState } from '../annotate/questions'
import { bi, tipText, type Bi } from '../i18n/tipText'
import ChartRefText from './ChartRefText.vue'
import QuestionItem from './QuestionItem.vue'

/** items 是 itemsOf 的结果;context 是一道题的字连起来(省了年份的日期照它补);stale 是过时的几条。 */
const props = defineProps<{
  question: ChoiceQuestion; items: ItemState[]; context: string; stale: ItemState[]; answered: boolean; allOutdated: boolean
}>()
const sides = computed(() => sidesOf(props.question, props.items))

const VS_TIP = bi('VS: the two sides this question is about', 'VS：上下两边就是这道题要你看的矛盾')
const LABEL_TIP: Record<FactGroup['label'], Bi> = {
  you: bi('you: what you wrote or said, and the day you did', 'you：你写的、说的原话，和哪天写的、说的'),
  pos: bi('pos: you marked this as a day to buy', 'pos：你标了该买'),
  neg: bi('neg: you marked this as a day not to buy', 'neg：你标了不该买'),
  chart: bi('chart: a chart you have not marked', 'chart：你没标过的图'),
  fact: bi('fact: written by annotation-round, not your words', 'fact：annotation-round 写的一句，不是你的话'),
}
</script>

<style src="./annotationPanel.css"></style>
<style scoped>
/* 左一列是标签、右一列是几条;格与格之间一道细线,两边之间换成 VS 那一行 */
.facts { display: flex; flex-direction: column; }
.fact { display: grid; grid-template-columns: 78px minmax(0, 1fr); gap: 6px; padding: 5px 0; border-top: 1px solid var(--line); }
.versus + .fact { border-top: none; }
.rows { display: flex; flex-direction: column; gap: 6px; }
.one { display: flex; padding: 2px 0 2px 6px; border-left: 2px solid var(--line-strong); }   /* flex:行内的字才认得最大宽度 */
.versus { display: flex; align-items: center; gap: 8px; font-weight: 700; }
.versus::before, .versus::after { content: ''; flex: 1; border-top: 2px solid var(--ink); }
.key { font-family: var(--mono); font-size: 12px; }
.label { padding-top: 3px; }
.num { font-variant-numeric: tabular-nums; }
.say { white-space: pre-wrap; }
.rows :deep(.say) { max-width: 30em; }   /* 左边多一列标签,字窄些,左栏不比没分格时宽多少 */
</style>
