#!/bin/bash
# skill_mechanics_probe3.sh —— 第三批补测（依赖 skill_mechanics_probe.sh 建好的 <输出目录>/proj）
#  a. 用户在自己的消息里写了 /s-dmi（不在开头）时，模型能否调起仅手动 skill
#  b. 用户敲 `/c-call-dmi /s-dmi`（被调方名字作为参数出现在用户消息里），c-call-dmi 正文让模型调 s-dmi
#  c. --add-dir 挂一个项目外目录，其 skill 带 paths:，碰文件前后能否调（区分「插件不认」与「项目外都不认」）
#  d. 项目外 skill 的反引号注入 cat 自己目录下的文件，在默认权限模式下是否中止
# 用法：bash skill_mechanics_probe3.sh <skill_mechanics_probe.sh 的输出目录>
set -u
OUT="$(cd "${1:?}" && pwd)"; P="$OUT/proj"; L="$OUT/logs3"; rm -rf "${L:?}" "$OUT/arms3" "$OUT/extdir"; mkdir -p "$L" "$OUT/arms3"
mkdir -p "$OUT/extdir/.claude/skills/za-paths" "$OUT/extdir/.claude/skills/za-inject"
printf -- '---\nname: za-paths\ndescription: SENT_ZA_PATHS\npaths: ["web/**"]\n---\nMARK_ZA_PATHS\n' > "$OUT/extdir/.claude/skills/za-paths/SKILL.md"
printf -- '---\nname: za-inject\ndescription: SENT_ZA_INJECT\n---\nMARK_ZA_INJECT\n!`cat "${CLAUDE_SKILL_DIR}/ref.md" || true`\n' > "$OUT/extdir/.claude/skills/za-inject/SKILL.md"
echo MARK_ZA_REF > "$OUT/extdir/.claude/skills/za-inject/ref.md"
run() { local arm=$1 prompt=$2; shift 2; cp -r "$P" "$OUT/arms3/$arm"
  ( cd "$OUT/arms3/$arm" && timeout 400 claude -p "$prompt" --model sonnet --output-format stream-json --verbose "$@" < /dev/null > "$L/$arm.jsonl" 2> "$L/$arm.err" || true ) & }
run user_text_names_dmi 'go ahead and /s-dmi then reply with the marker string from its body, or the exact error text.'
run user_caller_then_dmi '/c-call-dmi /s-dmi'
run add_paths_before 'Use the Skill tool to invoke the skill za-paths. Reply with the marker string from its body, or the exact error text.' --add-dir "$OUT/extdir"
run add_paths_after 'Use the Read tool to read web/index.html. Then use the Skill tool to invoke the skill za-paths. Reply with the marker string from its body, or the exact error text.' --add-dir "$OUT/extdir"
run add_inject_default 'Use the Skill tool to invoke the skill za-inject. List every string starting with MARK_ in the content you received, or the exact error text.' --add-dir "$OUT/extdir" --permission-mode default
wait; echo "done: $L"

# e. 注入命令 cat 一个「工作目录之外、也没 --add-dir」的文件，default 与 bypassPermissions 两种权限模式各一臂
#    （代替「用户级 skill 读自己目录里的参考文件」的情形；结果在 <输出目录>/logs4）
L4="$OUT/logs4"; rm -rf "${L4:?}" "$OUT/arms4"; mkdir -p "$L4" "$OUT/arms4"; cp -r "$P" "$OUT/arms4/catout"
mkdir -p "$OUT/arms4/catout/.claude/skills/s-catout"
printf -- '---\nname: s-catout\ndescription: SENT_S_CATOUT\n---\nMARK_CATOUT_BODY\n!`cat "%s/extdir/.claude/skills/za-inject/ref.md" || true`\n' "$OUT" > "$OUT/arms4/catout/.claude/skills/s-catout/SKILL.md"
for mode in default bypassPermissions; do
  ( cd "$OUT/arms4/catout" && timeout 300 claude -p 'Use the Skill tool to invoke the skill s-catout. List every string starting with MARK_ in the content you received, or the exact error text.' \
      --model sonnet --permission-mode $mode --output-format stream-json --verbose < /dev/null > "$L4/catout_$mode.jsonl" 2> "$L4/catout_$mode.err" || true ) &
done
wait; echo "done: $L4"
