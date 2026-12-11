#!/bin/sh
# 用法：sh trials.sh <worktree> <标签>；每个试验文件在暂存区加一行注释、挑一次、还原
set -u
WT="$1"; TAG="$2"
cd "$WT" || exit 9
for f in path2/dag/_solve.py path2_apps/new_step/params.yaml path2_web/api.py path2_apps/new_step/mapping.yaml configs/path2_web.yaml path2_web_ui/src/components/ScanResultDialog.vue; do
  case "$f" in
    *.vue) line='<!-- trial -->' ;;
    *) line='# trial' ;;
  esac
  printf '%s\n' "$line" >> "$f"
  git add -- "$f"
  echo "### $TAG $f"
  python3 ~/.claude/skills/test-suite/scripts/select_tests.py --manifest .test-suite-e2e --base HEAD 2>&1
  echo "exit=$?"
  git restore --staged --worktree -- "$f"
done
git status --short
