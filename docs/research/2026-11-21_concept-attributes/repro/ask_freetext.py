"""一次性：从本机 cc 会话记录里取 AskUserQuestion 中用户自己打字（不是点选项）的回答，连同对应的问题。
用法：uv run python ask_freetext.py <jsonl>...  只读，输出到 stdout。"""
import json, re, sys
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
                labels = {opt.get("label", "") for q in asks[p["tool_use_id"]].get("questions", []) for opt in q.get("options", [])}
                qmap = {q.get("question", ""): q for q in asks[p["tool_use_id"]].get("questions", [])}
                for qtext, ans in re.findall(r'"(.+?)"="(.+?)"(?:,|\.)\s', s + " ", flags=re.S):
                    if ans in labels:
                        continue
                    print("==", path.rsplit("/", 1)[-1][:8], o.get("timestamp", "")[:16])
                    print("  Q:", qtext[:400].replace("\n", " / "))
                    print("  A:", ans[:1500].replace("\n", " / "))
