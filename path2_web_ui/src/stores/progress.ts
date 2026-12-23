/**
 * 页头流程导航(components/FlowNav.vue)、流程面板(components/FlowPanel.vue)与通知区 other 一块的状态:各 pattern
 * 的一轮现在第几步、第几轮,修工具的两个数与各是哪几条,面板里的数。怎么算(步名、该谁、悬停、面板的数)是 annotate/progress.ts 的
 * 纯函数。
 *
 * - 步、第几轮、修工具的两个数与清单:GET /progress(会话侧命令记在轮次目录里的步与毛病记录,后端只读投影)。页面打开时取
 *   一次,窗口重新拿到焦点时再取(同 stores/questions.ts 取题的时机:会话记完一步,切回浏览器就看得到);页面看得见时另外
 *   每分钟取一次(POLL_MS):他答题可能两三个小时没离开过页面,工具改好了在等他看,要在这期间就写出来。只在页面内存里,
 *   不写浏览器存储。
 * - 页面旧了没有(pageOutdated,通知区写 page outdated):后端同时报前端文件最新的修改时刻(page_changed),记住载入后第一次
 *   取到的那个,之后取到的不一样就是换过新的;刷新以后重新记,自己就没了。读不出(null)、旧后端没带当没变。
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

/** 页面看得见时多久重取一次(毫秒;待验证) */
export const POLL_MS = 60_000

export type ProgressStatus = 'idle' | 'loading' | 'ready' | 'load_failed'

export const useProgressStore = defineStore('progress', () => {
  const ann = useAnnotationStore()
  const qs = useQuestionsStore()

  const patterns = shallowRef<Record<string, PatternProgress>>({})
  const fixes = shallowRef<ToolFixes | null>(null)
  /** 记下、还没处理的,和在等他看图、等他定的工具毛病各是哪几条(流程面板 tool_noted、tool_needs_you 两节);旧后端没带为空 */
  const fixItems = shallowRef<FixItems>(NO_FIX_ITEMS)
  const status = ref<ProgressStatus>('idle')
  /** 页面载入以后前端文件又换过新的(刷新就有) */
  const pageOutdated = ref(false)
  let loadedAt: number | null = null                 // 载入后第一次取到的 page_changed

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
      fixItems.value = { ...NO_FIX_ITEMS, ...r.fix_items }
      const changed = r.page_changed ?? null
      if (changed !== null) {
        loadedAt ??= changed
        pageOutdated.value = changed !== loadedAt
      }
      status.value = 'ready'
    } catch {
      if (mine === request) status.value = 'load_failed'
    }
  }
  function onFocus() { void refresh() }
  window.addEventListener('focus', onFocus)
  const timer = window.setInterval(() => { if (document.visibilityState === 'visible') void refresh() }, POLL_MS)
  onScopeDispose(() => { window.removeEventListener('focus', onFocus); window.clearInterval(timer) })

  /** 当前 pattern 还没答的题数(questions N;不靠 /progress,取失败时照样有)。 */
  const open = computed(() => {
    const p = ann.currentPattern
    return p === null ? 0 : qs.rows.filter(r => r.question.pattern === p).length
  })

  /** 导航(pattern 下拉之后的部分);还没取到、取失败为 null。 */
  const nav = computed<FlowNav | null>(() => {
    if (status.value !== 'ready') return null
    const p = ann.currentPattern
    return flowNav(p === null ? null : patterns.value[p], open.value, fixes.value)
  })

  /** 流程面板 numbers 节的数(当前 pattern 的;题与答没答取 stores/questions.ts,收走的题不算摆过);还没取到、取失败为 null。 */
  const numbers = computed<FlowNumbers | null>(() => {
    if (status.value !== 'ready') return null
    const p = ann.currentPattern
    return flowNumbers(p === null ? null : patterns.value[p], p, qs.all.filter(q => !qs.withdrawn.includes(q)), qs.shown)
  })

  /** 别的 pattern 有轮在走的(通知区 other 一块);还没取到、取失败为空。 */
  const others = computed<OtherRound[]>(() =>
    (status.value === 'ready' ? otherRounds(ann.currentPattern, patterns.value) : []))

  return { patterns, fixes, fixItems, status, pageOutdated, open, nav, numbers, others, refresh }
})
