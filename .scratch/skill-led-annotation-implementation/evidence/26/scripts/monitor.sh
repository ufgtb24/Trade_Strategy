#!/bin/sh
# 票 26 监视：等一条新的运行记录（不是彩排那条），每 2 秒记看守进程 / claude 是否还在、所在分组、该分组单元的状态；运行记录不再是 running 时退出
T=/tmp/claude-1000/s/818637966596/scratchpad/t26; F=$T/rounds-standin/_tool_bugs/fix_runs; LOG=$T/real/monitor.log; mkdir -p $T/real
end=$(( $(date +%s) + 1800 ))
while :; do
  R=$(ls $F/*.json 2>/dev/null | grep -v pc-20261215T100157.241Z | head -1); [ -n "$R" ] && break
  [ $(date +%s) -gt $end ] && { echo "等不到新运行记录" >> $LOG; exit 2; }; sleep 1
done
echo "record $R" >> $LOG
while :; do
  eval "$(python3 -c "import json;r=json.load(open('$R'));print(f\"st={r['status']} wp={r.get('pid') or ''} cp={r.get('claude_pid') or ''}\")" 2>/dev/null)"
  wa=$( [ -n "$wp" ] && kill -0 $wp 2>/dev/null && echo up || echo down ); ca=$( [ -n "$cp" ] && kill -0 $cp 2>/dev/null && echo up || echo down )
  cg=$(cat /proc/$wp/cgroup 2>/dev/null | sed 's#.*/##'); [ -n "$cg" ] && SC=$cg
  ss=$( [ -n "$SC" ] && systemctl --user show "$SC" -p ActiveState --value 2>/dev/null )
  echo "$(date -Is) status=$st watcher=$wp:$wa claude=$cp:$ca cgroup=${cg:-?} scope=$SC:$ss" >> $LOG
  [ -n "$st" ] && [ "$st" != running ] && break
  if [ "$wa" = down ] && [ "$ca" = down ] && [ -n "$cp" ]; then dn=$((${dn:-0}+1)); [ $dn -ge 5 ] && { echo "看守进程与 claude 都没了、记录还写 running：判被杀" >> $LOG; exit 4; }; else dn=0; fi
  [ $(date +%s) -gt $end ] && { echo "超时" >> $LOG; exit 3; }
  sleep 2
done
