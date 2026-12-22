"""一段对话的上下文用量随时间怎么涨:每次模型回话时实际送进去多少 token。只读,一次性。ctx.py <jsonl>"""
import json, sys, datetime as dt
last, seen, out = None, set(), []
P = lambda s: dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
for l in open(sys.argv[1], encoding="utf-8"):
    d = json.loads(l)
    if d.get("type") == "system" and d.get("subtype") == "compact_boundary": out.append((d["timestamp"], "压缩", d.get("compactMetadata")))
    if d.get("type") == "user" and (d.get("origin") or {}).get("kind") == "human" and not d.get("isMeta"):
        c = d["message"]["content"]; c = c if isinstance(c, str) else " ".join(b.get("text", "[图]") for b in c)
        out.append((d["timestamp"], "他", c[:50].replace("\n", " ")))
    if d.get("type") == "assistant" and not d.get("isSidechain"):
        m = d["message"]; u = m.get("usage") or {}
        if m["id"] in seen or m.get("model") == "<synthetic>": continue
        seen.add(m["id"]); n = sum(u.get(k) or 0 for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
        if n: last = n; out.append((d["timestamp"], "回", n, m.get("model")))
prev = 0
for x in out:
    if x[1] == "回":
        if abs(x[2] - prev) > 15000 : print(x[0][5:19], f"{x[2]/1000:.0f}k", x[3]); prev = x[2]
    else: print(x[0][5:19], x[1], x[2])
print("最后", f"{last/1000:.0f}k", "回话次数", len(seen))
