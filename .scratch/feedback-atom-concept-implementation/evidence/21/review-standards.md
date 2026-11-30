# 票 21 独立审查：规范轴

审的是 `impl/21-round-checks-and-report`，固定点 `41b1a85`，审时分支尖 `c827e6c`。由 mattpocock-skills code-review 派出的子代理写，下面原样照录。

**硬违规（成文规范）**
1. `path2_web/annotation/round_checks.py` 的 `_record_order` 没有 docstring。违反 CLAUDE.md「编码规范」：类、函数要写明用途和参数。测试 helper 不写 docstring 是基线就有的写法，不报。
2. `revision.py` 的 `_state_words`、`_group_lines` 把 `follows`、`not_found` 这类内部归类名，以及 `atom:<字>`、`<反馈编号>/<行号>` 这类清单编号印进了交给用户的改版报告。违反 CLAUDE.md「创作 skill：运行时只对用户暴露业务层」。
3. 「组」「原子组」「共享标识」用进了报告标题和账本固定句，词表里却没有词条。可能违反 GLOSSARY-MAP 命名规则第 4、6 条。

**判断题（基线坏味道）**
- **Duplicated Code**：两个 `_group_content` 分别在 round_checks 和 revision 里各写一份；`plan_marks.cut_token` 重写了 `heads.cut_form`。
- **Repeated Switches**：按编号前缀分支的 if 级联有两份，分别在 `token_problem` 和 `_bad_tokens`；cut、deny、add 的白话说法表散在三处。
- **Shotgun Surgery**：`_CUT_STATE` 正则加上「第 k 行的现象时段」这句原文，用来反解 revision 生成的报告行，报告格式一改两边都得跟着改。
- **Primitive Obsession**：`"核不了"` 被当成状态值传来传去；`_line_landing` 靠比较字符串 `version` 来分支。
- **Mysterious Name**：`Escalation.issue`、`_check_issue`、`--issue` 现在装的都是组名；`_within` 实际返回的是落在外面的那些 node。
- **Speculative Generality / Middle Man**：`CUT_PREFIXES` 是一张恒等映射；`_app_spec` 只是一行 `getattr`。
- **Feature Envy**：`_meta_reads` 在解读 path2/dag 里 where 的 meta 结构。

以下几项查过，没有违规：后端纯投影红线、`docs/research` 引用、argparse 规则、`__init__` 概述、`_Avoid_` 用词。
