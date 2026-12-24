#!/bin/bash
# 实验用 Stop 钩子:记一笔,再起一个脱离会话的 claude -p。DEPTH 只作保险,最多三层
D="${MECH_DIR:?}"
echo "$(date +%T.%N | cut -c1-12) stop depth=${MECH_DEPTH:-0} guard=${MECH_GUARD:-none} sid=$(python3 -c 'import json,sys;print(json.load(sys.stdin)["session_id"][:8])')" >> "$D/log.txt"
n=$(( ${MECH_DEPTH:-0} + 1 ))
[ "$n" -gt 3 ] && { echo "  保险停" >> "$D/log.txt"; exit 0; }
extra=()
[ "$MECH_GUARD" = "safe" ] && extra=(--safe-mode)
[ "$MECH_GUARD" = "settings" ] && extra=(--settings '{"disableAllHooks":true}')
MECH_DEPTH=$n setsid nohup claude -p "只回一个字:好" --model haiku --no-session-persistence --strict-mcp-config --setting-sources project "${extra[@]}" --output-format json > "$D/child_$n.json" 2> "$D/child_$n.err" < /dev/null &
exit 0
