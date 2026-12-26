/**
 * 当前 pattern 的 app(spec 5.8):图头 mode 的 compare / app 两种看法靠它。
 *
 * - 哪个 app、哪个 node 认哪个特征:读后端 /mappings(path2_apps/<app>/mapping.yaml,由会话为 V-S1 手工写,
 *   格式见 path2_web/mapping.py)。页头当前 pattern 恰好有一个没有问题的 mapping,就算「有 app」(mapping)。
 *   页面启动时读一次,之后每次窗口重新拿到焦点再读一次(会话写完 mapping、用户切回浏览器就生效);正在读时
 *   再要读就等这一次读完。loaded():等 mapping 读到(页面刚打开时还是 null;直达链接要落在 compare 时先等它);
 * - compare / app 两种看法只在有 app、且切过去时落的那只股票不为空时可用(available;扫描块里按回标注块时落的那只,
 *   view.frontTierSymbol);切过去走 view.enterLinked;
 * - 页头块页签 annotation(enterAnnotationBlock):从扫描块回到进扫描前的那种看法(view.preScanMode),那种看法这时
 *   用不了(没有 app、回去落的那只为空)就落在 annotate,免得停在扫描块里;
 * - 跑 app:在 compare 或 app 看法下,对当前股票走 /preview,区间是这只股票截到训练段末日的全部 K 线
 *   (起点 WHOLE_HISTORY_START 早于任何行情、终点 TRAIN_END;后端读行情截到训练段末日,数据墙见 spec 4.1)。
 *   每次切进这两种看法、换股票、换 app 都重跑(参数文件改了,切一下就看到新结果);compare 与 app 之间互切不重跑。
 *   结果交给 view.setLinkedRun,图与诊断照它画;
 * - 正在 compare / 现算的 app 下,当前 pattern 变得没有 app(换了 pattern、mapping 被删或出了问题):回到 annotate。
 * runStatus:loading 正在跑;load_failed 没跑成。
 */
import { defineStore } from 'pinia'
import { computed, ref, shallowRef, watch } from 'vue'
import { getMappings, getPreview } from '../api'
import type { AppMapping, FeedbackVerdict } from '../types'
import { TRAIN_END } from '../annotate/directLinks'
import { bi, biJoin, type Bi } from '../i18n/tipText'
import { useAnnotationStore } from './annotation'
import { useHintPoolStore } from './hintPool'
import { useViewStore, type ViewMode } from './view'

/** 跑 app 的区间起点:早于任何行情,后端按日期切片时等于从这只股票的第一根 K 线开始。 */
export const WHOLE_HISTORY_START = '1900-01-01'
/** hit 的前瞻收益看几根(悬停里的 ret_20);后端读行情截到训练段末日,最后这些根上的 hit 没有前瞻收益。 */
export const LABEL_HORIZON = 20

export type RunStatus = 'loading' | 'load_failed'

/** 后端还没带 verdicts 键时(后端是改版前的代码、还没重启),从旧格式会话段里取用户说的逐天判断;新格式或没有为 {}。 */
function legacyVerdicts(m: AppMapping | null): Readonly<Record<string, FeedbackVerdict>> {
  const s = m?.session as { verdicts?: Record<string, FeedbackVerdict> } | null | undefined
  return s?.verdicts ?? {}
}

export const useAppLinkStore = defineStore('appLink', () => {
  const view = useViewStore()
  const ann = useAnnotationStore()
  const mappings = shallowRef<AppMapping[] | null>(null)   // null:还没读到
  const runStatus = ref<RunStatus | null>(null)

  let inflight: Promise<void> | null = null
  function load(): Promise<void> {
    if (!inflight) {
      const p = (async () => {
        try { mappings.value = await getMappings() } catch { /* 读不到就留着上次的 */ }
      })()
      inflight = p
      void p.finally(() => { if (inflight === p) inflight = null })
    }
    return inflight
  }

  /** 等 mapping 读到:还没读到就读一次(正在读就等它读完);读不到时 mappings 仍为 null。 */
  async function loaded(): Promise<void> {
    if (mappings.value === null) await load()
  }

  /** 写了当前 pattern 的 mapping(可能不止一个,也可能有问题)。 */
  const entries = computed(() => (mappings.value ?? []).filter(m => m.pattern === ann.currentPattern))
  /** 当前 pattern 的 app 的 mapping:恰好一个、没有问题的;否则 null。 */
  const mapping = computed<AppMapping | null>(() =>
    entries.value.length === 1 && entries.value[0].problem === null ? entries.value[0] : null)
  /** 当前 pattern 还没有 app(流程导航的说明按它换一套)。只在说得准时为 true,app 有、只是坏了的不能说成没有:
   *  - mapping 还没读到、没选 pattern:不算;写了它却有问题的有一项,也不算;
   *  - 有哪一项读不出写的是哪个 pattern(pattern 为 null):可能就是它,不算(会话侧 round_checks.py 的 opening 同);
   *  - app 导入不了时后端一项都不列:它有 feedback 就一定有过 app,不算。 */
  const noApp = computed(() => mappings.value !== null && ann.currentPattern !== null && entries.value.length === 0
    && mappings.value.every(m => m.pattern !== null) && ann.feedbackOfPattern().length === 0)
  /** 写了 mapping 却用不了的原因(悬停提示用,两版:后端的 problem_bi,老接口只有 problem 时按数据原样);
   *  没写 mapping 为 null。判断用不用得了照旧只看 problem 原字段。 */
  const problem = computed<Bi | null>(() => {
    const es = entries.value
    if (!es.length || mapping.value) return null
    return biJoin(es.map(m => biJoin([bi(`${m.app}: `, `${m.app}：`), m.problem_bi ?? m.problem])), '\n')
  })
  const available = computed(() => mapping.value !== null && view.frontTierSymbol !== null)
  // 当前 pattern 的基准 node 与用户说的逐天判断(后端按账本现在的值算好的 verdicts;后端还没带这个键时退回读旧格式
  // 会话段里的 verdicts,legacyVerdicts)登记进 view:一条反馈收进来的 hit(view 的选中模型)按这两样认,
  // 新建整族反馈存的基准 event 起止(stores/feedback.ts)按基准 node 认;view、反馈 store 不反过来 import 本 store
  view.setSelSources({ referenceNode: () => mapping.value?.reference ?? null,
                       verdicts: () => mapping.value?.verdicts ?? legacyVerdicts(mapping.value),
                       // 他在对话里对整天下的判断(反馈收进来的 hit 扣正样本日时同页面样本算,stores/feedback.ts)
                       saidSamples: () => mapping.value?.said_samples ?? [] })
  // 读到的 mapping 登记给提示列表:排「这个 pattern 用到没有」时 mapping 写了的特征也算用到
  useHintPoolStore().setMappingSource(() => mappings.value)

  /** 图头 mode:annotate 随时可切;compare / app 要 available。 */
  function setMode(m: ViewMode): void {
    if (m === 'annotate') { view.enterAnnotate(); return }
    if (available.value) view.enterLinked(m)
  }

  /** 页头块页签 annotation:从扫描块回到进扫描前的那种看法;用不了就落在 annotate。股票照 view.leaveScan 换回。
   *  已在标注块就什么都不做。 */
  function enterAnnotationBlock(): void {
    if (!view.scanView) return
    const m = view.preScanMode
    if (m !== 'annotate' && available.value) view.enterLinked(m)
    else view.enterAnnotate()
  }

  let request = 0                                   // 只认最后一次跑的结果
  async function run(): Promise<void> {
    const mine = ++request
    const sym = view.symbol
    const app = mapping.value?.app ?? null
    view.setLinkedRun(null)
    if (!view.linkedView || !sym || !app) { runStatus.value = null; return }
    runStatus.value = 'loading'
    try {
      const r = await getPreview(app, sym, WHOLE_HISTORY_START, TRAIN_END, LABEL_HORIZON)
      if (mine !== request) return
      view.setLinkedRun({ symbol: sym, app, analysis: r.analysis, pattern_spec: r.pattern_spec, scan: r.scan })
      runStatus.value = null
    } catch {
      if (mine === request) runStatus.value = 'load_failed'
    }
  }

  // 切进 compare / 现算的 app(从 annotate 或扫描结果过来)、换股票、换 app:重跑;两档之间互切不重跑
  watch(() => [view.linkedView, view.symbol, mapping.value?.app ?? null] as const, ([on, sym, app], old) => {
    if (on && old && old[0] && old[1] === sym && old[2] === app) return
    if (on && !app) { view.enterAnnotate(); return }   // 当前 pattern 没有 app 了
    void run()
  })

  function onFocus() { void load() }
  window.addEventListener('focus', onFocus)

  return { mappings, entries, mapping, noApp, problem, available, runStatus, load, loaded, setMode, enterAnnotationBlock }
})
