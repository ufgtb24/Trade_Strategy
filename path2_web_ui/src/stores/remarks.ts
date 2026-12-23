/**
 * 贴在页面上的说明(components/RemarkItem.vue 画一条;答题那一块里贴在还摆着的题旁的画在那道题下面、其余列在说明
 * 一览,侧栏 feedback 页在那条反馈下面列贴着它的)的状态:说明从哪来、他点没点「不对」、点「不对」与撤回、点一条
 * 落到它那张图。形状与判法是 annotate/remarks.ts 的纯函数。
 *
 * - 说明:GET /remarks(会话侧脚本写进轮次目录的、还贴着的说明,后端只读投影)。页面打开时取一次,窗口重新拿到焦点时
 *   再取(同 stores/questions.ts:会话写完说明,切回浏览器就看得到)。只在页面内存里。
 * - 挪出去的旁注(deferred)不进说明一览:还摆着的题的画在那道题下面,其余单列(nextRound)。
 * - 「不对」:照当前显示的标注里的回答记录判(value wrong、question 是说明编号);点 wrong 写一条,再点一次删掉它
 *   (撤回「不对」)。写、删都走 stores/annotation.ts 的 saveAnswer / deleteAnswer。
 * - 点一条:落到它贴着的那张图(compare、当前日竖线停在那天,走直达链接同一条路);没有图的(不带图的题)不动。
 */
import { defineStore } from 'pinia'
import { computed, onScopeDispose, ref, shallowRef } from 'vue'
import { getRemarks } from '../api'
import { questionKey, type Question } from '../annotate/questions'
import {
  deferredShown, questionAnswer, remarkChart, remarkKey, remarkOrder, remarksOnQuestions, wrongMarks, wrongReply, type Remark,
} from '../annotate/remarks'
import type { Bi } from '../i18n/tipText'
import { useAnnotationStore } from './annotation'
import { useDirectLinkStore } from './directLinks'
import { useQuestionsStore } from './questions'

export type RemarksStatus = 'idle' | 'loading' | 'ready' | 'load_failed'

export const useRemarksStore = defineStore('remarks', () => {
  const ann = useAnnotationStore()
  const qs = useQuestionsStore()

  const all = shallowRef<Remark[]>([])
  const fileProblems = shallowRef<Bi[]>([])
  const status = ref<RemarksStatus>('idle')

  let request = 0
  /** 取全部说明;连着取时只认最后一次的结果。 */
  async function refresh(): Promise<void> {
    const mine = ++request
    if (status.value === 'idle') status.value = 'loading'
    try {
      const r = await getRemarks()
      if (mine !== request) return
      all.value = r.remarks
      fileProblems.value = r.problems_bi
      status.value = 'ready'
    } catch {
      if (mine === request) status.value = 'load_failed'
    }
  }
  function onFocus() { void refresh() }
  window.addEventListener('focus', onFocus)
  onScopeDispose(() => window.removeEventListener('focus', onFocus))

  /** 页面上要显示的说明:新写的在前;挪出去的旁注只留别处看不出没处理的(annotate/remarks.ts 的 deferredShown)。 */
  const shown = computed(() =>
    remarkOrder(all.value.filter(r => r.kind !== 'deferred' || deferredShown(r, qs.all, ann.state))))
  /** 贴在一览里看得到的那几道题旁的:画在那道题下面。 */
  const byRow = computed(() => remarksOnQuestions(shown.value, qs.visible.flatMap(r => r.days ?? [r.question])))
  /** 不画在题下面的其余各条(题答过了的、贴在反馈 / 样本 / 图旁的、题折起来了的)。 */
  const rest = computed(() => {
    const under = new Set([...byRow.value.values()].flat())
    return shown.value.filter(r => !under.has(r))
  })
  /** 说明一览:能点「不对」的那两种。 */
  const listed = computed(() => rest.value.filter(r => r.kind !== 'deferred'))
  /** 下一轮处理的各处(挪出去的旁注),单列在说明一览上面。 */
  const nextRound = computed(() => rest.value.filter(r => r.kind === 'deferred'))
  /** 贴在这道题下面的。 */
  const onQuestion = (q: Question): Remark[] => byRow.value.get(questionKey(q.pattern, q.id)) ?? []
  /** 说明贴着的那道题与他的作答(不贴在题旁、或题不在 GET /questions 里为 null)。 */
  function questionOf(r: Remark): { question: Question; answer: ReturnType<typeof questionAnswer> } | null {
    const q = r.question ? qs.all.find(x => x.pattern === r.pattern && x.id === r.question) : undefined
    return q ? { question: q, answer: questionAnswer(q, ann.state) } : null
  }
  const marks = computed(() => wrongMarks(ann.state))
  /** 他点了「不对」的那条回答记录的编号(没点为 null)。 */
  const wrongOf = (r: Remark): string | null => marks.value.get(remarkKey(r.pattern, r.id)) ?? null
  /** 说明贴着的那张图(没有为 null)。 */
  const chartOf = (r: Remark) => remarkChart(r, qs.all, ann.state)

  /** 点 wrong:没点过就记一个「不对」,点过就撤回它。 */
  function toggleWrong(r: Remark): void {
    const id = wrongOf(r)
    if (id) ann.deleteAnswer('reply', id)
    else ann.saveAnswer('reply', rid => ({ ...wrongReply(r, rid) }))
  }

  /** 落到这条说明贴着的那张图;没有图的不动。 */
  async function open(r: Remark): Promise<void> {
    const c = chartOf(r)
    if (c) await useDirectLinkStore().openCompare({ kind: 'compare', symbol: c.symbol, date: c.date, pattern: r.pattern })
  }

  return { all, fileProblems, status, shown, listed, nextRound, onQuestion, questionOf, wrongOf, chartOf, toggleWrong, open, refresh }
})
