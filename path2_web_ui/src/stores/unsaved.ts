/**
 * 刷新、关掉页面会丢的东西(components/App.vue 在浏览器要离开页面时问这里):有才拦一下,一样都没有就一声不吭。只看会不会丢,
 * 不看面板开没开:开着没改动的、存过的都不算(和 stores/openDrafts.ts 不同,那里反馈、切法面板开着就算)。标注这边
 * 各样都在这里:
 * - feedback、note、definition:反馈面板、选中的样本的 note、pattern 定义,各看自己的 dirty;
 * - cut:副图 band 上起的切法面板(stores/bandCut.ts 的 unsaved:dirty 之外,写了话、切法还没拨的也算);
 * - question:开着的那道题点了答法、写了话还没存(stores/questions.ts 的 unsaved);
 * - input:字只在组件自己的输入框里、确认或离开那一格才存的:特征的定义、框的 note、框的起名与加属性、特征改名、
 *   新 pattern 的名字。各组件用 useUnsavedInput 登记一句「此刻有没有打了还没存的字」;框的起名与加属性走开后按框留着的
 *   (stores/boxDrafts.ts)也算;
 * - lost:没存成、又放不回原处的字,还列在页头的通知里(stores/annotation.ts 的 lostWords);
 * - saving:动作已经做了、后端还没回话(通常几十毫秒)。
 * 别的动作(画框、放样本、判断、⊂、盲看标记里逐处退出等)点一下当场就存,只可能落在 saving 里。
 */
import { onBeforeUnmount, onMounted } from 'vue'
import { useAnnotationStore } from './annotation'
import { useBandCutStore } from './bandCut'
import { useBoxDraftsStore } from './boxDrafts'
import { useFeedbackStore } from './feedback'
import type { OpenDraft } from './openDrafts'
import { usePatternDefinitionStore } from './patternDefinition'
import { useQuestionsStore } from './questions'
import { useSampleNoteStore } from './sampleNote'

export type Unsaved = OpenDraft | 'input' | 'lost' | 'saving'

const inputs = new Set<() => boolean>()
/** 组件里自己留着字的输入框:挂着的时候登记 typed(此刻有没有打了还没存的字),拆掉时撤下。 */
export function useUnsavedInput(typed: () => boolean): void {
  onMounted(() => { inputs.add(typed) })
  onBeforeUnmount(() => { inputs.delete(typed) })
}

/** 此刻刷新会丢的几样;没有为空。 */
export function unsavedNow(): Unsaved[] {
  const out: Unsaved[] = []
  if (useFeedbackStore().dirty) out.push('feedback')
  if (useBandCutStore().unsaved) out.push('cut')
  if (useSampleNoteStore().dirty) out.push('note')
  if (usePatternDefinitionStore().dirty) out.push('definition')
  if (useQuestionsStore().unsaved) out.push('question')
  if ([...inputs].some(typed => typed()) || useBoxDraftsStore().left) out.push('input')
  if (useAnnotationStore().lostWords.length) out.push('lost')
  if (useAnnotationStore().saving) out.push('saving')
  return out
}
