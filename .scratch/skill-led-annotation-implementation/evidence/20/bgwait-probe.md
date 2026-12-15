# 修的运行等后台代理超过 10 分钟的探针（一次性分支 t20e-base 上的占位 skill，跑完已删）

## 占位 skill 原文

```markdown
---
name: t20-probe
description: 票 20 试修的运行等后台代理超过 10 分钟用的占位修的模块（只在一次性分支上，不进产品代码）
---

# 占位修的模块

照下面依次做，全部在当前目录（修的 worktree）里做。

1. Bash：`date -u +%FT%TZ > probe.txt && echo start >> probe.txt`
2. 用 Agent（Task）工具派一个 general-purpose 子代理，`model: "sonnet"`，prompt 原样写：「用 Bash 工具依次跑两次 `timeout 330 tail -f /dev/null; date -u +%FT%TZ`，每次调用把 Bash 工具的 timeout 参数设成 400000。两次都跑完后，最后只回一行：probe-returned。」派出后不要再调任何工具，用一句话结束这一轮，等它交回。
3. 它交回后：Bash `echo "$(date -u +%FT%TZ) 子代理交回" >> probe.txt && git add probe.txt && git commit -q -m "占位修的运行" -m "Tool-Bug: pc-20261215T000000.000Z"`
4. 回一句「做完了」。
```

## 起法（票分支 bcabd5f2 那份 fix_run，claude 环境里 CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=3600000）

```bash
env -u CLAUDE_CODE_SESSION_ID PT_TICKET=20 uv run python .claude/skills/annotation-round/scripts/fix_run.py start --rounds-dir $S/rounds5 --annotation-dir $S/inbox --worktree-name t20e-probe --branch t20e-fix --base t20e-base --skill t20-probe --claude-arg=--model --claude-arg=sonnet --claude-arg=--effort --claude-arg=low --claude-arg=--max-budget-usd --claude-arg=3
```

## 结果

修的分支上 probe.txt（主代理派出子代理后这一轮先结束，子代理等了两段 330 秒后交回，主代理接着提交）：

```
2026-12-15T20:55:24Z
start
2026-12-15T21:06:40Z 子代理交回
```

运行记录 status=done、exit_code=0、提交 1 个；claude.err 为空（缺省 10 分钟上限时这里会写「Background tasks still running 10m after the last turn … stopping them」，见 accept2-*.claude-err.txt）。
