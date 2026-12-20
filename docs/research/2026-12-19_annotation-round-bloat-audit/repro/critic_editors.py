"""谁的命令像在改 annotation-round 的文字(路径和写入动作出现在同一条命令里,是上界,不等于真改了)、用什么工具改、
之前读没读 CONVENTIONS.md / 数没数总量。只读对话记录(约留 14 天);两次审核自己的会话不算。
用法: python3 critic_editors.py"""
import glob, json, os, re
B = os.path.expanduser("~/.claude/projects/-home-yu-PycharmProjects-Trade-Strategy")
TXT = re.compile(r"annotation-round/(SKILL\.md|references/[\w-]+\.md)|agents/annotation-(fact-check|unjudged-days)\.md")
WR = re.compile(r"write_text|open\([^)]*['\"]w|sed -i|cat > |tee |\bsub\(|\brep\(")
AUDIT = ("edc493e2", )          # 这次审核;另一个会话里 12-19 22 点起的审核代理按时间去掉
rows = []
for f in glob.glob(B + "/*.jsonl") + glob.glob(B + "/*/subagents/**/*.jsonl", recursive=True):
    first = None; conv = cnt = None; how = {"Edit/Write": 0, "Bash": 0}; sel = full = None
    for i, l in enumerate(open(f, encoding="utf-8")):
        if '"tool_use"' not in l: continue
        try: d = json.loads(l)
        except Exception: continue
        if d.get("type") != "assistant": continue
        for it in (d.get("message") or {}).get("content") or []:
            if not isinstance(it, dict) or it.get("type") != "tool_use": continue
            s = json.dumps(it["input"], ensure_ascii=False); t = (d.get("timestamp") or "")[:16]
            if "CONVENTIONS.md" in s and conv is None and it["name"] in ("Read", "Bash"): conv = t
            if re.search(r"rules\.py (count|compare)", s) and cnt is None: cnt = t
            if it["name"] in ("Edit", "Write") and TXT.search(it["input"].get("file_path", "")) and "worktrees/x" not in s:
                how["Edit/Write"] += 1; first = first or t
            elif it["name"] == "Bash" and TXT.search(s) and WR.search(it["input"].get("command", "")) and not re.search(r"scratchpad.*cat > .*\.md|docs/research", s[:200]):
                how["Bash"] += 1; first = first or t
    if first and not any(a in f for a in AUDIT) and first < "2026-12-20T02:46": rows.append((first, f.replace(B + "/", "")[:70], how["Edit/Write"], how["Bash"], conv, cnt))
for r in sorted(rows): print(*r, sep="\t")
print(len(rows), "份记录;12-17 起:", sum(r[0] >= "2026-12-17" for r in rows))
