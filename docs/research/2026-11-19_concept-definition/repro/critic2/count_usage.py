"""一次性只读：A1 第 1 条用到的计数——每个特征当框用几次、当属性填「有 / 没有」各几次、样本计数；
以及反馈 note 里出现「底部平稳 / 派发 / 支撑 / 出货 / 离场 / 吸筹」的条目。只经 read_annotations 读。
用法：uv run python <本文件>
"""
from collections import Counter
from path2_web.config import load_config
from path2_web.annotation.store import read_annotations

st = read_annotations(load_config())["state"]
box, attr_t, attr_f = Counter(), Counter(), Counter()
for c in st["charts"]:
    for b in c["boxes"]:
        box[b["feature"]] += 1
        for k, v in (b.get("attrs") or {}).items():
            (attr_t if v else attr_f)[k] += 1
print("box", dict(box)); print("attr true", dict(attr_t)); print("attr false", dict(attr_f))
print(Counter((s["pattern"], s["judgment"]) for c in st["charts"] for s in c["samples"]))
seen = set()
for c in st["charts"]:
    for f in c.get("feedback", []):
        n = f.get("note") or ""
        for kw in ["底部平稳", "派发", "支撑", "出货", "离场", "吸筹"]:
            if kw in n and (f.get("id"), kw) not in seen:
                seen.add((f.get("id"), kw))
                print(c["symbol"], f.get("id"), f.get("issue"), kw, "|", n.replace("\n", " ")[:160])
