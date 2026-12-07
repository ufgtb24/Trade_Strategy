"""票 10 的 FU-V5(`.scratch/feature-unification/spec.md`「验证契约」):在 FU-V3 两次保存之后的那份标注(真标注拷贝 + 页面补建)
上,照认引用的规则(后端 path2_web/annotation/mentions.py)数五种文字里的引用:自动匹配按记录种类、按特征名分开数,主动引用
认回的处数,特征定义写到自己名字的处数(不算引用,单列)。只经 read_annotations 读那份拷贝,不写任何东西。

另把每段文字摊成认引用的输入,连同后端的输出写进一个临时 json(含原话,只放会话暂存区),给 fu_v5_cross_check.ts 用前端的
规则逐段再认一遍。

跑法:uv run python <本文件> <两次保存之后的标注目录拷贝> <临时 json>
"""
import collections
import json
import sys

from path2_web.annotation import store
from path2_web.annotation.mentions import mentions
from path2_web.annotation.store import read_annotations

r = read_annotations({"annotation_dir": sys.argv[1]})
st = r["state"]
feats = st["features"]
history = (r.get("name_history") or {}).get("by_name") or None
names = {f["id"]: f["name"] for f in feats}

items = []          # (记录种类, 定义的主人, store.text_marks 的结果)
for p in st["patterns"]:
    if p.get("definition"):
        items.append(("pattern_definition", None, store.text_marks("pattern", p)))
for f in feats:
    if f.get("definition"):
        items.append(("feature_definition", f["id"], store.text_marks("feature", f)))
for c in st["charts"]:
    for b in c.get("boxes") or []:
        if b.get("note"):
            items.append(("box_note", None, store.text_marks("box", b)))
    for rec, kind in [(x, "feedback") for x in c.get("feedback") or []] + [(x, "sample") for x in c.get("samples") or []]:
        if rec.get("lines") or rec.get("note"):
            items.append((kind, None, store.text_marks(kind, rec)))

auto = collections.defaultdict(collections.Counter)      # 记录种类 → 特征名 → 处数
marked = collections.Counter()                           # 记录种类 → 主动引用接上特征的处数
unlinked = collections.Counter()
self_named = collections.Counter()                       # 特征名 → 它自己定义里写到自己的处数(不算引用)
dump = []
for kind, owner, m in items:
    got = mentions(m["body"], kind, feats, owner=owner, history=history, exits=m["exits"])
    for x in got:
        if x.state == "auto_matched" and x.counted:
            auto[kind][names[x.fids[0]]] += 1
        elif x.state == "marked":
            (marked if x.fids else unlinked)[kind] += 1
    if owner:
        own = names[owner]
        alone = mentions(m["body"], kind, [f for f in feats if f["id"] == owner], exits=m["exits"])
        self_named[own] += sum(1 for x in alone if x.state == "auto_matched")
    dump.append({"kind": kind, "owner": owner, "body": m["body"], "exits": [list(x) for x in m["exits"]],
                 "py": [x.as_dict() for x in got]})
json.dump({"features": feats, "history": history, "items": dump}, open(sys.argv[2], "w"), ensure_ascii=False)

kinds = ["feedback", "sample", "pattern_definition", "feature_definition", "box_note"]
print("特征", len(feats), "个;名字历史", "有" if history else "空")
print("段数", {k: sum(1 for i in items if i[0] == k) for k in kinds})
for k in kinds:
    print(f"自动匹配 {k}: {sum(auto[k].values())} {dict(sorted(auto[k].items()))}")
print("自动匹配 合计", sum(sum(c.values()) for c in auto.values()))
print("主动引用接上特征", dict(marked), "合计", sum(marked.values()), ";没接上", dict(unlinked))
print("特征定义写到自己(不算)", {k: v for k, v in self_named.items() if v})
