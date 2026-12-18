"""各项目转录里 Read 调用带 offset/limit 的比例，按文件大小、行数和扩展名分层（一次性脚本）。
用于判 TS「读文件省上下文」一条是不是 no-op。Read 工具单次读有上限（默认 2000 行、约 25k token），
读不完的文件不管有没有规则都得分段读，所以只比「一次读得完」那一层才有意义。
限制：文件大小与行数取现在磁盘上的，已删除的文件（含已删 worktree 里的）被排除。"""
import json, os, sys
from collections import defaultdict
from pathlib import Path
ROOT = Path.home() / ".claude/projects"

def band(p):
    try:
        sz = os.path.getsize(p)
        with open(p, 'rb') as fh: n = fh.read().count(b'\n')
    except Exception:
        return None
    if sz < 15000: return None
    fits = n <= 2000 and sz <= 50000   # 约一次读得完（中文 50KB 约 1.7 万字、2 万 token 上下）
    return ('一次读得完' if fits else '读不完') + ('·' + (os.path.splitext(p)[1] or '无扩展名'))

for proj in sys.argv[1:]:
    st = defaultdict(lambda: [0, 0])
    for f in (ROOT / proj).rglob("*.jsonl"):
        for line in f.open(encoding="utf-8", errors="replace"):
            if '"Read"' not in line: continue
            try: d = json.loads(line)
            except Exception: continue
            c = (d.get("message") or {}).get("content")
            if not isinstance(c, list): continue
            for b in c:
                if isinstance(b, dict) and b.get("type") == "tool_use" and b.get("name") == "Read":
                    i = b.get("input", {}); k = band(i.get("file_path", ""))
                    if not k: continue
                    st[k][0] += 1
                    if "offset" in i or "limit" in i: st[k][1] += 1
    print("==", proj)
    agg = defaultdict(lambda: [0, 0])
    for k, (t, p) in sorted(st.items(), key=lambda x: -x[1][0]):
        agg[k.split('·')[0]][0] += t; agg[k.split('·')[0]][1] += p
        if t >= 10: print(f"  {k}\t{t}\t{p}\t{p/t:.0%}")
    for k, (t, p) in agg.items(): print(f"  [合计]{k}\t{t}\t{p}\t{p/t:.0%}")
