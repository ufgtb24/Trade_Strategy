# 票 15 审查报告 · 规范（Standards）

审查范围：`git diff b6d4bc3b0c1ce3e7429a58f683abd3bfcbb1507a...HEAD`（审查时 HEAD 为 `6bc45f8`）。子代理只读，看不到执行过程。下面是它交回的报告原文。

---

Standards 审查（范围 b6d4bc3...HEAD）：硬违规 2 处、可酌情的气味 6 条。三个新测试文件只看了文件头，正文只 grep 过注释语言，都是中文。

**硬违规（违反明文规范）**

1. `path2_web_ui/src/components/AnnotationNotices.vue:191`，`RENAME_UNDO_TIP`。中文版写「把特征名改回原来的」，英文版写 "give the 特征 its old name back"。违反 `.claude/rules/ui-tip-bilingual.md` 翻译规则 1：用到词条时，中英两版都写第一名称（这里是 `path2/GLOSSARY.md:137` 的「特征名」）。英文版应写 "its old 特征名"，同文件 `TO_TIP` 就是这么写的。其余地方泛称「新名字 / new name」，基线里早有同样用法，不算违规。
2. 新写的注释里又用了已退役的「原子」（`path2/GLOSSARY.md:135` 的 _Avoid_，对应 CLAUDE.md 编码规范「术语」条）：
   - `path2_web/annotation/changes.py` 第 33 行，以及第 466 行 `_marked_and_renamed` 的 docstring；
   - `path2_web_ui/src/annotate/featureRename.ts` 第 10、135 行。

   同一批改动刚把 `atomToText.ts` 的文件头改掉了这个词，这几处又写了回来。存储里的键本身就叫 `atom`，所以严重度低。

**酌情项（基线气味，可改可不改）**

- **重复代码**：`featureRename.ts:79` 的 `keptNames(state, fid).has(x)` 和 `featureRecords.ts:268` 的 `nameTakenByOther` 语义完全一样。`undoBlocked` 和 `renameProblem` 里判 `name_taken` 那一步都可以直接复用后者。`AnnotationNotices.vue` 现在两个函数都导入了。
- **重复代码**：`renameOps`（181 行）和 `renameRecord`（193 行）开头的校验一模一样（找特征、调 `renameProblem`、调 `trimName`）。store 的 `renameFeature` 已经先判过一次，所以同一次改名要校验三遍。
- **同一个量两个来源**：`renameRecord` 里的 `n` 取自 `renameCounts`（206 行），`places` 取自 `renamedRecords`。两边的判断条件是各写各的，日后容易对不上。
- **用基本类型顶替领域概念 / 重复分支**：`ToTextRecord`（`atomToText.ts:43`）靠一堆可选字段 `to / feature / n` 兼作「退回」和「改名」两种记录。`AnnotationNotices.vue` 里 `rec.to !== undefined` 或 `renamedTo === null` 的分支出现了四五次。改名时 `atom` 字段装的是原来的名字，字段名也看不出来。建议改成带 `kind` 字段区分两种情况的联合类型。
- **名字看不出用途**：`changes.py:459` 的 `hit.add((i, None))` 只是为了让 `hit` 不为空、通过 `if not hit`，读的人看不出意图。
- **重复代码**：`if (sampleNote.draft) sampleNote.discard()` 加上 `peek.renamed(...)` 这组收尾，在 `FeatureRename.vue:85-86` 和 `AnnotationNotices.vue:202-203` 各写了一遍。

**低优先级**

- `.scratch` 两份 spec 新加了「12-07 改」「上一份 spec…」这类日期和来历标注，碰到了「不写开发历史」那条。不过这本来就是 spec 一贯的写法，只算酌情项。`manual.md` 的新增内容没有写历史。
- 悬停说明的译法前后一致，没有引用 `docs/research`，没有新增颜色，界面固定文字都是标识符风格，这几项都没发现问题。
