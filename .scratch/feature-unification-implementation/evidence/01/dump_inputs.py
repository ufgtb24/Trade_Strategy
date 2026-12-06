"""票 01 的核对:把标注目录一份拷贝里的全部原话(反馈、样本各行 body;旧写法 note;pattern 定义;特征定义;框 note)摊成
认引用的输入,连同后端的输出,写进一个临时 json(不入库,里面有原话),给 cross_check.ts 读。
跑法:uv run python <本文件> <标注目录拷贝> <输出 json>。"""
import sys, json
from path2_web.annotation.store import read_annotations
from path2_web.annotation.mentions import mentions
st = read_annotations({"annotation_dir": sys.argv[1]})["state"]
feats = st["features"]
items = []
for p in st["patterns"]:
    if p.get("definition"): items.append(("pattern_definition", None, p["definition"]))
for f in feats:
    if f.get("definition"): items.append(("feature_definition", f["id"], f["definition"]))
for c in st["charts"]:
    for b in c.get("boxes") or []:
        if b.get("note"): items.append(("box_note", None, b["note"]))
    for r, kind in [(x, "feedback") for x in c.get("feedback") or []] + [(x, "sample") for x in c.get("samples") or []]:
        if r.get("lines"):
            for l in r["lines"]: items.append((kind, None, l["body"]))
        elif r.get("note"):
            items.append((kind, None, r["note"]))
out = [{"kind": k, "owner": o, "body": b, "py": [m.as_dict() for m in mentions(b, k, feats, owner=o)]} for k, o, b in items]
json.dump({"features": feats, "items": out}, open(sys.argv[2], "w"), ensure_ascii=False)
print(len(out), "段;", sum(len(i["py"]) for i in out), "处")
