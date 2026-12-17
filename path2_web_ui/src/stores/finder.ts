/**
 * 标注三档左栏找图清单(components/FinderList.vue)的状态:当前页签、大涨段清单、这次抽过的图。
 *
 * - 页签:rally / random / charts / questions,打开、刷新页面时落在 rally;切到 scan 档再切回来还是原来那页(左栏只藏不拆)。
 *   questions 是答题那一块(状态在 stores/questions.ts)。
 * - 大涨段清单:页面一打开就向后端要一次(后端首次整池算一遍约半分钟,之后读缓存),拿到后留在这里。
 * - 这次抽过的图:左栏顶行 random 每抽一张就按先后加一行(SymbolRandomRow.vue 调 addDraw),点回去、挨个翻都不改它。
 * - 跳到答题(jumpToQuestions,页头流程导航的 questions N 按钮):左栏收着时先展开,切到 questions 页(页签跟着亮起),
 *   再让那一页滚到当前 pattern 第一道没答的题(滚动由 FinderList.vue 照 questionsJump 做;每跳一次加一,已在 questions
 *   页时再点也滚)。不自动切页签:只在点按钮时切(流程走到 answer 那步就自动翻页,会打断正在 rally 里翻图的人)。
 *
 * 全部只在页面内存里:不写文件、不写浏览器存储,刷新后回到 rally 页、random 页清空。看过什么一律不记。
 */
import { defineStore } from 'pinia'
import { ref, shallowRef } from 'vue'
import { getRally } from '../api'
import type { RallyItem, RandomWindow } from '../types'
import { usePanelsStore } from './panels'

export const FINDER_TABS = ['rally', 'random', 'charts', 'questions'] as const
export type FinderTab = typeof FINDER_TABS[number]
export type RallyStatus = 'idle' | 'loading' | 'load_failed' | 'empty' | 'ready'

export const useFinderStore = defineStore('finder', () => {
  const tab = ref<FinderTab>('rally')
  const rally = shallowRef<RallyItem[]>([])
  const rallyStatus = ref<RallyStatus>('idle')
  const draws = shallowRef<RandomWindow[]>([])     // 这次抽过的图,按抽的先后

  const questionsJump = ref(0)                     // 跳到答题的次数:FinderList.vue 每见它变一次就滚一次

  function setTab(t: FinderTab): void { tab.value = t }

  /** 跳到答题:展开左栏、切到 questions 页、让它滚到当前 pattern 第一道没答的题。 */
  function jumpToQuestions(): void {
    usePanelsStore().leftCollapsed = false
    tab.value = 'questions'
    questionsJump.value++
  }

  /** 取大涨段清单;已经在取或取到了就什么都不做,取失败了可以再取。 */
  async function loadRally(): Promise<void> {
    if (rallyStatus.value === 'loading' || rallyStatus.value === 'ready' || rallyStatus.value === 'empty') return
    rallyStatus.value = 'loading'
    try {
      rally.value = await getRally()
      rallyStatus.value = rally.value.length ? 'ready' : 'empty'
    } catch {
      rallyStatus.value = 'load_failed'
    }
  }

  /** 左栏顶行 random 抽到一张:排到最后。 */
  function addDraw(w: RandomWindow): void {
    draws.value = [...draws.value, { symbol: w.symbol, start: w.start, end: w.end }]
  }

  return { tab, rally, rallyStatus, draws, questionsJump, setTab, jumpToQuestions, loadRally, addDraw }
})
