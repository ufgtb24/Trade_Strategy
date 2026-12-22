<template>
  <span><template v-for="(s, i) in segs" :key="i"><a v-if="s.ref" :class="['ref', { stale: isStale(s.ref) }]" data-testid="chart-ref" :data-symbol="s.ref.symbol"
    :data-date="s.ref.date" :href="chartRefHash(s.ref, pattern)" :title="tipText(refTip(s.ref))"
    @click.exact.prevent="open(i, s.ref)">{{ s.text }}</a><template v-else>{{ s.text }}</template><span
    v-if="failed?.at === i" class="miss" data-testid="chart-ref-problem"
    :title="tipText(landTip(failed.problem))">{{ failed.problem.code }}</span></template></span>
</template>

<script setup lang="ts">
/**
 * 会话写的一段字(题面、说明),里面提到的「股票 + 日期」画成能点的小块(认法见 annotate/chartRefs.ts):点了落到那张图的
 * compare、当前日竖线停在那天(同点一道题,stores/directLinks.ts 的 openCompare);不动开着的题和已经填的。
 * 中键、Ctrl+点在新标签页打开那张图。没落成时在它后面标出原因(再点一处就换掉)。
 * 指到的那条标注他后来改过的(stale),划掉、边框换虚线,照样能点。
 * 外层的 class、data-testid 由用它的地方给。段与段之间不能有多余的空白:外层多半是 white-space: pre-wrap。
 */
import { computed, ref } from 'vue'
import { chartRefHash, chartRefSegs, type ChartRef } from '../annotate/chartRefs'
import { useDirectLinkStore, type LinkProblem } from '../stores/directLinks'
import { bi, biJoin, tipText } from '../i18n/tipText'
import { landTip } from './landTip'

const props = defineProps<{
  text: string
  /** 落到 compare 时用的 pattern */
  pattern: string
  /** 省了年份的日期照哪些字补(整道题的字;缺省就是 text) */
  context?: string
  /** 已经过时的几条(他后来改了那条标注):指到它们的画成划掉的 */
  stale?: readonly { symbol: string; start: string; end: string }[]
}>()

const OPEN_TIP = bi('click to open this chart in compare (the current-day line on that day)', '点开：落到这张图的 compare（当前日竖线停在那天）')
const STALE_TIP = bi('crossed out: you changed your feedback or sample here after this question was put here',
                     '划掉的：这道题摆出来以后，你改过这里的 feedback 或 sample')
const isStale = (r: ChartRef) => !!props.stale?.some(x => x.symbol === r.symbol && x.start <= r.date && r.date <= x.end)
const refTip = (r: ChartRef) => biJoin([`${r.symbol} ${r.date} · `, OPEN_TIP, ...(isStale(r) ? [' · ', STALE_TIP] : [])])

const segs = computed(() => chartRefSegs(props.text, props.context))
const failed = ref<{ at: number; problem: LinkProblem } | null>(null)

async function open(at: number, r: ChartRef): Promise<void> {
  failed.value = null
  const problem = await useDirectLinkStore().openCompare({ kind: 'compare', ...r, pattern: props.pattern })
  failed.value = problem && { at, problem }
}
</script>

<style scoped>
/* 能点的:白底带边(题面是浅灰底),同按钮一样靠边框认,不靠字色;折行时每一截都带边 */
.ref {
  padding: 0 3px; border: 1px solid var(--line-strong); border-radius: 3px; background: #fff;
  color: var(--ink); text-decoration: none; cursor: pointer;
  -webkit-box-decoration-break: clone; box-decoration-break: clone;
}
.ref:hover { border-color: var(--ink); }
.ref.stale { border-style: dashed; text-decoration: line-through; }   /* 过时:靠划线和虚边认,不靠颜色 */
.miss { margin-left: 4px; padding: 0 3px; border: 1px dashed var(--ink); border-radius: 2px; font-family: var(--mono); font-size: 12px; }
</style>
