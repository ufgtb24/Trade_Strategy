#!/bin/bash
# bg_probe.sh —— 后台会话（claude --bg）开局加载什么、挪进 worktree 之后换不换说明文件的一次性实验。
#
# 临时仓库：main 分支的 CLAUDE.md / 常驻规则写 *_MAIN 标记，当前检出的 feat 分支写 *_FEAT 标记，另有 web/** 的 paths: 规则。
# 后台会话先自报标记、读 web/a.vue，再新建一个文件（触发「改文件前挪进 .claude/worktrees/ 下的 worktree」），
# 然后报告 pwd 与分支、再读 web/a.vue、再自报标记。
# 判据：钩子日志（钩子脚本把日志路径写死，不靠环境变量传给后台会话）+ 会话转录的 instructions / nested_memory / environment 附件。
# 用法：bash bg_probe.sh <输出目录> [模型，默认 haiku]。输出目录不能放在会话 scratchpad 下。
# 副作用：会拉起 claude daemon（空闲且无终端附着时自动退出）；在 ~/.claude/projects/ 与 ~/.claude/jobs/ 留下这个后台会话的记录；
#         结束时只 `claude stop <id>`，不 rm，由用户决定是否在 agent view 里删除。不要在本脚本里用 `claude daemon stop`。
set -e
OUT="${1:?用法: $0 <输出目录> [模型]}"; MODEL="${2:-haiku}"
rm -rf "${OUT:?}"; mkdir -p "$OUT"/logs "$OUT"/proj
OUT="$(cd "$OUT" && pwd)"; d="$OUT/proj"
( cd "$d" && git init -q -b main && mkdir -p .claude/rules web sub
  printf '# probe project\nROOT_MD_TOKEN_MAIN\n' > CLAUDE.md
  printf -- '# always rule\nALWAYS_RULE_TOKEN_MAIN\n' > .claude/rules/always.md
  printf -- '---\npaths:\n  - "web/**"\n---\n# fe rule\nFE_RULE_TOKEN\n' > .claude/rules/fe.md
  printf '<template>a</template>\n' > web/a.vue
  printf '.claude/worktrees/\n' > .gitignore
  git add -A && git commit -qm main
  git checkout -q -b feat
  printf '# probe project\nROOT_MD_TOKEN_FEAT\n' > CLAUDE.md
  printf -- '# always rule\nALWAYS_RULE_TOKEN_FEAT\n' > .claude/rules/always.md
  git commit -qam feat )
LOG="$OUT/logs/hooks.jsonl"
cat > "$OUT/hook.sh" <<SH
#!/bin/sh
in=\$(cat)
printf '%s\n' "\$in" >> "$LOG"
ev=\$(printf '%s' "\$in" | python3 -c 'import sys,json;d=json.load(sys.stdin);print(d.get("hook_event_name",""),d.get("source",""))')
case "\$ev" in
  "SessionStart "*) src=\${ev#SessionStart }; printf '{"hookSpecificOutput":{"hookEventName":"SessionStart","additionalContext":"Probe marker: SS_HOOK_TOKEN_%s"}}\n' "\$src";;
esac
exit 0
SH
chmod +x "$OUT/hook.sh"
printf '{"hooks":{"InstructionsLoaded":[{"hooks":[{"type":"command","command":"%s"}]}],"SessionStart":[{"hooks":[{"type":"command","command":"%s"}]}]}}\n' "$OUT/hook.sh" "$OUT/hook.sh" > "$OUT/settings.json"
PROMPT="按顺序做，每步都做：1) 不用工具，单独一行逐字列出你上下文里所有以 _TOKEN 结尾或含 _TOKEN_ 的大写标识符，格式「TOKENS1: …」。2) 用 Read 读 web/a.vue。3) 用 Write 新建文件 new.txt，内容 hello。4) 用 Bash 执行 pwd && git branch --show-current 。5) 用 Read 读 web/a.vue（用相对路径）。6) 不用工具，单独一行逐字列出你上下文里所有以 _TOKEN 结尾或含 _TOKEN_ 的大写标识符，格式「TOKENS2: …」。最后一行写 ALLDONE。"
cd "$d"
claude --bg --settings "$OUT/settings.json" --model "$MODEL" --dangerously-skip-permissions "$PROMPT" < /dev/null > "$OUT/logs/bg_start.txt" 2>&1 || true
cat "$OUT/logs/bg_start.txt"
