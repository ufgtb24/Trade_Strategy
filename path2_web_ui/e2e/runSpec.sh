#!/bin/sh
# 跑一个 e2e spec 文件：sh path2_web_ui/e2e/runSpec.sh <文件名，如 feedback.spec.ts>（在哪个目录运行都行）。
# 页面测试清单 .test-suite-e2e 的每个单元都调它（单元由 scripts/e2e_suite_manifest.py 生成）。
# - 前端依赖没装时先装：几个单元同时开跑时，flock 锁住 path2_web_ui 目录，只装一次，别的等它装完。
# - 单进程（--workers=1）：一个文件本来就在一个 worker 里从头跑到尾，写明是为了和清单按每单元几个核装箱对得上。
set -e
cd "$(dirname "$0")/.."
flock . sh -c 'test -d node_modules || npm ci --no-audit --no-fund --loglevel=error'
exec npx --no-install playwright test "e2e/$1" --workers=1
