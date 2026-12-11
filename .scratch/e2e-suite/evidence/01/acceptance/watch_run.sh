#!/bin/bash
# 用法: watch_run.sh <日志> -- 在 playwright 跑着时每 2 秒记一次: vite 开发服务(按监听端口找进程号)的端口与工作目录
LOG="$1"
while true; do
  ss -ltnpH 2>/dev/null | awk '{print $4, $6}' | while read addr proc; do
    pid=$(echo "$proc" | grep -o 'pid=[0-9]*' | head -1 | cut -d= -f2)
    [ -z "$pid" ] && continue
    cmd=$(tr '\0' ' ' < /proc/$pid/cmdline 2>/dev/null)
    case "$cmd" in *vite*) echo "$(date +%T) port=${addr##*:} pid=$pid cwd=$(readlink /proc/$pid/cwd) cmd=${cmd:0:120}";; esac
  done >> "$LOG"
  sleep 2
done
