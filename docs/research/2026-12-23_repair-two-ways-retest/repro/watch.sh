#!/bin/bash
# watch.sh <组> [最多分钟]:等到这组跑完、或 8 分钟没有任何动静、或到时限,打印近况
W=/home/yu/.cache/repair-two-ways; g=$1; end=$(( $(date +%s) + ${2:-60}*60 ))
while [ $(date +%s) -lt $end ]; do
  n=0; q=0; for f in $W/log/$g-[0-9].txt; do n=$((n+1)); [ $(( $(date +%s) - $(stat -c %Y $f) )) -gt 1500 ] && q=$((q+1)); done
  [ $q = $n ] && { echo "25 分钟没动静"; break; }
  grep -q '对话退出' $W/log/$g-[0-9].txt && { echo "有对话退出"; break; }
  sleep 10
done
date +%T; cat $W/$g/done.json 2>/dev/null; echo; for f in $W/log/$g-[0-9].txt; do echo "== $f"; grep -v "系统\|  帮手" $f | tail -6 | cut -c1-500; done; tail -3 $W/log/$g.load
