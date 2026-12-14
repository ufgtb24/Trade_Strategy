#!/bin/sh
# 票 04 验收：要整台机器空着的三遍页面测试，前后核对工作区与主目录 annotations/、outputs/。
# 在 worktree 根目录运行：PT_TICKET=04 sh .scratch/e2e-suite/evidence/04/acceptance/run.sh
WT=$(pwd)
EV=$WT/.scratch/e2e-suite/evidence/04/acceptance
MAIN=/home/yu/PycharmProjects/Trade_Strategy
FILES="kline-ctrl-wheel-right-anchor shift-pair-feedback subchart-band-zoom subchart-scroll-drag subchart-tooltip-crosshair subchart-blankclick-yaxis dev-ui-replication flow symbol-search scan-dialog"
export PATH2_E2E_PYTHON=$WT/.venv/bin/python

snap() {  # $1 = before | after
  git -C "$WT" status --porcelain > "$EV/git-status-$1.txt"
  git -C "$WT" status --porcelain --ignored --untracked-files=all | grep -v '^!! path2_web_ui/test-results/' | grep -v '^!! path2_web_ui/playwright-report/' > "$EV/git-status-ignored-$1.txt"
  find "$MAIN/annotations/" "$MAIN/outputs/" -printf '%p %s %T@\n' 2>/dev/null | sort > "$EV/main-dirs-$1.txt"
  stat -c '%n %Y' "$MAIN/annotations" "$MAIN/outputs" >> "$EV/main-dirs-$1.txt"
  ls -1 /tmp | sort > "$EV/tmp-$1.txt"
}

{ echo "head $(git -C "$WT" rev-parse HEAD)"; date -Is; uptime; cat /proc/pressure/cpu; } > "$EV/state-before.txt"
snap before

# ① 10 个文件单进程
specs=""; for f in $FILES; do specs="$specs e2e/$f.spec.ts"; done
t0=$(date +%s)
(cd path2_web_ui && PLAYWRIGHT_JSON_OUTPUT_NAME="$EV/workers1.json" npx --no-install playwright test $specs --workers=1 --reporter=list,json) > "$EV/workers1.log" 2>&1
echo "exit=$? wall_sec=$(( $(date +%s) - t0 ))" >> "$EV/workers1.log"

# ② 照清单 --only 这 10 个单元
units=""; for f in $FILES; do units="$units cmd:e2e-$f"; done
t0=$(date +%s)
python3 ~/.claude/skills/test-suite/scripts/run_suite.py --manifest .test-suite-e2e run --only $units > "$EV/manifest-only10.log" 2>&1
echo "exit=$? wall_sec=$(( $(date +%s) - t0 ))" >> "$EV/manifest-only10.log"

# ③ 合回前按改动挑出的那一批
t0=$(date +%s)
python3 ~/.claude/skills/test-suite/scripts/select_tests.py --manifest .test-suite-e2e --base annotation-path2 --run > "$EV/selected.log" 2>&1
echo "exit=$? wall_sec=$(( $(date +%s) - t0 ))" >> "$EV/selected.log"

snap after
{ date -Is; uptime; } > "$EV/state-after.txt"
echo done > "$EV/finished"
