#!/bin/bash
# resume.sh <状态名> <会话编号> [额外参数/开场白]
P=/tmp/claude-1000/s/741873430119/scratchpad/probe; D=/home/yu/PycharmProjects/Trade_Strategy/docs/research/2026-12-21_annotation-fix-window/repro; st=$1 sid=$2; shift 2
rm -f $P/s/$st/pid; python3 $D/ptyrun.py $P/s/$st ${CWD:-$P/repo} -- claude --settings '{"remoteControlAtStartup":false}' --model haiku -r $sid "$@"
for i in 1 2 3 4 5 6 7 8 9 10; do sleep 0.2; [ -s $P/s/$st/pid ] && break; done
echo "$st(重开) $(cat $P/s/$st/pid) $sid" | tee -a $P/manifest.txt
