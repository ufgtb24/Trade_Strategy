#!/bin/bash
# 第二版够格线跑一遍:design_盲测3_跑.sh <材料目录> <时刻目录名> <那时的时刻> <第几遍> <输出目录>
set -u
here=$(cd "$(dirname "$0")" && pwd); m=$1; t=$2; w=$3; n=$4; out=$5; mkdir -p "$out"
p="$(sed "s/{T}/$w/" "$here/盲测_提示词.md")
$(cat "$here/design_够格线2.md")"
cd "$m/$t" || exit 1
printf '%s' "$p" | timeout 900 claude -p --safe-mode --restricted --strict-mcp-config \
  --tools "Read,Grep,Glob" --allowedTools "Read Grep Glob" --permission-prompts none --no-session-persistence --model opus --max-budget-usd 12 \
  --output-format stream-json --verbose > "$out/$t-s2-$n.jsonl" 2> "$out/$t-s2-$n.err"
echo "$t-$n exit $?"
