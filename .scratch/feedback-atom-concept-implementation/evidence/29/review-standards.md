# 票 29 规范轴审查（code-review，mattpocock-skills 1.3.1）

固定点 20c1a09e0b66f18c0fb313bb24b490fe39d5fffb，审到 ff180bb（提交 f664339、1a79f57、4152689、197039e、9cd3c35、ff180bb）。审查子代理原文：

## Standards 轴审查：票 29（atom to text）

**结论**：没有确定的硬违规，只有两处偏离成文规范（第 1、2 条），其余全是判断项。已核对、符合规范的有：
- 悬停说明全部经 `bi`。
- 术语都用了词表第一名称：`原子` 在英文版里也写中文（`path2_web/GLOSSARY.md:109`）；`feedback`（`:78`）、`sample`（`path2/GLOSSARY.md:158`）在中文版里也写英文。
- 注释是中文；diff 里没有 `docs/research`。
- 代码里的 D12 是 spec 的决策编号，以前就这样用过（`hints.ts`、`FeedbackPage.vue`），不算研究编号。
- 界面固定文字是标识符风格，没有新增颜色。

### 偏离成文规范

1. **`path2_web_ui/src/annotate/atomToText.ts` 的 `interface Touched`**：说明写的是「股票、改之前存下的值、改后的各行」，实际字段是 `kind / id / lines / changed`，说明和字段对不上。违反 CLAUDE.md「编码规范」里「类/函数说明用途、参数」那条。另外 `FeedbackPage.vue` 的 `askToText` 没有说明（小问题，`markCur` 以前也没有）。
2. **`FeedbackPage.vue` 的 `CONFIRM_TIP`**：英文 `(undo at the top of the chart)` 指的是 `undo` 按钮，中文版却译成「图上方可以撤销」。`ui-tip-bilingual.md` 规则 2 要求按钮标签两版照写，可以改成「图上方可 `undo`」。英文也能当普通动词读，所以算可疑、不算定论。
   - 同类的小问题：`openDrafts.ts` 里 note 一项，英文 `(not saved)` 和中文「有没存的改动」意思略有出入。

### 代码气味（都是判断项）

- **重复代码 ①**：复制原话的写法 `x => typeof x === 'string' ? x : { atom: x.atom }` 在 `atomToText.ts` 里出现 3 次（`changedLines` 一次，`undoToTextOps` 两次），`model.ts` 的 `copyAnnLine` 里还有一次。建议抽成一个 `copyBody`。
- **重复代码 ②**：`atomPlaces`、`toTextRecord`、`currentLines` 三处各写了一遍同样的遍历（charts → 用户自己挑的反馈 / samples），「是否用户自己挑的」这个判断也写了三遍。`toTextRecord` 可以改成在 `currentLines` 的结果上算。
- **重复代码 ③（跨组件）**：`FeedbackPage.vue` 的 `toText` 和 `AnnotationNotices.vue` 的 `undoToText` 是同一个套路：`if (held) return; ann.X(); if (sampleNote.draft) sampleNote.discard()`。「改完重开样本 note 草稿」这件事散在两个组件里，建议收进 store 动作或一个共用函数。
- **数据成团 + 霰弹式修改**：`lastDeletion` 和 `lastToText` 是两个 ref，「最近一次只能有一份」全靠手工维护：`commitDeletion`、`atomToText`、队列里两处，加上 Notices 的 `shown`，都要互相清掉对方。以后每加一种可撤销动作，又得改这几处。建议合成一个可区分类型的 `lastUndoable`。
  - 另外 `LastToText.atom` 和 `record.atom` 重复存了一份。
- **重复代码 ④**：`LinesEditor.vue` 里 `unmark` 的后半段，和 `mark` 结构完全一样（`expectChange` → `setText` → `setSelectionRange` → `prevSel` → `sel`），可以抽一个带光标落点参数的共用函数。
- **命名不一致**：同一个数，代码和 testid 里叫 `here`，界面标签叫 `group`，看代码时要自己对照一下。
