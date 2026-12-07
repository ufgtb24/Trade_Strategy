# 票 17 代码审查：Spec 轴

这份是 code-review skill（mattpocock-skills 1.3.1）派出的独立审查子代理的报告。

- 固定点：`1516814`，即本票分支与 `annotation-path2` 的分叉点。审到 `e31eec8`。
- spec 来源：本票票文件，以及它引用的 `.scratch/feature-unification/spec.md` 第 2、3、4、6、9、10、13 节和「上线时同步改」。
- 审查方式：只读，没跑测试。

下面是报告原文，处理结果在文末。

---

**(a) 要求了但缺失或只做了一部分：没有发现。**

- What to build 列的几项都已接上：编辑器、两份存储、补建，改名、`all to text`、合并（含拆回）、`to current` 管到 pattern 定义，merge 的置灰也去掉了。
- 两条词条和 spec「上线时同步改」里的定稿逐行对得上。
- spec.md、manual.md 里分给票 17 的两项都改了：「说 pattern 定义怎么写、怎么存的各节」和新加的一段。
- 后端本来就支持，不用改：`_merged_texts` 收 `kind: 'pattern'`，pattern 定义里的引用读成用到、不进次数也早已实现，新补的测试只是把它验了一遍。

**(b) 范围蔓延：没有实质性的。**

- `path2_web/annotation/changes.py` 属于票 05，不在 Scope 排除的「票 06 的比两版」之内。这处改动是本票的必要连带：spec 第 6 节说「其中改不了的（特征定义的条目、盲看标记里的）单独报数」，没把 pattern 定义算进去，所以 `mark_first` 会在 pattern 定义里先标上字；第 3 节又要求「改名带出的各处原话改动归成一项」，`changes.py` 得跟着认得这种情况。
- manual 里顺带改了分给票 15、16、09 的几句（特征名一行、合并、升级次序）。这几句在本票之后会变成错的，改掉符合「文档只反映当前代码」。

**(c) 看似实现了，但实现可能不对**

1. **草稿可能把改名、合并的结果悄悄写回旧样子（读代码推出来的，没跑过）。** 位置在 `path2_web_ui/src/stores/patternDefinition.ts`：
   - 第 68 行，没有要存的改动时直接返回，不按存下的重开草稿；
   - 第 90 行，存下的定义变了，只有草稿没改过才重开；
   - 而 `stores/openDrafts.ts` 只在有要存的改动时才挡住改名等操作。

   这样一串操作就会出事：
   - 用户在定义末尾多敲一个空格或空行，按 Enter。去掉首尾空白后和存下的一样，所以什么都没写，草稿却记着「改过」。
   - 接着在特征页改名或合并，不会被挡住。存下的定义换了字，草稿没有重开。
   - 这时草稿和新存的对不上了，下一次失焦、页签卸载或换 pattern 都会把旧的字写回去。只是回到 pattern 页再离开也算。

   这违反了验收里的「定义里那几个字换了、纯文字跟着变且两份对得上」，也正是票里改名那条要防的「用户读自己的 pattern 定义时看到一个已经不存在的名字」。现有的单测「字改过时……去掉首尾空白」就停在「草稿留着、没写」这一步，前提是成立的。

2. **说明书多说了一项（小问题）。** `.scratch/annotation-path2/manual.md` 第 352 行写「改特征名、合并两个特征、对一个特征 `all to text`、`to current` 都会……（确认里各多一项 `pattern_definition`）」。`to current` 其实是一键执行，没有确认行，`components/ToCurrentName.vue` 只把 pattern 定义算进 n 里，不单列。

**附带核对过、没问题的：**

- 行首和现象时段：编辑器没给 `headOps`，工具栏、提示列表里都没有加它们的入口，e2e 里也断言了这两个元素数量为 0。
- pattern 定义里标一个还没有的说法时同一批补建：`tests/stores.annotation.spec.ts` 第 528 行有测试覆盖。

---

## 处理（提交 `c364096`）

- **(c)1 写回旧字**：bug 属实，已修。
  - 复现：在 `tests/components.pattern-definition.spec.ts` 加了一条单测。先在开头多敲两个空格按 Enter（没写），确认 openDrafts 不挡，然后用 mark_first 改名「站上新平台 → 新平台」。断言草稿按改名后存下的重开，失焦、卸载后不再多写一批。把修正撤掉跑这条，失败在「草稿仍是 `  右侧在企稳后站上新平台…`」，修正后通过。
  - 修法：`stores/patternDefinition.ts` 里，存下的定义变了时，草稿没改过的照旧按存下的重开；改过但要存的样子和变之前存下的一样，也按存下的重开（`savesAs(before)`，拿变之前那份存下的值比）。真有没存的改动的照旧留着，这时 openDrafts 会挡住改名、合并，只有另一台机器同步来的会碰到。模块说明随改。
- **(c)2 说明书**：改了。现在写的是「前三样的确认里各多一项 `pattern_definition`，`to current n` 的 n 也算上定义里的」。
- **(b) 两条**：审查判为必要连带，不动。

修正后重跑：
- 类型检查（`npx vue-tsc --noEmit`）无输出；
- vitest 全量通过；
- 碰到改动的 e2e 共 5 个文件 19 条，全过：`pattern-definition-mentions`、`feature-rename`、`feature-merge`、`feedback-atom-to-text`、`annotate-grouping`。

详见 `test-runs.md`。
