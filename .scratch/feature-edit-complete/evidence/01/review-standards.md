# 票 01 代码审查:Standards 轴

审查对象:`impl/01-drafts-follow-rename` 自 `c44add7d`(与 `annotation-path2` 的分叉点)起到 `e65963c5` 的改动。
审查方式:code-review skill(mattpocock-skills 1.3.1)派出的独立子代理,对照 CLAUDE.md「编码规范」「工作原则」、
`.claude/rules/ui-tip-bilingual.md`、`~/.claude/rules/ui-text-style.md` 与 Fowler 坏味道清单;子代理看不到执行过程。
以下为子代理报告原文(轻度整理)。

**结论：** 只有一处违反了明文规定，就是继续使用已退役的术语「原子」。其余都是判断项，不算硬违规。

下面几条我查过，没有问题：
- 悬停说明里唯一改动的一句（`stores/openDrafts.ts:51`）中英两版都写了，全仓只有这一份。动作「改名」的译法和别处的悬停说明一致。
- 新增内容里没有引用 `docs/research`。
- 注释引用 `.scratch/...spec.md` 和 D 编号，是仓库原有的写法。
- 注释都是中文，新函数都有说明。

**硬违规**

- **继续使用已退役词「原子」。** 依据是 `path2/GLOSSARY.md:135`，「特征」词条的 _Avoid_ 写明「原子、atom —— 已退役……原话里写到它的那一处叫引用」，加上 CLAUDE.md「编码规范」的术语条。这次在 src 新增 13 行、测试新增 17 行用了这个词。`draftRename.ts:20` 同一句里两个词混着用；`LinesEditor.vue:783` 写「编辑器之外只把原子里的字换了」。
  - 可以从宽的地方：改动之前的 src 里已有 232 处，标识符 `atom` 也是旧名，属于沿袭旧写法。
  - 修法：新写的注释改用「主动引用」或「引用里的字」，存量另开一次清理。

**判断项**（按轻重排）

1. **同一条规则写了两份，还有一个名字撞车。** 「哪几份草稿算有没存的改动」现在有两处定义：`stores/openDrafts.ts` 的 `useOpenDrafts`，以及三个宿主各自的 `unsaved`。另外 `annotation.ts` 的局部函数 `openDrafts(unsaved)` 和模块里的概念同名，但覆盖的范围不同，不含 `cut`。建议让 `useOpenDrafts` 改为从登记的宿主推出来，或者把局部函数改名为 `draftTexts`。
2. **重复代码。** 三个宿主的 `apply` 逐字相同。建议在 `draftRename.ts` 里提一个公用函数。
3. **冗余字段和字符串键。** `DraftText.kind` 和 `record.kind` 说的是同一件事；记录的键在 `featureRename.ts` 与 `annotation.ts` 各拼一次，靠 `EditableKind` 的取值恰好等于键的前缀对上；`box:`、`feature:` 两种键没有任何地方用到。建议改成 `recordId: string | null`，再加一个统一拼键的函数。
4. **同一件事有两套做法。** 「一批改完原话后，没改动的样本 note 按存下的重开」:改名和撤销改名交给 store 的 `reopen`，合并、拆回、`all to text`、`to current` 还在组件里自己调 `sampleNote.discard()`。
5. **重复的分支和字面量。** `draftCounts` 按种类分桶的三元表达式和 `textRecords` 的分类重复；全零的计数在 `annotation.ts` 和 `FeatureRename.vue` 的 `EMPTY` 各写了一份；`FeatureRename.vue` 的 `ann.view ? … : EMPTY` 重复检查了 `renameCountsOf` 内部已经检查过的条件。

**小问题**
- `back` 在 `draftRename.ts` 指一组要换回的字（旁边还有 `dir: 'back'`），在 `FeatureRename.vue` 指焦点要还回去的那一行，同名不同义。
- `followDrafts(change, before)` 里的 `before` 实际是 commit 回调。
- `annotation.ts` 传一个空变化 `{ lines: [...d.lines], changed: false }`，只为让宿主重开。
- `noteFocus.ts` 导出了 `NOTE_ATTR`，但没有别处用；`LinesEditor.vue` 模板里手写了 `data-note-line`。
- 同样讲 `data-feedback-keep` 的注释，有的写「作答面板」，有的写「反馈面板」。
- 新的 e2e 文件又复制了一份 `openCompare`、`waitChart`、`putFixture` 等辅助函数，不过这是仓库的惯例。
- `.scratch/annotation-path2/spec.md` 新写了「12-11 起」，和 CLAUDE.md「不写开发历史」相冲，但这份 spec 原本就有带日期的写法。
