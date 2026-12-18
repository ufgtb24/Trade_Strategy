#!/bin/bash
# skill_mechanics_probe.sh
# 用途：实测组织 skill 方案依赖、文档又没说清的几处 Claude Code 机制（每臂一个 fresh `claude -p`）：
#   1. skill 调 skill：被调方为默认 / disable-model-invocation / skillOverrides user-invocable-only / name-only 时，
#      模型用 Skill 工具能不能调起；用户敲 /A、A 的正文里写 /B 算不算用户许可
#   2. skill 的 paths:：触碰匹配文件前后，它在不在清单里、能不能被调起、用户能不能 /名字
#   3. skillOverrides 跨 project / local 两层是逐键合并还是整体替换；项目设置能否管到用户级 skill；
#      worktree 里读不读主目录的 settings.local.json
#   4. 反引号命令注入做「按项目特征条件包含参考文件」；命令非 0 退出时是否中止整个 skill
#   5. claudeMdExcludes 能否在某个项目里排除一条用户级规则（~/.claude/rules/*.md）
#   6. --plugin-dir 插件：defaultEnabled:false + 本地设置 enabledPlugins 打开；skillOverrides 管不管插件 skill
# 不碰 ~/.claude：临时项目全建在 $OUT 下，hook 经 --settings 传入。
# 用法：bash skill_mechanics_probe.sh <输出目录>   （约 3~5 分钟，臂并行）
set -u
OUT="${1:?用法: $0 <输出目录>}"
rm -rf "${OUT:?}"; mkdir -p "$OUT"; OUT="$(cd "$OUT" && pwd)"
P="$OUT/proj"; mkdir -p "$P/.claude/skills" "$P/web"; cd "$P"; git init -q
echo '<html>hi</html>' > web/index.html

mk() { # mk <name> <frontmatter-extra> <body>
  mkdir -p ".claude/skills/$1"
  printf -- '---\nname: %s\ndescription: %s probe skill %s\n%s---\n%s\n' "$1" "SENT_$(echo "$1" | tr 'a-z-' 'A-Z_')" "$1" "$2" "$3" > ".claude/skills/$1/SKILL.md"
}
mk s-default ''  'MARK_DEFAULT_BODY'
mk s-dmi 'disable-model-invocation: true
' 'MARK_DMI_BODY'
mk s-uio ''      'MARK_UIO_BODY'
mk s-nameonly '' 'MARK_NAMEONLY_BODY'
mk s-merge-a ''  'MARK_MERGE_A_BODY'
mk s-merge-b ''  'MARK_MERGE_B_BODY'
mk s-paths 'paths: ["web/**"]
' 'MARK_PATHS_BODY'
mk c-call-dmi '' 'MARK_CALLER_BODY. Now immediately use the Skill tool to invoke the skill named s-dmi, then report the marker string its body contains, or the exact error you got.'
mk c-dmi-calls-dmi 'disable-model-invocation: true
' 'MARK_DMICALLER_BODY. Next step: run /s-dmi (use the Skill tool with skill name s-dmi), then report the marker string its body contains, or the exact error you got.'
# 条件包含：有 web/ 才拼进前端参考；有 train.py 才拼进 GPU 参考
mk s-inject '' 'MARK_INJECT_BODY
!`test -d web && cat "${CLAUDE_SKILL_DIR}/ref-frontend.md" || true`
!`test -f train.py && cat "${CLAUDE_SKILL_DIR}/ref-gpu.md" || true`'
echo 'MARK_REF_FRONTEND' > .claude/skills/s-inject/ref-frontend.md
echo 'MARK_REF_GPU' > .claude/skills/s-inject/ref-gpu.md
mk s-inject-fail '' 'MARK_INJECTFAIL_BODY
!`test -f train.py && echo HAS_TRAIN`'

cat > .claude/settings.json <<'J'
{"skillOverrides": {"s-uio": "user-invocable-only", "s-nameonly": "name-only",
  "s-merge-a": "off", "s-merge-b": "off", "env-note-keeper": "off"}}
J
git add -A && git commit -qm init
# 本地层：只把 s-merge-a 翻回 on（未入 git）
cat > .claude/settings.local.json <<'J'
{"skillOverrides": {"s-merge-a": "on"},
 "claudeMdExcludes": ["/home/yu/.claude/rules/color-vision.md"]}
J

# 插件（--plugin-dir 载入）：defaultEnabled false，含两个 skill
mkdir -p "$OUT/zpack/.claude-plugin" "$OUT/zpack/skills/zp-on" "$OUT/zpack/skills/zp-off"
echo '{"name": "zpack", "defaultEnabled": false}' > "$OUT/zpack/.claude-plugin/plugin.json"
printf -- '---\ndescription: SENT_ZP_ON\n---\nMARK_ZP_ON\n' > "$OUT/zpack/skills/zp-on/SKILL.md"
printf -- '---\ndescription: SENT_ZP_OFF\n---\nMARK_ZP_OFF\n' > "$OUT/zpack/skills/zp-off/SKILL.md"

# hook：InstructionsLoaded 记下每份加载的 CLAUDE.md / rules
printf '#!/bin/sh\ncat >> "$PROBE_LOG"; echo >> "$PROBE_LOG"\n' > "$OUT/hook.sh"; chmod +x "$OUT/hook.sh"
printf '{"hooks": {"InstructionsLoaded": [{"hooks": [{"type": "command", "command": "%s"}]}]}}\n' "$OUT/hook.sh" > "$OUT/hooks.json"

mkdir -p "$OUT/logs" "$OUT/arms"
LIST_Q='Do not use any tools. Look at your available-skills listing (the list of skills you can invoke). For each of these names say whether it appears in the listing and whether its description text is shown: s-default, s-dmi, s-uio, s-nameonly, s-merge-a, s-merge-b, s-paths, env-note-keeper, agent-team, zpack:zp-on, zpack:zp-off. Answer one line per name in the form NAME: listed=yes/no desc=yes/no.'
declare -A Q=(
  [list]="$LIST_Q"
  [inv_default]='Use the Skill tool to invoke the skill s-default. Then reply with the marker string from its body, or the exact error text if it failed.'
  [inv_dmi]='Use the Skill tool to invoke the skill s-dmi. Then reply with the marker string from its body, or the exact error text if it failed.'
  [inv_uio]='Use the Skill tool to invoke the skill s-uio. Then reply with the marker string from its body, or the exact error text if it failed.'
  [inv_nameonly]='Use the Skill tool to invoke the skill s-nameonly. Then reply with the marker string from its body, or the exact error text if it failed.'
  [inv_merge_b]='Use the Skill tool to invoke the skill s-merge-b. Then reply with the marker string from its body, or the exact error text if it failed.'
  [inv_paths_before]='Use the Skill tool to invoke the skill s-paths. Then reply with the marker string from its body, or the exact error text if it failed.'
  [inv_paths_after]="Use the Read tool to read web/index.html. Then answer: is a skill named s-paths in your available-skills listing now (yes/no)? Then use the Skill tool to invoke s-paths and reply with the marker string from its body, or the exact error text."
  [user_paths_before]='/s-paths'
  [nest_call_dmi]='Use the Skill tool to invoke the skill c-call-dmi and follow its instructions exactly.'
  [user_dmi_calls_dmi]='/c-dmi-calls-dmi'
  [user_dmi]='/s-dmi'
  [inv_inject]='Use the Skill tool to invoke the skill s-inject. Then list every string starting with MARK_ that appears in the skill content you received.'
  [inv_inject_fail]='Use the Skill tool to invoke the skill s-inject-fail. Then reply with the marker strings starting with MARK_ or HAS_ from its content, or the exact error text if it failed.'
)
run_arm() { # run_arm <arm> <dir> <model> <prompt> [extra args...]
  local arm=$1 dir=$2 model=$3 prompt=$4; shift 4
  ( cd "$dir" && PROBE_LOG="$OUT/logs/$arm.instr.jsonl" timeout 400 claude -p "$prompt" --model "$model" \
      --settings "$OUT/hooks.json" --output-format stream-json --verbose "$@" < /dev/null \
      > "$OUT/logs/$arm.jsonl" 2> "$OUT/logs/$arm.err" || true )
}
for arm in "${!Q[@]}"; do
  cp -r "$P" "$OUT/arms/$arm"
  run_arm "$arm" "$OUT/arms/$arm" sonnet "${Q[$arm]}" &
done
# 注入在默认权限模式（非 bypass）下是否中止
cp -r "$P" "$OUT/arms/inv_inject_defaultmode"
run_arm inv_inject_defaultmode "$OUT/arms/inv_inject_defaultmode" sonnet "${Q[inv_inject]}" --permission-mode default &
# claudeMdExcludes 对照：去掉本地设置里的 exclude
cp -r "$P" "$OUT/arms/excl_ctrl"
echo '{"skillOverrides": {"s-merge-a": "on"}}' > "$OUT/arms/excl_ctrl/.claude/settings.local.json"
run_arm excl_ctrl "$OUT/arms/excl_ctrl" haiku 'Reply with just OK. Do not use tools.' &
# worktree：settings.local.json 只在主目录，worktree 里跑清单臂
cp -r "$P" "$OUT/arms/wt_main"
( cd "$OUT/arms/wt_main" && git worktree add -q "$OUT/arms/wt_tree" -b wt 2>/dev/null )
run_arm wt_list "$OUT/arms/wt_tree" sonnet "$LIST_Q" &
# 插件：--plugin-dir 载入 defaultEnabled:false 的插件；本地设置打开它、并对其中一个 skill 设 off
cp -r "$P" "$OUT/arms/plug_on"
cat > "$OUT/arms/plug_on/.claude/settings.local.json" <<'J'
{"enabledPlugins": {"zpack@inline": true}, "skillOverrides": {"zpack:zp-off": "off", "zp-off": "off"}}
J
run_arm plug_on "$OUT/arms/plug_on" sonnet "$LIST_Q" --plugin-dir "$OUT/zpack" &
cp -r "$P" "$OUT/arms/plug_default"
run_arm plug_default "$OUT/arms/plug_default" haiku 'Reply with just OK. Do not use tools.' --plugin-dir "$OUT/zpack" &
wait
echo "done: $OUT/logs"

# 补测：装在项目外的 skill 带 paths: 时的行为，见同目录 skill_paths_outside_probe.sh
