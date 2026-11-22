"""一次性：只读导出当前标注全部内容（特征及定义、pattern 定义、框及属性/note、样本 note、反馈），只经 read_annotations 读。
用法：uv run python dump_state.py <输出 json>
"""
import json, sys
from collections import Counter
from path2_web.config import load_config
from path2_web.annotation.store import read_annotations

r = read_annotations(load_config())
st = r["state"]
out = {"machines": r["machines"], "keys": list(st.keys()), "features": st["features"], "patterns": st["patterns"],
       "feedback": [], "samples_with_note": [], "boxes": [], "sample_counts": Counter(), "issues": st.get("issues")}
for c in st["charts"]:
    sym = c["symbol"]
    for f in c.get("feedback", []):
        out["feedback"].append({"symbol": sym, **f})
    for s in c["samples"]:
        out["sample_counts"][f'{s["pattern"]}:{s["judgment"]}'] += 1
        if s.get("note"):
            out["samples_with_note"].append({"symbol": sym, **s})
    for b in c["boxes"]:
        out["boxes"].append({"symbol": sym, **b})
out["sample_counts"] = dict(out["sample_counts"])
json.dump(out, open(sys.argv[1], "w"), ensure_ascii=False, indent=1, default=str)
print("state keys", list(st.keys()))
print("features", len(out["features"]), "patterns", len(out["patterns"]), "feedback", len(out["feedback"]),
      "samples_with_note", len(out["samples_with_note"]), "boxes", len(out["boxes"]))
print("machines", r["machines"], "conflicts", len(r["conflicts"]))
