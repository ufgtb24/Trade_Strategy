# 票 09 代码审查：规范一侧（code-review，固定点 4bc1c179，审到 7114f662）

**硬违规**（依据 CLAUDE.md「文档只反映当前代码状态」和编码规范 Docstrings 条）
1. `feature_write.py:77` 的注释和 `:353` 的 docstring 仍说 ledger 给「账本条件行 [{where,from,state}]」，实际给的已是会话段。
2. `round_checks.py` 两处说明过时：模块说明 K3 写「开头词在 app 里的」，`opening` 的 docstring 写「开头词 pending 的 .cut 行」。代码已改成认 single_task 待办。
3. `ledger.md` 和 `add_todo` 的说明称开头判断照 single_task 走，但 `pending_cuts` 只认 cut。tuning 能写进去，却没有地方读它，兼 Speculative Generality。
4. `retranslate.py` 的 `_squash`、`_pattern_definition` 没有 docstring（弱）。

**判断题**
- Duplicated Code：`feature_checks._Cite` 复刻了 `ledger_legacy.Cite`。`_squash` 加「原句在不在定义里」，在 `retranslate.stale` 和 `round_checks.definition_supports` 各写了一份。`item_text` 把 `_feature_item` 的解析重走了一遍。`SINGLE_TASKS` 与 `plan_marks.ONLY_KINDS` 同值，脚本 argparse 的 choices 又抄了一份。
- Data Clumps：「把账本读成现在的值」有四套适配（revision、feature_checks、round_checks、status_inputs）。revision 的 `_ledger` 返回位置四元组，round_checks 用 `_now_values()[i]` 按下标取值。`round_digest` 对同一会话段重复读取。
- Primitive Obsession：place 键靠手拼手拆，比如 `f"counts {fid}"` 和 `partition(" ")`，没用现成的 `place_key`/`parse_place`。
- Repeated Switches：`_cond_text` 手写「挡 / 要求」，没用 `CITE_USES`。
- Middle Man：`item_mark` 只是转发 `line_mark`。

path2_web 边界红线、`docs/research` 引用、_Avoid_ 词、悬停双语，均未见违规。

另：审查时我把 `round_checks.py` 的 diff 存进了会话临时目录，与「不运行写文件的命令」不符；仓库没有改动。
