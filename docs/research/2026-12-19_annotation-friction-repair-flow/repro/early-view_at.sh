#!/bin/bash
# at.sh '2026-12-12 05:00' 文件 → 那一刻本机 annotation-path2 实际停在的提交(引用日志)里的版本
cd /home/yu/PycharmProjects/Trade_Strategy
rev=$(git rev-parse "annotation-path2@{$1}")
echo "REV $(git log -1 --format='%h %cd' --date=format-local:'%m-%d %H:%M' $rev)" >&2
[ -n "$2" ] && git show "$rev:$2"
