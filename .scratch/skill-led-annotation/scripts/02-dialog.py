"""票 02：按时间窗列一个会话的对话（用户的字 + 会话的正文，不含工具调用细节），只读。
用法：python3 02-dialog.py <会话id前缀> <起 UTC ISO> <止 UTC ISO> [每条最多字数]
时间按 UTC 比较（jsonl 原样），显示时换成本机时区（EST）。"""
import json, sys, glob, datetime
SRC = "/home/yu/.claude/projects/-home-yu-PycharmProjects-Trade-Strategy"
sid, t0, t1 = sys.argv[1], sys.argv[2], sys.argv[3]
cap = int(sys.argv[4]) if len(sys.argv) > 4 else 600
f = glob.glob(f"{SRC}/{sid}*.jsonl")[0]
def loc(ts):
    return datetime.datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone().strftime("%m-%d %H:%M")
for line in open(f, encoding="utf-8"):
    d = json.loads(line)
    ts = d.get("timestamp") or ""
    if not (t0 <= ts <= t1) or d.get("isSidechain"):
        continue
    msg = d.get("message") if isinstance(d.get("message"), dict) else {}
    c = msg.get("content")
    items = [{"type": "text", "text": c}] if isinstance(c, str) else (c or [])
    for it in items:
        if not isinstance(it, dict):
            continue
        if it.get("type") == "text" and it.get("text", "").strip():
            t = it["text"].strip()
            if t.startswith(("<local-command", "<system-reminder", "Base directory", "<task-notification")):
                continue
            who = "用户" if d.get("type") == "user" else "会话"
            print(f"[{loc(ts)} {who}] {t[:cap]}{' …' if len(t) > cap else ''}\n")
        elif it.get("type") == "tool_use" and it.get("name") in ("AskUserQuestion", "Skill", "Agent", "Write"):
            inp = it.get("input", {})
            brief = inp.get("skill") or inp.get("description") or inp.get("file_path") or ""
            if it.get("name") == "AskUserQuestion":
                brief = " / ".join(q.get("question", "")[:120] for q in inp.get("questions", []))
            print(f"[{loc(ts)} 会话调 {it['name']}] {brief[:400]}\n")
        elif it.get("type") == "tool_result" and d.get("type") == "user":
            cc = it.get("content")
            s = cc if isinstance(cc, str) else " ".join(x.get("text", "") for x in cc if isinstance(x, dict)) if isinstance(cc, list) else ""
            if s.startswith(("Your questions", "The user answered", "The user doesn't")):
                print(f"[{loc(ts)} 用户作答] {s[:cap]}\n")
