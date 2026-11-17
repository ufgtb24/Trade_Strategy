#!/usr/bin/env bash
# 票 22 试写:在标注目录的字节拷贝上走一遍 status → plan → write → status(--expect-backfilled),
# 产物进本目录的 dry-run/,拷贝用完删掉。真标注目录只读(cp 与 diff)。
#
#     bash <本文件> <拷贝放哪的临时目录(scratchpad 里)>
#
# 在本票 worktree 里任意位置运行都行:脚本自己找 worktree 根目录,用它的 .venv;真标注目录是 worktree 里的
# annotations 软链(指向主目录 annotations/)。
set -euo pipefail
SCRATCH="${1:?要给拷贝放哪的临时目录}"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(git -C "$HERE" rev-parse --show-toplevel)"
E=.scratch/annotation-path2-implementation/evidence/22
COPY="$SCRATCH/ann_copy"
cd "$ROOT"
rm -rf "${COPY:?}"
cp -a "$(readlink -f annotations)" "$COPY"
diff -rq annotations/ "$COPY"
mkdir -p "$E/dry-run"
export PT_TICKET=22
.venv/bin/python "$E/backfill_reference.py" status --annotation-dir "$COPY" --out "$E/dry-run/status_before.json" \
    > /dev/null 2>&1
.venv/bin/python "$E/backfill_reference.py" plan --annotation-dir "$COPY" --out-dir "$E/dry-run" > /dev/null
H=$(python3 -c "import json, sys; print(json.load(open(sys.argv[1]))['ops_sha256'])" "$E/dry-run/plan.json")
.venv/bin/python "$E/backfill_reference.py" write --annotation-dir "$COPY" --out-dir "$E/dry-run" \
    --expect-ops-sha256 "$H" > /dev/null
.venv/bin/python "$E/backfill_reference.py" status --annotation-dir "$COPY" --out "$E/dry-run/status_after.json" \
    --expect-backfilled > /dev/null 2>&1
rm -rf "${COPY:?}"
echo "dry-run ok: ops_sha256=$H"
