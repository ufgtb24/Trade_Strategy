#!/bin/bash
# watch.sh   每 10 秒记一次各副本里有哪些改动(含已提交的),清单什么时候写好;PID 写进 log/watch.pid,log/stop 出现就停
. "$(dirname "$0")/env.sh"; echo $$ > "$W/log/watch.pid"
while [ ! -e "$W/log/stop" ]; do for d in "$W"/*/wt/*/; do n=$(basename "$d"); b=$(cat "$d/../../base"); L=$( (git -C "$d" diff --name-only "$b"; git -C "$d" ls-files -o --exclude-standard) 2>/dev/null | sort -u | tr '\n' ' '); P=$(ls "$d/.plan" 2>/dev/null | tr '\n' ' '); S="$n|$P|$(git -C "$d" rev-list --count "$b"..HEAD)|$L"; [ "$(cat "$W/log/last-$n" 2>/dev/null)" = "$S" ] || { echo "$S" > "$W/log/last-$n"; echo "$(date +%s)|$S" >> "$W/log/watch.log"; }; done; sleep 10; done
