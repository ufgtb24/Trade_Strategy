/**
 * 开着没存的面板(要改原话的几样点不了时用,原子反馈 spec 第 7 节「有面板开着没存时点不了」):合并、拆回(特征页的
 * unmerge 与页头撤销那一行的 merge … undo)、侧栏 feedback 页的 `all to text`、换成现名(`to current`),以及退回、换成现名的撤销。
 * 面板里那份草稿是按打开时存下的原话取的,这时一批改掉各处原话,之后存面板会把原来的字写回去、和刚改的记录对不上。
 * 改名和它的撤销不在其内(规格 `.scratch/feature-edit-complete/spec.md` 第一节):开着的草稿跟着改名一起换
 * (stores/annotation.ts 的「开着的草稿跟着改名」),所以不挡。合并(含改名时打了已有的名字)照旧挡:它还改框和属性、
 * 拿掉一个特征连同它的定义,草稿怎么跟着并没定过;代价是写着反馈时要并,得先存掉反馈。
 *
 * 算开着的五样:反馈面板开着(feedback)、副图 band 上起的切法记录面板开着(cut)、选中的样本 note 有没存的改动(note)、
 * pattern 页的 definition 有没存的改动(definition)。样本 note 的草稿在选中样本时一直在,所以只算有没存的改动的;没改动的
 * 那份在一批改完之后按存下的重开(stores/sampleNote.ts 的 discard)。definition 的草稿没有没存的改动时
 * (没改过,或改过但要存的样子和存下的一样),存下的定义一变就自己按存下的重开(stores/patternDefinition.ts),焦点离开
 * 那一块就存,所以通常只在正写着的时候算开着。开着的那道题的附话只在标了特征、还没存时算(question;stores/questions.ts)。
 */
import { computed, type ComputedRef } from 'vue'
import { bi, biJoin, type Bi } from '../i18n/tipText'
import { useBandCutStore } from './bandCut'
import { useFeedbackStore } from './feedback'
import { usePatternDefinitionStore } from './patternDefinition'
import { useQuestionsStore } from './questions'
import { useSampleNoteStore } from './sampleNote'

/** 开着没存的是哪一样。 */
export type OpenDraft = 'feedback' | 'cut' | 'note' | 'definition' | 'question'

/** 开着没存的那几样(按 feedback、cut、note、definition、question 的次序);都没有为空。 */
export function useOpenDrafts(): ComputedRef<OpenDraft[]> {
  const fb = useFeedbackStore()
  const bandCut = useBandCutStore()
  const sampleNote = useSampleNoteStore()
  const definition = usePatternDefinitionStore()
  const questions = useQuestionsStore()
  return computed(() => {
    const out: OpenDraft[] = []
    if (fb.panel) out.push('feedback')
    if (bandCut.draft) out.push('cut')
    if (sampleNote.dirty) out.push('note')
    if (definition.dirty) out.push('definition')
    if (questions.noteOpen) out.push('question')
    return out
  })
}

const DRAFT_TEXT: Record<OpenDraft, Bi> = {
  feedback: bi('the feedback panel', 'feedback 面板'),
  cut: bi('the cut panel', 'cut 面板'),
  note: bi("the changes not saved in the selected sample's note", '选中的 sample 的 note 里没存的改动'),
  definition: bi('the changes not saved in the pattern 定义', 'pattern 定义里没存的改动'),
  question: bi('the note of the open question', '开着的那道题的 note'),
}

/** 点不了时的悬停:先存或关掉开着的那几样(改名会跟着换、不挡,悬停里点明);都没开为 null。 */
export function openDraftsTip(open: readonly OpenDraft[]): Bi | null {
  if (!open.length) return null
  return biJoin([bi('save or close first: ', '先存或关掉：'), biJoin(open.map(k => DRAFT_TEXT[k]), bi(', ', '、')),
    bi(' (its draft was taken from the words saved when it opened and does not follow this change; only a rename does)',
       '（它的草稿是按打开时存下的原话取的，这一下改的原话不会跟进草稿；只有改名会跟着换）')])
}
