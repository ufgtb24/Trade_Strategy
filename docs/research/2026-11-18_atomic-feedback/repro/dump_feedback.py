"""一次性：只读导出当前标注里的反馈、负样本 note、框 note，供原子拆分。只经 read_annotations 读。"""
import json, sys
from collections import Counter, defaultdict
from path2_web.config import load_config
from path2_web.annotation.store import read_annotations

r = read_annotations(load_config())
st = r["state"]
out = {"machines": r["machines"], "features": st["features"], "patterns": st["patterns"],
       "feedback": [], "samples_with_note": [], "boxes_with_note": [], "sample_counts": Counter()}
for c in st["charts"]:
    sym = c["symbol"]
    for f in c.get("feedback", []):
        out["feedback"].append({"symbol": sym, **f})
    for s in c["samples"]:
        out["sample_counts"][f'{s["pattern"]}:{s["judgment"]}'] += 1
        if s.get("note"):
            out["samples_with_note"].append({"symbol": sym, **s})
    for b in c["boxes"]:
        if b.get("note"):
            out["boxes_with_note"].append({"symbol": sym, **b})
out["sample_counts"] = dict(out["sample_counts"])
json.dump(out, open(sys.argv[1], "w"), ensure_ascii=False, indent=1, default=str)
print("feedback", len(out["feedback"]), "samples_with_note", len(out["samples_with_note"]),
      "boxes_with_note", len(out["boxes_with_note"]))
print("conflicts", len(r["conflicts"]), "machines", r["machines"])
