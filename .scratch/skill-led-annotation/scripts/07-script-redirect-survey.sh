#!/usr/bin/env bash
# 07 票：只读盘点 annotation-round 各脚本能不能把「标注目录 / 轮次目录 / mapping / app 包」指到别处。
# 只 grep 源码，不运行任何脚本。用法：bash 07-script-redirect-survey.sh <仓库根>
set -u
ROOT="${1:?仓库根}"
cd "$ROOT" || exit 1
for f in .claude/skills/annotation-round/scripts/*.py; do
  n=$(basename "$f")
  ad=$(grep -c -- '--annotation-dir' "$f")
  rd=$(grep -c -- '--rounds-dir' "$f")
  mp=$(grep -c -- '"--mapping"' "$f")
  ap=$(grep -c -- '--apps-pkg' "$f")
  lc=$(grep -c 'load_config()' "$f")
  wr=$(grep -c -E 'write_batch|append_batch|save_batch|--write' "$f")
  printf '%-28s annotation-dir=%s rounds-dir=%s mapping=%s apps-pkg=%s load_config()=%s 写标注入口=%s\n' "$n" "$ad" "$rd" "$mp" "$ap" "$lc" "$wr"
done
echo
echo "# 会话侧库函数里缺省读 configs/path2_web.yaml 的地方（cfg=None 时 load_config()）"
grep -n -E 'load_config\(\) if cfg is None|cfg if cfg is not None else load_config\(\)' path2_web/annotation/*.py .claude/skills/annotation-round/scripts/*.py
echo
echo "# 后端：create_app 的 config_override / config_path；e2e 临时后端的拦截"
grep -n -E 'def create_app|config_override' path2_web/app.py | head -5
grep -n -E 'adir == real|real in adir.parents' path2_web_ui/e2e/annotationBackend.py
echo
echo "# worktree 准备清单里链到主目录的路径"
grep -E '^(link|require|run) ' .worktree-prep
