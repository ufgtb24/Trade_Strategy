# 票 19 独立审查：Standards 轴（审的是 3e4e608，固定点 16a382d）

## Standards 审查：票 19（16a382d...HEAD）

**硬违规（成文规范）**

1. **`path2_web_ui/src/annotate/feedback.ts` 有三处 docstring 没跟着代码改。** 这次 diff 让 `feedbackRank` 把 `unjudged` 也排进第 1 档，但下面三处仍写第 1 档只有「不买了却还挂着原因标签的」：
   - 模块说明 L34（`sortIssueGroups` 那条）
   - `sortFeedbackRows` 的 docstring（L295）
   - `sortIssueGroups` 的 docstring（L417-418）

   同一个 diff 已经把模块说明 L36 和 `FeedbackPage.vue` 的说明改对了。违反 CLAUDE.md「文档只反映当前代码状态」和编码规范里「函数说明写算法逻辑」那条。
2. **`evidence/19/real_data_check.py` 的参数没放在 `main()` 开头。** 这个脚本的 docstring 写明由人手动运行，但 `FID, SYMBOL` 放在模块顶层。违反 CLAUDE.md「入口脚本：参数声明在 main() 起始位置」。只是一次性核对脚本，影响很小。

**需要判断的（配色、命名）**

3. **unjudged 的黄色。** `feedbackStrip.ts` 的 `FEEDBACK_UNJUDGED_FILL = '#F0E442'` 出自 palette 安全色，符合执行边界第 5 条。但它在 hits 区奶油底 `#fffbdb` 上明度只差约 9，和白色常色只差约 11，又同属暖色，正好落在 color-vision.md「浅底上的浅黄看不出、深浅要明显拉开」的雷区。代码自己标了「待验证」。看截图，记号能分开，主要靠的是 `#555` 描边。另外同一个 unjudged 状态，反馈带上用 `#F0E442`，侧栏用 `#F5D76E`（和 unsure 共用）：一个状态两种黄。
4. **一个名字占了两格**（GLOSSARY-MAP「命名规则」第 2 条）：
   - `upheld` / `cleared` 既是逐天判断的键（用户判过的全部日子），又是 `days` 里的分组（其中的子集）；
   - `unjudged` 既是状态值，又是日子分组。

   新词 `verdicts / upheld / cleared / unjudged / in_range` 都没进 `path2_web/GLOSSARY.md`，按 CLAUDE.md 该提示一句「要不要进词表」。

**基线坏味道（都属判断）**

5. **Mysterious Name**：`match.py` 的 `said = {d for d in buys.buy_days if d in upheld} - in_range`，看名字看不出它装的是「范围外、用户说还算的买点日」。
6. **Repeated Switches / Shotgun Surgery**：
   - 排档规则「red→0；unjudged 或 (unmatched 且有 tag)→1」同时写在 `api.py` 的 `rank = 0 if red else 1 if shown == "unjudged" or ...` 和 TS 的 `feedbackRank` 里，这次两边一起改；
   - 两个同名导出的 `feedbackTone`（`annotate/feedback.ts` 和 `render/feedbackStrip.ts`，返回类型不同）各加了一条 `=== 'unjudged'` 分支。

   这两组都不在「`feedback_hits` 双实现」那条已成文的豁免里。
7. **放错模块（Feature Envy / Divergent Change）**：`feedbackStatusTip` 放在 `render/feedbackStrip.ts`，但只有 `FeedbackPage.vue` 和 `FeedbackPanel.vue` 在用，反馈带本身不用。它更该和 `tagHint` 一起放进 `annotate/feedback.ts`。

**查过、没发现问题的**

- **研究目录**：改动文件里 grep `docs/research` 结果为空。
- **数据墙**：状态接口仍经 `run_app` 读到 `TRAIN_END`，有测试断言；e2e 只写临时后端的 `b.root`；核对脚本只读。
- **前端不认事件类型**：没有按事件类型写分支。
- **新加的界面文字**：`unjudged n`、`in_range:`、`none` 都是等宽标识符，解释都放进了 `title` 悬停。
- **真 mapping 账本**：`new_step/mapping.yaml` 里那一条是票 19 指定写的。
- **一处轻微的措辞出入**：CLAUDE.md 红线写的是反馈状态「再减去用户逐天判断」，而代码里的 `upheld` 还会把范围外的日子**加进** matched。它仍然只是日期比对、不含走势语义，算不上越界，只是文档措辞比代码窄。
