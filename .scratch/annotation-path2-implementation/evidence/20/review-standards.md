# 票 20 独立审查：Standards 轴

审的是 `c2b581b...54e1ee0`（票分支 impl/20-round-per-day-verdicts 相对调度分支的分叉点）。审查子代理的原文如下。

对照项目文档，这次改动有 3 处硬违规，另有 5 处属于判断题，都不涉及功能写错。

## 硬违规（有成文规范可依）

1. **测试文件开头的「钉住的要求」没跟着改，还有一处写的是旧行为**
   - 依据：`docs/agents/implementation-tickets.md`「Completion artifacts」要求测试的要求写在文件开头；CLAUDE.md 规定文档只写代码现在的样子。
   - `tests/path2_web/test_annotation_revision.py` 第 13 行仍写「同一次形状在范围外还买的日子」。
   - 第 862 行附近 `test_family_judged_by_reference_and_shape_bought_outside_range` 的说明也是这句，可它的断言已经改成「同一次形状上还没评 1 天」。
   - 新加的几条要求都没进文件开头：「还没评的日子」那一段、「改写过的反馈」、离范围几根带正负号、三种反馈都写存下的起止。

2. **skill 文档和说明书写的是这条分支上还没有的行为**
   - 依据：CLAUDE.md「文档……不写未实现的设计」。
   - 本分支的 `match.py` 第 57 行只给整族反馈认同一次形状：`if fb.get("target") == "family" else None`，所以一天、一段的反馈只按范围判。
   - 但 `checklist.md` 新表「存了起止（……一天、一段的看写入时带没带）」那一行、说明 lost 那种情况的段落、`manual.md`「浅黄」一条，以及 `_digest_place` 的 docstring，都写一天、一段的反馈也会变浅黄、也会落到「基准 node 对不上」。
   - 票 20 只写了被票 19 挡着，没写依赖票 21。这条只在票 21 先合回时才不算违规，合并顺序要定下来。

3. **真数据核对的结果没写跑的是哪份代码**
   - 依据：「Evidence identifies the code it ran」。
   - `evidence/20/real_data_check.json` 只记了 app 的版本指纹 `app_ver`，没记 `revision.py` 所在的 commit；同目录的两份 pytest 结果和票 18 的 json 都记了。票 19 的 json 也缺这一项。

## 判断题

- **改版报告把账本里的内部词原样给了用户**：新段落写成「`plateau.settled`（from_definition）」，而 SKILL.md 第 9 步要求报告原样交给用户。SKILL.md 的对照表规定 `state` 的开头词不对用户说；`from_definition`、`declined`、`pending` 页面上都没有。依据是 CLAUDE.md「创作 skill · 运行时只对用户暴露业务层」。
- **skill 的触发说明没回头改**：`between-rounds.md` 现在会记两轮之间用户说的「这几天不算这条的错」「还算」，但 description 里没有这类说法。CLAUDE.md 明确说功能扩展后必须回头改 description；不过票 20 列出的可改范围里没有它，需要主会话拍板。
- **重复代码**：「找出 `from` 含这条编号的条件，再拼成一行」在 `_unjudged_block` 和 `_digest_issues` 里各写了一遍，取值写法（`c.get("from") or ()` 对 `c["from"]`）和显示（只取开头词对整串 state）都不一样，同一份摘要里同一条条件会有两种写法。判断「有没有逐天判断」也写了两遍：`_rewritten_lines` 只看 `upheld`/`cleared` 两个键，`_digest_issues` 用 `any(...values())`。
- **几个参数总是一起传**：`_unjudged_section` 收 7 个、`_unjudged_block` 收 6 个，其中 `link, verdicts, conds, reference` 一路一起传。`_Ctx` 新加了 `conds` 和 `reference`，却只是在 `_verdict_lines` 里被拆开传下去。
- **常量写法不统一**：`_VERDICT_WORDS` 用的是 `mapping_mod.VERDICT_*` 常量，`_DAY_GROUPS` 写的是字面量 `"upheld"`/`"cleared"`。

不算问题的几项：新文字里没有出现词表 `_Avoid_` 掉的词；「译出的条件」「按字面读」都出自决策票 17；`docs/research` 一处都没被引用。
