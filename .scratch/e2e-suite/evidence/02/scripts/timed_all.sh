#!/usr/bin/env bash
# 票 02 的计时作业：机器空着时一次跑完，依次：
#   startup  单独量起临时后端、前端开发服务与首次加载（measure_startup.mjs）
#   S        单进程一遍（--workers=1，与过去执行者的跑法可比）
#   M1、M2   Playwright 默认 worker 数两遍（本机 28 个逻辑核，默认 14）
#   W7       中间点：--workers=7
# 每遍的原始数据在 raw/<遍名>/（见 run_pass.sh）。在本票 worktree 里后台运行：
#   PT_TICKET=02 setsid nohup bash timed_all.sh > raw/timed_all.log 2>&1 &
set -u
HERE=$(cd "$(dirname "$0")" && pwd)
RAW=$(dirname "$HERE")/raw
WT=$(git -C "$HERE" rev-parse --show-toplevel)
mkdir -p "$RAW"
{
  echo "start $(date -Is) commit $(git -C "$WT" rev-parse HEAD)"
  lscpu | grep -E 'Model name|^CPU\(s\)|Thread|Core\(s\)'
  free -m | head -2
  node --version; (cd "$WT/path2_web_ui" && npx playwright --version); /opt/google/chrome/chrome --version
} > "$RAW/machine.txt" 2>&1

cd "$WT/path2_web_ui"
echo "startup $(date -Is)"
node "$HERE/measure_startup.mjs" "$RAW/startup.json" "$(mktemp -d /tmp/pt02-startup-XXXX)" > "$RAW/startup.log" 2>&1
echo "startup exit=$?"

bash "$HERE/run_pass.sh" S "$RAW/S" --workers=1
bash "$HERE/run_pass.sh" M1 "$RAW/M1"
bash "$HERE/run_pass.sh" M2 "$RAW/M2"
bash "$HERE/run_pass.sh" W7 "$RAW/W7" --workers=7
echo "done $(date -Is)"
