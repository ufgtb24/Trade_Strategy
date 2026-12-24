#!/bin/bash
# 跑一遍:design_盲测2_跑.sh <材料目录> <时刻目录名> <那时的时刻> <g|s> <输出目录>;g = 取证的原提示词,s = 末尾加够格线。
set -u
here=$(cd "$(dirname "$0")" && pwd); m=$1; t=$2; w=$3; k=$4; out=$5; mkdir -p "$out"
p=$(sed "s/{T}/$w/" "$here/盲测_提示词.md"); [ "$k" = s ] && p="$p
$(cat "$here/design_够格线.md")"
cd "$m/$t" || exit 1
printf '%s' "$p" | timeout 900 claude -p --safe-mode --restricted --strict-mcp-config \
  --tools "Read,Grep,Glob" --allowedTools "Read Grep Glob" --permission-prompts none --no-session-persistence --model opus --max-budget-usd 12 \
  --output-format stream-json --verbose > "$out/$t-$k.jsonl" 2> "$out/$t-$k.err"
echo "$t-$k exit $?"
