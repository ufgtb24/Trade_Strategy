/**
 * 对照窗的状态(规格 `.scratch/feature-unification/spec.md` 第 8 节「对照窗、`places`、`locate`」;窗在
 * components/AtomPeek.vue,翻哪几处的规则在 annotate/atomPeek.ts):开着哪个特征(按名字,同侧栏的特征组)、能翻的各处
 * (打开时按次序记下编号)、翻到第几处,以及各股票的 K 线。认引用用当前显示的读结果(ann.view:特征清单连同名字历史)。
 *
 * - 打开(open):原话编辑器工具行的 `places n`(光标挨着一处引用:主动引用,或自动匹配上的特征名)、提示列表里特征那一条
 *   右边的处数(都经装编辑器的面板给的 places)、侧栏 `feedback` 页特征组组头的 `places`。给的是一处引用的字或特征名,
 *   按认引用的规则认到特征(annotate/feedback.ts 的 wordName:写着旧名的照名字历史认到现在那个特征)。打开时按当时的
 *   标注与当前 pattern 排好各处、记下编号;之后在里面翻(step,到头绕回)用这份编号,每一处的内容按编号现从标注里取
 *   (placeOf),翻到的那条已删时为 null(窗里写明)。from 给了时从第一处不是它的地方开始(面板里点开的,先翻到别处:
 *   正在写的这一条就在主图上)。
 * - countOf(word):这个字指的特征被引用的处数(annotate/atomPeek.ts 的 peekCounts,按当前显示的标注算一次、缓存着),
 *   编辑器工具行 `places n` 的 n。
 * - 只读:除了盲看标记上的逐处退出与恢复(窗里点,stores/annotation.ts 的 setBlindExits)不改任何标注,不换主图的股票,
 *   不让 app 重跑。K 线只经后端现成的 /ohlc(getAllOhlc:这只股票的全部 K 线,后端截到训练段末日)按股票取一次、留在
 *   这里;取不到时记下原因(窗里写明),再打开时重取。
 * - Esc(annotate/escLayers.ts 的 peek 层):开着时各个面板(反馈面板、样本 note、cut 面板)把它算作叠在自己上面的
 *   一层(escLayer,传给各自的 createEscLayers 的 shared),先收提示、再关它、最后才轮到面板原来的那几档;没有面板接
 *   这一下 Esc 时由窗自己接(components/AtomPeek.vue)。
 * - focusReq:要窗取得焦点(侧栏打开的:← / → 马上就能翻)时加一,窗看着它 focus 自己。
 * - 特征改名、撤销改名之后(renamed):开着的窗认的是那个特征时跟上它现在的名字,能翻的各处不变。
 */
import { defineStore } from 'pinia'
import { computed, ref, shallowRef } from 'vue'
import { getAllOhlc } from '../api'
import type { Bar } from '../types'
import { peekCounts, peekPlaces, placeOf, type PeekPlace } from '../annotate/atomPeek'
import { groupRefsOf, wordName } from '../annotate/feedback'
import type { SharedEscLayer } from '../annotate/escLayers'
import { useAnnotationStore } from './annotation'

/** 一只股票的 K 线:取着、取到了、取不到(error 是原因,后端或网络给的原话)。 */
export type PeekBars = { status: 'loading' } | { status: 'ok'; bars: Bar[] } | { status: 'error'; error: string }

export const useAtomPeekStore = defineStore('atomPeek', () => {
  const ann = useAnnotationStore()
  /** 开着的特征(它的名字,同侧栏特征组的组名去掉 feature: 前缀);没开为 null */
  const name = ref<string | null>(null)
  /** 能翻的各处的编号(打开时排好) */
  const ids = ref<string[]>([])
  /** 翻到第几处(从 0 起) */
  const at = ref(0)
  /** 打开过几次(每次打开加一:窗据此重新定位、图回到这一处的默认图窗) */
  const opens = ref(0)
  const focusReq = ref(0)
  const isOpen = computed(() => name.value !== null)
  /** 认引用要的特征清单与名字历史 */
  const refs = computed(() => groupRefsOf(ann.view))
  /** 各个特征被引用的处数 */
  const counts = computed(() => (ann.state ? peekCounts(ann.state, refs.value) : new Map<string, number>()))
  /** 一处引用的字(或特征名)指的特征的名字 */
  const nameOf = (word: string): string => wordName(refs.value, word)
  /** 一处引用的字(或特征名)指的特征被引用的处数(还没在哪一处存下为 0) */
  const countOf = (word: string): number => counts.value.get(nameOf(word)) ?? 0
  /** 翻到的那一处(现从标注里取);没开、一处都没有为 null,那条已删也为 null(看 id 区分) */
  const id = computed(() => (isOpen.value ? ids.value[at.value] ?? null : null))
  const place = computed<PeekPlace | null>(() => (id.value && ann.state ? placeOf(ann.state, id.value) : null))

  /**
   * 打开 word 指的那个特征的对照窗(已开着别的就换成它)。
   * @param word 一处引用的字(主动引用的字或自动匹配上的特征名),或特征名
   * @param opts.from 先翻到第一处不是它的地方(面板里正在写的那一条的编号)
   * @param opts.focus 打开后窗取得焦点
   */
  function open(word: string, opts: { from?: string | null; focus?: boolean } = {}): void {
    const n = nameOf(word)
    const list = ann.state ? peekPlaces(ann.state, refs.value, n, ann.currentPattern) : []
    name.value = n
    ids.value = list.map(p => p.id)
    const k = opts.from ? list.findIndex(p => p.id !== opts.from) : 0
    at.value = Math.max(0, k)
    opens.value++
    // 上次没取到的股票再打开时重取
    const next = new Map(bars.value)
    for (const [sym, b] of next) if (b.status === 'error') next.delete(sym)
    bars.value = next
    if (opts.focus) focusReq.value++
  }
  function close(): void {
    name.value = null
    ids.value = []
    at.value = 0
  }
  /** 特征从 from 改名成 to(或撤销改名换回)之后:开着的窗认的是 from 时换成 to,各处与翻到的位置不变。 */
  function renamed(from: string, to: string): void {
    if (name.value === from) name.value = to
  }
  /** 翻到上一处(-1)或下一处(1),到头绕回。 */
  function step(d: 1 | -1): void {
    const n = ids.value.length
    if (!isOpen.value || !n) return
    at.value = (at.value + d + n) % n
  }

  // ── K 线:按股票取一次 ──
  const bars = shallowRef(new Map<string, PeekBars>())
  /** 取这只股票的 K 线(结果进 bars:取着为 loading);取着、取到了、上次没取到又还没重新打开过的都不再取。 */
  function load(symbol: string): void {
    if (bars.value.has(symbol)) return
    set(symbol, { status: 'loading' })
    getAllOhlc(symbol).then(
      (r) => { set(symbol, { status: 'ok', bars: r.bars }) },
      (e: unknown) => { set(symbol, { status: 'error', error: e instanceof Error ? e.message : String(e) }) },
    )
  }
  function set(symbol: string, b: PeekBars): void {
    const next = new Map(bars.value)
    next.set(symbol, b)
    bars.value = next
  }

  /** 各个面板的 Esc 逐层退里的对照窗那一层(见模块说明) */
  const escLayer: SharedEscLayer = { layer: 'peek', held: () => isOpen.value, exit: close }

  return { name, ids, at, opens, focusReq, isOpen, id, place, refs, countOf, open, close, renamed, step, bars, load, escLayer }
})
