"""一次性：按批次序号逐步截取（as_of），追踪每条反馈的 note / nodes / issue 演变，含已删的反馈。只读。"""
import json, sys
from path2_web.config import load_config
from path2_web.annotation.store import read_annotations

cfg = load_config()
full = read_annotations(cfg)
n_max = full["machines"]["pc"]["through"]
print("all feedback ids ever:", sorted(full["revs"]["feedback"], key=lambda s: int(s.split("-")[-1])))
hist = {}   # id -> list of (seq, snapshot)
prev = {}
for n in range(1, n_max + 1):
    st = read_annotations(cfg, as_of={"pc": n})["state"]
    cur = {}
    for c in st["charts"]:
        for f in c.get("feedback", []):
            cur[f["id"]] = (c["symbol"], f.get("source"), f.get("answer"), f.get("note"), tuple(f.get("nodes") or ()),
                            f.get("issue"), f["start"], f["end"], f["target"], f.get("dag"))
    for fid in set(prev) | set(cur):
        if prev.get(fid) != cur.get(fid):
            hist.setdefault(fid, []).append((n, cur.get(fid)))
    prev = cur
json.dump(hist, open(sys.argv[1], "w"), ensure_ascii=False, indent=1)
for fid in sorted(hist, key=lambda s: int(s.split("-")[-1])):
    print("=====", fid)
    for n, v in hist[fid]:
        print(" seq", n, json.dumps(v, ensure_ascii=False))
