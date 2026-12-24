#!/bin/bash
# mkwt.sh <克隆名> <副本名> [起点]   在克隆里开一份副本并装好依赖(计时)
. "$(dirname "$0")/env.sh"; set -e; S=$(date +%s.%N); cd "$W/$1/Trade_Strategy"; D=$W/$1/wt/$2; git worktree add -q -b "fix-$2" "$D" "${3:-annotation-path2}"
ln -s "$MAIN/datasets" "$D/datasets"; ln -s "$W/$1/Trade_Strategy/annotations" "$D/annotations"; cd "$D"; echo ".plan/" >> "$(git rev-parse --git-common-dir)/info/exclude"
uv sync -q; (cd path2_web_ui && npm ci --no-audit --no-fund --loglevel=error >/dev/null); echo "$2 建好 $(echo "$(date +%s.%N)-$S" | bc | cut -c1-5) 秒"
