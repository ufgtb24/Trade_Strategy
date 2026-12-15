/**
 * 页头「下一步」一格(components/TopBar.vue)的状态:各 pattern 的一轮现在第几步,和当前 pattern 那一格要显示的东西。
 * 一格怎么算(步名、该谁、悬停)是 annotate/progress.ts 的纯函数。
 *
 * - 步:GET /progress(会话侧命令记在轮次目录里的步,后端只读投影)。页面打开时取一次,窗口重新拿到焦点时再取
 *   (同 stores/questions.ts 取题的时机:会话记完一步,切回浏览器就看得到)。只在页面内存里,不写浏览器存储。
 * - 当前 pattern:顶栏的当前 pattern(stores/annotation.ts);没选(unsorted)、后端没列它,都是第 1 步。
 * - 没答的题数:答题那一块还摆着的题(stores/questions.ts 的 shown,同 questions 页签上的数)里当前 pattern 的。
 * - 还没取到(idle、loading):那一格不显示;取失败(load_failed):显示 load_failed,悬停说没取到。
 */
import { defineStore } from 'pinia'
import { computed, onScopeDispose, ref, shallowRef } from 'vue'
import { getProgress } from '../api'
import { nextCell, type NextCell, type PatternProgress } from '../annotate/progress'
import { useAnnotationStore } from './annotation'
import { useQuestionsStore } from './questions'

export type ProgressStatus = 'idle' | 'loading' | 'ready' | 'load_failed'

export const useProgressStore = defineStore('progress', () => {
  const ann = useAnnotationStore()
  const qs = useQuestionsStore()

  const patterns = shallowRef<Record<string, PatternProgress>>({})
  const status = ref<ProgressStatus>('idle')

  let request = 0
  /** 取各 pattern 的步;连着取时只认最后一次的结果。 */
  async function refresh(): Promise<void> {
    const mine = ++request
    if (status.value === 'idle') status.value = 'loading'
    try {
      const r = await getProgress()
      if (mine !== request) return
      patterns.value = r.patterns
      status.value = 'ready'
    } catch {
      if (mine === request) status.value = 'load_failed'
    }
  }
  function onFocus() { void refresh() }
  window.addEventListener('focus', onFocus)
  onScopeDispose(() => window.removeEventListener('focus', onFocus))

  /** 当前 pattern 的那一格;还没取到为 null。 */
  const cell = computed<NextCell | null>(() => {
    if (status.value !== 'ready') return null
    const p = ann.currentPattern
    const open = p === null ? 0 : qs.shown.filter(q => q.pattern === p).length
    return nextCell(p === null ? null : patterns.value[p], open)
  })

  return { patterns, status, cell, refresh }
})
