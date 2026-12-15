# 票 20 独立审查：规范（code-review skill，固定点 22078525，审的是 78f98b4c）

**成文规范**

1. **硬违规**：`.claude/skills/annotation-fix/SKILL.md` 第 3 行的 description 写进了「无人值守修的运行、派找毛病代理、分档、规则不净增、修的分支」这些实现细节。CLAUDE.md「创作 skill」要求实现细节一律留在正文里。三句触发词本身合规。
2. **硬违规**：SKILL.md §3 的 general-purpose 兜底路径只附两样输入，没要求附调工具纪律片段；`annotation-bug-finder.md` 正文里也没有这段，兜底派出时 prompt 就缺它。违反 `tool-call-discipline.md`。
3. **轻度违规**：几个新函数缺 docstring，不合编码规范，例如 `fix.py` 的 `start`、`sync`、`push`，`record_kinds` 的 `_count_*`，`rules.py` 的 `count`。

以下几项核过，没有违规：
- argparse 只用在 skill 自己调起的脚本里。
- 标注只经 `read_annotations` 读。
- 没有引用 docs/research。
- 标记格式一致，标 none 的都写了理由。

**坏味道（均为判断题）**

- **可能是 Duplicated Code**：`fix.py` 的 `_git` 已是第三份（`fix_run`、`tool_fixes` 里各有一份）；`latest_handed_back` 自己重做了 round 排序，而 `round_step._round_key` 已经有。
- **可能是 Feature Envy 加 Primitive Obsession**：`fix.py` 的 `record()` 自己拼 `fix_run` 运行记录的路径，再拆 `base` 里「分支 提交号」这个串。
- **可能是 Shotgun Surgery**：`record_kinds._count_legacy` 照抄了 `convert_legacy` 的转换规则，以后改一处就得两处一起改。
- **可能是 Primitive Obsession**：记录种类名是拼出来的字符串，`replay.py` 再用 `split("=")` 和重复的字面量 `"旧账本 "` 反解回去。
- **可能是 Speculative Generality**：`rules.py` 的 `count`、`list` 子命令和 `--json`、`--rev` 参数，skill 和审查代理都没用到。
