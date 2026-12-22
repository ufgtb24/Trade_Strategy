#!/bin/bash
# start.sh <状态名> <会话编号> <对话名> <开场白文件> [额外参数...]
P=/tmp/claude-1000/s/741873430119/scratchpad/par; D=/home/yu/PycharmProjects/Trade_Strategy/docs/research/2026-12-22_annotation-fix-orchestration/repro
st=$1 sid=$2 name=$3 pf=$4; shift 4
python3 $D/ptyrun.py $P/s/$st ${CWD:-$P/repo} -- claude --settings '{"remoteControlAtStartup":false}' --model haiku --session-id $sid --name "$name" "$@" "$(cat $pf)"
for i in 1 2 3 4 5 6 7 8 9 10; do sleep 0.2; [ -s $P/s/$st/pid ] && break; done
echo "$st $(cat $P/s/$st/pid) $sid ${CWD:-$P/repo} $name" | tee -a $P/manifest.txt
