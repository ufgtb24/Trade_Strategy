"""一次性只读：打印特征（名、定义、用到它的框数与属性数）、pattern 定义、样本计数。只经 read_annotations 读。
用法：uv run python <本文件> <输出 json>
"""
import json, sys
from collections import Counter
from path2_web.config import load_config
from path2_web.annotation.store import read_annotations

st = read_annotations(load_config())["state"]
use = Counter()
for c in st["charts"]:
    for b in c["boxes"]:
        for k, v in b.items():
            if isinstance(v, str) and v.startswith("w-"):
                use[v] += 1
            if isinstance(v, list):
                for x in v:
                    if isinstance(x, str) and x.startswith("w-"):
                        use[x] += 1
                    if isinstance(x, dict):
                        for y in x.values():
                            if isinstance(y, str) and y.startswith("w-"):
                                use[y] += 1
out = {"features": st["features"], "patterns": st["patterns"], "feature_use": dict(use),
       "box_example": next((b for c in st["charts"] for b in c["boxes"]), None)}
json.dump(out, open(sys.argv[1], "w"), ensure_ascii=False, indent=1, default=str)
print(json.dumps(out, ensure_ascii=False, indent=1, default=str)[:6000])
