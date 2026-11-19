"""一次性：按批次序号逐步截取（as_of）重放标注，追踪特征（名、定义）、pattern 定义、底部平稳 / 触底放量相关的框与属性、
样本 note 的演变（含已删的）。批次时间取自 read_annotations 返回的 revs 引用（引用里带批次文件名，文件名含时间戳），
不自己解析 annotations/ 下的文件。只读。
用法：uv run python history.py <输出 json>
"""
import json, sys
from path2_web.config import load_config
from path2_web.annotation.store import read_annotations

cfg = load_config()
full = read_annotations(cfg)
n_max = full["machines"]["pc"]["through"]
hist = {}
prev = {}
for n in range(1, n_max + 1):
    r = read_annotations(cfg, as_of={"pc": n})
    st = r["state"]
    cur = {}
    for f in st["features"]:
        cur[("feature", f["id"])] = (f.get("name"), f.get("definition"))
    for p in st["patterns"]:
        cur[("pattern", p["name"])] = (p.get("definition"),)
    for c in st["charts"]:
        for b in c["boxes"]:
            cur[("box", b["id"])] = (c["symbol"], b["feature"], b["start"], b["end"], json.dumps(b.get("attrs"), ensure_ascii=False),
                                     b.get("note"))
        for s in c["samples"]:
            cur[("sample", s["id"])] = (c["symbol"], s["date"], s.get("pattern"), s.get("judgment"), s.get("note"))
    for k in set(prev) | set(cur):
        if prev.get(k) != cur.get(k):
            kind = {"feature": "feature", "pattern": "pattern", "box": "box", "sample": "sample"}[k[0]]
            ref = r["revs"].get(kind, {}).get(k[1])
            hist.setdefault(f"{k[0]}:{k[1]}", []).append({"seq": n, "ref": ref, "value": cur.get(k)})
    prev = cur
json.dump(hist, open(sys.argv[1], "w"), ensure_ascii=False, indent=1)
print("revs kinds", list(full["revs"].keys()))
for key in sorted(hist):
    if key.startswith(("feature", "pattern")) or key.startswith("sample"):
        print("=====", key)
        for h in hist[key]:
            print(" seq", h["seq"], h["ref"], json.dumps(h["value"], ensure_ascii=False)[:400])
