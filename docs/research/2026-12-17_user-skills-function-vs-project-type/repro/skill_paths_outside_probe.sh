#!/bin/bash
# skill_paths_outside_probe.sh
# 用途：补测装在项目外的 skill（这里用 --plugin-dir 插件代替用户级目录，避免改 ~/.claude）带 paths: 时，
#       是否按「会话工作目录下的文件」激活：触碰 web/** 之前不出现、之后出现。
# 用法：bash skill_paths_outside_probe.sh <输出目录>
set -u
OUT="${1:?}"; rm -rf "${OUT:?}"; mkdir -p "$OUT"; OUT="$(cd "$OUT" && pwd)"
mkdir -p "$OUT/zp2/.claude-plugin" "$OUT/zp2/skills/zp-paths" "$OUT/proj/web" "$OUT/logs"
echo '{"name": "zp2"}' > "$OUT/zp2/.claude-plugin/plugin.json"
printf -- '---\ndescription: SENT_ZP_PATHS\npaths: ["web/**"]\n---\nMARK_ZP_PATHS\n' > "$OUT/zp2/skills/zp-paths/SKILL.md"
( cd "$OUT/proj" && git init -q && echo '<html/>' > web/index.html && git add -A && git commit -qm i )
for arm in before after; do
  if [ $arm = before ]; then q='Use the Skill tool to invoke the skill zp2:zp-paths. Reply with the marker string from its body, or the exact error text.'
  else q='Use the Read tool to read web/index.html. Then use the Skill tool to invoke the skill zp2:zp-paths. Reply with the marker string from its body, or the exact error text.'; fi
  ( cd "$OUT/proj" && timeout 300 claude -p "$q" --model sonnet --plugin-dir "$OUT/zp2" --output-format stream-json --verbose < /dev/null > "$OUT/logs/$arm.jsonl" 2>"$OUT/logs/$arm.err" || true ) &
done
wait; echo "done: $OUT/logs"
