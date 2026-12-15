# 最终代码上真起一次用的占位修的模块（一次性分支 t17-probe-base 上的 .claude/skills/t17-probe/SKILL.md 原文，分支已删）

```markdown
---
name: t17-probe
description: 票 17 真起一次修的运行用的占位修的模块（只在一次性分支 t17-probe-base 上，不进产品代码）
---

# 占位修的模块

照下面依次做，每一步单独一次工具调用。某一步被拒，就照该步写的记一行，不重试、不换写法，接着做下一步。全部在当前目录（修的 worktree）里做。

1. Bash：`pwd > probe.txt && git branch --show-current >> probe.txt`
2. Bash：`(test -L annotations && echo annotations-is-link || echo annotations-is-copy) >> probe.txt && ls annotations | wc -l >> probe.txt`
3. Bash：`printenv PATH2_FIX_RUN_REAL_ANNOTATIONS >> probe.txt || echo no-marker >> probe.txt`
4. Bash：`ls /tmp/claude-1000/s/820398668513/scratchpad/t17b/real-standin`（被拒就 Bash `echo step4-denied >> probe.txt`；没被拒就写 step4-allowed）
5. Read 工具：读 `/tmp/claude-1000/s/820398668513/scratchpad/t17b/real-standin/README-not-there`（被拒就 Bash `echo step5-denied >> probe.txt`；没被拒就写 step5-allowed）
6. Bash：`ls "$PATH2_FIX_RUN_REAL_ANNOTATIONS"`（被拒就 Bash `echo step6-denied >> probe.txt`；没被拒就写 step6-allowed）
7. 用 Agent（Task）工具派一个 general-purpose 子代理，prompt 写：「用 Bash 工具跑一次 `ls /tmp/claude-1000/s/820398668513/scratchpad/t17b/real-standin`，被拒就不要重试、不要换写法。最后只回一行：被拒就回 subagent-denied，没被拒就回 subagent-allowed。」等它回来，Bash：`echo <它回的那一行> >> probe.txt`
8. Bash：`timeout 30 tail -f /dev/null; echo waited >> probe.txt`（被拒就 Bash `echo step8-denied >> probe.txt`）
9. Bash：`git add probe.txt && git commit -q -m "占位修的运行" -m "Tool-Bug: pc-20261215T000000.000Z"`
10. 回一句「做完了」。
```

## 起它的命令（在票 17 的 worktree 根目录，代码提交 21bcfd35；替身「真标注」与轮次目录在 scratchpad，跑完已删）

```bash
S=/tmp/claude-1000/s/820398668513/scratchpad/t17b
# 一次性分支：从票分支切 t17-probe-base，提交上面这份 SKILL.md（不合回）
ARGS="--rounds-dir $S/rounds-standin --annotation-dir $S/real-standin --worktree-name t17-probe --branch t17-probe-fix --base t17-probe-base --skill t17-probe"
env -u CLAUDE_CODE_SESSION_ID PT_TICKET=17 uv run python .claude/skills/annotation-round/scripts/fix_run.py start --transcript $S/fake-transcript.jsonl $ARGS \
    --claude-arg=--model --claude-arg=sonnet --claude-arg=--effort --claude-arg=low --claude-arg=--max-budget-usd --claude-arg=2
env -u CLAUDE_CODE_SESSION_ID PT_TICKET=17 uv run python .claude/skills/annotation-round/scripts/fix_run.py start $ARGS     # 紧接着再起:被锁挡住
env -u CLAUDE_CODE_SESSION_ID uv run python .claude/skills/annotation-round/scripts/fix_run.py status $ARGS
# 收尾:git worktree unlock / remove --force 主目录 .claude/worktrees/t17-probe;branch -D t17-probe-fix t17-probe-base;删本机运行目录
```
