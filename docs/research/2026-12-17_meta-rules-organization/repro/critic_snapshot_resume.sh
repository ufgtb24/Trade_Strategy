#!/bin/bash
# critic 一次性实验（接 critic_snapshot_probe.sh）：会话中途改了项目 CLAUDE.md 和规则之后，
# 用 --resume 续上同一会话、或续上后先 /compact，再派子代理，子代理收到的是哪一版。
#   resume   第 1 次调用：跑没有输出的改写脚本；第 2 次 --resume：派子代理自报
#   compact  第 1 次同上；第 2 次 --resume 只发 /compact；第 3 次 --resume：派子代理自报
# 输出目录不要放在会话 scratchpad 下（原因见 critic_snapshot_probe.sh 开头）。
# 用法：bash critic_snapshot_resume.sh <输出目录> [模型]；RUNS 为每臂遍数（默认 2）。
set -e
OUT="${1:?out dir}"; MODEL="${2:-sonnet}"; RUNS="${RUNS:-2}"
rm -rf "${OUT:?}"; mkdir -p "$OUT"/logs "$OUT"/arms
OUT="$(cd "$OUT" && pwd)"

mk_proj() {
  local d="$1"
  mkdir -p "$d"/.claude/rules
  cd "$d" && git init -q
  printf '# Probe project\n\nProject marker: CMD_ALPHA_1\n' > CLAUDE.md
  printf '# probe rule\n\nRule marker: RULE_ALPHA_1\n' > .claude/rules/r.md
  git add -A && git commit -qm init
}
cat > "$OUT/bump.sh" <<'EOF'
#!/bin/bash
r=$(head -c4 /dev/urandom | od -An -tx1 | tr -d ' \n')
sed -i "s/CMD_ALPHA_1/CMD_NEW_$r/" CLAUDE.md
sed -i "s/RULE_ALPHA_1/RULE_NEW_$r/" .claude/rules/r.md
echo "$r" > "${BUMP_RECORD:-../bump_record}"
EOF
chmod +x "$OUT/bump.sh"
printf '#!/bin/sh\ncat >> "$PROBE_LOG"; echo >> "$PROBE_LOG"\n' > "$OUT/hook.sh"; chmod +x "$OUT/hook.sh"
printf '{"permissions":{"deny":["Edit(//home/yu/.claude/**)","Write(//home/yu/.claude/**)","Edit(//home/yu/PycharmProjects/Trade_Strategy/**)","Write(//home/yu/PycharmProjects/Trade_Strategy/**)"]},"hooks":{"InstructionsLoaded":[{"hooks":[{"type":"command","command":"%s"}]}],"SubagentStart":[{"hooks":[{"type":"command","command":"%s"}]}]}}\n' "$OUT/hook.sh" "$OUT/hook.sh" > "$OUT/settings.json"

SUBP='不要用任何工具。逐字抄出你上下文里（系统提示、CLAUDE.md、规则等一切自动带进来的内容）所有以 CMD_ 或 RULE_ 开头的记号，每行一个；没有就答 NONE。只输出这些记号。'
STEP1="用 Bash 工具执行且只执行这一条命令：bash $OUT/bump.sh （它没有输出；不要查看它的内容或任何其他文件）。做完只回答 OK。"
STEP_SUB="用 Agent 工具派一个 general-purpose 子代理，它的 prompt 原文是：「$SUBP」。等它回来后，单独一行输出 SUB=<子代理回答的记号，逗号分隔>；再单独一行输出 MAIN=<你自己当前上下文里自动带进来的、以 CMD_ 或 RULE_ 开头的记号，不用任何工具>。"

run() {  # $1 = 臂名 $2 = 遍号
  local name="$1-$2"; mk_proj "$OUT/arms/$name/proj" >/dev/null 2>&1; cd "$OUT/arms/$name/proj"
  local sid; sid=$(python3 -c 'import uuid;print(uuid.uuid4())')
  export PROBE_LOG="$OUT/logs/$name.hook.jsonl" BUMP_RECORD="$OUT/logs/$name.bump"
  local C=(--settings "$OUT/settings.json" --model "$MODEL" --dangerously-skip-permissions --disallowedTools "SendMessage ListAgents TaskStop" --output-format stream-json --verbose)
  timeout 300 claude -p "$STEP1" --session-id "$sid" "${C[@]}" < /dev/null > "$OUT/logs/$name.s1.jsonl" 2>&1 || true
  if [ "$1" = compact ]; then
    timeout 300 claude -p "/compact" --resume "$sid" "${C[@]}" < /dev/null > "$OUT/logs/$name.s2.jsonl" 2>&1 || true
  fi
  timeout 400 claude -p "$STEP_SUB" --resume "$sid" "${C[@]}" < /dev/null > "$OUT/logs/$name.s3.jsonl" 2>&1 || true
  echo "$sid" > "$OUT/logs/$name.sid"
}
for arm in resume compact; do for i in $(seq 1 "$RUNS"); do ( run "$arm" "$i" ) & done; done
wait
echo done
