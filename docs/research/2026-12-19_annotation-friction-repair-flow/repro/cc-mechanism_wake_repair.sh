#!/bin/bash
# 试验脚本：标注对话记下一处阻力后跑它，把话递给维修对话。只在临时仓库里试过，不是正式实现。
# 用法：wake_repair.sh <维修对话名字> <交代或阻力的话> [起新会话时附加的 claude 参数…]
# 三种情形，按 `claude agents --json --all` 里有没有它、进程在不在来分：
#   没有     → 从当前对话分出一份（带全部上下文），交代作第一句话
#   在、活着 → 脚本递不进去（再用 --resume 会另起副本），打印 SEND，由标注对话用 SendMessage 递
#   在、停了 → claude --resume <完整编号> --bg "<话>"，不带别的参数，接着原来那份往下走
set -eu
name=$1 msg=$2; shift 2
row=$(claude agents --json --all | jq -c --arg n "$name" --arg d "$PWD" '[.[]|select(.kind=="background" and .name==$n and (.cwd|startswith($d)))]|last // empty')
if [ -z "$row" ]; then
  claude --bg --resume "$CLAUDE_CODE_SESSION_ID" --fork-session --name "$name" "$@" "$msg" </dev/null | head -1
  echo "NEW 已从当前对话分出维修对话"
elif [ "$(jq -r '.pid // empty' <<<"$row")" ]; then
  echo "SEND 维修对话活着：用 SendMessage 发给 $name，写成「用户在标注里的原话：「…」。照你开头的交代分析。」"
else
  claude --resume "$(jq -r .sessionId <<<"$row")" --bg "$msg" </dev/null 2>&1 | head -2
  echo "WOKE 维修对话原来停着，已接着叫起来"
fi
