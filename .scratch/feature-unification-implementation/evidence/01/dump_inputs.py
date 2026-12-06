"""票 01 的核对:把标注目录一份拷贝里的全部原话(反馈、样本、pattern 定义、特征定义、框 note,每条记录一段)经 store.text_marks
摊成认引用的输入(只带原子的 body 加退出的各处),连同后端的输出,写进一个临时 json(不入库,里面有原话),给 cross_check.ts 读。
跑法:uv run python <本文件> <标注目录拷贝> <输出 json>。"""
import sys, json
from path2_web.annotation import store
from path2_web.annotation.store import read_annotations
from path2_web.annotation.mentions import mentions
st = read_annotations({"annotation_dir": sys.argv[1]})["state"]
feats = st["features"]
items = []        # (记录种类, 定义的主人, store.text_marks 的结果):只带原子的 body 加退出的各处
for p in st["patterns"]:
    if p.get("definition"): items.append(("pattern_definition", None, store.text_marks("pattern", p)))
for f in feats:
    if f.get("definition"): items.append(("feature_definition", f["id"], store.text_marks("feature", f)))
for c in st["charts"]:
    for b in c.get("boxes") or []:
        if b.get("note"): items.append(("box_note", None, store.text_marks("box", b)))
    for r, kind in [(x, "feedback") for x in c.get("feedback") or []] + [(x, "sample") for x in c.get("samples") or []]:
        if r.get("lines") or r.get("note"):
            items.append((kind, None, store.text_marks(kind, r)))
out = [{"kind": k, "owner": o, "body": m["body"], "exits": [list(x) for x in m["exits"]],
        "py": [x.as_dict() for x in mentions(m["body"], k, feats, owner=o, exits=m["exits"])]} for k, o, m in items]
json.dump({"features": feats, "items": out}, open(sys.argv[2], "w"), ensure_ascii=False)
print(len(out), "段;", sum(len(i["py"]) for i in out), "处")
