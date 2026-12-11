#!/usr/bin/env bash
# 票 02：跑一遍 e2e 并采样。在本票 worktree 里运行：
#   PT_TICKET=02 bash run_pass.sh <遍名> <输出目录> [playwright test 的参数...]
# 例：bash run_pass.sh S  .../raw/S  --workers=1
#     bash run_pass.sh M1 .../raw/M1            （不给 --workers：Playwright 默认 worker 数）
# 做的事：
#   1. 跑前状态：时刻、提交、git status、node_modules/.vite 是否在、整机负载、内存、别的测试进程（独占核对）；
#   2. 整遍 playwright 套一个 systemd scope（挂在 claude-work.slice，MemoryMax=24G、不许换页）：本遍所有进程
#      （含脱离父进程的临时后端）都在里面，scope 的 memory.peak、cpu.stat 就是整遍的内存峰值与 CPU 秒数；
#   3. scope 外起 sample_procs.py 每秒采样；
#   4. reporter：timing-reporter.cjs（每例与 hook/fixture 时间）+ json（Playwright 原样报告）+ line（日志）；
#   5. 跑后状态同 1，另记 scope 的 memory.events（有没有被上限杀掉）。
set -u
NAME=$1; OUT=$2; shift 2
HERE=$(cd "$(dirname "$0")" && pwd)
WT=$(git -C "$HERE" rev-parse --show-toplevel)
UI=$WT/path2_web_ui
mkdir -p "$OUT"
UNIT=pt02-$NAME-$(date +%s)

state() {  # $1 = pre|post
  {
    echo "== $1 $(date -Is)"
    echo "commit $(git -C "$WT" rev-parse HEAD)"
    echo "git-status-porcelain-sha1 $(git -C "$WT" status --porcelain -- . ':!.scratch' | sha1sum | cut -c1-12) lines=$(git -C "$WT" status --porcelain -- . ':!.scratch' | wc -l)（不含 .scratch）"
    echo "vite-cache $( [ -d "$UI/node_modules/.vite" ] && echo present || echo absent )"
    echo "uptime $(uptime)"
    free -m | sed 's/^/free /'
    echo "-- 别的测试进程（playwright / pytest / vitest / run_suite / vite 开发服务；不含本遍 scope）"
    ps -eo pid,etimes,pcpu,rss,args --no-headers | grep -E 'playwright|pytest|vitest|run_suite|vite --port|annotationBackend' \
      | grep -v -E 'grep -E|run_pass.sh' | cut -c1-200 || true
    echo "-- CPU 占用前 10 的进程"
    ps -eo pid,pcpu,etimes,comm --sort=-pcpu --no-headers | head -10
  } >> "$OUT/state.txt"
}

: > "$OUT/state.txt"
state pre
echo "unit $UNIT args $*" >> "$OUT/state.txt"

cd "$UI"
T0=$(date +%s.%N)
systemd-run --user --scope -q --collect --slice=claude-work.slice --unit="$UNIT" \
  -p MemoryMax=24G -p MemorySwapMax=0 \
  env PT02_TIMING_OUT="$OUT/timing.jsonl" PLAYWRIGHT_JSON_OUTPUT_FILE="$OUT/report.json" \
  npx playwright test --reporter="$HERE/timing-reporter.cjs,json,line" "$@" > "$OUT/run.log" 2>&1 &
RUN=$!
CG=
for _ in $(seq 200); do  # scope 建好后从 systemd 取它的 cgroup 路径（claude-work.slice 挂在 claude.slice 下）
  G=$(systemctl --user show -p ControlGroup --value "$UNIT.scope" 2>/dev/null)
  [ -n "$G" ] && [ -d "/sys/fs/cgroup$G" ] && CG=/sys/fs/cgroup$G && break
  sleep 0.05
done
echo "cgroup $CG" >> "$OUT/state.txt"
python3 "$HERE/sample_procs.py" "$CG" "$OUT/samples.jsonl" 1 &
SMP=$!
wait $RUN; RC=$?
T1=$(date +%s.%N)
kill -TERM $SMP 2>/dev/null; wait $SMP 2>/dev/null
echo "exit $RC wall_sec $(echo "$T1 - $T0" | bc)" >> "$OUT/state.txt"
state post
echo "$NAME exit=$RC"
