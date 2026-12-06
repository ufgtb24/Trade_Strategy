#!/usr/bin/env bash
# 票 01 的定位脚本：把各范围里和「原子 / 特征」有关的命中行带行号落盘，供逐处打开核对。
# 只读；在仓库根目录运行：bash .scratch/feature-unification/scripts/01-grep-hits.sh
set -euo pipefail
OUT=.scratch/feature-unification/scripts
PAT='atom|原子|feature|特征|find_names|findNames|attrs|flags|places|locate|rename|to text|toText|body|sharedLine|共享'
{
  echo "# commit: $(git rev-parse --short HEAD)"
  echo "# pattern: $PAT"
  echo "## 1a 前端（非测试）"
  grep -rInEi "$PAT" path2_web_ui/src --include=*.ts --include=*.vue --exclude=*.test.ts --exclude=*.spec.ts || true
} > "$OUT/01-hits-ui.txt"
{
  echo "# commit: $(git rev-parse --short HEAD)"
  echo "## 1b 后端 path2_web（非测试）"
  grep -rInEi "$PAT" path2_web --include=*.py || true
} > "$OUT/01-hits-backend.txt"
{
  echo "# commit: $(git rev-parse --short HEAD)"
  echo "## 3 会话侧 .claude/skills/annotation-round"
  grep -rInEi "$PAT" .claude/skills/annotation-round || true
} > "$OUT/01-hits-skill.txt"
{
  echo "# commit: $(git rev-parse --short HEAD)"
  echo "## 2/4 path2_apps/*/mapping.yaml"
  grep -nEi "$PAT" path2_apps/*/mapping.yaml || true
} > "$OUT/01-hits-mapping.txt"
{
  echo "# 每个文件的命中行数"
  for f in "$OUT"/01-hits-*.txt; do
    echo "## $f"
    grep -vE '^#' "$f" | cut -d: -f1 | sort | uniq -c | sort -rn
  done
} > "$OUT/01-hits-per-file.txt"
wc -lc "$OUT"/01-hits-*.txt
