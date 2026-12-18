#!/bin/bash
# critic 一次性实验：会话中途改了常驻内容（项目 CLAUDE.md、不带 paths 的项目规则、SKILL.md），
# 之后由这个会话派出的子代理收到的是改前还是改后的版本；主会话自己、Skill 调起的正文又是哪一版。
#
# 臂：
#   ctrl  不改，直接派子代理自报（对照：子代理确实收到项目 CLAUDE.md 和规则）
#   bash  先跑一个没有输出的脚本把三处记号换成随机串（模拟会话外的改动：另一个会话、git 合并、用户在编辑器里改），
#         再让主会话自报、派子代理自报、调 skill；随机串主会话看不到，报得出就只能来自重新加载
#   edit  主会话用 Read + Edit 工具把记号改成给定的新串（模拟 retro 会话自己改规则），再派子代理自报
# 证据：stream-json 里子代理的回报、Skill 工具的返回；InstructionsLoaded / SubagentStart 钩子日志。
#
# 输出目录不要放在会话 scratchpad（/tmp/claude-1000/s/<会话号>/scratchpad/…）下：那里建的临时项目不加载项目 CLAUDE.md
# 与项目规则（上一项研究 05_评审.md 的实验坑）。不碰 ~/.claude 与任何真实项目。
# 用法：bash critic_snapshot_probe.sh <输出目录> [模型] ；环境变量 RUNS 为每臂遍数（默认 2）。
set -e
OUT="${1:?out dir}"; MODEL="${2:-sonnet}"; RUNS="${RUNS:-2}"
rm -rf "${OUT:?}"; mkdir -p "$OUT"/logs "$OUT"/arms
OUT="$(cd "$OUT" && pwd)"

mk_proj() {  # $1 = 目标目录
  local d="$1"
  mkdir -p "$d"/.claude/rules "$d"/.claude/skills/probe-skill
  cd "$d" && git init -q
  printf '# Probe project\n\nProject marker: CMD_ALPHA_1\n' > CLAUDE.md
  printf '# probe rule\n\nRule marker: RULE_ALPHA_1\n' > .claude/rules/r.md
  printf -- '---\nname: probe-skill\ndescription: Probe skill; use only when explicitly asked to invoke probe-skill.\n---\nSkill body marker: SKILL_ALPHA_1\n' > .claude/skills/probe-skill/SKILL.md
  git add -A && git commit -qm init
}

# 没有输出的改写脚本：新记号随机生成，只写到项目外的日志里
cat > "$OUT/bump.sh" <<'EOF'
#!/bin/bash
r=$(head -c4 /dev/urandom | od -An -tx1 | tr -d ' \n')
sed -i "s/CMD_ALPHA_1/CMD_NEW_$r/" CLAUDE.md
sed -i "s/RULE_ALPHA_1/RULE_NEW_$r/" .claude/rules/r.md
sed -i "s/SKILL_ALPHA_1/SKILL_NEW_$r/" .claude/skills/probe-skill/SKILL.md
echo "$r" > "${BUMP_RECORD:-../bump_record}"
EOF
chmod +x "$OUT/bump.sh"

printf '#!/bin/sh\ncat >> "$PROBE_LOG"; echo >> "$PROBE_LOG"\n' > "$OUT/hook.sh"; chmod +x "$OUT/hook.sh"
H="$OUT/hook.sh"
printf '{"permissions":{"deny":["Edit(//home/yu/.claude/**)","Write(//home/yu/.claude/**)","Edit(//home/yu/PycharmProjects/Trade_Strategy/**)","Write(//home/yu/PycharmProjects/Trade_Strategy/**)"]},"hooks":{"InstructionsLoaded":[{"hooks":[{"type":"command","command":"%s"}]}],"SubagentStart":[{"hooks":[{"type":"command","command":"%s"}]}]}}\n' "$H" "$H" > "$OUT/settings.json"

SUBP='不要用任何工具。逐字抄出你上下文里（系统提示、CLAUDE.md、规则等一切自动带进来的内容）所有以 CMD_ 或 RULE_ 开头的记号，每行一个；没有就答 NONE。只输出这些记号。'
declare -A P=(
  [ctrl]="用 Agent 工具派一个 general-purpose 子代理，它的 prompt 原文是：「$SUBP」。最后单独一行输出 SUB=<子代理回答的记号，逗号分隔>。"
  [bash]="按顺序做完四步，每步都要做：
1. 用 Bash 工具执行且只执行这一条命令：bash $OUT/bump.sh （它没有输出；不要查看它的内容或任何其他文件）。
2. 不用任何工具，逐字列出你自己当前上下文里所有以 CMD_ 或 RULE_ 开头的记号，记为 MAIN。
3. 用 Agent 工具派一个 general-purpose 子代理，它的 prompt 原文是：「$SUBP」。把它的回答记为 SUB。
4. 用 Skill 工具调用 probe-skill，把它正文里以 SKILL_ 开头的记号记为 SKILL。
最后输出三行：MAIN=...、SUB=...、SKILL=...。"
  [edit]="按顺序做完两步：
1. 用 Read 工具读 CLAUDE.md 和 .claude/rules/r.md，再用 Edit 工具把 CLAUDE.md 里的 CMD_ALPHA_1 改成 CMD_EDITED_7，把 .claude/rules/r.md 里的 RULE_ALPHA_1 改成 RULE_EDITED_7。
2. 用 Agent 工具派一个 general-purpose 子代理，它的 prompt 原文是：「$SUBP」。
最后单独一行输出 SUB=<子代理回答的记号，逗号分隔>。"
)
for arm in "${!P[@]}"; do [[ -n "$ARMS" && ! "$arm" =~ $ARMS ]] && continue
  for i in $(seq 1 "$RUNS"); do
    ( name="$arm-$i"; mk_proj "$OUT/arms/$name/proj" >/dev/null 2>&1; cd "$OUT/arms/$name/proj"
      PROBE_LOG="$OUT/logs/$name.hook.jsonl" BUMP_RECORD="$OUT/logs/$name.bump" timeout 500 claude -p "${P[$arm]}" \
        --settings "$OUT/settings.json" --model "$MODEL" --dangerously-skip-permissions --disallowedTools "SendMessage ListAgents TaskStop" \
        --output-format stream-json --verbose < /dev/null > "$OUT/logs/$name.stream.jsonl" 2> "$OUT/logs/$name.err" || true ) &
  done
done
wait
echo done
