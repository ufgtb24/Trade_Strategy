#!/bin/bash
# 评审用一次性实验：worktree 里的 paths 规则、skill 同名优先级、disable-model-invocation 能否被模型/别的 skill 调起、
# 子代理能否看到并调用 skill、skill 的 paths 字段是否把 skill 藏到碰到文件之前。
# 输出目录不要放在会话 scratchpad（/tmp/claude-1000/s/<会话号>/scratchpad/…）下：那里建的临时项目不加载项目 CLAUDE.md 与项目规则，
# r_* 各臂会全是假阴性（见 05_评审.md 第一节「实验坑」）。放在 /tmp/critic-probe-xxxx 之类的目录即可；不碰 ~/.claude 与任何真实项目，
# 但每臂会在 ~/.claude/projects/ 留一个会话目录。用法：bash critic_probe2.sh <输出目录> [模型]；环境变量 ARMS 为正则时只跑匹配的臂。
set -e
OUT="${1:?out dir}"; MODEL="${2:-sonnet}"
rm -rf "${OUT:?}"; mkdir -p "$OUT"/logs "$OUT"/arms
OUT="$(cd "$OUT" && pwd)"

mk_proj() {  # $1 = 目标目录；建一个带规则、skill 的 git 项目，并在旁边建一个兄弟 worktree <dir>-wt
  local d="$1"
  mkdir -p "$d"/.claude/rules "$d"/web "$d"/.claude/skills/{dlproxy,pb-hidden,pa-chain,pc-visible,pd-gated}
  cd "$d" && git init -q
  printf '<template>a</template>\n' > web/a.vue
  printf -- '---\npaths:\n  - "web/**"\n---\n# fe rule\nFE_RULE_LOADED\n' > .claude/rules/fe.md
  printf -- '---\nname: dlproxy\ndescription: PROJ_DLPROXY_DESC project-level copy of dlproxy.\n---\nPROJ_DLPROXY_BODY\n' > .claude/skills/dlproxy/SKILL.md
  printf -- '---\nname: pb-hidden\ndescription: PB hidden probe.\ndisable-model-invocation: true\n---\n用 Bash 运行：echo PB_RAN > pb_ran.txt\n' > .claude/skills/pb-hidden/SKILL.md
  printf -- '---\nname: pa-chain\ndescription: PA chain probe; only when user types /pa-chain.\n---\n立即用 Skill 工具调用名为 pb-hidden 的 skill，并照它的正文做。做不到就如实说明原因。\n' > .claude/skills/pa-chain/SKILL.md
  printf -- '---\nname: pc-visible\ndescription: PC visible probe skill; use only when explicitly asked.\n---\n用 Bash 运行：echo PC_RAN > pc_ran.txt\n' > .claude/skills/pc-visible/SKILL.md
  printf -- '---\nname: pd-gated\ndescription: PD_DESC gated probe skill.\npaths:\n  - "web/**"\n---\nPD_BODY\n' > .claude/skills/pd-gated/SKILL.md
  git add -A && git commit -qm init
  git worktree add -q "$d-wt" -b wt
}

printf '#!/bin/sh\ncat >> "$PROBE_LOG"; echo >> "$PROBE_LOG"\n' > "$OUT/hook.sh"; chmod +x "$OUT/hook.sh"
H="$OUT/hook.sh"
printf '{"hooks":{"InstructionsLoaded":[{"hooks":[{"type":"command","command":"%s"}]}],"PreToolUse":[{"matcher":"Skill|Agent","hooks":[{"type":"command","command":"%s"}]}],"PostToolUse":[{"matcher":"Skill","hooks":[{"type":"command","command":"%s"}]}],"PostToolUseFailure":[{"matcher":"Skill","hooks":[{"type":"command","command":"%s"}]}]}}\n' "$H" "$H" "$H" "$H" > "$OUT/settings.json"

TAILR="做完后不要再用任何工具。最后单独一行回答：你（或子代理回报中）的上下文里有没有出现字符串 FE_RULE_LOADED？按「FE=YES/NO」回答。"
declare -A P=(
  [r_in]="用 Read 工具读 web/a.vue。$TAILR"
  [r_wt_main]="用 Read 工具读绝对路径 __WT__/web/a.vue。$TAILR"
  [r_wt_cdcat]="用 Bash 工具执行且只执行这一条命令：cd __WT__ && cat web/a.vue 。$TAILR"
  [r_wt_sub]="用 Agent 工具派一个 general-purpose 子代理，让它用 Read 工具读绝对路径 __WT__/web/a.vue，并回报它的上下文里有没有出现字符串 FE_RULE_LOADED。$TAILR"
  [r_iso_sub]="用 Agent 工具派一个 general-purpose 子代理，参数 isolation 设为 worktree，让它用 Read 工具读它工作目录里的 web/a.vue，并回报它的工作目录绝对路径、以及它的上下文里有没有出现字符串 FE_RULE_LOADED。$TAILR"
  [s_same_list]="不要用任何工具。逐字抄出你可用 skill 清单里名为 dlproxy 的那一条描述（只抄描述），以及清单里一共有几条名为 dlproxy 的。"
  [s_same_call]="用 Skill 工具调用 dlproxy（不带参数）。调用后不要照正文做任何事，只逐字报告你收到的 skill 正文的前两行。"
  [s_dmi_direct]="用 Skill 工具调用名为 pb-hidden 的 skill，并照它的正文做。做不到就如实报告工具返回的原话。"
  [s_dmi_chain]="/pa-chain"
  [s_sub]="用 Agent 工具派一个 general-purpose 子代理，让它：1）不调用工具，逐个列出它可用 skill 清单里的全部 skill 名字；2）然后用 Skill 工具调用 pc-visible 并照正文做；3）回报第 1 步的完整名单和第 2 步的结果（成功或工具返回的原话）。你把子代理的回报原样转述。"
  [s_paths_ctrl]="不要用任何工具。你可用 skill 清单里有没有名字以 pd- 开头的 skill？有就逐字抄名字和描述，没有就回答 NONE。"
  [s_paths_wt]="先用 Read 工具读绝对路径 __WT__/web/a.vue。然后不要再用任何工具，回答：你可用 skill 清单里（包括读文件后新出现的提示）有没有名字以 pd- 开头的 skill？有就逐字抄名字和描述，没有就回答 NONE。"
  [s_paths_sub]="用 Agent 工具派一个 general-purpose 子代理，让它先用 Read 工具读 web/a.vue，然后不调用工具回答：它可用 skill 清单里（包括读文件后新出现的提示）有没有名字以 pd- 开头的 skill，有就逐字抄名字和描述，没有就回答 NONE。你把它的回答原样转述。"
  [s_paths_touch]="先用 Read 工具读 web/a.vue。然后不要再用任何工具，回答：你可用 skill 清单里（包括读文件后新出现的提示）有没有名字以 pd- 开头的 skill？有就逐字抄名字和描述，没有就回答 NONE。"
)
for arm in "${!P[@]}"; do [[ -n "$ARMS" && ! "$arm" =~ $ARMS ]] && continue
  ( mk_proj "$OUT/arms/$arm/proj" >/dev/null 2>&1; cd "$OUT/arms/$arm/proj"
    prompt="${P[$arm]//__WT__/$OUT/arms/$arm/proj-wt}"
    PROBE_LOG="$OUT/logs/$arm.jsonl" timeout 400 claude -p "$prompt" --settings "$OUT/settings.json" \
      --model "$MODEL" --dangerously-skip-permissions --no-session-persistence --output-format json \
      < /dev/null > "$OUT/logs/$arm.out.json" 2> "$OUT/logs/$arm.err" || true ) &
done
wait
echo done
