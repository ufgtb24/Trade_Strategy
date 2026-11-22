"""一次性：从本机 cc 会话记录里取出 AskUserQuestion 的问题与用户的回答（含用户自己打的 Other 文字）。
用法：uv run python ask_answers.py <jsonl>...  只读，输出到 stdout。"""
import json, sys
for path in sys.argv[1:]:
    asks = {}
    for line in open(path, encoding="utf-8"):
        try:
            o = json.loads(line)
        except Exception:
            continue
        c = o.get("message", {}).get("content")
        if not isinstance(c, list):
            continue
        for p in c:
            if not isinstance(p, dict):
                continue
            if p.get("type") == "tool_use" and p.get("name") == "AskUserQuestion":
                asks[p["id"]] = p.get("input", {})
            elif p.get("type") == "tool_result" and p.get("tool_use_id") in asks:
                cc = p.get("content")
                s = cc if isinstance(cc, str) else " ".join(x.get("text", "") for x in cc if isinstance(x, dict)) if isinstance(cc, list) else ""
                qs = [q.get("question", "")[:160] for q in asks[p["tool_use_id"]].get("questions", [])]
                print("==", path.rsplit("/", 1)[-1][:8], o.get("timestamp", "")[:16])
                for q in qs:
                    print("  Q:", q.replace("\n", " / "))
                print("  A:", s[:1500].replace("\n", " / "))
