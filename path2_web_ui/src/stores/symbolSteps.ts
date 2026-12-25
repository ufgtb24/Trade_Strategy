/**
 * 看过的股票之间后退、前进(图头的两个箭头,Alt+, / Alt+.;用户 2026-12-25 定)。只在标注块(annotate / compare / app)里。
 * - 一步:标注块里开着的股票换成另一只就算,不管从哪换的(找图清单、PageUp / PageDown、symbol、random、样本、题、链接);
 *   同一只股票换一段图窗不算。扫描块里翻过的不算,带着其中一只回到标注块时,那只算一步。
 * - 回到一只:图停在离开它时的样子(放大到哪、拖到哪),看法(annotate / compare / app)保持现在这种;选中的框、样本不恢复。
 * - 后退以后又开了别的股票:前进那边清掉(同浏览器)。
 * - 最多记 MAX_STEPS 步,超出丢最早的。只在页面内存里,刷新就清空(同 random 页)。
 * - 开着的面板、样本的 note 里有没存的,走之前先问(stores/leaveDraft.ts),他不走就什么都不动。
 */
import { defineStore } from 'pinia'
import { computed, shallowRef, watch } from 'vue'
import type { ViewWindow } from '../types'
import { mayLeave } from './leaveDraft'
import { useViewStore } from './view'

/** 后退、前进加起来最多记几步 */
export const MAX_STEPS = 100

/** 主图 dataZoom 的起止百分比 */
export interface Zoom { start: number; end: number }
/** 看过的一只:代码、打开它时给的图窗(找图清单靠它认行)、离开时图停在哪(没记到为 null) */
interface Stop { symbol: string; win: ViewWindow | null; zoom: Zoom | null }

export const useSymbolStepsStore = defineStore('symbolSteps', () => {
  const view = useViewStore()
  // 两摞都是最后一个离现在最近
  const back = shallowRef<readonly Stop[]>([])
  const forward = shallowRef<readonly Stop[]>([])
  let here: Stop | null = null            // 标注块里现在(在扫描块时:进去之前)开着的那只

  let readZoom: (symbol: string) => Zoom | null = () => null
  /** 主图(KlineChart.vue)登记:这只股票的图现在停在哪,没画着它为 null。 */
  function readZoomWith(f: (symbol: string) => Zoom | null): void { readZoom = f }
  /** 记下 here 的图停在哪;还没画上(连着走得快)就留着上次记的。 */
  function noteZoom(): void { if (here) here.zoom = readZoom(here.symbol) ?? here.zoom }

  // 要在换的当下读(sync):再晚图上可能已经是新的那只
  watch([() => view.scanView, () => view.symbol], (_now, [wasScan, wasSymbol]) => {
    if (!wasScan && here && wasSymbol === here.symbol) noteZoom()
  }, { flush: 'sync' })

  // 记一步要等这一下全换完(不用 sync):从扫描块直接开一只时,档先变、股票后变,中间那一下不是他看的
  watch([() => view.scanView, () => view.symbol, () => view.viewWindow], ([scan, symbol, win]) => {
    if (scan || !symbol) return
    if (here?.symbol === symbol) { here.win = win; return }
    if (here) back.value = [...back.value, here].slice(-MAX_STEPS)
    forward.value = []
    here = { symbol, win, zoom: null }
  }, { immediate: true })

  function go(dir: 'back' | 'forward'): void {
    const [from, to] = dir === 'back' ? [back, forward] : [forward, back]
    const stop = from.value.at(-1)
    if (view.scanView || !here || !stop) return
    if (!mayLeave({ symbol: stop.symbol })) return
    noteZoom()
    from.value = from.value.slice(0, -1)
    to.value = [...to.value, here]
    here = stop                             // 先换成它:上面那条 watch 就不当成新的一步
    view.returnToSymbol(stop.symbol, stop.win, stop.zoom)
  }

  /** 后退、前进各会到哪只;没有为 null */
  const backTo = computed(() => back.value.at(-1)?.symbol ?? null)
  const forwardTo = computed(() => forward.value.at(-1)?.symbol ?? null)

  return { backTo, forwardTo, go, readZoomWith }
})
