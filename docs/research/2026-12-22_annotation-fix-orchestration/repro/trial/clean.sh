#!/bin/bash
# clean.sh <遍名>  按记下的进程号关掉这遍起的,删对话记录、测试缓存、克隆
RUN=$1; . "$(dirname "$0")/env.sh"; cd /
for p in $(awk '{print $2}' "$B/pids") $(cat "$B/drive.pid" 2>/dev/null); do a=$(tr '\0' ' ' < "/proc/$p/cmdline" 2>/dev/null); case "$a" in *"ws/$RUN/"*|*"drive.py $RUN "*) kill "$p" && echo "关 $p";; esac; done; sleep 3
for d in /proc/[0-9]*; do c=$(readlink "$d/cwd" 2>/dev/null); case "$c" in "$B"/*) echo "还在:${d#/proc/} $(tr '\0' ' ' < "$d/cmdline" | cut -c1-100)";; esac; done
[ -n "$KEEP" ] && { mkdir -p "$W/keep/$RUN"; cp $(ls "$HOME"/.claude/projects/*/"$(cat "$B/win.sid")".jsonl) "$W/keep/$RUN/" 2>/dev/null; cp -r "$L" "$B"/{ids,win.sid,t0,base} "$W/keep/$RUN/"; }
claude purge -y "$R" 2>&1 | tail -1; for d in "$HOME"/.claude/projects/"$SLUG"--claude-worktrees-*; do [ -d "$d" ] && rm -rf "$d" && echo "删 $d"; done
K=$(cat "$B/cachekey"); case "$K" in "$HOME"/.cache/test-suite/Trade_Strategy-00866f96f8a6) echo "缓存目录是他的,不删";; "$HOME"/.cache/test-suite/?*) rm -rf "$K";; esac
rm -rf "${W:?}/${RUN:?}"; echo "清完 $RUN"
