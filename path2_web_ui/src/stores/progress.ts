/**
 * 页头流程导航(components/FlowNav.vue)、流程面板(components/FlowPanel.vue)与通知区 other 一块的状态:各 pattern
 * 的一轮现在第几步、第几轮,修工具的两个数与各是哪几条,面板里的数。怎么算(步名、该谁、悬停、面板的数)是 annotate/progress.ts 的
 * 纯函数。
 *
 * - 步、第几轮、修工具的两个数与清单:GET /progress(会话侧命令记在轮次目录里的步与毛病记录,后端只读投影)。页面打开时取
 *   一次,窗口重新拿到焦点时再取(同 stores/questions.ts 取题的时机:会话记完一步,切回浏览器就看得到)。只在页面内存里,
 *   不写浏览器存储。
 * - 导航只说当前 pattern(页头下拉里那个;后端没列的、没选 pattern 是第 1 步、第 1 轮)。别的 pattern 有轮在走时
 *   (others,annotate/progress.ts 的 otherRounds)由通知区的 other 一块说(NoticeArea.vue)。
 * - 没答的题数:答题那一块还摆着的题(stores/questions.ts 的 shown,同 questions 页签上的判法)里当前 pattern 的。
 * - 流程面板的数(numbers):这一轮(或上一轮)摆了几道、答了几道、还剩几道、改了几处,两轮之间摆的题,更早几轮还没
 *   答的题(annotate/progress.ts 的 flowNumbers)。
 * - 还没取到(idle、loading):导航只有 pattern 下拉;取失败(load_failed):各步的位置写 load_failed(FlowNav.vue)。
 */
import { defineStore } from 'pinia'
import { computed, onScopeDispose, ref, shallowRef } from 'vue'
import { getProgress } from '../api'
import {
  NO_FIX_ITEMS, flowNav, flowNumbers, otherRounds, type FixItems, type FlowNav, type FlowNumbers, type OtherRound,
  type PatternProgress, type ToolFixes,
} from '../annotate/progress'
import { useAnnotationStore } from './annotation'
import { useQuestionsStore } from './questions'

export type ProgressStatus = 'idle' | 'loading' | 'ready' | 'load_failed'

export const useProgressStore = defineStore('progress', () => {
  const ann = useAnnotationStore()
  const qs = useQuestionsStore()

  const patterns = shallowRef<Record<string, PatternProgress>>({})
  const fixes = shallowRef<ToolFixes | null>(null)
  /** 记下、还没处理的工具毛病是哪几条(流程面板 tool_noted 节);旧后端没带为空 */
  const fixItems = shallowRef<FixItems>(NO_FIX_ITEMS)
  const status = ref<ProgressStatus>('idle')

  let request = 0
  /** 取各 pattern 的步与修工具的两个数、清单;连着取时只认最后一次的结果。 */
  async function refresh(): Promise<void> {
    const mine = ++request
    if (status.value === 'idle') status.value = 'loading'
    try {
      const r = await getProgress()
      if (mine !== request) return
      patterns.value = r.patterns
      fixes.value = r.fixes ?? null
      fixItems.value = r.fix_items ?? NO_FIX_ITEMS
      status.value = 'ready'
    } catch {
      if (mine === request) status.value = 'load_failed'
    }
  }
  function onFocus() { void refresh() }
  window.addEventListener('focus', onFocus)
  onScopeDispose(() => window.removeEventListener('focus', onFocus))

  /** 当前 pattern 还没答的题数(questions N;不靠 /progress,取失败时照样有)。 */
  const open = computed(() => {
    const p = ann.currentPattern
    return p === null ? 0 : qs.shown.filter(q => q.pattern === p).length
  })

  /** 导航(pattern 下拉之后的部分);还没取到、取失败为 null。 */
  const nav = computed<FlowNav | null>(() => {
    if (status.value !== 'ready') return null
    const p = ann.currentPattern
    return flowNav(p === null ? null : patterns.value[p], open.value, fixes.value)
  })

  /** 流程面板 numbers 节的数(当前 pattern 的;题与答没答取 stores/questions.ts);还没取到、取失败为 null。 */
  const numbers = computed<FlowNumbers | null>(() => {
    if (status.value !== 'ready') return null
    const p = ann.currentPattern
    return flowNumbers(p === null ? null : patterns.value[p], p, qs.all, qs.shown)
  })

  /** 别的 pattern 有轮在走的(通知区 other 一块);还没取到、取失败为空。 */
  const others = computed<OtherRound[]>(() =>
    (status.value === 'ready' ? otherRounds(ann.currentPattern, patterns.value) : []))

  return { patterns, fixes, fixItems, status, open, nav, numbers, others, refresh }
})
