#!/usr/bin/env bash
# 票 02：在票 01 之前的提交（326ab558）上，照老办法复现单进程那遍没过的用例。在本票 worktree 里运行：
#   PT_TICKET=02 bash repro_old.sh <输出目录> <spec 文件名...>
# 两个提交的产品代码（path2_web/、path2_web_ui/src/ 等）完全相同（git diff 326ab558 b06ca865 只动了
# path2_web_ui/e2e/ 与 playwright.config.ts），所以只换回旧的 e2e 目录与配置：
#   1. 把 326ab558 的 path2_web_ui/e2e/ 解到 path2_web_ui/e2e_old/（不入库，跑完删）；
#   2. 老办法 = 执行者当时的变通：单进程、临时端口、不复用开着的前端、系统 Chrome、输出放临时目录。
#      旧 ports.ts 读 configs/path2_web.yaml 的端口（用户标注工具的 5171/8001），这里改成读两个自选的空闲端口
#      （跑前用 ss 核对空着），不改 configs/；配置另写一份 playwright.old.config.ts（不入库，跑完删）；
#   3. 旧的 C 类 spec 不起临时后端、直接打 apiBase：在自选的后端端口上起一个临时后端（e2e/annotationBackend.py，
#      与旧版只差文档字符串；标注目录、扫描输出在临时目录），相当于「旧 spec 对着自己的临时后端」；
#   4. 旧 annotate-rally-random 的看图快照会 find -L annotations（用户的标注目录，经软链）：改成 find 临时后端的
#      标注目录，不去列用户的目录（这一处正是票 01 改过的地方，与要复现的失败无关）；
#   5. 旧 miss-detection 的准备步骤调 path2_web_ui/e2e/fixtures/ 下的夹具脚本（现行版要一个参数）：改成调
#      e2e_old/fixtures/ 里的旧版（同深度，REPO 一样解析到仓库根），stdio 照旧；跑完再把旧版、现行版夹具脚本各直接
#      运行一次，命令与输出末尾写进 fixture.log；
#   6. 跑完按进程号关后端、删临时文件，核对 git status 与跑前一致。
set -u
OUT=$(realpath -m "$1"); shift
HERE=$(cd "$(dirname "$0")" && pwd)
WT=$(git -C "$HERE" rev-parse --show-toplevel)
UI=$WT/path2_web_ui
OLD=326ab558
mkdir -p "$OUT"
free_port() { python3 -c "import socket;s=socket.socket();s.bind(('127.0.0.1',0));print(s.getsockname()[1])"; }
FE=$(free_port); BE=$(free_port)
for p in $FE $BE; do
  if ss -ltn "( sport = :$p )" | grep -q LISTEN || [ "$p" = 5171 ] || [ "$p" = 8001 ]; then echo "端口 $p 不空"; exit 2; fi
done
TMP=$(mktemp -d /tmp/pt02-old-XXXX)
{
  echo "== $(date -Is) commit-under-test $OLD（e2e 与配置），产品代码取自 $(git -C "$WT" rev-parse HEAD)"
  echo "product-code-diff $(git -C "$WT" diff --name-only $OLD HEAD -- . ':!.scratch' ':!path2_web_ui/e2e' ':!path2_web_ui/playwright.config.ts' | wc -l) 个文件"
  echo "ports frontend=$FE backend=$BE（ss 核对空着；不是 5171/8001）"
  echo "git-status-before $(git -C "$WT" status --porcelain -- . ':!.scratch' | sha1sum | cut -c1-12)"
  echo "script-blob $(git -C "$WT" hash-object "$0")（本脚本）；scripts/ 未提交改动 $(git -C "$WT" status --porcelain -- "$HERE" | wc -l) 处"
  echo "specs $*"
} > "$OUT/state.txt"

rm -rf "${UI:?}/e2e_old"; mkdir -p "$UI/e2e_old"
git -C "$WT" archive $OLD path2_web_ui/e2e | tar -x -C "$TMP" && cp -r "$TMP/path2_web_ui/e2e/." "$UI/e2e_old/" && rm -rf "${TMP:?}/path2_web_ui"
cat > "$UI/e2e_old/ports.ts" <<EOF
// 票 02 复现用：旧 ports.ts 读 configs/path2_web.yaml，这里换成自选的空闲端口
export const backendPort = $BE
export const frontendPort = $FE
export const apiBase = \`http://localhost:\${backendPort}\`
export const baseURL = \`http://localhost:\${frontendPort}\`
EOF
mkdir -p "$TMP/ann"
sed -i "s#find -L annotations -type f#find -L $TMP/ann -type f#" "$UI/e2e_old/annotate-rally-random.spec.ts"
sed -i "s#path2_web_ui/e2e/fixtures/#path2_web_ui/e2e_old/fixtures/#" "$UI/e2e_old/miss-detection-walkthrough.spec.ts"
cat > "$UI/playwright.old.config.ts" <<EOF
import { defineConfig } from '@playwright/test'
import { apiBase, baseURL, frontendPort } from './e2e_old/ports'
export default defineConfig({
  testDir: './e2e_old',
  timeout: 600_000,
  outputDir: '$TMP/test-results',
  use: { baseURL, headless: true, channel: 'chrome', launchOptions: { env: { ...process.env, TMPDIR: '$TMP' } } },
  webServer: {
    command: \`npm run dev -- --port \${frontendPort} --strictPort\`,
    url: baseURL,
    reuseExistingServer: false,
    timeout: 60_000,
    env: { VITE_API_BASE: apiBase },
  },
})
EOF

cd "$WT"
setsid uv run python path2_web_ui/e2e/annotationBackend.py $BE "$TMP/ann" e2e > "$OUT/backend.log" 2>&1 &
BPID=$!
for _ in $(seq 100); do curl -s -o /dev/null "http://127.0.0.1:$BE/annotations" && break; sleep 0.2; done
echo "backend pid $BPID（进程组组长）" >> "$OUT/state.txt"

cd "$UI"
args=(); for f in "$@"; do args+=("e2e_old/$f"); done
PT02_TIMING_OUT="$OUT/timing.jsonl" PLAYWRIGHT_JSON_OUTPUT_FILE="$OUT/report.json" \
  npx playwright test -c playwright.old.config.ts "${args[@]}" --workers=1 \
  --reporter="$HERE/timing-reporter.cjs,json,line" > "$OUT/run.log" 2>&1
RC=$?
cd "$WT"
{
  for cmd in "uv run python path2_web_ui/e2e_old/fixtures/build_miss_detection_fixture.py" \
             "uv run python path2_web_ui/e2e/fixtures/build_miss_detection_fixture.py $TMP/fx-outputs"; do
    echo "\$ $cmd"
    $cmd 2>&1 | tail -3
    echo "exit ${PIPESTATUS[0]}"
  done
  echo "\$ ls datasets/"; ls datasets/
} > "$OUT/fixture.log" 2>&1
kill -KILL -- -$BPID 2>/dev/null; sleep 0.5
rm -rf "${UI:?}/e2e_old" "${UI:?}/playwright.old.config.ts" "${TMP:?}"
# 旧 miss-detection 的夹具若写成了，会在仓库 outputs/ 留一份 29991231T235959.json：查一下，有就记下并删掉
LEFT=$(ls "$WT/outputs/path2_web/scans/29991231T235959.json" 2>/dev/null)
{
  echo "exit $RC"
  echo "fixture-left ${LEFT:-none}"
  echo "git-status-after $(git -C "$WT" status --porcelain -- . ':!.scratch' | sha1sum | cut -c1-12)"
  echo "tmp-removed $([ -d "$TMP" ] && echo no || echo yes)"
} >> "$OUT/state.txt"
[ -n "$LEFT" ] && rm -f "${LEFT:?}"
echo "old exit=$RC"
