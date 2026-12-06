"""票 01 的核对:在标注目录的一份拷贝上跑会话「被点名的特征」,逐处列出,并标出那条记录里有没有原子「持续放量」
(不抄原话)。跑法:uv run python <本文件> <标注目录拷贝>。改动前后各跑一次,输出即 named-before.txt / named-after.txt。"""
import sys
from path2_web.annotation.store import read_annotations
from path2_web.annotation import feature_checks as FC
st = read_annotations({"annotation_dir": sys.argv[1]})["state"]
recs = {}
for c in st["charts"]:
    for r in (c.get("feedback") or []) + (c.get("samples") or []):
        recs[r["id"]] = r
for p in st["patterns"]:
    for n in FC.named_features(st, p["name"]):
        print(f"{p['name']} {n.fid} {n.name} 处数={len(n.places)}")
        for where, name in n.places:
            r = recs.get(where)
            atoms = [e["atom"] for l in r["lines"] for e in l["body"] if not isinstance(e, str)] if r and r.get("lines") else []
            flag = "pattern 定义" if r is None else ("原子「持续放量」在这条记录里" if "持续放量" in atoms else "没有原子「持续放量」")
            print(f"  {where} 「{name}」  [{flag}]")
