<template>
  <section class="finder-list" data-testid="finder-list">
    <nav class="tabs" role="tablist">
      <button v-for="t in FINDER_TABS" :key="t" type="button" role="tab"
              :class="['tab', { on: finder.tab === t }]" :aria-selected="finder.tab === t"
              :data-testid="`finder-tab-${t}`" :title="tipText(TAB_HINT[t])" @click="finder.setTab(t)">{{ t }}<span
              v-if="t === 'questions' && qs.waiting.length" class="count" data-testid="questions-count">{{ qs.waiting.length }}</span></button>
    </nav>

    <!-- 四页各是一个滚动区,只显示当前页:左栏的内容全宽按当前页定(左栏抽屉见 LeftPanel.vue,换到内容更窄的页
         露出宽度跟着缩)。切页签、切到 scan 档、收起左栏都只藏不拆:滚动位置、rally 的排序都留着 -->
    <div class="pages">
      <div v-show="finder.tab === 'rally'" ref="rallyEl" class="page" data-testid="finder-page-rally">
        <span v-if="finder.rallyStatus !== 'ready'" :class="['status', { empty: finder.rallyStatus === 'empty' }]"
              data-testid="rally-status"
              :title="tipText(RALLY_HINT[finder.rallyStatus])">{{ rallyStatusText }}</span>
        <table v-else>
          <thead>
            <tr>
              <th v-for="k in RALLY_SORT_KEYS" :key="k" class="sortable" :data-testid="`rally-sort-${k}`"
                  :aria-sort="sortKey === k ? (desc ? 'descending' : 'ascending') : 'none'"
                  :title="tipText(RALLY_COLUMN_HINT[k])" @click="sortBy(k)">
                {{ k }}<span class="arrow">{{ sortKey === k ? (desc ? '▼' : '▲') : '' }}</span>
              </th>
              <th :title="tipText(MARK_HINT.patterns)">patterns</th>
              <th :title="tipText(MARK_HINT.boxes)">boxes</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="(r, i) in rallyRows" :key="`${r.item.symbol}@${r.item.date}`"
                :class="{ current: i === rallyCur }" data-testid="rally-row"
                :data-symbol="r.item.symbol" :data-date="r.item.date" @click="go(r.item.symbol, r.win)">
              <td><span class="chip">{{ r.item.symbol }}</span></td>
              <td class="num" :title="rawTip(peakTip(r.item))">{{ r.item.date }}</td>
              <td class="num">{{ formatRise(r.item.rise) }}</td>
              <td class="pats" data-testid="row-patterns" @mouseenter="showSamples($event, r.marks)" @mouseleave="hideSamples">
                <PatternNames :patterns="r.marks.patterns" />
              </td>
              <td class="num" data-testid="row-boxes">{{ r.marks.boxes || '' }}</td>
            </tr>
          </tbody>
        </table>
      </div>

      <div v-show="finder.tab === 'random'" ref="randomEl" class="page" data-testid="finder-page-random">
        <span v-if="!randomRows.length" class="status empty" data-testid="random-page-status"
              :title="tipText(RANDOM_EMPTY_HINT)">empty</span>
        <table v-else>
          <thead>
            <tr>
              <th :title="tipText(SYMBOL_COL_TIP)">symbol</th>
              <th :title="tipText(START_COL_TIP)">start</th>
              <th :title="tipText(END_COL_TIP)">end</th>
              <th :title="tipText(MARK_HINT.patterns)">patterns</th>
              <th :title="tipText(MARK_HINT.boxes)">boxes</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="(r, i) in randomRows" :key="i" :class="{ current: i === randomCur }" data-testid="random-row"
                :data-symbol="r.draw.symbol" :data-start="r.draw.start" :data-end="r.draw.end" @click="openRandom(r.draw)">
              <td><span class="chip">{{ r.draw.symbol }}</span></td>
              <td class="num">{{ r.draw.start }}</td>
              <td class="num">{{ r.draw.end }}</td>
              <td class="pats" data-testid="row-patterns" @mouseenter="showSamples($event, r.marks)" @mouseleave="hideSamples">
                <PatternNames :patterns="r.marks.patterns" />
              </td>
              <td class="num" data-testid="row-boxes">{{ r.marks.boxes || '' }}</td>
            </tr>
          </tbody>
        </table>
      </div>

      <div v-show="finder.tab === 'charts'" ref="chartsEl" class="page" data-testid="finder-page-charts">
        <span v-if="!ann.state" class="status" data-testid="charts-status">{{ ann.status }}</span>
        <span v-else-if="!chartRows.length" class="status empty" data-testid="charts-status"
              :title="tipText(CHARTS_EMPTY_TIP)">empty</span>
        <table v-else>
          <thead>
            <tr>
              <th :title="tipText(SYMBOL_COL_TIP)">symbol</th>
              <th :title="tipText(CHART_PATTERNS_TIP)">patterns</th>
              <th :title="tipText(POS_COL_TIP)">pos</th>
              <th :title="tipText(NEG_COL_TIP)">neg</th>
              <th :title="tipText(CHART_BOXES_TIP)">boxes</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="(r, i) in chartRows" :key="r.symbol" :class="{ current: i === chartsCur }" data-testid="charts-row"
                :data-symbol="r.symbol" @click="go(r.symbol)">
              <td><span class="chip">{{ r.symbol }}</span></td>
              <td class="pats" data-testid="row-patterns" @mouseenter="showSamples($event, r)" @mouseleave="hideSamples">
                <PatternNames :patterns="r.patterns" />
              </td>
              <td class="num" data-testid="row-pos">{{ r.pos || '' }}</td>
              <td class="num" data-testid="row-neg">{{ r.neg || '' }}</td>
              <td class="num" data-testid="row-boxes">{{ r.boxes || '' }}</td>
            </tr>
          </tbody>
        </table>
      </div>

      <div v-show="finder.tab === 'questions'" ref="questionsEl" class="page" data-testid="finder-page-questions">
        <QuestionList />
      </div>
    </div>

    <!-- 悬停 patterns 一格:列出算进来的样本 -->
    <div v-if="hovered" class="samples-pop" data-testid="finder-samples"
         :style="{ right: fixedPx(hovered.right), top: fixedPx(hovered.top) }">
      <table>
        <tr v-for="s in hovered.samples" :key="s.id" data-testid="finder-sample">
          <td class="num">{{ s.date }}</td>
          <td class="key">{{ s.judgment }}</td>
          <td><PatternNames :patterns="[s.pattern]" /></td>
        </tr>
      </table>
    </div>
  </section>
</template>

<script setup lang="ts">
/**
 * 标注三档(annotate / compare / app)的左栏:找图清单,四页 rally / random / charts / questions(状态在 stores/finder.ts,
 * 每行标过什么在 annotate/finderList.ts)。
 * - rally:训练段里的大涨段清单,按 symbol / date / rise 排(点表头切换,再点反向);每行写这张图窗里标过的
 *   pattern 名和框数,悬停 pattern 名一格列出算进来的样本;
 * - random:这次用左栏顶行 random(SymbolRandomRow.vue)抽过的图,按抽的先后;每行同样写标过什么;
 * - charts:全部标过的股票,一只一行,写 pattern 名、正负样本数、框数;
 * - questions:答题那一块(components/QuestionList.vue),页签上带还没答的道数;PageUp / PageDown 挨个开题。
 *   页头流程导航的 questions N 按钮跳过来时(stores/finder.ts 的 jumpToQuestions),这一页滚到当前 pattern 第一道没答的题
 *   (把那一行顶到这一页最上面;它在折起的部分里就先展开;当前 pattern 没有题就滚回顶上)。
 * 点一行,或在当前页签上按 PageUp / PageDown 挨个翻,换到那张图;换图不换档(view.openFromFinder)。
 * 焦点在任何输入框(单行、多行)、下拉框里时翻页键不切(守卫同 Delete 删框,另加自绘下拉的菜单开着时);
 * scan 档里左栏换成扫描列表,这里的翻页键不接。不带「敲字母搜股票」,搜股票用左栏顶行的 symbol。
 * 只把当前打开的那一行标出来,看过哪几行不记。
 */
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useViewStore } from '../stores/view'
import { useAnnotationStore } from '../stores/annotation'
import { FINDER_TABS, useFinderStore, type FinderTab, type RallyStatus } from '../stores/finder'
import { chartsBySymbol, chartsRows, marksInWindow, stepIndex, type Marks } from '../annotate/finderList'
import { RALLY_SORT_KEYS, formatRise, sortRally, type RallySortKey } from '../annotate/rallyList'
import PatternNames from './PatternNames.vue'
import QuestionList from './QuestionList.vue'
import { useQuestionsStore } from '../stores/questions'
import { useRemarksStore } from '../stores/remarks'
import { mayLeave } from '../stores/leaveDraft'
import { focusBlocksKeys } from './keyGuard'
import { fixedPx, zoomOf } from './textScale'
import type { RallyItem, RandomWindow, ViewWindow } from '../types'
import { bi, rawTip, tipText, type Bi } from '../i18n/tipText'

const view = useViewStore()
const ann = useAnnotationStore()
const finder = useFinderStore()
const qs = useQuestionsStore()
const rs = useRemarksStore()

const TAB_HINT: Record<FinderTab, Bi> = {
  rally: bi('list of big rallies in the 训练段; click a row to open the chart just before that rise',
            '训练段里的大涨段清单，点一行打开那段涨之前的图'),
  random: bi('charts picked with random above this time, in the order picked; cleared on refresh',
             '这次用上面的 random 抽过的图，按抽的先后；刷新就清空'),
  charts: bi('every symbol you have annotated (drew a box or placed a sample)', '全部标过的股票（画了框或放了 sample）'),
  questions: bi('questions annotation-round put here for you, the most urgent first; the number is how many wait for an answer. '
                + 'Click one to open its chart and answer it there; unanswered ones stay here across rounds. '
                + 'Below them are the remarks annotation-round left while revising',
                'annotation-round 摆给你的题，最要紧的在前；数字是还没答的道数。点一道打开它的图、就地答；没答的跨轮一直在这里。'
                + '题下面是 annotation-round 改版时贴的说明（remarks）'),
}
const RALLY_HINT: Record<RallyStatus, Bi | null> = {
  idle: bi('the big-rally list is not fetched yet', '还没取大涨段清单'),
  loading: bi('fetching the big-rally list (the first time computes over the whole pool, about half a minute)',
              '正在取大涨段清单（第一次要整池算一遍，约半分钟）'),
  load_failed: bi('could not fetch the big-rally list', '没取到大涨段清单'),
  empty: bi('no big rally in the 训练段 meets the threshold', '训练段里没有够得上门槛的大涨段'),
  ready: null,
}
const SYMBOL_COL_TIP = bi('stock symbol', '股票代码')
const RALLY_COLUMN_HINT: Record<RallySortKey, Bi> = {
  symbol: SYMBOL_COL_TIP,
  date: bi('the day before the rise (decide after the close, buy at the next open); hover to see the day of the top and the relative rise',
           '涨前那天（收盘后决定、次日开盘买入）；悬停看最高点那天与相对涨幅'),
  rise: bi('the rise you could get within the watch period (cut off once it breaks the stop line)',
           '观察期里拿得到的涨幅（跌破止损线就截住）'),
}
const MARK_HINT = {
  patterns: bi('which patterns the samples in this chart window belong to (counted only if the sample date is in the window); hover to list the samples',
               '这张图窗里的 sample 归哪些 pattern（sample date 在图窗里才算）；悬停列出 sample'),
  boxes: bi('number of boxes overlapping this chart window', '和这张图窗有重叠的框数'),
} as const
const RANDOM_EMPTY_HINT = bi('no chart picked yet this time: press random above to pick one (kept on this page only; cleared on refresh)',
                             '这次还没抽过图：按上面的 random 抽一张（只记在本页，刷新就清空）')
const START_COL_TIP = bi('first day of the picked chart window', '抽到的这段图从哪天起')
const END_COL_TIP = bi('last day of the picked chart window', '抽到的这段图到哪天止')
const CHARTS_EMPTY_TIP = bi('no annotated symbol yet (only a drawn box or a placed sample counts)',
                            '还没有标过的股票（画了框或放了 sample 的才算）')
const CHART_PATTERNS_TIP = bi('which patterns the samples on this symbol belong to; hover to list the samples',
                              '这只股票上的 sample 归哪些 pattern；悬停列出 sample')
const POS_COL_TIP = bi('number of positive samples', 'positive sample 数')
const NEG_COL_TIP = bi('number of negative samples', 'negative sample 数')
const CHART_BOXES_TIP = bi('number of boxes drawn on this symbol', '这只股票上画的框数')
/** rally 行日期格的悬停(数据):最高点那天与相对涨幅 */
const peakTip = (it: RallyItem): string => `peak_date ${it.peak_date} · rel ${it.rel.toFixed(2)}`

const rallyStatusText = computed(() => (finder.rallyStatus === 'idle' ? 'loading' : finder.rallyStatus))

const byChart = computed(() => chartsBySymbol(ann.state))
const sortKey = ref<RallySortKey>('rise')
const desc = ref(true)
/** rally 的一行:清单项、打开时的图窗(停在那段涨之前、看得见那段涨)、图窗里标过什么。 */
const rallyRows = computed(() => sortRally(finder.rally, sortKey.value, desc.value).map(item => {
  const win: ViewWindow = { start: item.view_start, end: item.view_end }
  return { item, win, marks: marksInWindow(byChart.value.get(item.symbol), win) }
}))
const randomRows = computed(() => finder.draws.map(draw => ({
  draw, marks: marksInWindow(byChart.value.get(draw.symbol), draw),
})))
const chartRows = computed(() => chartsRows(ann.state))

function sortBy(k: RallySortKey) {
  if (sortKey.value === k) desc.value = !desc.value
  else { sortKey.value = k; desc.value = k === 'rise' }
}

/** 当前打开的是不是这只股票的这段图窗。 */
function isOpen(symbol: string, win: ViewWindow): boolean {
  return view.symbol === symbol && view.viewWindow?.start === win.start && view.viewWindow?.end === win.end
}
const rallyCur = computed(() => rallyRows.value.findIndex(r => isOpen(r.item.symbol, r.win)))
const randomCur = computed(() => randomRows.value.findIndex(r => isOpen(r.draw.symbol, r.draw)))
const chartsCur = computed(() => chartRows.value.findIndex(r => r.symbol === view.symbol))

/** 换到清单里的一张图;开着的面板里有没存的字先问一声(stores/leaveDraft.ts) */
function go(symbol: string, win: ViewWindow | null = null) { if (mayLeave({ symbol })) view.openFromFinder(symbol, win) }
function openRandom(d: RandomWindow) { go(d.symbol, d) }

// ── 悬停列出样本 ──
// 浮层右缘对齐这一格的右缘、挂在它下面:往左展开,留在左栏里,不盖住图
const hovered = ref<{ samples: Marks['samples']; right: number; top: number } | null>(null)
function showSamples(e: MouseEvent, m: Marks) {
  const cell = e.currentTarget as HTMLElement | null
  if (!cell || !m.samples.length) { hovered.value = null; return }
  const r = cell.getBoundingClientRect()
  hovered.value = { samples: m.samples, right: Math.max(0, window.innerWidth - r.right), top: r.bottom + 2 }
}
function hideSamples() { hovered.value = null }

// ── PageUp / PageDown 在当前页签里挨个翻 ──
const rallyEl = ref<HTMLElement | null>(null)
const randomEl = ref<HTMLElement | null>(null)
const chartsEl = ref<HTMLElement | null>(null)

/** 当前页签的行数、当前行、换到第 i 行、它的滚动区。 */
function currentPage(): { n: number; cur: number; open: (i: number) => void; el: HTMLElement | null } {
  if (finder.tab === 'rally') {
    return { n: finder.rallyStatus === 'ready' ? rallyRows.value.length : 0, cur: rallyCur.value,
             open: i => go(rallyRows.value[i].item.symbol, rallyRows.value[i].win), el: rallyEl.value }
  }
  if (finder.tab === 'random') {
    return { n: randomRows.value.length, cur: randomCur.value, open: i => openRandom(randomRows.value[i].draw),
             el: randomEl.value }
  }
  if (finder.tab === 'questions') {
    const rows = qs.visible
    const cur = rows.findIndex(r => qs.isCurrent(r.question))
    return { n: rows.length, cur, open: i => void qs.select(rows[i].question), el: null }
  }
  return { n: chartRows.value.length, cur: chartsCur.value, open: i => go(chartRows.value[i].symbol),
           el: chartsEl.value }
}

/** 把第 i 行滚进视野(不被吸顶的表头盖住)。 */
function revealRow(page: HTMLElement | null, i: number) {
  const row = page?.querySelectorAll('tbody tr')[i] as HTMLElement | undefined
  if (!page || !row) return
  const head = page.querySelector('thead')?.getBoundingClientRect().height ?? 0
  const pr = page.getBoundingClientRect()
  const rr = row.getBoundingClientRect()
  const z = zoomOf(page)   // 量出来的是视口像素,scrollTop 是栏内像素(textScale.ts)
  if (rr.top < pr.top + head) page.scrollTop -= (pr.top + head - rr.top) / z
  else if (rr.bottom > pr.bottom) page.scrollTop += (rr.bottom - pr.bottom) / z
}

// ── 跳到答题:滚到当前 pattern 第一道没答的题 ──
const questionsEl = ref<HTMLElement | null>(null)
watch(() => finder.questionsJump, async () => {
  const page = questionsEl.value
  if (!page) return
  const first = qs.rows.find(r => r.question.pattern === ann.currentPattern)
  if (!first) { page.scrollTop = 0; return }
  if (!qs.visible.includes(first)) { qs.unfolded = true; await nextTick() }
  const row = page.querySelectorAll('.question-list > .q')[qs.visible.indexOf(first)] as HTMLElement | undefined   // QuestionList 按 visible 的先后排的行
  if (!row) return
  page.scrollTop += (row.getBoundingClientRect().top - page.getBoundingClientRect().top) / zoomOf(page)
}, { flush: 'post' })

function onPageKey(e: KeyboardEvent) {
  if (view.scanView) return
  if (e.key !== 'PageUp' && e.key !== 'PageDown') return
  if (e.ctrlKey || e.metaKey || e.altKey || e.shiftKey || e.isComposing) return
  if (focusBlocksKeys()) return
  const page = currentPage()
  if (!page.n) return
  e.preventDefault()
  const next = stepIndex(page.n, page.cur, e.key)
  if (next === null) return
  page.open(next)
  revealRow(page.el, next)
}

onMounted(() => {
  void finder.loadRally()
  void qs.refresh()
  void rs.refresh()
  document.addEventListener('keydown', onPageKey)
})
onBeforeUnmount(() => document.removeEventListener('keydown', onPageKey))
</script>

<style scoped>
/* 字体与色值见 shared/theme.css 的 :root 变量。页签、表头、状态是程序固定文字(等宽);行里是数据(正常字体),
   股票代码与用户起的 pattern 名加浅灰底;unsorted 是程序的词,等宽、不加底。
   悬停底色取比浅灰底深一档的 --hover-bg,白底上看得出、行里的浅灰底也还分得开;当前打开的那行加黑框 */
.finder-list { display: flex; flex-direction: column; flex: 1; min-height: 0; background: #fff; color: var(--ink); }
.tabs {
  display: flex; flex-wrap: wrap; gap: 0 12px; padding: 6px calc(8px + var(--fit-gap, 0px)) 0 8px; flex: none;   /* --fit-gap 见 LeftPanel.vue */
  background: #fff; border-bottom: 1px solid var(--line-soft);
}
/* 没选上的页签按「没选上的状态」用灰字,选中的加黑色下划线(同侧栏页签) */
.tab {
  padding: 2px 2px 4px; border: none; border-bottom: 2px solid transparent;
  background: none; color: var(--ink-off); cursor: pointer; font-family: var(--mono); font-size: 12px;
}
.tab.on { color: var(--ink); border-bottom-color: var(--ink); }
.count { margin-left: 4px; padding: 0 3px; border: 1px solid currentColor; border-radius: 2px; font-size: 11px; }
.pages { flex: 1; min-height: 0; display: grid; grid-template: minmax(0, 1fr) / auto; }
.page { grid-area: 1 / 1; min-height: 0; overflow: auto; }
.status { display: block; padding: 8px 12px; font-family: var(--mono); font-size: 12px; }
.status.empty { color: var(--ink-empty); }
table { border-collapse: collapse; font-size: 12px; }
th {
  position: sticky; top: 0; padding: 4px 6px; background: var(--bar-bg); border-bottom: 1px solid var(--line);
  font-family: var(--mono); font-size: 12px; font-weight: normal; text-align: left; white-space: nowrap;
}
th.sortable { cursor: pointer; user-select: none; }
.arrow { display: inline-block; width: 1em; margin-left: 2px; }
td { padding: 2px 6px; white-space: nowrap; }
td.num { font-variant-numeric: tabular-nums; }
tbody tr { cursor: pointer; }
tbody tr:hover { background: var(--hover-bg); }
tbody tr.current { outline: 2px solid var(--ink); outline-offset: -2px; }
.chip { padding: 0 4px; border-radius: 2px; background: var(--chip-bg); }
.key { font-family: var(--mono); font-size: 12px; }
.samples-pop {
  position: fixed; z-index: 60; padding: 4px 6px; background: #fff; color: var(--ink);
  border: 1px solid var(--line-strong); border-radius: 3px; box-shadow: 0 2px 8px rgb(0 0 0 / 12%);
  font-size: 12px; pointer-events: none;
}
.samples-pop td { padding: 1px 6px; }
</style>
