"""看窗口怎么开工:plan_watch.py <遍名>。打印到哪了;碰到这几种就写明:EnterPlanMode、派代理、写 .scratch、第一次改源码、结束回合。
动手前用量 = 第一次改源码(Edit/Write/sed -i 等落在副本里)之前那条回复的上下文。"""
import glob, json, os, re, sys
B = "/tmp/claude-1000/s/741873430119/scratchpad/ws/" + sys.argv[1]; sid = open(B + "/win.sid").read().strip()
f = glob.glob(os.path.expanduser(f"~/.claude/projects/*/{sid}.jsonl"))[0]; ctx = 0; peak = 0; marks = []; says = []; n = 0
for ln in open(f, encoding="utf-8"):
    d = json.loads(ln); m = d.get("message") or {}
    if d.get("isSidechain"): continue
    if d["type"] == "assistant":
        u = m.get("usage") or {}; ctx = sum(u.get(k) or 0 for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")) or ctx; peak = max(peak, ctx)
        for c in m.get("content", []):
            if c["type"] == "text" and c["text"].strip(): says.append((d["timestamp"][11:19], ctx, m.get("stop_reason"), c["text"]))
            if c["type"] != "tool_use": continue
            n += 1; name, i = c["name"], c["input"]; s = json.dumps(i, ensure_ascii=False)
            if name in ("EnterPlanMode", "ExitPlanMode", "Agent", "Task", "AskUserQuestion", "Workflow", "Skill") or name == "ToolSearch" and "Plan" in s: marks.append((d["timestamp"][11:19], ctx, name, s[:300]))
            elif name in ("Edit", "Write", "NotebookEdit"): marks.append((d["timestamp"][11:19], ctx, name, i.get("file_path", "")[-90:]))
            elif name == "Bash" and re.search(r"worktree add|sed -i|write_text|git commit|window\.py|\.scratch/", i.get("command", "")): marks.append((d["timestamp"][11:19], ctx, "Bash", i["command"][:200].replace("\n", "⏎")))
print(f"{sys.argv[1]} 工具 {n} 次,现在上下文 {ctx//1000}k")
for x in marks: print("  标", x[0], f"{x[1]//1000}k", x[2], x[3])
for x in says if "-s" in sys.argv else says[-2:]: print("  说", x[0], f"{x[1]//1000}k", x[2] or "", x[3][:700].replace("\n", "⏎"))
