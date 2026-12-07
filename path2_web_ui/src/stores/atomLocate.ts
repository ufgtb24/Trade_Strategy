/**
 * 从反馈面板定位到侧栏 `feedback` 页里某个原子的那一组(原子反馈 spec 第 1 节「定位到侧栏」):原话编辑器工具行的
 * `locate`(components/LinesEditor.vue,由 components/FeedbackPanel.vue 接)调这里;components/FeedbackPage.vue 照请求
 * 展开那一组、滚到看得见、闪一下。只动界面(页签、右栏的收起、组的展开),不碰标注、不换主图的股票、不关面板。
 * 侧栏按特征分组,原子落进的是它指的那个特征的组(annotate/feedback.ts 的 wordGroupKey,和侧栏同一种分法)。
 *
 * - canLocate(atom):这个原子在侧栏有没有组——侧栏只按当前 pattern 里用户自己挑的反馈成组,所以只在样本、盲看标记、
 *   别的 pattern 里用过的原子,和刚标还没存下的原子,没有组可去(它指的特征在侧栏另有组时照样去得了);
 * - locate(atom):有组时把标注侧栏展开(收起着的话)、切到 feedback 页,记下一份请求(pending:组的 key;n 每次加一,
 *   同一组连点两次也再闪一次)。侧栏那一页可能这时才挂上,所以请求留着,由它挂上或看到 n 变了时取走(take)。
 */
import { defineStore } from 'pinia'
import { ref } from 'vue'
import { feedbackGroups, wordGroupKey, type GroupRefs } from '../annotate/feedback'
import { useAnnotationStore } from './annotation'
import { usePanelsStore } from './panels'

export const useAtomLocateStore = defineStore('atomLocate', () => {
  const ann = useAnnotationStore()
  const panels = usePanelsStore()
  /** 还没取走的请求:要定位到的组的 key;没有为 null */
  const pending = ref<string | null>(null)
  /** 每次定位加一(侧栏那一页看它) */
  const n = ref(0)

  /** 认引用要的特征清单与名字历史(同侧栏) */
  const refs = (): GroupRefs => ({ features: ann.state?.features ?? [], history: ann.view?.name_history?.by_name })
  /** 原子 atom 在侧栏落进的那一组的 key;那一组眼下不在侧栏为 null。 */
  function keyOf(atom: string): string | null {
    const r = refs()
    const key = wordGroupKey(r, atom)
    const rows = ann.feedbackOfPattern().filter(x => x.feedback.source === 'picked')
    return feedbackGroups(rows, r).some(g => g.key === key) ? key : null
  }
  function canLocate(atom: string): boolean {
    return keyOf(atom) !== null
  }
  /** 定位到原子 atom 的那一组;没有组时不做事,返回 false。 */
  function locate(atom: string): boolean {
    const key = keyOf(atom)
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
