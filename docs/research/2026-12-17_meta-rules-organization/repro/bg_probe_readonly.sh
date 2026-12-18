#!/bin/bash
# bg_probe_readonly.sh —— 后台会话（claude --bg）开局加载哪些说明文件。只读版。
#
# 为什么不在临时仓库里测：后台会话要求工作区已受信任，临时目录会报「Workspace not trusted」，
# 接受信任要改 ~/.claude.json。所以改在已受信任的本项目主目录里起，用 plan 权限模式 + 只读提示，保证不改任何文件。
# 判据：钩子日志（InstructionsLoaded / SessionStart，日志路径写死在钩子脚本里）+ 会话转录里的 instructions / skill_listing 附件。
# 用法：bash bg_probe_readonly.sh <输出目录> <要起会话的目录> [模型，默认 haiku]
# 副作用：拉起 claude daemon（空闲且无终端附着时自动退出）；在 ~/.claude/jobs/ 与 ~/.claude/projects/ 留下这个后台会话的记录。
#         脚本只在会话结束后 `claude stop <id>`，不 rm；不要用 `claude daemon stop`。
set -e
OUT="${1:?用法: $0 <输出目录> <起会话的目录> [模型]}"; DIR="${2:?}"; MODEL="${3:-haiku}"
rm -rf "${OUT:?}"; mkdir -p "$OUT"/logs; OUT="$(cd "$OUT" && pwd)"
LOG="$OUT/logs/hooks.jsonl"
cat > "$OUT/hook.sh" <<SH
#!/bin/sh
cat >> "$LOG"; echo >> "$LOG"
exit 0
SH
chmod +x "$OUT/hook.sh"
printf '{"hooks":{"InstructionsLoaded":[{"hooks":[{"type":"command","command":"%s"}]}],"SessionStart":[{"hooks":[{"type":"command","command":"%s"}]}]}}\n' "$OUT/hook.sh" "$OUT/hook.sh" > "$OUT/settings.json"
PROMPT="这是一次只读的机制探测，不要用任何工具、不要改任何文件。只回答：你上下文里能看到哪些说明文件（逐个写出路径，包括 CLAUDE.md、rules、MEMORY.md 之类），以及你的 skill 清单里有没有 test-suite 和 annotation-round 两个名字。最后一行写 ALLDONE。"
cd "$DIR"
claude --bg --permission-mode plan --settings "$OUT/settings.json" --model "$MODEL" "$PROMPT" < /dev/null > "$OUT/logs/bg_start.txt" 2>&1 || true
cat "$OUT/logs/bg_start.txt"
