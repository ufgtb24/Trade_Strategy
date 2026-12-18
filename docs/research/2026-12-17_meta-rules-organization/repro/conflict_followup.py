"""执行者看到跑器报 conflict? 之后，有没有去读 test-suite 正文（一次性脚本）。
判据：同一子代理转录里，第一次出现 'conflict?: ' 的工具结果之后，是否出现含 test-suite 正文「跑全量」一节原文的工具结果。"""
import json, sys
from pathlib import Path
ROOT = Path.home() / ".claude/projects"
SKILL_MARK = "并行时没过的文件会单独重跑一次"
for f in sorted(ROOT.glob("-home-yu*/*/subagents/*.jsonl")):
    seen = read_before = read_after = False
    for line in f.open(encoding="utf-8", errors="replace"):
        try: d = json.loads(line)
        except Exception: continue
        c = (d.get("message") or {}).get("content")
        if not isinstance(c, list): continue
        for b in c:
            if isinstance(b, dict) and b.get("type") == "tool_result":
                x = b.get("content")
                t = "\n".join(y.get("text", "") for y in x if isinstance(y, dict)) if isinstance(x, list) else str(x)
                if SKILL_MARK in t:
                    if seen: read_after = True
                    else: read_before = True
                if ("conflict?: " in t and "final:" in t) or ("\nconflict?: tests/" in t) or ("\nconflict?: cmd:" in t):
                    seen = True
    if seen:
        print(f.relative_to(ROOT).parts[0][-22:], f.name[:30], "read_before" if read_before else "", "read_after" if read_after else "NOT_READ_AFTER")
