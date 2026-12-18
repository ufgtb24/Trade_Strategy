#!/bin/bash
# compact_inproc_probe.sh —— 在同一个进程里 compact（不经 --resume 换进程），看调过的 skill 正文会不会被重新附上。
# 背景：compact_probe.sh 用 `claude -p --resume` 分进程走，compact 后没有看到 skill 正文被重新附上；
#       怀疑「调过哪些 skill」只记在进程内存里、换进程就丢了。本脚本用 --input-format stream-json 在一个进程里连发三条消息：
#       1) 读文件 + 调 probe-skill  2) /compact  3) 再读 web/a.vue 并自报。
# 项目与钩子沿用 compact_probe.sh 的做法。环境变量 MANY=1：读完触发文件后再读 7 个无关文件，看按需规则的重新附上是否只跟着「最近读过的文件」。用法：bash compact_inproc_probe.sh <输出目录> [模型，默认 haiku]
# 副作用：在 ~/.claude/projects/ 留会话目录。
set -e
OUT="${1:?用法: $0 <输出目录> [模型]}"; MODEL="${2:-haiku}"
rm -rf "${OUT:?}"; mkdir -p "$OUT"/logs "$OUT"/proj
OUT="$(cd "$OUT" && pwd)"; HERE="$(cd "$(dirname "$0")" && pwd)"
d="$OUT/proj"
mkdir -p "$d"/.claude/rules "$d"/web "$d"/sub "$d"/.scratch "$d"/.claude/skills/probe-skill
( cd "$d" && git init -q -b main
  printf '# probe project\nROOT_MD_TOKEN\n' > CLAUDE.md
  printf '# sub dir\nSUB_MD_TOKEN\n' > sub/CLAUDE.md; printf 'sub file\n' > sub/x.txt
  printf '<template>a</template>\n' > web/a.vue; printf 'scratch note\n' > .scratch/a.md
  printf 'reference doc\nREF_TOKEN\n' > ref.md
  printf -- '# always rule\nALWAYS_RULE_TOKEN\n' > .claude/rules/always.md
  printf -- '---\npaths:\n  - "web/**"\n---\n# fe rule\nFE_RULE_TOKEN\n' > .claude/rules/fe.md
  printf -- '---\nname: probe-skill\ndescription: Probe skill. Use only when the user explicitly asks to invoke probe-skill.\n---\nSKILL_BODY_TOKEN\n调起后什么都不用做，回答 OK。\n' > .claude/skills/probe-skill/SKILL.md
  for i in 1 2 3 4 5 6 7; do printf 'filler %s\n' "$i" > "f$i.txt"; done
  git add -A && git commit -qm init )
cat > "$OUT/hook.sh" <<'SH'
#!/bin/sh
in=$(cat)
printf '%s\n' "$in" >> "$PROBE_LOG"
ev=$(printf '%s' "$in" | python3 -c 'import sys,json;d=json.load(sys.stdin);print(d.get("hook_event_name",""),d.get("source",""))')
case "$ev" in
  "SessionStart "*) src=${ev#SessionStart }; printf '{"hookSpecificOutput":{"hookEventName":"SessionStart","additionalContext":"Probe marker: SS_HOOK_TOKEN_%s"}}\n' "$src";;
esac
exit 0
SH
chmod +x "$OUT/hook.sh"; H="$OUT/hook.sh"
printf '{"hooks":{"InstructionsLoaded":[{"hooks":[{"type":"command","command":"%s"}]}],"SessionStart":[{"hooks":[{"type":"command","command":"%s"}]}]}}\n' "$H" "$H" > "$OUT/settings.json"
sid=$(python3 -c 'import uuid;print(uuid.uuid4())'); echo "$sid" > "$OUT/logs/sid"
cd "$d"
# 逐条发：等上一条的 result 行出来再发下一条（一次全写进 stdin 会被并成一轮）
PROBE_LOG="$OUT/logs/hooks.jsonl" python3 - "$sid" "$OUT" "$MODEL" <<'DRV'
import json, subprocess, sys
sid, out, model = sys.argv[1:4]
import os
first = "按顺序做：1) 用 Read 读 ref.md；2) 用 Read 读 web/a.vue；3) 用 Read 读 sub/x.txt；4) 用 Skill 工具调用 probe-skill。做完只回答 DONE。"
if os.environ.get("MANY"):  # 读完 web/a.vue、sub/x.txt 后再读 7 个无关文件，让它们挤出「最近读过的文件」
    first = "按顺序做：1) 用 Read 读 web/a.vue；2) 用 Read 读 sub/x.txt；3) 用 Skill 工具调用 probe-skill；4) 用 Read 依次读 f1.txt、f2.txt、f3.txt、f4.txt、f5.txt、f6.txt、f7.txt（一次一个）。做完只回答 DONE。"
msgs = [first,
        "/compact",
        "用 Read 读 web/a.vue。然后不再用工具，回答 DONE2。"]
p = subprocess.Popen(["claude", "-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose",
                      "--session-id", sid, "--settings", f"{out}/settings.json", "--model", model, "--dangerously-skip-permissions"],
                     stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=open(f"{out}/logs/err.txt", "w"), text=True)
log = open(f"{out}/logs/stream.jsonl", "w")
for m in msgs:
    p.stdin.write(json.dumps({"type": "user", "message": {"role": "user", "content": m}}, ensure_ascii=False) + "\n"); p.stdin.flush()
    for line in p.stdout:
        log.write(line); log.flush()
        try: o = json.loads(line)
        except Exception: continue
        if o.get("type") == "result":
            print("result:", m[:20], "->", str(o.get("result"))[:60]); break
p.stdin.close(); p.wait(timeout=300)
DRV
python3 - "$sid" "$OUT" <<'PY'
import json, sys, glob, os, re
sid, out = sys.argv[1], sys.argv[2]
tr = glob.glob(os.path.expanduser(f'~/.claude/projects/*/{sid}.jsonl'))
print('转录:', tr)
if not tr: sys.exit()
lines = [json.loads(l) for l in open(tr[0]) if l.strip()]
after = False
for i, o in enumerate(lines):
    t = o.get('type')
    if t == 'system' and o.get('subtype') == 'compact_boundary':
        after = True; print(i, 'BOUNDARY', o.get('compactMetadata', {}).get('trigger')); continue
    if not after: continue
    if t == 'attachment':
        a = o['attachment']
        extra = ''
        if a.get('type') == 'instructions': extra = [os.path.basename(x['path']) for x in a['files']]
        elif a.get('type') == 'nested_memory': extra = a.get('path', '').split('/proj/')[-1]
        elif a.get('type') == 'hook_additional_context': extra = a.get('content')
        elif a.get('type') in ('invoked_skills', 'skill_content', 'compact_file_reference'): extra = json.dumps(a, ensure_ascii=False)[:300]
        print(i, 'ATT', a.get('type'), extra)
    elif t in ('user', 'assistant'):
        c = o.get('message', {}).get('content'); s = c if isinstance(c, str) else json.dumps(c, ensure_ascii=False)
        flags = ('summary ' if o.get('isCompactSummary') else '') + ('meta ' if o.get('isMeta') else '')
        print(i, t, flags, s[:150].replace('\n', ' '), '| 含SKILL_BODY' if 'SKILL_BODY_TOKEN' in s else '')
print('钩子 InstructionsLoaded:')
for l in open(f'{out}/logs/hooks.jsonl'):
    try: o = json.loads(l)
    except Exception: continue
    if o.get('hook_event_name') == 'InstructionsLoaded':
        print('  ', o.get('load_reason'), (o.get('file_path') or '').split('/proj/')[-1].replace(os.path.expanduser('~'), '~'))
    elif o.get('hook_event_name') == 'SessionStart':
        print('   SessionStart', o.get('source'))
PY
