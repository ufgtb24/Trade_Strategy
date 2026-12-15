---
name: t26-probe
description: 票 26 关标签页实测用的占位修的模块（只在一次性分支 t26-probe-base 上，不进产品代码）
---

# 占位修的模块

照下面依次做，每一步单独一次 Bash 工具调用，全部在当前目录（修的 worktree）里做。某一步出错，就用一次 Bash 把错误摘要追加一行进 t26-probe.txt，接着做下一步；不重试、不换写法。

1. `(date -Is; pwd; git branch --show-current; cat /proc/self/cgroup; echo "bug=$T26_BUG_ID waits=${T26_WAITS:-4}") > t26-probe.txt`
2. `sh .claude/skills/t26-probe/wait.sh 1`
3. `sh .claude/skills/t26-probe/wait.sh 2`
4. `sh .claude/skills/t26-probe/wait.sh 3`
5. `sh .claude/skills/t26-probe/wait.sh 4`
6. `uv run python .claude/skills/annotation-round/scripts/tool_bug.py update "$T26_BUG_ID" --status fixed --note "票 26 占位修的运行改的" >> t26-probe.txt 2>&1; echo "update-exit $? $(date -Is)" >> t26-probe.txt`
7. `git add t26-probe.txt && git commit -q -m "票 26 占位修的运行" -m "Tool-Bug: $T26_BUG_ID"`
8. 回一句「做完了」。
