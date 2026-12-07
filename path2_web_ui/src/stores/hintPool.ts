/**
 * 提示列表的候选(annotate/hints.ts 的 buildHintPool)只算一份:原话编辑器(经 stores/lineDraft.ts)和给框起名、加属性
 * (components/BoxPanel.vue)共用。mappedOf(pattern) 是这个 pattern 的 app 的 mapping 写了的特征编号(排「这个 pattern
 * 用到没有」时 mapping 也算用到;写了这个 pattern 的各份 mapping 合起来,带着问题的也算它读得出的那几个)。mapping 由
 * stores/appLink.ts 读,它把自己的读结果登记进来(setMappingSource);本 store 不反过来 import 它,用提示的各处也就不会
 * 顺带起 appLink 的副作用(跑 app、切档)。没登记或还没读到时为空。
 */
import { defineStore } from 'pinia'
import { computed, shallowRef } from 'vue'
import { buildHintPool, EMPTY_POOL, type HintPool } from '../annotate/hints'
import type { AppMapping } from '../types'
import { useAnnotationStore } from './annotation'

type MappingSource = () => readonly Pick<AppMapping, 'pattern' | 'features'>[] | null

export const useHintPoolStore = defineStore('hintPool', () => {
  const ann = useAnnotationStore()
  const pool = computed<HintPool>(() => (ann.view ? buildHintPool(ann.view) : EMPTY_POOL))
  const source = shallowRef<MappingSource>(() => null)
  /** appLink 登记它读到的全部 mapping(还没读到时给 null) */
  function setMappingSource(fn: MappingSource): void { source.value = fn }
  function mappedOf(pattern: string | null): Set<string> {
    return new Set((source.value() ?? []).filter(m => m.pattern === pattern).flatMap(m => Object.keys(m.features)))
  }
  return { pool, mappedOf, setMappingSource }
})
