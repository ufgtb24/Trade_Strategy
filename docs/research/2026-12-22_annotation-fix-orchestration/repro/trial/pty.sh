#!/bin/bash
# pty.sh <遍名> <状态名> <模型> <会话编号> <对话名> <开场白>   伪终端里起一个对话,不弹窗;进程号记进 pids
RUN=$1; . "$(dirname "$0")/env.sh"; st=$2
python3 "$T/../ptyrun.py" "$B/s/$st" "$R" -- claude --settings "$B/settings.json" --model "$3" --session-id "$4" --name "$5" "$6"
for i in $(seq 1 20); do [ -s "$B/s/$st/pid" ] && break; sleep 0.2; done; echo "$st $(cat "$B/s/$st/pid") $4" | tee -a "$B/pids"
