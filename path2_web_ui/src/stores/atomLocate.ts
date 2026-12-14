/**
 * 从反馈面板定位到侧栏 `feedback` 页里某个特征的那一组(规格 `.scratch/feature-unification/spec.md` 第 8 节「对照窗、
 * `places`、`locate`」):原话编辑器工具行的 `locate`(components/LinesEditor.vue,由 components/FeedbackPanel.vue 接)调
 * 这里;components/FeedbackPage.vue 照请求展开那一组、滚到看得见、闪一下。只动界面(页签、右栏的收起、组的展开),不碰
 * 标注、不换主图的股票、不关面板。收的是光标挨着的那处引用的字(主动引用的字,或自动匹配上的特征名),落进的是它指的
 * 那个特征的组(annotate/feedback.ts 的 wordGroupKey,和侧栏同一种分法:写着旧名的照名字历史认到现在那个特征)。
 *
 * - canLocate(word):它指的特征在侧栏有没有组——侧栏只按当前 pattern 里用户自己挑的反馈成组,所以只在样本、盲看标记、
 *   别的 pattern 里被引用过的特征,和刚标还没存的说法,没有组可去;
 * - locate(word):有组时把标注侧栏展开(收起着的话)、切到 feedback 页,记下一份请求(pending:组的 key;n 每次加一,
 *   同一组连点两次也再闪一次)。侧栏那一页可能这时才挂上,所以请求留着,由它挂上或看到 n 变了时取走(take)。
 */
import { isOwnFeedback } from '../annotate/model'
import { defineStore } from 'pinia'
import { ref } from 'vue'
import { feedbackGroups, groupRefsOf, wordGroupKey } from '../annotate/feedback'
import { useAnnotationStore } from './annotation'
import { usePanelsStore } from './panels'

export const useAtomLocateStore = defineStore('atomLocate', () => {
  const ann = useAnnotationStore()
  const panels = usePanelsStore()
  /** 还没取走的请求:要定位到的组的 key;没有为 null */
  const pending = ref<string | null>(null)
  /** 每次定位加一(侧栏那一页看它) */
  const n = ref(0)

  /** 一处引用的字 word 指的特征在侧栏的那一组的 key;那一组眼下不在侧栏为 null。 */
  function keyOf(word: string): string | null {
    const r = groupRefsOf(ann.view)
    const key = wordGroupKey(r, word)
    const rows = ann.feedbackOfPattern().filter(x => isOwnFeedback(x.feedback))
    return feedbackGroups(rows, r).some(g => g.key === key) ? key : null
  }
  function canLocate(word: string): boolean {
    return keyOf(word) !== null
  }
  /** 定位到 word 指的特征的那一组;没有组时不做事,返回 false。 */
  function locate(word: string): boolean {
    const key = keyOf(word)
    if (key === null) return false
    panels.annCollapsed = false
    ann.tab = 'feedback'
    pending.value = key
    n.value++
    return true
  }
  /** 侧栏那一页取走请求(取过就没了)。 */
  function take(): string | null {
    const k = pending.value
    pending.value = null
    return k
  }
  return { pending, n, canLocate, locate, take }
})
