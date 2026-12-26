/**
 * 框页(components/BoxPanel.vue)里打了还没加的字:起名、换特征那一格的名字,+ attr 里的属性名。走开——选别的框、点空白、
 * 换图、换侧栏页签、删掉这个框——时按框留在这里,再选中那个框(删了又撤销的也算)就放回输入框。留得住,所以走开时不问(没存的先问再丢,
 * 见 stores/leaveDraft.ts);只在这个页面里留着,刷新会丢,由浏览器先问(stores/unsaved.ts 看 left):框不在了的、属性名在那个框上
 * 已经列着的(加不进去)不算。
 */
import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { attrWordsOf, findBox, kidWordsOf } from '../annotate/model'
import type { AnnBox } from '../annotate/model'
import { useAnnotationStore } from './annotation'

export interface BoxDraft { name: string; attr: string }

export const useBoxDraftsStore = defineStore('boxDrafts', () => {
  const ann = useAnnotationStore()
  const parked = ref(new Map<string, BoxDraft>())

  /** 走开时留下;两格都空着的不留。 */
  function park(boxId: string, d: BoxDraft): void {
    if (d.name.trim() || d.attr.trim()) parked.value.set(boxId, d)
  }
  /** 回到这个框:取走留着的;没有为两格空着。 */
  function take(boxId: string | null): BoxDraft {
    const d = boxId === null ? undefined : parked.value.get(boxId)
    if (boxId !== null) parked.value.delete(boxId)
    return d ?? { name: '', attr: '' }
  }
  /** 属性名 name 在这个框的 attrs 里已经列着。 */
  function listed(box: AnnBox, name: string): boolean {
    if (!box.feature || !ann.state) return false
    const charts = ann.state.charts
    return [...kidWordsOf(box.feature, charts, s => ann.daysBySymbol[s] ?? null).keys(), ...attrWordsOf(box.feature, charts),
            ...Object.keys(box.attrs ?? {})].some(w => ann.nameOf(w) === name.trim())
  }
  /** 此刻有没有留着、还加得进去的。 */
  const left = computed(() => [...parked.value].some(([id, d]) => {
    const box = ann.state && findBox(ann.state, id)?.box
    return !!box && (!!d.name.trim() || !!d.attr.trim() && !listed(box, d.attr))
  }))

  return { park, take, left }
})
