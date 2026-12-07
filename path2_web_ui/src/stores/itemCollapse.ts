/**
 * 标注侧栏 features 页、feedback 页条目的收起与展开(只是界面布局,不算标注;记在 localStorage,刷新不丢,
 * 存不了时只在本页记住)。两页切页签时组件会拆掉,所以状态放在 store 里。
 *
 * 每页存「基线 + 和基线不同的条目」,不存全量清单:
 * - 基线(collapsed):没点过的条目是收起还是展开,初始 features 页收起、feedback 页展开。页头的 collapse all / expand all 按哪边,就把哪边定成
 *   这一页的基线,并清掉当前这一份(scope)里逐条的例外;之后新出现的条目跟基线走;
 * - 例外(items[scope][id]):逐条点过、和基线不同的条目。点回和基线相同时拿掉,它重新跟基线走;
 * - scope:features 页只有一份('');feedback 页按 pattern 各一份(各 pattern 的例外互不影响,基线两边共用)。
 *   id:features 页是特征编号(改名不丢),feedback 页是组的 key(特征组按名字认,改了名是新的一组,跟基线走)。
 *   已经不存在的 id 不专门清理。
 *
 * feedback 页的组按特征分(`.scratch/feature-unification/spec.md` D30):存下的 feedback 页带一项 by: 'feature';
 * 不带它的值(组按原子分时记下的,组名对不上)连同基线一起不读、不迁移,从全部展开起。features 页照旧读。
 */
import { defineStore } from 'pinia'
import { ref } from 'vue'

export const ITEM_COLLAPSE_KEY = 'path2_web_ui.itemCollapse.v1'

export type CollapsePage = 'features' | 'feedback'
interface PageState { collapsed: boolean; items: Record<string, Record<string, boolean>> }
type State = Record<CollapsePage, PageState>

/** 存下的 feedback 页按什么分组(见模块说明);不是它的不读。 */
const FEEDBACK_BY = 'feature'

/** 读到的一页:基线不是布尔值按 dflt(缺省收起);例外里不是布尔值的丢掉。 */
function normalizePage(v: unknown, dflt = true): PageState {
  const o = (v && typeof v === 'object' ? v : {}) as Record<string, unknown>
  const items: PageState['items'] = {}
  if (o.items && typeof o.items === 'object') {
    for (const [scope, ids] of Object.entries(o.items as Record<string, unknown>)) {
      if (!ids || typeof ids !== 'object') continue
      const kept = Object.entries(ids as Record<string, unknown>).filter(([, c]) => typeof c === 'boolean')
      if (kept.length) items[scope] = Object.fromEntries(kept) as Record<string, boolean>
    }
  }
  return { collapsed: typeof o.collapsed === 'boolean' ? o.collapsed : dflt, items }
}

function loadState(): State {
  let obj: Record<string, unknown> = {}
  try {
    const raw = localStorage.getItem(ITEM_COLLAPSE_KEY)
    const parsed = raw ? JSON.parse(raw) : null
    if (parsed && typeof parsed === 'object') obj = parsed
  } catch { /* 读不到、坏值:回落默认 */ }
  const fb = obj.feedback as { by?: unknown } | null | undefined
  return {
    features: normalizePage(obj.features),
    feedback: fb && typeof fb === 'object' && fb.by === FEEDBACK_BY ? normalizePage(fb, false) : { collapsed: false, items: {} },
  }
}

export const useItemCollapseStore = defineStore('itemCollapse', () => {
  const state = ref<State>(loadState())

  function persist(): void {
    const { features, feedback } = state.value
    try {
      localStorage.setItem(ITEM_COLLAPSE_KEY, JSON.stringify({ features, feedback: { ...feedback, by: FEEDBACK_BY } }))
    } catch { /* 存不了:只在本页记住 */ }
  }

  /** 这一条现在是不是收起的:有例外按例外,没有按这一页的基线。 */
  function isCollapsed(page: CollapsePage, scope: string, id: string): boolean {
    const p = state.value[page]
    return p.items[scope]?.[id] ?? p.collapsed
  }

  /** 点一条:收起的展开、展开的收起;点回和基线相同时拿掉例外。 */
  function toggle(page: CollapsePage, scope: string, id: string): void {
    const p = state.value[page]
    const next = !isCollapsed(page, scope, id)
    const ids = { ...(p.items[scope] ?? {}) }
    if (next === p.collapsed) delete ids[id]
    else ids[id] = next
    if (Object.keys(ids).length) p.items[scope] = ids
    else delete p.items[scope]
    persist()
  }

  /** 页头的 collapse all / expand all:定这一页的基线,清掉这一份里逐条的例外。 */
  function setAll(page: CollapsePage, scope: string, collapsed: boolean): void {
    const p = state.value[page]
    p.collapsed = collapsed
    delete p.items[scope]
    persist()
  }

  return { state, isCollapsed, toggle, setAll }
})
