#!/bin/bash
# 用法: snap.sh <输出前缀> -- 记下验收要比对的状态:worktree 的 git status、主目录 annotations/ 与 outputs/ 的文件清单与修改时间、系统临时目录的顶层清单
P="$1"; W=/home/yu/PycharmProjects/Trade_Strategy-01-isolation; M=/home/yu/PycharmProjects/Trade_Strategy
git -C $W status --porcelain > $P.gitstatus
git -C $W status --porcelain --ignored --untracked-files=all | grep -v ' path2_web_ui/test-results/\| path2_web_ui/node_modules/\|__pycache__/\| \.venv/' > $P.gitstatus-ignored
(cd $M && find -L annotations outputs -printf '%p %s %T@\n' 2>/dev/null | sort) > $P.main-files
stat -c '%n %Y' $M/annotations $M/outputs >> $P.main-files
ls -1A /tmp | sort > $P.tmp-list
