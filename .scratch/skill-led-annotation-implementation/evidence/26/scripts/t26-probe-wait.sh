#!/bin/sh
# 票 26 占位：第 $1 段等待。T26_WAITS（缺省 4）段以内等 60 秒，之外立即返回；都往 t26-probe.txt 记一行。
k=$1; n=${T26_WAITS:-4}
if [ "$k" -le "$n" ]; then timeout 60 tail -f /dev/null; fi
echo "wait $k/$n $(date -Is)" >> t26-probe.txt
