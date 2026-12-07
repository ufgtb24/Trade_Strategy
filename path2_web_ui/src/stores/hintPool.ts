/**
 * 提示列表的候选(annotate/hints.ts 的 buildHintPool)只算一份:原话编辑器(经 stores/lineDraft.ts)和给框起名、加属性
 * (components/BoxPanel.vue)共用。mappedOf(pattern) 是这个 pattern 的 app 的 mapping 写了的特征编号(排「这个 pattern
 * 用到没有」时 mapping 也算用到;写了这个 pattern 的各份 mapping 合起来,带着问题的也算它读得出的那几个;mapping 还没
 * 读到时为空)。
 */
import { defineStore } from 'pinia'
import { computed } from 'vue'
import { buildHintPool, EMPTY_POOL, type HintPool } from '../annotate/hints'
import { useAnnotationStore } from './annotation'
import { useAppLinkStore } from './appLink'

export const useHintPoolStore = defineStore('hintPool', () => {
  const ann = useAnnotationStore()
  const appLink = useAppLinkStore()
  const pool = computed<HintPool>(() => (ann.view ? buildHintPool(ann.view) : EMPTY_POOL))
  function mappedOf(pattern: string | null): Set<string> {
    return new Set((appLink.mappings ?? []).filter(m => m.pattern === pattern).flatMap(m => Object.keys(m.features)))
  }
  return { pool, mappedOf }
})
