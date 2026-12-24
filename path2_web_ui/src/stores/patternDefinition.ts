/**
 * pattern 页 definition 的草稿(规格 `.scratch/feature-unification/spec.md` 第 2 节「pattern 定义能主动引用、不挂行首」、
 * 第 3 节「新存的三样」第 3 样;纯函数在 annotate/patternDefinition.ts)。编辑器是原话编辑器(components/LinesEditor.vue),
 * 装它的是 components/PatternPanel.vue;这里只给它不挂行首的那几样改动:不给 headOps(没有行首、没有现象时段),不给整行
 * 挑来(提示列表里不列整行:整行带着共享标识、出处,定义里放不下),不给对照窗与定位。
 *
 * 草稿(draft):对着当前 pattern(stores/annotation.ts 的 currentPattern;unsorted、标注还没读到时没有),按存下的定义打开
 * (annotate/patternDefinition.ts 的 definitionDraft);opens 每打开一次加一(编辑器据此清空撤销栈);since 记下打开时各行的
 * 样子,改过没有(edited)和它比。
 * - 换了当前 pattern:草稿有没存的改动时先存(这一格从来是离开就存),再按新 pattern 存下的打开;
 * - 存下的定义变了(改名、合并、all to text、换成现名与它们的撤销换了定义里的字;另一台机器同步来的):草稿没改过、或改过
 *   但要存的样子和变之前存下的一样(只多了首尾空白之类,openDrafts 那时不挡合并)时按存下的重开;真有没存的改动的
 *   留着(改名时里面的字已跟着换),存的时候照存下的新值比。
 * 存(save):有没存的改动(dirty:各行要存的样子换进 pattern 后和存下的不一样)才存,同一批里先建亲手标旧名时选了 new
 * 的特征(fresh;stores/annotation.ts 的 savePatternDefinition),存了按存下的重开。dirty 也给 stores/openDrafts.ts:
 * 有没存的改动时改原话的那几样(合并、拆回、all to text、换成现名与它们的撤销)先等它存;改名不等,有没存的改动时
 * 草稿里主动引用它的字跟着换(登记成 stores/annotation.ts 的草稿宿主,规则见 annotate/draftRename.ts)。discard 丢掉没存的
 * 改动、按存下的重开。没存成时(stores/annotation.ts 的 ifLost)写的放回来;这时已经换了 pattern 的,字留在页头的通知里。
 */
import { defineStore } from 'pinia'
import { computed, nextTick, ref, watch } from 'vue'
import { draftText, type DraftLine } from '../annotate/draftLines'
import { definitionDraft, definitionToSave, sameDefinition, type DefinitionLine } from '../annotate/patternDefinition'
import { withChange } from '../annotate/draftRename'
import { patternValue, type AnnPattern } from '../annotate/model'
import type { HintSource } from '../annotate/hints'
import { useAnnotationStore } from './annotation'
import { useHintPoolStore } from './hintPool'
import { plainLineOps, type PlainDraft } from './plainLines'

/** 定义的草稿:对着哪个 pattern、各行、当前行、打开时各行的样子、亲手标旧名时选了另起新特征的名字。 */
export interface DefinitionDraft extends PlainDraft { pattern: string; since: string }

/** 各行的字与原子、退出(比改过没有用;行首这里没有)。 */
const snap = (lines: readonly DraftLine[]) => JSON.stringify(lines.map(l => [l.text, l.atoms ?? [], l.exits ?? []]))

export const usePatternDefinitionStore = defineStore('patternDefinition', () => {
  const ann = useAnnotationStore()
  const hintPools = useHintPoolStore()

  const draft = ref<DefinitionDraft | null>(null)
  const opens = ref(0)
  const patternOf = (name: string | null): AnnPattern | null =>
    (name === null ? null : ann.state?.patterns.find(p => p.name === name) ?? null)

  /** 按 name 现在存下的定义打开一份草稿(unsorted、标注还没读到时没有)。 */
  function open(name: string | null): void {
    if (name === null || !ann.state) { draft.value = null; return }
    const lines = definitionDraft(patternOf(name))
    draft.value = { pattern: name, lines, cur: lines.length - 1, since: snap(lines) }
    opens.value++
  }

  /** 要存的各行(annotate/patternDefinition.ts 的 definitionToSave);没有草稿为 null。 */
  const content = computed<DefinitionLine[] | null>(() => {
    const d = draft.value
    return d ? definitionToSave(d.lines, patternOf(d.pattern)?.definition ?? '') : null
  })
  /** 打开以后改过字、原子或退出。 */
  const edited = computed(() => !!draft.value && snap(draft.value.lines) !== draft.value.since)
  /** 有没存的改动:改过,并且要存的样子和存下的不一样(pattern 还不在时算没有,存不了)。 */
  const dirty = computed(() => {
    const d = draft.value, p = d ? patternOf(d.pattern) : null
    return !!p && !!content.value && edited.value && !sameDefinition(p, content.value)
  })

  /** 存:有没存的改动才存;存了按存下的重开。返回存没存(没有改动时什么都不写,也算存了)。 */
  function save(): boolean {
    const d = draft.value
    if (!d || !content.value) return false
    if (!dirty.value) return true
    ann.savePatternDefinition(d.pattern, content.value, d.fresh ?? [])
    open(d.pattern)
    // 等存下的定义退回去、下面按它重开完了再放
    ann.ifLost(`pattern:${d.pattern}`, () => !!patternOf(d.pattern), () => void nextTick(() => {
      if (draft.value?.pattern !== d.pattern) ann.keepWords('definition', d.pattern, draftText(d.lines))
      else if (!edited.value) { draft.value = d; opens.value++ }        // 又接着改了的不动
    }))
    return true
  }
  /** 丢掉没存的改动:按存下的重开。 */
  function discard(): void {
    if (draft.value) open(draft.value.pattern)
  }

  // 换了当前 pattern:有没存的改动先存,再打开新的
  watch(() => ann.currentPattern, (name) => {
    if (dirty.value) save()
    open(name)
  }, { immediate: true })
  // 存下的定义变了(或标注刚读到):没改过的草稿按存下的重开;改过、但要存的样子和变之前存下的一样(比如只多敲了首尾
  // 空白,Enter 时没写)也重开——不然它会拿变之前的字去比新存下的,算成有没存的改动,下次存就把改名、合并换掉的字写回去
  const storedKey = computed(() => {
    const name = ann.currentPattern
    if (!ann.state || name === null) return null
    const p = patternOf(name)
    return p ? JSON.stringify(patternValue(p)) : ''
  })
  /** 草稿要存的样子和 key(storedKey 的一个值)那份存下的定义一样。 */
  function savesAs(key: string | null | undefined): boolean {
    const d = draft.value
    if (!d || !key) return false
    const p = JSON.parse(key) as AnnPattern
    return p.name === d.pattern && sameDefinition(p, definitionToSave(d.lines, p.definition ?? ''))
  }
  watch(storedKey, (_, before) => { if (!edited.value || savesAs(before)) open(ann.currentPattern) })

  // 改名时草稿跟着换(stores/annotation.ts 的「开着的草稿跟着改名」):有没存的改动的照改名换;没有的不用这里管,存下的
  // 定义一变上面的 watch 就按存下的重开
  ann.registerDraftHost({
    draft: () => (draft.value ? { kind: 'pattern_definition', record: { kind: 'pattern', id: draft.value.pattern },
                                  lines: draft.value.lines, fresh: draft.value.fresh } : null),
    unsaved: () => dirty.value,
    apply: (c) => { if (draft.value) draft.value = withChange(draft.value, c) },
  })

  const lineOps = plainLineOps(() => draft.value, (d) => { draft.value = d })

  /** 交给原话编辑器的提示来源:候选、当前 pattern 与它的 mapping 写了的特征;记录种类是 pattern 定义(认引用照它;
   *  特征不分反馈、样本哪边用过,见 annotate/hints.ts「写在哪一边」)。 */
  const hints = computed<HintSource | null>(() => {
    const d = draft.value
    return d ? { pool: hintPools.pool, pattern: d.pattern, mapped: hintPools.mappedOf(d.pattern), selfId: null,
                 kind: 'pattern_definition' as const }
      : null
  })

  /** 各行连起来的字(测试与界面核对用)。 */
  const text = computed(() => (draft.value ? draftText(draft.value.lines) : ''))

  return { draft, opens, content, edited, dirty, hints, text, lineOps, save, discard, open }
})
