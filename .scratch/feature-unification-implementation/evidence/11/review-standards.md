# 票 11 代码审查：Standards（code-review skill 的规范子代理，2026-12-06）

固定点 63262b4（annotation-path2 分叉点），审到 56d01f1。原文照录：

我按仓库成文规范审了这次改动，外加一份坏味道基线。硬违规 3 处，都很轻，都在注释和悬停文字里；逻辑上没发现违反规范的地方。

范围：worktree `/home/yu/PycharmProjects/Trade_Strategy-11-feature-page-tidy`。源码和 spec 改动全读；三个测试文件只读了文件头，并 grep 了退役词。改动里 grep `docs/research` 为空。

**硬违规**
1. `e2e/feature-page-tidy.spec.ts` 里 `lineState` 的注释写了「原子」。这个词已退役（CLAUDE.md「术语」节，`path2/GLOSSARY.md:135`）。这段是从别的 e2e 文件照抄来的，页面元素也还叫 `sample-atom`，可以留给票 19 一起收。
2. `FeaturesPanel.vue` 的 `DELETE_TIP`：`undo is at the top of the chart` 这句已经有译法「图上方有 undo」（`FeedbackPage.vue:382`、`:427`），这里写成了「图上方可以 undo」。违反 `ui-tip-bilingual.md` 规则 5（同一句英文各处译成同一句中文）。
3. 同文件 `SEGMENT_TIPS` 的英文写 `an attr`、`in your words`，已有写法是 `an attribute`（`BoxPanel.vue:162`）和 `your own words`（三处）。按规则 5、6 算，这条可议。

**判断题（坏味道基线）**
- 可能的 Speculative Generality：`mappedApps` 把 app 名排序、去重后存下，但源码只看它是不是 null、是不是空，名字只有测试在读。另外 `m.features ?? {}` 和声明的非可选类型对不上。
- 可能的 Mysterious Name：`featureUses` 和已有的 `featureUsage`（`model.ts:621`）只差一个词尾，装的东西却不同。`mapped` 也是同名两种形状：在组件和 `deleteFeature` 里是查表用的 Map，在 `FeatureUses` 里是数组。
- 可能的 Repeated Switches：`storedValue`、`undoOps`、`AnnotationNotices` 的 `deleted` 三处各加了一个 `kind === 'feature'` 分支。
- 可能的 Data Clumps：`SEGMENT_LABELS`、`SEGMENT_TIPS` 和段的顺序数组是三张按段名并列的表。

**看过、没报的**
- `deleteFeature` 让组件传 `mapped`：`appLink` 已经 import 了 annotation store，反过来 import 会成环，这么传是合理的。
- e2e helper 每个文件各抄一份、注释里的「票 11」、spec 里的「12-06 加」、用「词表」指特征清单：仓库里都已有同样写法。
