/**
 * 开着没存的面板(侧栏 feedback 页的 `all to text` 和它的撤销点不了时用,原子反馈 spec 第 7 节「有面板开着没存时点不了」):
 * 面板里那份草稿是按打开时存下的原话取的,这时一批改掉各处原话,之后存面板会把原子写回去、和刚改的记录对不上。
 *
 * 算开着的三样:反馈面板开着(feedback)、副图 band 上起的切法记录面板开着(cut)、选中的样本 note 有没存的改动(note)。
 * 样本 note 的草稿在选中样本时一直在,所以只算有没存的改动的;没改动的那份在一批改完之后由按按钮的一方按存下的
 * 重开(stores/sampleNote.ts 的 discard)。
 */
import { computed, type ComputedRef } from 'vue'
import { bi, biJoin, type Bi } from '../i18n/tipText'
import { useBandCutStore } from './bandCut'
import { useFeedbackStore } from './feedback'
import { useSampleNoteStore } from './sampleNote'

/** 开着没存的是哪一样。 */
export type OpenDraft = 'feedback' | 'cut' | 'note'

/** 开着没存的那几样(按 feedback、cut、note 的次序);都没有为空。 */
export function useOpenDrafts(): ComputedRef<OpenDraft[]> {
  const fb = useFeedbackStore()
  const bandCut = useBandCutStore()
  const sampleNote = useSampleNoteStore()
  return computed(() => {
    const out: OpenDraft[] = []
    if (fb.panel) out.push('feedback')
    if (bandCut.draft) out.push('cut')
    if (sampleNote.dirty) out.push('note')
    return out
  })
}

const DRAFT_TEXT: Record<OpenDraft, Bi> = {
  feedback: bi('the feedback panel', 'feedback 面板'),
  cut: bi('the cut panel', 'cut 面板'),
  note: bi("the changes not saved in the selected sample's note", '选中的 sample 的 note 里没存的改动'),
}

/** 点不了时的悬停:先存或关掉开着的那几样;都没开为 null。 */
export function openDraftsTip(open: readonly OpenDraft[]): Bi | null {
  if (!open.length) return null
  return biJoin([bi('save or close first: ', '先存或关掉：'), biJoin(open.map(k => DRAFT_TEXT[k]), bi(', ', '、')),
    bi(' (its draft was taken from the words saved when it opened; changing them now would not match it)',
       '（它的草稿是按打开时存下的原话取的，这时改了原话就和它对不上）')])
}
