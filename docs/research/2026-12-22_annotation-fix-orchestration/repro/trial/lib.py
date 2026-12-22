"""读试跑的对话记录、清单、测试记录。"""
import glob, json, os, re, subprocess, datetime as dt
P = lambda s: dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
def sh(*a, cwd=None): return subprocess.run(a, cwd=cwd, capture_output=True, text=True).stdout
def transcript(sid):
    f = glob.glob(os.path.expanduser(f"~/.claude/projects/*/{sid}.jsonl")); return max(f, key=os.path.getmtime) if f else None
def events(sid):
    """按先后:('user', 时刻, 字) ('say', 时刻, 字, 收尾没有) ('do', 时刻, 工具, 入参, 结果时刻, 结果)。"""
    out, use, f = [], {}, transcript(sid)
    for l in open(f, encoding="utf-8") if f else ():
        try: d = json.loads(l)
        except ValueError: continue
        if d.get("isSidechain") or d.get("type") not in ("user", "assistant"): continue
        c, t = d["message"]["content"], P(d["timestamp"])
        if d["type"] == "user" and (d.get("origin") or {}).get("kind") == "human" and not d.get("isMeta"):
            out.append(["user", t, c if isinstance(c, str) else " ".join(b.get("text", "") for b in c)])
        for b in c if isinstance(c, list) else []:
            if b["type"] == "text" and d["type"] == "assistant": out.append(["say", t, b["text"], d["message"].get("stop_reason") == "end_turn"])
            if b["type"] == "tool_use": e = ["do", t, b["name"], b.get("input") or {}, None, ""]; use[b["id"]] = e; out.append(e)
            if b["type"] == "tool_result" and b["tool_use_id"] in use:
                r = b.get("content"); r = r if isinstance(r, str) else " ".join(x.get("text", "") for x in r or [])
                use[b["tool_use_id"]][4:] = [t, r]
    return out
def status(sid):
    for f in glob.glob(os.path.expanduser("~/.claude/sessions/*.json")):
        try: d = json.load(open(f))
        except (OSError, ValueError): continue
        if d.get("sessionId") == sid and os.path.exists(f"/proc/{d['pid']}"): return d.get("status")
def suites(repo):
    """这遍里正在跑的大测试(全量、或一次 20 份以上的页面测试)的进程数。"""
    n = 0
    for p in glob.glob("/proc/[0-9]*"):
        try:
            if os.readlink(p + "/cwd").startswith(repo) and re.search(rb"(run_suite|select_tests)\.py", open(p + "/cmdline", "rb").read()): n += 1
        except OSError: pass
    return n
def bugs(repo): return {e["id"]: e for e in (json.load(open(f)) for f in glob.glob(repo + "/outputs/annotation_rounds/_tool_bugs/*.bug"))}
