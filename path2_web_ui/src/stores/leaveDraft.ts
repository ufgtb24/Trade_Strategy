/**
 * 开着的面板(反馈面板、副图 band 上起的 cut 面板)、选中的样本的 note、开着的那道题里有没存的时,不替他丢掉(用户 2026-12-23 定):
 * - 点别处、按键走开:留着,要丢按 Esc 或点 cancel;什么都没写的照旧。面板点外面不关,样本的选中不因点空白、按键走到别的样本
 *   或框而取消(components/KlineChart.vue、stores/compare.ts),题本来就不随图走;
 * - 没法留着的动作:动手之前问一声,他确认了才做,不要就什么都不动。问哪几样:
 *   · mayLeave:换图(换股票、前进后退、随机一张、直达链接、扫描块);开另一道带图的题时连题一起问;
 *   · mayClosePanel:只换掉面板——换模式、换 pattern、打开另一条反馈或另一个事件、显示栏那个关面板的按钮;
 *   · mayLeaveNote:只换掉样本的选中——选另一个样本或框、画新框、放样本;mayDropNoteOf:这几个样本要换 pattern、要删,
 *     对着的那个 note 有没存的才问;
 *   · mayLeaveQuestion:只收起、换掉题。
 *   删正写着的那条反馈由 stores/feedback.ts 的 remove 自己问(撤回删除找不回没存的字)。
 *   新加一处会换走它们的,也在最前面、别的状态还没变的时候先问。
 * 各样由管它的 store 登记(hold):有没有没存的、怎么丢。这里不去引它们,免得问一声就把它们提前建起来。
 * 框页的起名框、+ attr 里打了还没加的字不在这里:按框留着、回来还在,用不着问(stores/boxDrafts.ts)。
 * 刷新、关页面由浏览器问(stores/unsaved.ts)。app 自己重跑(mapping 换了 app)时面板照旧关:那不是他的动作,没有可问的时刻。
 */
import { defineStore } from 'pinia'
import { bi, biJoin, tipText, type Bi } from '../i18n/tipText'
import { useAnnotationStore } from './annotation'
import { useViewStore } from './view'

export type Kept = 'feedback' | 'cut' | 'note' | 'question'
interface Holder { dirty: () => boolean; drop: () => void; sampleId?: () => string | null }

const WHERE: Record<Kept, Bi> = {
  feedback: bi('the open panel', '开着的面板里'),
  cut: bi('the open panel', '开着的面板里'),
  note: bi('the note of the selected sample', '选中的 sample 的 note 里'),
  question: bi('the open question', '开着的那道题里'),
}
const PANELS: readonly Kept[] = ['feedback', 'cut']

export const useLeaveDraftStore = defineStore('leaveDraft', () => {
  const holders = new Map<Kept, Holder>()
  /** 登记一样:有没有没存的、怎么丢;note 另给对着哪个样本。 */
  function hold(kind: Kept, h: Holder): void { holders.set(kind, h) }
  const dirty = (kind: Kept): boolean => !!holders.get(kind)?.dirty()

  /** 这个动作会换走 kinds:其中有没存的就问一声(只问一次),确认了丢掉、返回 true(后面的步骤不再问);不要返回 false。
   *  没有没存的直接返回 true。 */
  function ask(kinds: readonly Kept[]): boolean {
    const lost = kinds.filter(dirty)
    if (!lost.length) return true
    if (!window.confirm(tipText(biJoin([biJoin(lost.map(k => WHERE[k]), bi(', ', '、')),
      bi(': something is not saved, going on drops it. Go on?', '有没存的，继续就不要了。继续吗？')])))) return false
    for (const k of lost) holders.get(k)!.drop()
    return true
  }
  const noteSample = (): string | null => holders.get('note')?.sampleId?.() ?? null

  return { hold, dirty, ask, noteSample }
})

/** 要去的图;不给就是哪都不确定(随机一张、扫描块)。question:开着的那道题也要换掉。 */
export interface LeaveTo { symbol: string; pattern?: string | null; sampleId?: string; question?: boolean }

/** 能不能换到别处去。还看着同一只股票、同一个 pattern 的 compare 时面板留得住,同一只股票、没指明去选另一个样本时 note 留得住:
 *  留得住的不问。 */
export function mayLeave(to?: LeaveTo): boolean {
  const store = useLeaveDraftStore(), view = useViewStore()
  const same = !!to && to.symbol === view.symbol
  const panelStays = same && view.comparing && (to.pattern === undefined || to.pattern === useAnnotationStore().currentPattern)
  const noteStays = same && (to.sampleId === undefined || to.sampleId === store.noteSample())
  return store.ask([...(panelStays ? [] : PANELS), ...(noteStays ? [] : ['note' as const]), ...(to?.question ? ['question' as const] : [])])
}

/** 换图会不会丢掉没存的:不问,给不是他当场点出来的换图用(扫描跑完、刷新后自动打开结果,random 取回来时:会丢就不换)。 */
export function leavingDrops(): boolean {
  const store = useLeaveDraftStore()
  return [...PANELS, 'note' as const].some(store.dirty)
}

/** 能不能关掉、换掉开着的面板(图不换,样本的 note 不受影响)。 */
export function mayClosePanel(): boolean { return useLeaveDraftStore().ask(PANELS) }

/** 能不能把样本的选中换成别的;sampleId 是要选的样本,就是现在这个的不问。 */
export function mayLeaveNote(sampleId?: string): boolean {
  const store = useLeaveDraftStore()
  return (!!sampleId && sampleId === store.noteSample()) || store.ask(['note'])
}

/** 能不能给这几个样本换 pattern、删掉它们:note 对着的那个在里面才问(换了 pattern,行首各块要重取,没存的留不住)。 */
export function mayDropNoteOf(ids: readonly string[]): boolean {
  const store = useLeaveDraftStore(), id = store.noteSample()
  return id === null || !ids.includes(id) || store.ask(['note'])
}

/** 能不能收起、换掉开着的那道题(点的答法、写的话没存就没了;逐天点的那几下收起也留着,不算)。 */
export function mayLeaveQuestion(): boolean { return useLeaveDraftStore().ask(['question']) }
