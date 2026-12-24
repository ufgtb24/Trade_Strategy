"""把一段对话摊成时间线:他说的、会话的回话、关键命令。一次性研究脚本,只读。
dump.py <编号前缀> <起 MM-DDTHH:MM 本机> <止> [--cmd] [--len N]"""
import json, sys, glob, re, os, datetime as dt
TZ = dt.timezone(dt.timedelta(hours=-5))
a = [x for x in sys.argv[1:] if not x.startswith("--")]; L = int(sys.argv[sys.argv.index("--len")+1]) if "--len" in sys.argv else 300
if "--len" in sys.argv: a.remove(str(L))
f = glob.glob(os.path.expanduser(f"~/.claude/projects/-home-yu-PycharmProjects-Trade-Strategy/{a[0]}*.jsonl"))[0]
lo, hi = [dt.datetime.fromisoformat("2026-" + x).replace(tzinfo=TZ) for x in a[1:3]]
KEY = re.compile(r"window\.py|tool_bug\.py|run_suite|select_tests|runSpec|worktree (add|remove)|git (-C \S+ )?(commit|merge)|vitest|pytest|look\.sh|round_step|vue-tsc")
one = lambda s: re.sub(r"\s+", " ", s)[:L]
for n, l in enumerate(open(f, encoding="utf-8"), 1):
    try: d = json.loads(l)
    except Exception: continue
    if not d.get("timestamp") or d.get("isSidechain"): continue
    t = dt.datetime.fromisoformat(d["timestamp"].replace("Z", "+00:00")).astimezone(TZ)
    if not lo <= t <= hi: continue
    c = (d.get("message") or {}).get("content") or d.get("content")
    T = f"{t:%m-%d %H:%M:%S} [{n}]"
    if isinstance(c, str):
        if d["type"] in ("user", "queue-operation"): print(T, d["type"], (d.get("origin") or {}).get("kind", d.get("operation", "")), "META" if d.get("isMeta") else "", "::", one(c))
        continue
    for b in c or []:
        k = b.get("type")
        if k == "text": print(T, ("他/系统 " + str((d.get("origin") or {}).get("kind", ""))) if d["type"] == "user" else "会话" + ("■" if d["message"].get("stop_reason") == "end_turn" else ""), "::", one(b["text"]))
        elif k == "tool_use":
            i = b.get("input") or {}
            if b["name"] == "Bash":
                cmd = i.get("command", "")
                if "--cmd" in sys.argv or KEY.search(cmd): print(T, "  $", "BG" if i.get("run_in_background") else "", one(i.get("description", "")), "|", one(cmd))
            elif b["name"] in ("Edit", "Write"): print(T, "  改", i.get("file_path", "").split("/Trade_Strategy/")[-1][-90:])
            elif b["name"] in ("AskUserQuestion", "Agent", "Task", "SendMessage"): print(T, "  ★", b["name"], one(json.dumps(i, ensure_ascii=False)))
        elif k == "tool_result" and d["type"] == "user":
            x = b.get("content"); x = x if isinstance(x, str) else " ".join(y.get("text", "") for y in x or [])
            if "answered" in x[:200] or "User has" in x[:100] or "task-notification" in x[:100]: print(T, "  ←", one(x))
