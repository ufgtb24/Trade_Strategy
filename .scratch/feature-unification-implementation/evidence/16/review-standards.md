# 票 16 代码审查：Standards 轴

code-review skill（mattpocock-skills 1.3.1）派出的独立审查子代理，固定点 `70e8138`（本票分支与 `annotation-path2` 的分叉点），审到 `0b4f5b8`。下面是它的报告原文（只读审查，没起服务、没碰标注目录）。

---

## 审查结论（Standards 轴）

路径都相对 worktree 根目录。源码逐段看过，测试只略读。

**(a) 违反成文规范**
1. **硬违反**，GLOSSARY-MAP.md 命名规则 2「一个名字只占一格，一格只用一个名字」：
   - `marked×n` 一名两义。在 `MergePreview.vue` 里是「主动引用它的处数」，含盲看标记和旧名；在 `FeaturesPanel.vue:50`、`AnnotationNotices.vue` 里是「这次合并换了字的处数」。
   - 同一个「旧名」在界面上有两个词：`FeedbackPage.vue:109` 用 `old`，`LinesEditor.vue` 和 `seenTips.ts` 用 `former_name`。
2. **判断项**，命名规则 1 加 ui-text-style「状态用枚举」：`FeatureSeen.vue` 的种类列里，`reuse` 是动词，却和 `same_name`、`former_name` 这类状态词并列。同一个告知在 `FeatureRename.vue` 写成 `reuse n`，在 `FeatureSeen.vue` 写成 `reuse <名> words×n`，格式不一。
3. **注释与界面不符**：`stores/annotation.ts:36` 写的是 `merged … undo`，界面上显示 `merge`。
4. **新界面词未进词表**：`to current`、`former_name`、`old`、`reuse` 都不在词表里。照 CLAUDE.md「上下文入口」第③条和 ui-tip-bilingual 第 7 条，应向用户问一句要不要进词表，不要直接改文件。
5. **轻微**：`MergePreview.vue:92` 用 `APPLY_TIP.en` / `.zh` 拼接悬停说明，仓库里没有先例；规范给的组合方式是 `biJoin`。

**(b) 坏味道（都是判断项）**
- **Shotgun Surgery**：「最近一次只有一份」靠 `lastDeletion`、`lastToText`、`lastMerge` 三个变量互相清空，在 `stores/annotation.ts` 里散在 5 处动作和 `commit` 中。
- **Repeated Switches**：`ToTextRecord` 靠可选字段 `to`、`feature`、`former` 区分三种记录。`AnnotationNotices.vue` 里 `toTextKind` 和 `undoToText` 用了两种判法。
- **Duplicated Code**：
  - `featureMerge.ts` 的 `changedLines` 和 `featureRename.ts` 的 `swappedPlaces` 是同一段逐行比对。
  - `store.py` 的 `_merged_texts` 照抄了 `_merged_by_mentions` 的循环。
  - `saveFeedback` 和 `saveSampleNote` 各写一遍新特征的序号切分。
  - `LinesEditor.vue` 里 `markSeen` 和 `markReuse` 用同一段判断条件，而且已经写分叉了。
  - 有 4 个组件重复「有面板开着 → 动作 → 丢弃样本 note 草稿」这一套。
- **Speculative Generality / 死代码**：
  - `store.py` 收集 pattern 的原话，但合并从不改 pattern，前端 `mergeRecords` 也把它丢掉。
  - store 的 `previewMerge` 现在只有测试在用。
  - `AnnMerge.texts` 用了 `any`。
- **Feature Envy**：`FeatureRename.vue` 的 `reuse` 自己去翻名字历史；`mergeInto` 把 `nameTakenByOther` 的比对又写了一遍。
