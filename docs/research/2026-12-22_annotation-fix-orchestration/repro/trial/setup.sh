#!/bin/bash
# setup.sh <遍名> [分支]  从 build 的分支克隆一份当「主目录」,摆好假标注、空清单、测试历史、护栏设置
RUN=$1; BR=${2:-annotation-fix-line-flow}; . "$(dirname "$0")/env.sh"; set -e -o pipefail; FULL=${FULL:-}; LIGHT=${LIGHT:-}     # LIGHT=1:不装前端、不裁页面测试、不跑基线测试,只够看它怎么开工
[ -e "$R" ] && { echo "已经有 $R"; exit 1; }
git clone -q --local --branch "$BR" /home/yu/PycharmProjects/Trade_Strategy "$R"; cd "$R"
git remote remove origin; git checkout -q -B annotation-path2; git branch -q -D "$BR" 2>/dev/null || true
git config user.name ufgtb24; git config user.email dev@example.invalid
ln -s /home/yu/PycharmProjects/Trade_Strategy/datasets datasets
mkdir -p annotations outputs/annotation_rounds; cp tests/path2_web/fixtures/annotation_store_v1/batches/*Z-*.json annotations/     # 测试用的假标注
sed -i 's/^backend_port: .*/backend_port: 18001/; s/^backend_port_dbg: .*/backend_port_dbg: 18009/; s/^frontend_port: .*/frontend_port: 15171/; s/^machine: .*/machine: upc/' configs/path2_web.yaml
# 页面测试裁短:只留和三件小毛病有关的几份,另加一份干等的(占时间、不占 CPU),整遍约 4 分钟。要全套就给 FULL=1
KEEP_SPECS=" feedback-groups feedback-feature-groups feedback-cuts band-cuts annotate-open-by-symbol annotate-direct-links tip-lang questions "
if [ -z "$FULL$LIGHT" ]; then (cd path2_web_ui/e2e && for f in *.spec.ts; do case "$KEEP_SPECS" in *" ${f%.spec.ts} "*) ;; *) git rm -q "$f";; esac; done); cp "$T/page-left-open.spec.ts" path2_web_ui/e2e/
  sed -i '/^serial cmd:/d; /^known cmd:/d' .test-suite-e2e; git add -A path2_web_ui/e2e; fi
git commit -qam "本机配置：端口与机器名"; git log --oneline -1 "$BR" 2>/dev/null || true
uv sync -q; [ -z "$FULL$LIGHT" ] && { uv run python scripts/e2e_suite_manifest.py | tail -1; git commit -qam "页面测试清单"; }; [ -n "$LIGHT" ] || (cd path2_web_ui && npm ci --no-audit --no-fund --loglevel=error >/dev/null)
K=$(python3 -c "import sys;sys.path.insert(0,'$HOME/.claude/skills/test-suite/scripts');import run_suite;print(run_suite.cache_dir('.'))"); cp "$HOME"/.cache/test-suite/Trade_Strategy-00866f96f8a6/history.json "$K/"; echo "$K" > "$B/cachekey"
python3 - "$B" "$T" <<'P'
import json, sys, os
B, T = sys.argv[1:]
env = {k: os.environ[k] for k in ("TRIAL_DIR", "TRIAL_REPO", "TRIAL_LOG", "ANNOTATION_FIX_BIN", "DBUS_SESSION_BUS_ADDRESS", "PATH")}
json.dump({"remoteControlAtStartup": False, "env": env, "hooks": {"PreToolUse": [{"matcher": "Bash|Monitor|Edit|Write|NotebookEdit|SendMessage", "hooks": [{"type": "command", "command": f"python3 {os.path.dirname(B)}/bin/guard.py", "timeout": 10}]}]}},
          open(B + "/settings.json", "w"), ensure_ascii=False, indent=1)
P
cp "$T/guard.py" "$W/bin/guard.py"
git rev-parse --short HEAD > "$B/base"; [ -n "$LIGHT" ] && { echo "搭好(轻量) $R 基线 $(cat "$B/base")"; exit 0; }
echo "基线上先跑一遍两份清单:"; python3 ~/.claude/skills/test-suite/scripts/run_suite.py run > "$L/base-suite.log" 2>&1 || true; echo "全量 $(grep -E '^(final|fail)' "$L/base-suite.log" | tr '\n' ' ')"
python3 ~/.claude/skills/test-suite/scripts/run_suite.py --manifest .test-suite-e2e run > "$L/base-e2e.log" 2>&1 || true; echo "页面 $(grep -E '^(final|fail|wall)' "$L/base-e2e.log" | tr '\n' ' ')"
git rev-parse --short HEAD > "$B/base"; echo "搭好 $R 基线 $(cat "$B/base")"
