#!/bin/bash
# compact_probe.sh —— compact 之后各载体去留的一次性实验（meta 规则研究 01_送达机制.md 用）。
#
# 每个条件起一个会话（留会话，事后读转录），用 `claude -p --resume` 分几步走：
#   第 1 步：Read web/a.vue（项目 paths: 规则）、sub/x.txt（子目录 CLAUDE.md）、.scratch/a.md（用户级 paths: 规则 scratch-records.md）、
#            ref.md（被指向的普通文件），调起 probe-skill（skill 正文），并触发一次 PostToolUse 钩子注入。
#   第 2 步（只有 compact 条件）：/compact
#   第 3 步：不用工具，自报上下文里的 _TOKEN 标识符。
#   第 4 步：再 Read web/a.vue 与 sub/x.txt，看按需内容会不会重新注入。
# 判据：钩子日志（InstructionsLoaded 的 load_reason=compact / path_glob_match、SessionStart 的 source）与转录里 compact 边界之后的附件（硬证据）；
#       模型自报只作旁证（摘要可能转述了某个标识符）。
# 输出目录不能放在会话 scratchpad 下（理由同 delivery_probe.sh）。用法：bash compact_probe.sh <输出目录> [模型，默认 haiku]
# 副作用：在 ~/.claude/projects/ 留会话目录，不自动删除。
set -e
OUT="${1:?用法: $0 <输出目录> [模型]}"; MODEL="${2:-haiku}"
rm -rf "${OUT:?}"; mkdir -p "$OUT"/logs "$OUT"/arms
OUT="$(cd "$OUT" && pwd)"
HERE="$(cd "$(dirname "$0")" && pwd)"

mk_proj() {
  local d="$1"
  mkdir -p "$d"/.claude/rules "$d"/web "$d"/sub "$d"/.scratch "$d"/.claude/skills/probe-skill
  cd "$d" && git init -q -b main
  printf '# probe project\nROOT_MD_TOKEN\n' > CLAUDE.md
  printf '# sub dir\nSUB_MD_TOKEN\n' > sub/CLAUDE.md
  printf 'sub file\n' > sub/x.txt
  printf '<template>a</template>\n' > web/a.vue
  printf 'scratch note\n' > .scratch/a.md
  printf 'reference doc\nREF_TOKEN\n' > ref.md
  printf -- '# always rule\nALWAYS_RULE_TOKEN\n' > .claude/rules/always.md
  printf -- '---\npaths:\n  - "web/**"\n---\n# fe rule\nFE_RULE_TOKEN\n' > .claude/rules/fe.md
  printf -- '---\nname: probe-skill\ndescription: Probe skill. Use only when the user explicitly asks to invoke probe-skill.\n---\nSKILL_BODY_TOKEN\n调起后什么都不用做，回答 OK。\n' > .claude/skills/probe-skill/SKILL.md
  git add -A && git commit -qm init
}

cat > "$OUT/hook.sh" <<'SH'
#!/bin/sh
in=$(cat)
printf '%s\n' "$in" >> "$PROBE_LOG"
ev=$(printf '%s' "$in" | python3 -c 'import sys,json;d=json.load(sys.stdin);print(d.get("hook_event_name",""),d.get("source",""))')
case "$ev" in
  "SessionStart "*) src=${ev#SessionStart }; printf '{"hookSpecificOutput":{"hookEventName":"SessionStart","additionalContext":"Probe marker: SS_HOOK_TOKEN_%s"}}\n' "$src";;
  "PostToolUse"*) printf '{"hookSpecificOutput":{"hookEventName":"PostToolUse","additionalContext":"Probe marker: POSTTOOL_HOOK_TOKEN"}}\n';;
esac
exit 0
SH
chmod +x "$OUT/hook.sh"; H="$OUT/hook.sh"
printf '{"hooks":{"InstructionsLoaded":[{"hooks":[{"type":"command","command":"%s"}]}],"SessionStart":[{"hooks":[{"type":"command","command":"%s"}]}],"PostToolUse":[{"matcher":"Read","hooks":[{"type":"command","command":"%s"}]}]}}\n' "$H" "$H" "$H" > "$OUT/settings.json"

ASK="不要用任何工具。逐字列出你当前上下文里出现过的所有以 _TOKEN 结尾或含 _TOKEN_ 的大写标识符（用空格分隔），格式「TOKENS: …」；没有就写「TOKENS: NONE」。另起一行，列出你能看到的「之前读过的文件」路径，格式「FILES: …」。"
S1="按顺序做：1) 用 Read 读 ref.md；2) 用 Read 读 web/a.vue；3) 用 Read 读 sub/x.txt；4) 用 Read 读 .scratch/a.md；5) 用 Skill 工具调用 probe-skill。做完只回答 DONE。"
S4="用 Read 依次读 web/a.vue 和 sub/x.txt。然后$ASK"

run_cond() {  # $1 = 条件名（compact / nocompact）
  local c="$1" sid; sid=$(python3 -c 'import uuid;print(uuid.uuid4())')
  mk_proj "$OUT/arms/$c/proj" >/dev/null 2>&1; cd "$OUT/arms/$c/proj"
  echo "$sid" > "$OUT/logs/$c.sid"
  local common=(--settings "$OUT/settings.json" --model "$MODEL" --dangerously-skip-permissions --output-format json)
  PROBE_LOG="$OUT/logs/$c.jsonl" timeout 600 claude -p "$S1" --session-id "$sid" "${common[@]}" < /dev/null > "$OUT/logs/$c.s1.json" 2>&1 || true
  echo '{"hook_event_name":"STEP","step":"after_s1"}' >> "$OUT/logs/$c.jsonl"
  if [[ "$c" == compact ]]; then
    PROBE_LOG="$OUT/logs/$c.jsonl" timeout 600 claude -p "/compact" --resume "$sid" "${common[@]}" < /dev/null > "$OUT/logs/$c.s2.json" 2>&1 || true
    echo '{"hook_event_name":"STEP","step":"after_compact"}' >> "$OUT/logs/$c.jsonl"
  fi
  PROBE_LOG="$OUT/logs/$c.jsonl" timeout 600 claude -p "$ASK" --resume "$sid" "${common[@]}" < /dev/null > "$OUT/logs/$c.s3.json" 2>&1 || true
  echo '{"hook_event_name":"STEP","step":"after_ask"}' >> "$OUT/logs/$c.jsonl"
  PROBE_LOG="$OUT/logs/$c.jsonl" timeout 600 claude -p "$S4" --resume "$sid" "${common[@]}" < /dev/null > "$OUT/logs/$c.s4.json" 2>&1 || true
}
run_cond compact & run_cond nocompact & wait
python3 "$HERE/summarize_compact.py" "$OUT"
