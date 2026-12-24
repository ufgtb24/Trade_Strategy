#!/bin/bash
# 用法: run.sh <目录> <输出名> <prompt> [额外参数...]
d=$1; o=$2; p=$3; shift 3
cd "$d" || exit 9
s=$(date +%s)
claude -p "$p" --model haiku --setting-sources project --strict-mcp-config --permission-mode bypassPermissions --output-format stream-json --verbose "$@" > "$o.jsonl" 2> "$o.err" < /dev/null
echo "exit=$? sec=$(( $(date +%s)-s ))"
