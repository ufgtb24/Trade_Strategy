/**
 * 同原子的对照窗的状态(原子反馈 spec 第 1 节「对照窗」;窗在 components/AtomPeek.vue,翻哪几处的规则在
 * annotate/atomPeek.ts):开着哪个原子、能翻的各处(打开时按次序记下编号)、翻到第几处,以及各股票的 K 线。
 *
 * - 打开(open):原话编辑器工具行的 `places n`、提示列表里原子的处数(都经装编辑器的面板给的 openPlaces)、侧栏
 *   `feedback` 页特征组组头的 `places`(按特征名)。打开时按当时的标注与当前 pattern 排好各处、记下编号;之后在里面翻(step,
 *   到头绕回)用这份编号,每一处的内容按编号现从标注里取(placeOf),翻到的那条已删时为 null(窗里写明)。from 给了
 *   时从第一处不是它的地方开始(面板里点开的,先翻到别处:正在写的这一条就在主图上)。
 * - 只读:不改任何标注,不换主图的股票,不让 app 重跑。K 线只经后端现成的 /ohlc(getAllOhlc:这只股票的全部 K 线,
 *   后端截到训练段末日)按股票取一次、留在这里;取不到时记下原因(窗里写明),再打开时重取。
 * - Esc(annotate/escLayers.ts 的 peek 层):开着时各个面板(反馈面板、样本 note、cut 面板)把它算作叠在自己上面的
 *   一层(escLayer,传给各自的 createEscLayers 的 shared),先收提示、再关它、最后才轮到面板原来的那几档;没有面板接
 *   这一下 Esc 时由窗自己接(components/AtomPeek.vue)。
 * - focusReq:要窗取得焦点(侧栏打开的:← / → 马上就能翻)时加一,窗看着它 focus 自己。
 */
import { defineStore } from 'pinia'
import { computed, ref, shallowRef } from 'vue'
import { getAllOhlc } from '../api'
import type { Bar } from '../types'
import { peekPlaces, placeOf, type PeekPlace } from '../annotate/atomPeek'
import type { SharedEscLayer } from '../annotate/escLayers'
import { useAnnotationStore } from './annotation'

/** 一只股票的 K 线:取着、取到了、取不到(error 是原因,后端或网络给的原话)。 */
export type PeekBars = { status: 'loading' } | { status: 'ok'; bars: Bar[] } | { status: 'error'; error: string }

export const useAtomPeekStore = defineStore('atomPeek', () => {
  const ann = useAnnotationStore()
  /** 开着的原子(它的字);没开为 null */
  const atom = ref<string | null>(null)
  /** 能翻的各处的编号(打开时排好) */
  const ids = ref<string[]>([])
  /** 翻到第几处(从 0 起) */
  const at = ref(0)
  /** 打开过几次(每次打开加一:窗据此重新定位、图回到这一处的默认图窗) */
  const opens = ref(0)
  const focusReq = ref(0)
  const isOpen = computed(() => atom.value !== null)
  /** 翻到的那一处(现从标注里取);没开、一处都没有为 null,那条已删也为 null(看 id 区分) */
  const id = computed(() => (isOpen.value ? ids.value[at.value] ?? null : null))
  const place = computed<PeekPlace | null>(() => (id.value && ann.state ? placeOf(ann.state, id.value) : null))

  /**
   * 打开原子 a 的对照窗(已开着别的就换成它)。
   * @param a 原子的字
   * @param opts.from 先翻到第一处不是它的地方(面板里正在写的那一条的编号)
   * @param opts.focus 打开后窗取得焦点
   */
  function open(a: string, opts: { from?: string | null; focus?: boolean } = {}): void {
    const list = ann.state ? peekPlaces(ann.state, a, ann.currentPattern) : []
    atom.value = a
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
    atom.value = null
    ids.value = []
    at.value = 0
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

  return { atom, ids, at, opens, focusReq, isOpen, id, place, open, close, step, bars, load, escLayer }
})
