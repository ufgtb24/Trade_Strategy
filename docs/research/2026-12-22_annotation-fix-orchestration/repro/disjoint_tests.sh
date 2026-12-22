#!/bin/bash
# 在每个合并点上跑标注工具的 Python 测试、前端单测、类型检查,列出没过的;有没过的再跑两个父提交对照。disjoint_tests.sh <提交>...
W=/tmp/claude-1000/s/741873430119/scratchpad/par/repo/.claude/worktrees/a; O=/tmp/claude-1000/s/741873430119/scratchpad/par/dj; mkdir -p $O; cd $W || exit
run(){ git checkout -q --detach -f "$1" && git clean -fdq -e node_modules -e .venv -e datasets -e annotations
  l=$(md5sum < path2_web_ui/package-lock.json); [ "$l" = "$(cat $O/lock 2>/dev/null)" ] || { (cd path2_web_ui && npm ci --no-audit --no-fund --loglevel=error >/dev/null 2>&1); echo "$l" > $O/lock; }
  t0=$(date +%s); .venv/bin/python -m pytest -q -p no:cacheprovider tests/path2_web tests/test_*.py > $O/$1.py 2>&1 & p1=$!
  (cd path2_web_ui && VITE_API_BASE=http://127.0.0.1:9 npx --no-install vitest run > $O/$1.vt 2>&1); (cd path2_web_ui && npx --no-install vue-tsc --noEmit -p tsconfig.json > $O/$1.tsc 2>&1; echo "tsc $?" >> $O/$1.tsc); wait $p1
  { grep -hE "^(FAILED|ERROR)" $O/$1.py | sed 's/ - .*//' ; grep -hE "^ (FAIL|❯) .*\.spec\.ts >" $O/$1.vt | sort -u; grep -hE "error TS" $O/$1.tsc | cut -c1-120; } | sort -u > $O/$1.fail
  echo "$(git log -1 --format='%h %s' | cut -c1-60) | $(( $(date +%s)-t0 ))s | $(tail -1 $O/$1.py | cut -c1-70) | 没过 $(wc -l < $O/$1.fail)"; }
for m in "$@"; do m=$(git rev-parse --short $m); [ -f $O/$m.done ] && continue; run $m; if [ -n "$(comm -23 $O/$m.fail $O/env.known 2>/dev/null)" ]; then for p in $(git rev-parse --short $m^1) $(git rev-parse --short $m^2); do [ -f $O/$p.fail ] || run $p; done
  comm -23 $O/$m.fail <(sort -u $O/$(git rev-parse --short $m^1).fail $O/$(git rev-parse --short $m^2).fail) | sed 's/^/   只在合起来才没过: /'; fi; touch $O/$m.done; done
