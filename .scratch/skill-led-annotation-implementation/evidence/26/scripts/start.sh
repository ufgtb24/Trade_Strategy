#!/bin/sh
# 票 26：建测试用毛病条目（主目录）→ 记真标注批次清单 → 起修的运行（占位 skill）。用法：sh start.sh <rehearsal|real> [等待段数]
set -e
T=/tmp/claude-1000/s/818637966596/scratchpad/t26; W=/home/yu/PycharmProjects/Trade_Strategy-26-tab-close-survival-test
L=$1; O="$T/$L"; mkdir -p "$O"; cd "$W"
P=.claude/skills/annotation-round/scripts
out=$(uv run python $P/tool_bug.py said --round 票26测试 --step 关标签页实测 --quote "票 26 关标签页实测用的测试条目，测完删" --cost "无（测试条目）")
echo "$out" > "$O/said.out"
id=$(echo "$out" | sed -n 's/^记下：//p'); [ -n "$id" ] || { echo "测试条目没建成：$out"; exit 1; }
echo "$id" > "$O/bug_id"
uv run python -c "import json,sys; from pathlib import Path; from path2_web.annotation import fix_run; print(json.dumps(fix_run.manifest(Path(sys.argv[1])), indent=0))" /home/yu/PycharmProjects/Trade_Strategy/annotations > "$O/before-manifest.json"
echo "$$ $(cat /proc/$$/cgroup)" > "$O/starter-cgroup.txt"
date -Is > "$O/start-time"
env -u CLAUDE_CODE_SESSION_ID T26_BUG_ID="$id" T26_WAITS="${2:-4}" uv run python $P/fix_run.py start \
  --rounds-dir "$T/rounds-standin" --worktree-name t26-probe --branch t26-probe-fix --base t26-probe-base --skill t26-probe \
  --claude-arg=--model --claude-arg=sonnet --claude-arg=--effort --claude-arg=low --claude-arg=--max-budget-usd --claude-arg=2 \
  | tee "$O/start.out"
echo "（测试条目 $id；起好了就可以关这个标签页）"
