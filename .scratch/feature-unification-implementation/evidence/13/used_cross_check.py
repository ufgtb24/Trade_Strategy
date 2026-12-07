"""票 13 的核对一:提示按「这个 pattern 用到没有」排,前端(path2_web_ui/src/annotate/hints.ts 的 buildHintPool + 档)
和后端 path2_web/annotation/feature_checks.py 的 used_features 算出的「用到的特征」必须是同一批。

在真标注的只读拷贝上:只经 read_annotations 读,mapping 只经 mapping.read_mappings 读;把读结果和各 pattern 的 mapping
写进一个临时 json(含原话,只放会话暂存区),同时打出后端每个 pattern 用到的特征编号。前端一侧 used_cross_check.ts
读同一个 json 算一遍,逐 pattern 比。

跑法:uv run python <本文件> <标注目录拷贝> <临时 json>
"""
import json
import sys

from path2_web import mapping as mapping_mod
from path2_web.annotation import feature_checks
from path2_web.annotation.store import read_annotations
from path2_web.discovery import PatternRegistry

r = read_annotations({"annotation_dir": sys.argv[1]})
st = r["state"]
history = (r.get("name_history") or {}).get("by_name") or None
maps = mapping_mod.read_mappings(PatternRegistry())
backend = {}
for p in st["patterns"]:
    ms = [m for m in maps if m["pattern"] == p["name"]]
    m = ms[0] if len(ms) == 1 else None
    backend[p["name"]] = sorted(feature_checks.used_features(st, p["name"], m, history=history))
print("后端每个 pattern 用到的特征数:", {k: len(v) for k, v in backend.items()})
with open(sys.argv[2], "w", encoding="utf-8") as f:
    json.dump({"read": {"state": st, "name_history": r.get("name_history")},
               "mappings": [{"pattern": m["pattern"], "features": m["features"]} for m in maps],
               "backend": backend}, f, ensure_ascii=False)
