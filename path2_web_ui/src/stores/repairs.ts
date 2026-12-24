/**
 * 标注工具的毛病按轮到谁动分好的几组(annotate/repairs.ts),维修看板与标注页头共用。
 * - 取的时机由用它的组件定:watch(ms) 马上取一次,之后窗口重新拿到焦点时取、页面看得见时每隔 ms 取;返回停下的函数。
 * - 去一个窗口(go):去得成的请后端把它调到最前;去不成的、到了还要他自己点标签的,写着怎么办的那个去处记在 told,由点的那一处显示
 *   (key 是点的哪一处;那一件已经变了的为空串,那一行可能没了,写在最上面)。只在页面内存里。
 */
import { defineStore } from 'pinia'
import { computed, ref, shallowRef } from 'vue'
import { getRepairs, postRepairJump, type HttpError } from '../api'
import { MOVED_ON, canGo, notReached, rowsOf, whyFailed, type RepairGroup, type Seat } from '../annotate/repairs'

/** 后端答了、但没给:它说的缘由;没应答为 null */
function said(e: unknown): string | null {
  const { status, detail } = e as Partial<HttpError>
  return status ? detail ?? `HTTP ${status}` : null
}

export const useRepairsStore = defineStore('repairs', () => {
  const groups = shallowRef<RepairGroup[]>([])
  const problems = shallowRef<string[]>([])
  /** 上一次取到是几时;还没取到为 null */
  const readAt = shallowRef<Date | null>(null)
  /** 最近一次没取成的缘由(写在看板上,中文);取成了为空。取到过的照旧留着 */
  const failed = ref('')
  const told = shallowRef<{ key: string; seat: Seat } | null>(null)

  let request = 0
  /** 连着取时只认最后一次的结果。 */
  async function refresh(): Promise<void> {
    const mine = ++request
    try {
      const r = await getRepairs()
      if (mine !== request) return
      groups.value = r.groups
      problems.value = r.problems
      readAt.value = new Date()
      failed.value = ''
    } catch (e) {
      if (mine === request) failed.value = whyFailed(said(e)).zh
    }
  }

  function watch(ms: number): () => void {
    const now = () => { void refresh() }
    now()
    window.addEventListener('focus', now)
    const timer = window.setInterval(() => { if (document.visibilityState === 'visible') now() }, ms)
    return () => { window.removeEventListener('focus', now); window.clearInterval(timer) }
  }

  async function go(key: string, seat: Seat): Promise<void> {
    told.value = null
    if (!canGo(seat)) { told.value = { key, seat }; return }
    try {
      const to = await postRepairJump(seat.session!)
      if (to.say) told.value = { key, seat: to }
    } catch (e) {
      const moved = (e as Partial<HttpError>).status === 404
      told.value = { key: moved ? '' : key, seat: { ...seat, how: 'unknown', say: moved ? MOVED_ON : notReached(said(e)), paste: null } }
      void refresh()
    }
  }

  /** 等他的那几件(页头的 N);没取到为空 */
  const yours = computed(() => rowsOf(groups.value, 'yours'))

  return { groups, problems, readAt, failed, told, yours, refresh, watch, go }
})
