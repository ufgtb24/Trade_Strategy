"""执行代理做一张票的时间拆开:读规矩认领开副本 / 查和改 / 审查到合进调度分支 / 测到合回 / 写记录清场。只读对话记录,一次性。"""
import json, glob, os, re, datetime as dt, statistics as st
B = os.path.expanduser("~/.claude/projects/-home-yu-PycharmProjects-Trade-Strategy/"); P = lambda s: dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
rows = []
for f in sorted(glob.glob(B + "*/subagents/agent-aticket-*.jsonl")):
    s = {}; last = None; out = 0; new = 0; seen = {}
    for l in open(f, encoding="utf-8"):
        d = json.loads(l)
        if not d.get("timestamp"): continue
        t = P(d["timestamp"]); s.setdefault("start", t); last = t
        if d["type"] == "assistant":
            m = d["message"]; seen[m.get("id")] = m.get("usage") or {}
            for b in m.get("content") or []:
                if b.get("type") != "tool_use": continue
                x = b["input"].get("command", "") if b["name"] == "Bash" else ""
                if "worktree add" in x: s.setdefault("wt", t)
                if b["name"] == "Agent": s.setdefault("review", t)
                if re.search(r"run_suite\.py.* run", x): s["full"] = t
                if re.search(r"merge --no-ff", x): s["back"] = t
                if re.search(r"worktree remove", x): s["end"] = t
    if not all(k in s for k in ("wt", "review", "back", "end")): continue
    m = lambda a, b: (s[b] - s[a]).total_seconds() / 60
    tot = m("start", "end"); u = seen.values()
    rows.append((tot, os.path.basename(f)[6:17] + f.split("/")[-3][:4], m("start", "wt"), m("wt", "review"), m("review", "back"), m("back", "end"),
                 sum(x.get("output_tokens", 0) for x in u) // 1000, sum(x.get("input_tokens", 0) + x.get("cache_creation_input_tokens", 0) for x in u) // 1000))
rows.sort()
print("票 | 合计 | 读规矩认领开副本 | 查改自测 | 审查+合进+大测试 | 合回到写完记录清场 | 写出k | 新读k")
for r in rows: print(r[1], "|", " | ".join(f"{x:.0f}" if i else f"{x:.0f}" for i, x in enumerate((r[0], *r[2:]))))
print("中位", [round(st.median(r[i] for r in rows), 1) for i in (0, 2, 3, 4, 5, 6, 7)], "张数", len(rows))
sm = [r for r in rows if r[0] <= 45]; print("45 分以内的", len(sm), [round(st.median(r[i] for r in sm), 1) for i in (0, 2, 3, 4, 5, 6, 7)])
