"""一次性：在会话记录里找含某段文字的用户消息，打印它后面第一条较长的 assistant 正文开头，用来核会话怎么回的。
用法：uv run python next_assistant.py <jsonl> <用户消息里的片段> [打印字数]  只读。"""
import json, sys
path, frag = sys.argv[1], sys.argv[2]
n = int(sys.argv[3]) if len(sys.argv) > 3 else 1500
rows = [json.loads(l) for l in open(path, encoding="utf-8")]
for i, o in enumerate(rows):
    c = o.get("message", {}).get("content") if o.get("type") == "user" else None
    t = c if isinstance(c, str) else "\n".join(p.get("text", "") for p in c if isinstance(p, dict) and p.get("type") == "text") if isinstance(c, list) else ""
    if frag not in t:
        continue
    for r in rows[i + 1:]:
        if r.get("type") != "assistant":
            continue
        txt = "\n".join(p.get("text", "") for p in r["message"].get("content", []) if isinstance(p, dict) and p.get("type") == "text")
        if len(txt) > 150:
            print("=== user@", o.get("timestamp"), "| next assistant@", r.get("timestamp"))
            print(txt[:n])
            break
    break
