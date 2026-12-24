#!/bin/bash
# 不带上下文看一遍一轮:mech_once.sh <对话记录.jsonl> <截到几点,如 11:43> <题清单.txt> <模型>
# 时间线只按钟点截,只适合当天的对话。提示词在 mech_once_prompt.txt;不触发钩子、不留对话记录、不给工具。
cd "$(git rev-parse --show-toplevel)" || exit 1
here=docs/research/2026-12-23_auto-improvement-recommendation/repro
{ cat "$here/mech_once_prompt.txt"; echo; echo "=== 一、对话时间线 ==="
  uv run python .claude/skills/annotation-round/scripts/transcript.py "$1" | awk -v t="$2" '/^[0-9][0-9]:[0-9][0-9] /{if (substr($0,1,5) >= t) exit} 1'
  echo; echo "=== 二、没答的题 ==="; cat "$3"; } |
claude -p --model "$4" --safe-mode --strict-mcp-config --no-session-persistence --tools "" --output-format json
