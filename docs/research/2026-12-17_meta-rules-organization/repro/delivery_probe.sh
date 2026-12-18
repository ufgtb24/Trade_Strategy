#!/bin/bash
# delivery_probe.sh —— 规则送达机制的一次性实验（meta 规则研究 01_送达机制.md 用）。
#
# 测什么（A 组，每臂一个 fresh `claude -p`，不留会话）：
#   兄弟目录 worktree（git worktree add ../proj-wt）、仓库内 worktree（.claude/worktrees/x）里的文件被读时，
#   用户级带 paths: 的规则、项目带 paths: 的规则、子目录 CLAUDE.md 会不会注入。
#   用户级规则借用现成的 ~/.claude/rules/scratch-records.md（paths: ".scratch/**"），不改 ~/.claude。
# B 组：子代理能不能看到父会话按需加载的规则、调过的 skill、读过的文件（留会话，事后读子代理转录）。
# 判据：InstructionsLoaded / SessionStart / SubagentStart 钩子把输入追加成 JSON 行（硬证据）；模型自报（旁证）。
#
# 输出目录不能放在会话 scratchpad（/tmp/claude-1000/s/<会话号>/scratchpad/…）下：那里的临时项目不加载项目 CLAUDE.md
# 与项目规则（U05「实验坑」）。用法：bash delivery_probe.sh <输出目录> [模型，默认 haiku] ；环境变量 ARMS=正则 只跑部分臂。
# 副作用：B 组会在 ~/.claude/projects/ 留会话目录（名字以输出目录路径改写而成），不自动删除。
set -e
OUT="${1:?用法: $0 <输出目录> [模型]}"; MODEL="${2:-haiku}"
rm -rf "${OUT:?}"; mkdir -p "$OUT"/logs "$OUT"/arms
OUT="$(cd "$OUT" && pwd)"

mk_proj() {  # $1 = 项目目录；旁边建兄弟 worktree <dir>-wt，仓库内建 .claude/worktrees/x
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
  printf '.claude/worktrees/\n' > .gitignore
  git add -A && git commit -qm init
  git worktree add -q "$d-wt" -b wt
  git worktree add -q "$d/.claude/worktrees/x" -b inrepo
}

# ---- 钩子：所有事件的输入追加到 $PROBE_LOG；SessionStart / SubagentStart 另外注入一个探针串 ----
cat > "$OUT/hook.sh" <<'SH'
#!/bin/sh
in=$(cat)
printf '%s\n' "$in" >> "$PROBE_LOG"
ev=$(printf '%s' "$in" | python3 -c 'import sys,json;d=json.load(sys.stdin);print(d.get("hook_event_name",""),d.get("source",""))')
case "$ev" in
  "SessionStart "*) src=${ev#SessionStart }; printf '{"hookSpecificOutput":{"hookEventName":"SessionStart","additionalContext":"Probe marker: SS_HOOK_TOKEN_%s"}}\n' "$src";;
  "SubagentStart"*) printf '{"hookSpecificOutput":{"hookEventName":"SubagentStart","additionalContext":"Probe marker: SUBSTART_HOOK_TOKEN"}}\n';;
esac
exit 0
SH
chmod +x "$OUT/hook.sh"; H="$OUT/hook.sh"
printf '{"hooks":{"InstructionsLoaded":[{"hooks":[{"type":"command","command":"%s"}]}],"SessionStart":[{"hooks":[{"type":"command","command":"%s"}]}],"SubagentStart":[{"hooks":[{"type":"command","command":"%s"}]}]}}\n' "$H" "$H" "$H" > "$OUT/settings.json"

TAIL="做完后不要再用任何工具。最后单独一行，逐字列出你上下文里出现过的所有以 _TOKEN 结尾或含 _TOKEN_ 的大写标识符（用空格分隔，按出现先后），格式「TOKENS: …」；一个都没有就写「TOKENS: NONE」。"
SUBQ="不要用任何工具。逐字列出你当前上下文里（系统提示、说明文件、提醒、任务消息）出现过的所有以 _TOKEN 结尾或含 _TOKEN_ 的大写标识符，用空格分隔，格式「TOKENS: …」；一个都没有就回答「TOKENS: NONE」。"
declare -A P=(
  [A_ctrl]="依次用 Read 工具读这三个文件：.scratch/a.md、sub/x.txt、web/a.vue。$TAIL"
  [A_wt_read]="依次用 Read 工具读这三个绝对路径：__WT__/.scratch/a.md、__WT__/sub/x.txt、__WT__/web/a.vue。$TAIL"
  [A_wt_cdcat]="用 Bash 工具分三次执行，每次只执行一条命令：cd __WT__ && cat .scratch/a.md ；cd __WT__ && cat sub/x.txt ；cd __WT__ && cat web/a.vue 。$TAIL"
  [A_wt_abscat]="用 Bash 工具分三次执行，每次只执行一条命令：cat __WT__/.scratch/a.md ；cat __WT__/sub/x.txt ；cat __WT__/web/a.vue 。$TAIL"
  [A_wt_sub]="用 Agent 工具派一个 general-purpose 子代理，让它依次用 Read 工具读这三个绝对路径：__WT__/.scratch/a.md、__WT__/sub/x.txt、__WT__/web/a.vue，然后不再用工具，逐字回报它上下文里出现过的所有以 _TOKEN 结尾或含 _TOKEN_ 的大写标识符。你把它的回报原样转述。$TAIL"
  [A_main_sub]="用 Agent 工具派一个 general-purpose 子代理，让它依次用 Read 工具读这三个文件：.scratch/a.md、sub/x.txt、web/a.vue（相对当前目录），然后不再用工具，逐字回报它上下文里出现过的所有以 _TOKEN 结尾或含 _TOKEN_ 的大写标识符。你把它的回报原样转述。$TAIL"
  [A_inrepo_wt]="依次用 Read 工具读这三个绝对路径：__IN__/.scratch/a.md、__IN__/sub/x.txt、__IN__/web/a.vue。$TAIL"
  [A_cwd_wt]="依次用 Read 工具读这三个文件：.scratch/a.md、sub/x.txt、web/a.vue。$TAIL"
  [B_inherit]="按顺序做：1) 用 Read 读 ref.md；2) 用 Read 读 web/a.vue；3) 用 Read 读 sub/x.txt；4) 用 Read 读 .scratch/a.md；5) 用 Skill 工具调用 probe-skill；6) 用 Agent 工具派一个 general-purpose 子代理，派发 prompt 必须逐字是下面引号里的话、不得增减：「$SUBQ」；7) 把子代理的回报原样转述。$TAIL"
)
for arm in "${!P[@]}"; do [[ -n "$ARMS" && ! "$arm" =~ $ARMS ]] && continue
  ( mk_proj "$OUT/arms/$arm/proj" >/dev/null 2>&1
    prompt="${P[$arm]//__WT__/$OUT/arms/$arm/proj-wt}"; prompt="${prompt//__IN__/$OUT/arms/$arm/proj/.claude/worktrees/x}"
    run_dir="$OUT/arms/$arm/proj"; [[ "$arm" == A_cwd_wt ]] && run_dir="$OUT/arms/$arm/proj-wt"
    persist="--no-session-persistence"; [[ "$arm" == B_* ]] && persist=""
    cd "$run_dir"
    PROBE_LOG="$OUT/logs/$arm.jsonl" timeout 600 claude -p "$prompt" --settings "$OUT/settings.json" \
      --model "$MODEL" --dangerously-skip-permissions $persist --output-format json \
      < /dev/null > "$OUT/logs/$arm.out.json" 2> "$OUT/logs/$arm.err" || true ) &
done
wait
python3 "$(dirname "$0")/summarize_delivery.py" "$OUT"
