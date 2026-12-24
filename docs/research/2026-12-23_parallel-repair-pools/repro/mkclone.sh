#!/bin/bash
# mkclone.sh <目录名> <提交>   只取到那个提交为止的历史(之后的提交一个对象都不带),去掉研究目录,摆假标注,换端口
. "$(dirname "$0")/env.sh"; set -e; D=$W/$1/Trade_Strategy; [ -e "$D" ] && { echo "已有 $D"; exit 1; }
mkdir -p "$D"; cd "$D"; git init -q -b annotation-path2; SHA=$(git -C "$MAIN" rev-parse "$2")
git fetch -q --no-tags "$MAIN" "$SHA"; git reset -q --hard FETCH_HEAD; rm -f .git/FETCH_HEAD
git config user.name ufgtb24; git config user.email dev@example.invalid; git config gc.auto 0
git rm -rq docs/research; ln -s "$MAIN/datasets" datasets
mkdir -p annotations outputs/annotation_rounds; cp tests/path2_web/fixtures/annotation_store_v1/batches/*Z-*.json annotations/ 2>/dev/null || true
sed -i 's/^backend_port: .*/backend_port: 18001/; s/^backend_port_dbg: .*/backend_port_dbg: 18009/; s/^frontend_port: .*/frontend_port: 15171/' configs/path2_web.yaml
git commit -qam "本机配置"; git rev-parse HEAD > "$W/$1/base"
git cat-file -e 94b1d565 2>/dev/null && { echo "漏了:克隆里有后来的提交"; exit 1; }
python3 - "$W/$1/settings.json" <<'P'
import json,os,sys
env={k:os.environ[k] for k in("TRIAL_DIR","TRIAL_LOG","ANNOTATION_FIX_BIN","DBUS_SESSION_BUS_ADDRESS")}
g=os.path.join(os.environ["TRIAL_DIR"],"guard.py")
json.dump({"remoteControlAtStartup":False,"autoMemoryEnabled":False,"env":env,"hooks":{"PreToolUse":[{"matcher":"Bash|Monitor|Read|Grep|Glob|Edit|Write|NotebookEdit|SendMessage","hooks":[{"type":"command","command":f"python3 {g}","timeout":10}]}]}},open(sys.argv[1],"w"),ensure_ascii=False,indent=1)
P
cp "$RP/guard.py" "$W/guard.py"; echo "搭好 $D @ $(git log -1 --format=%h HEAD~1)"
