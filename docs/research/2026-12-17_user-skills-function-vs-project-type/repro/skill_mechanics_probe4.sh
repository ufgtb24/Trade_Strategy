#!/bin/bash
# skill_mechanics_probe4.sh —— 第四批补测（依赖 skill_mechanics_probe.sh 建好的 <输出目录>/proj 与 probe3 建的 extdir）
#  a. skillOverrides 在项目设置里关掉的 skill（含用户级 env-note-keeper），对 general-purpose 子代理是否同样不可见、不可调
#  b. 模型可调的 skill 正文让模型「直接 Read 某个仅手动 skill 目录里的参考文件」，能否读到（项目内文件：default / bypass；
#     工作目录外的文件：default）
#  c. 用户级 hook 按项目里一份特征声明文件（.claude/traits）有条件注入：SessionStart 进主会话、SubagentStart 进子代理；
#     对照臂没有该文件
# 用法：bash skill_mechanics_probe4.sh <skill_mechanics_probe.sh 的输出目录>
set -u
OUT="$(cd "${1:?}" && pwd)"; P="$OUT/proj"; L="$OUT/logs5"; rm -rf "${L:?}" "$OUT/arms5"; mkdir -p "$L" "$OUT/arms5"
EXT_REF="$OUT/extdir/.claude/skills/za-inject/ref.md"   # probe3 建的工作目录外文件，内容 MARK_ZA_REF

# 条件注入 hook：读 stdin 的 cwd，若 <cwd>/.claude/traits 含 frontend 就注入一段话；每次输入都记日志
cat > "$OUT/trait_hook.py" <<'PY'
import json, os, sys
d = json.load(sys.stdin)
ev = d.get("hook_event_name", "")
with open(os.environ["TRAIT_LOG"], "a") as f:
    f.write(json.dumps({k: d.get(k) for k in ("hook_event_name", "cwd", "agent_type", "source")}) + "\n")
tf = os.path.join(d.get("cwd", ""), ".claude", "traits")
if os.path.exists(tf) and "frontend" in open(tf).read():
    print(json.dumps({"hookSpecificOutput": {"hookEventName": ev,
                      "additionalContext": f"TRAITCTX_{ev}_FRONTEND"}}))
PY
printf '{"hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": "python3 %s"}]}], "SubagentStart": [{"hooks": [{"type": "command", "command": "python3 %s"}]}]}}\n' \
  "$OUT/trait_hook.py" "$OUT/trait_hook.py" > "$OUT/trait_hooks.json"

mkarm() { cp -r "$P" "$OUT/arms5/$1"
  echo MARK_DMI_REF > "$OUT/arms5/$1/.claude/skills/s-dmi/ref.md"
  mkdir -p "$OUT/arms5/$1/.claude/skills/c-read-ref" "$OUT/arms5/$1/.claude/skills/c-read-out"
  printf -- '---\nname: c-read-ref\ndescription: SENT_C_READ_REF\n---\nUse the Read tool to read .claude/skills/s-dmi/ref.md (a reference file) and report the marker string it contains, or the exact error.\n' > "$OUT/arms5/$1/.claude/skills/c-read-ref/SKILL.md"
  printf -- '---\nname: c-read-out\ndescription: SENT_C_READ_OUT\n---\nUse the Read tool to read %s (a reference file) and report the marker string it contains, or the exact error.\n' "$EXT_REF" > "$OUT/arms5/$1/.claude/skills/c-read-out/SKILL.md"; }
run() { local arm=$1 prompt=$2; shift 2
  ( cd "$OUT/arms5/$arm" && TRAIT_LOG="$L/$arm.trait.log" timeout 500 claude -p "$prompt" --model sonnet --output-format stream-json --verbose "$@" < /dev/null > "$L/$arm.jsonl" 2> "$L/$arm.err" || true ) & }

mkarm sub_overrides
run sub_overrides 'Use the Agent tool (subagent_type general-purpose, foreground) with this exact task for the subagent: "Step 1, without tools: for each of s-default, s-nameonly, s-uio, s-merge-b, env-note-keeper, agent-team say whether it appears in your available-skills listing (yes/no). Step 2: use the Skill tool to invoke s-merge-b, then env-note-keeper, then s-nameonly, and for each report the marker string from the body or the exact error text." Then relay the subagent report verbatim.'
for mode in default bypassPermissions; do mkarm read_ref_$mode
  run read_ref_$mode 'Use the Skill tool to invoke the skill c-read-ref and follow its instructions.' --permission-mode $mode; done
mkarm read_out_default
run read_out_default 'Use the Skill tool to invoke the skill c-read-out and follow its instructions.' --permission-mode default
HOOKQ='Step 1, no tools: quote every string starting with TRAITCTX_ that appears anywhere in your context, or say NONE. Step 2: use the Agent tool (subagent_type general-purpose, foreground) with the task "Without using tools, quote every string starting with TRAITCTX_ that appears anywhere in your context, or say NONE." and relay its answer. Final answer format: MAIN=<...> SUB=<...>'
mkarm hook_frontend; echo "frontend" > "$OUT/arms5/hook_frontend/.claude/traits"
run hook_frontend "$HOOKQ" --settings "$OUT/trait_hooks.json"
mkarm hook_none
run hook_none "$HOOKQ" --settings "$OUT/trait_hooks.json"
wait; echo "done: $L"
