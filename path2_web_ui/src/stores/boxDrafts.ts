/**
 * 框页(components/BoxPanel.vue)里打了还没加的字:起名框里的名字(框还没起名时)、+ attr 里的属性名。走开——选别的框、点空白、
 * 换图、换侧栏页签——时按框留在这里,再选中那个框就放回输入框。留得住,所以走开时不问(没存的先问再丢,见 stores/leaveDraft.ts);
 * 只在这个页面里留着,刷新会丢,由浏览器先问(stores/unsaved.ts 看 left)。框删掉了的不算。
 */
import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { findBox } from '../annotate/model'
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
  /** 此刻有没有留着的(框还在的)。 */
  const left = computed(() => !!ann.state && [...parked.value.keys()].some(id => findBox(ann.state!, id)))

  return { park, take, left }
})
