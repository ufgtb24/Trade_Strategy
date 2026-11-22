"""一次性：在会话记录里找含某段文字的用户消息，打印它前面最近一条较长的 assistant 正文末尾，用来核对「这个词是谁先说的」。
用法：uv run python prev_assistant.py <jsonl> <用户消息里的片段> [打印字数]  只读。"""
import json, sys
path, frag = sys.argv[1], sys.argv[2]
n = int(sys.argv[3]) if len(sys.argv) > 3 else 2500
rows = [json.loads(l) for l in open(path, encoding="utf-8")]
for i, o in enumerate(rows):
    c = o.get("message", {}).get("content") if o.get("type") == "user" else None
    t = c if isinstance(c, str) else "\n".join(p.get("text", "") for p in c if isinstance(p, dict) and p.get("type") == "text") if isinstance(c, list) else ""
    if frag not in t:
        continue
    for j in range(i - 1, 0, -1):
        r = rows[j]
        if r.get("type") != "assistant":
            continue
        txt = "\n".join(p.get("text", "") for p in r["message"].get("content", []) if isinstance(p, dict) and p.get("type") == "text")
        if len(txt) > 150:
            print("=== user@", o.get("timestamp"), "| prev assistant@", r.get("timestamp"))
            print(txt[-n:])
            break
    break
