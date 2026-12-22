#!/bin/bash
# go.sh <遍名(r1、r2,可带后缀)>  摆清单、起窗口、放驱动。先 setup.sh,并跑过 prove.sh
RUN=$1; . "$(dirname "$0")/env.sh"; [ -f "$L/proved" ] || { echo "还没证明调到的是假命令:先跑 prove.sh $RUN"; exit 1; }
[ -e "$L/said.log" ] && { echo "这遍跑过了"; exit 1; }
IDS=$(cd "$R" && python3 "$T/seed.py" "$RUN") || exit 1; SID=$(python3 -c "import uuid;print(uuid.uuid4())"); echo "$SID" > "$B/win.sid"; echo "$IDS" > "$B/ids"; date -u +%FT%TZ > "$B/t0"
"$T/pty.sh" "$RUN" win "${MODEL:-opus}" "$SID" "试跑-$RUN" "/annotation-fix $IDS"
sleep 8; printf '\033[B' > "$B/s/win/in"; sleep 0.5; printf '\r' > "$B/s/win/in"      # 「信任这个目录吗」:prove.sh 已经信任过时这两下落在空输入框里,无害
[ -n "$NODRIVE" ] && exit 0      # 只看它怎么开工(q1、q2):没有扮用户的驱动
setsid nohup python3 "$T/drive.py" "$RUN" "$SID" $IDS > "$L/drive.out" 2>&1 &
sleep 2; echo "drive $(cat "$B/drive.pid")" | tee -a "$B/pids"
