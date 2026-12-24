#!/bin/bash
# 跑一遍盲测:盲测_跑.sh <材料目录> <T1|T2|T3|T4> <第几遍> <输出目录>
# --safe-mode 不读用户与项目的 CLAUDE.md、自动记忆、skill、钩子、MCP;--restricted 把读文件限在当前目录里;只给三样读文件的工具。
set -u
here=$(cd "$(dirname "$0")" && pwd); m=$1; t=$2; n=$3; out=$4; mkdir -p "$out"
declare -A when=([T1]='2026-12-18 10:20' [T2]='2026-12-20 09:45' [T3]='2026-12-22 07:45' [T4]='2026-12-23 01:50')
cd "$m/$t" || exit 1
sed "s/{T}/${when[$t]}/" "$here/盲测_提示词.md" | timeout 1500 claude -p --safe-mode --restricted --strict-mcp-config \
  --tools "Read,Grep,Glob" --allowedTools "Read Grep Glob" --permission-prompts none --no-session-persistence --model opus --max-budget-usd 12 \
  --output-format stream-json --verbose > "$out/$t-$n.jsonl" 2> "$out/$t-$n.err"
echo "$t-$n exit $?"
