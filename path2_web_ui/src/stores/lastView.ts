/**
 * 刷新后回到上次看的地方:顶栏的档(annotate / compare / app / scan)、开着的股票、标注侧栏停在哪页。
 * 只是看的位置(同 stores/panels.ts 记的界面布局),不算标注或反馈;存在本浏览器的 localStorage,存不了就只在本页记住。
 * 图窗缩放、选中、当前日竖线不记:回到那只股票时按打开图的默认样子。
 *
 * 记什么(LastView):
 * - tier:四档之一。mode = app 的那一档分两种来源(现算的 app、扫描文件),这里分开记成 app 与 scan;
 * - symbol:开着的股票(scan 档里是扫描列表上停的那只);
 * - front:回前三档时落在哪只(view.frontTierSymbol;前三档里就是 symbol);
 * - scan:加载着的扫描(view.currentScanName);
 * - tab:标注侧栏的页签。
 *
 * 怎么回(restore,页面打开时由 App.vue 调一次;地址带着直达链接时不回,跟链接,见 keep):
 * - 先翻到上次那页;股票代码先对股票列表核一遍(列表拿不到时不拦),核不上就停在没开股票的 annotate;
 * - annotate:打开那只股票;
 * - compare / app:打开那只股票,等标注与 mapping 读到,当前 pattern 有能用的 app 就切过去,没有就留在 annotate;
 * - scan:先在 annotate 打开回前三档要落的那只,再按名字重新加载那份扫描(扫描已删、读不出时留在 annotate);
 *   上次扫描列表停的那只在这份扫描里就换回它,不记作在列表里选过(回前三档仍落在 front);
 * - 等待中用户已经自己开了图或切了档,就不再往下回。
 * 回完(或决定不回)才开始记:回的过程会先经过 annotate,先记的话中途的样子会盖掉上次存的;
 * 回不成时上次存的也还在,下次刷新再试(会话改完 app、后端重启时 mapping 可能一时读不到)。
 */
import { defineStore } from 'pinia'
import { computed, watch } from 'vue'
import { resolveSymbolInput } from '../annotate/symbolInput'
import { useAnnotationStore, type SidebarTab } from './annotation'
import { useAppLinkStore } from './appLink'
import { annotationsSettled, symbolSet } from './directLinks'
import { useScanStore } from './scan'
import { useViewStore } from './view'

const STORAGE_KEY = 'path2_web_ui.last_view.v1'

type Tier = 'annotate' | 'compare' | 'app' | 'scan'
export interface LastView {
  tier: Tier
  symbol: string | null
  front: string | null
  scan: string | null
  tab: SidebarTab
}

const TIERS: readonly Tier[] = ['annotate', 'compare', 'app', 'scan']
const TABS: readonly SidebarTab[] = ['selection', 'features', 'pattern', 'feedback']
const str = (v: unknown): string | null => (typeof v === 'string' && v ? v : null)

/** 读存下的;没存过、坏值为 null(各字段坏了按缺省:档 annotate、页签 selection、其余 null)。 */
export function readLastView(): LastView | null {
  try {
    const o = JSON.parse(localStorage.getItem(STORAGE_KEY) ?? 'null')
    if (!o || typeof o !== 'object') return null
    return {
      tier: TIERS.includes(o.tier) ? o.tier : 'annotate',
      symbol: str(o.symbol),
      front: str(o.front),
      scan: str(o.scan),
      tab: TABS.includes(o.tab) ? o.tab : 'selection',
    }
  } catch { return null }
}

function writeLastView(v: LastView): void {
  try { localStorage.setItem(STORAGE_KEY, JSON.stringify(v)) } catch { /* 存不了就只在本页记住 */ }
}

export const useLastViewStore = defineStore('lastView', () => {
  const view = useViewStore()
  const ann = useAnnotationStore()

  const current = computed<LastView>(() => ({
    tier: view.mode === 'annotate' ? 'annotate' : view.mode === 'compare' ? 'compare'
      : view.appSource === 'scan' ? 'scan' : 'app',
    symbol: view.symbol,
    front: view.frontTierSymbol,
    scan: view.currentScanName,
    tab: ann.tab,
  }))

  let saving = false
  /** 开始记:之后每变一次存一次(不立即存:刚打开的空样子不盖掉上次的)。只开一次。 */
  function keep(): void {
    if (saving) return
    saving = true
    watch(current, writeLastView)
  }

  /** 回到上次看的地方(见模块说明);回完开始记。 */
  async function restore(): Promise<void> {
    try {
      const last = readLastView()
      if (last) await goBack(last)
    } finally {
      keep()
    }
  }

  /** 用户还没自己开图、切档(等待期间动过就不再往下回)。 */
  const untouched = (sym: string | null, mode: string) => view.symbol === sym && view.mode === mode

  async function goBack(last: LastView): Promise<void> {
    ann.tab = last.tab
    const list = await symbolSet()
    const resolve = (s: string | null) => {
      if (!s) return null
      const r = resolveSymbolInput(s, list)
      return r.kind === 'ok' ? r.symbol : null
    }
    if (!untouched(null, 'annotate')) return
    if (last.tier === 'scan') {
      const front = resolve(last.front)
      if (front) view.openSymbol(front)
      if (!last.scan) return
      try { await useScanStore().open(last.scan, true) } catch { return }
      if (!view.scanView) return
      const s = last.symbol
      if (s && s !== view.symbol && view.scanFile?.results.some(r => r.symbol === s)) view.selectSymbol(s, { picked: false })
      return
    }
    const s = resolve(last.symbol)
    if (!s) return
    view.openSymbol(s)
    if (last.tier === 'annotate') return
    await annotationsSettled()
    const appLink = useAppLinkStore()
    await appLink.loaded()
    if (untouched(s, 'annotate')) appLink.setMode(last.tier)
  }

  return { restore, keep }
})
