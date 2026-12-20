"""列一份对话记录里会话调的 annotation-round 命令(哪个脚本、子命令)、读了哪几份说明、工具输出里的拒绝(没写/没摆/没挪/没做/没记/没通过)。
用法: uv run python session_calls.py <jsonl> [--calls|--reads|--refusals|--count]"""
import json, re, sys
from collections import Counter
path, mode = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "--count")
uses = {}
rows = []
for i, line in enumerate(open(path, encoding="utf-8"), 1):
    try: d = json.loads(line)
    except ValueError: continue
    m = d.get("message") or {}
    c = m.get("content")
    if not isinstance(c, list): continue
    for x in c:
        if not isinstance(x, dict): continue
        if x.get("type") == "tool_use":
            uses[x["id"]] = (i, x["name"], x.get("input") or {})
            rows.append((i, "use", x["name"], x.get("input") or {}, d.get("isSidechain")))
        elif x.get("type") == "tool_result":
            t = x.get("content")
            if isinstance(t, list): t = "\n".join(y.get("text", "") for y in t if isinstance(y, dict))
            rows.append((i, "res", x.get("tool_use_id"), t or "", d.get("isSidechain")))
SCR = re.compile(r"annotation-round/scripts/(\w+)\.py|\$(?:P|S)\b")
if mode == "--count":
    n = Counter()
    for r in rows:
        if r[1] == "use" and r[2] == "Bash":
            cmd = r[3].get("command", "")
            for m in re.finditer(r"annotation-round/scripts/(\w+)\.py", cmd): n[m.group(1)] += 1
    print(n.most_common())
    reads = Counter()
    for r in rows:
        if r[1] == "use":
            s = json.dumps(r[3], ensure_ascii=False)
            for m in re.finditer(r"annotation-round/(references/[\w-]+\.md|SKILL\.md)", s): reads[m.group(1)] += 1
    print(reads.most_common())
elif mode == "--calls":
    for r in rows:
        if r[1] == "use" and r[2] == "Bash" and ("annotation-round" in r[3].get("command", "") or "round_digest" in r[3].get("command","")):
            print(r[0], r[3]["command"].replace("\n", " ⏎ ")[:420])
elif mode == "--refusals":
    for r in rows:
        if r[1] == "res" and re.search(r"^(没写|没摆|没挪|没做|没记|没判|没改|定格没做成|读不了|读不出|usage:|.*error:)|没通过，", r[3], re.M):
            u = uses.get(r[2])
            print(r[0], "<-", (u[2].get("command", "") if u else "")[:200].replace("\n", " "), "\n    =>", r[3][:700].replace("\n", "\n       "))
