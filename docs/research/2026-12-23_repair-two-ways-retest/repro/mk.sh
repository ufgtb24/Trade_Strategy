#!/bin/bash
# mk.sh <组名> <副本>:单独一份仓库,历史停在这几件修好之前,再加一笔快照;答案(后来的提交)一个对象都不带
set -e; W=/home/yu/.cache/repair-two-ways; MAIN=/home/yu/PycharmProjects/Trade_Strategy; D=$W/$1/Trade_Strategy
mkdir -p $D; cd $D; git init -q -b annotation-path2; OLD=$(git -C $MAIN rev-parse f1338edb^)
git fetch -q --no-tags $MAIN $OLD; git reset -q --hard FETCH_HEAD; rm -f .git/FETCH_HEAD
git config user.name ufgtb24; git config user.email dev@example.invalid; git config gc.auto 0
git rm -rq . ; git -C $MAIN archive $(git -C $W/$2 rev-parse HEAD) | tar x -C $D; rm -rf docs/research; mkdir -p annotations outputs/annotation_rounds
ln -s $MAIN/datasets datasets; cp tests/path2_web/fixtures/annotation_store_v1/batches/*Z-*.json annotations/ 2>/dev/null || true
sed -i "s/^backend_port: .*/backend_port: $3/; s/^backend_port_dbg: .*/backend_port_dbg: $(($3+8))/; s/^frontend_port: .*/frontend_port: $(($3+100))/" configs/path2_web.yaml
sed -i "s/^LIMIT = 62166/LIMIT = 62400/" .claude/skills/annotation-fix/scripts/rules.py
git add -A; git commit -qm "到 2026-12-23 为止的改动"; git rev-parse HEAD > $W/$1/base
uv sync -q; (cd path2_web_ui && npm ci --no-audit --no-fund --loglevel=error >/dev/null)
git status --short | head -3; echo "$1 $(git log --oneline -1)"
