"""一次性：从本机 cc 会话记录里只取用户亲手打的消息（不含工具结果、不含 teammate / 系统注入），按时间列出。
用法：uv run python user_msgs.py <会话 jsonl> [关键词...]
只读；输出到 stdout。"""
import json, sys

path = sys.argv[1]
kws = sys.argv[2:]
for line in open(path, encoding="utf-8"):
    try:
        o = json.loads(line)
    except Exception:
        continue
    if o.get("type") != "user" or o.get("isMeta") or o.get("isSidechain"):
        continue
    m = o.get("message", {})
    c = m.get("content")
    texts = []
    if isinstance(c, str):
        texts.append(c)
    elif isinstance(c, list):
        for p in c:
            if isinstance(p, dict) and p.get("type") == "text":
                texts.append(p.get("text", ""))
    t = "\n".join(texts).strip()
    if not t or t.startswith("<teammate-message") or t.startswith("<command-") or t.startswith("<local-command") or "tool_use_id" in t:
        continue
    if t.startswith("<system-reminder>") or t.startswith("Caveat:"):
        continue
    if kws and not any(k in t for k in kws):
        continue
    print("=====", o.get("timestamp"))
    print(t[:3000])
