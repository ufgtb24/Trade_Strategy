"""票 09 合回前告知:在真标注的一份拷贝上重数 spec 第 14 节里的计数。只读拷贝,不写任何东西。"""
import sys, collections
from path2_web.config import load_config
from path2_web.annotation.store import read_annotations, text_marks
from path2_web.annotation.mentions import mentions

cfg = load_config()
cfg["annotation_dir"] = sys.argv[1]
r = read_annotations(cfg)
st = r["state"]
feats = st["features"]
names = {f["name"].strip() for f in feats}
former = set((r.get("name_history") or {}).get("by_name", {}).keys())
fbs = [f for c in st["charts"] for f in c.get("feedback", [])]
sms = [s for c in st["charts"] for s in c["samples"]]
print("features", len(feats), [f["name"] for f in feats])
print("feedback", len(fbs), "blind", sum(f["source"] != "picked" for f in fbs), "samples", len(sms))
# 主动引用(原子)
atoms = collections.Counter()
atom_places = collections.defaultdict(set)
for rec in fbs + sms:
    for l in rec.get("lines", []):
        for e in l["body"]:
            if isinstance(e, dict) and "atom" in e:
                atoms[e["atom"]] += 1
                atom_places[e["atom"]].add(rec["id"])
print("主动引用处数(元素)", sum(atoms.values()), "原子个数", len(atoms))
print("每个原子的记录数", {a: len(p) for a, p in atom_places.items()})
backfill = [a for a in atoms if a.strip() not in names and a.strip() not in former]
same_name = [a for a in atoms if a.strip() in names]
print("会补建的只有名字的特征", len(backfill), backfill)
print("和已有特征同名的原子", same_name)
# 自动匹配:按记录种类
def auto(kind, value, owner=None):
    m = text_marks(kind, value)
    out = []
    for x in mentions(m["body"], {"feature": "feature_definition", "pattern": "pattern_definition"}.get(kind, kind), feats,
                      owner=owner, exits=m["exits"]):
        if x.state == "auto_matched" and x.counted:
            out.append(x.text)
    return out
fa = collections.Counter(t for f in fbs for t in auto("feedback", f))
sa = collections.Counter(t for s in sms for t in auto("sample", s))
pa = collections.Counter(t for p in st["patterns"] for t in auto("pattern", p))
da = collections.Counter(t for f in feats for t in auto("feature", f, owner=f["id"]))
print("自动匹配 feedback", sum(fa.values()), dict(fa))
print("自动匹配 sample", sum(sa.values()), dict(sa))
print("自动匹配 pattern 定义", sum(pa.values()), dict(pa))
print("自动匹配 特征定义", sum(da.values()), dict(da))
exits = sum(1 for rec in fbs + sms for l in rec.get("lines", []) for e in l["body"] if isinstance(e, dict) and "exit" in e)
print("已有的退出", exits, "note_exits", sum("note_exits" in x for x in fbs + sms))

# 模拟票 10 的补建(只在内存里):9 个原子各加一条只有名字的特征,再数一遍自动匹配
feats2 = feats + [{"id": f"w-sim-{i}", "name": a} for i, a in enumerate(backfill)]
def auto2(kind, value, owner=None):
    m = text_marks(kind, value)
    return [x.text for x in mentions(m["body"], {"feature": "feature_definition", "pattern": "pattern_definition"}.get(kind, kind),
                                     feats2, owner=owner, exits=m["exits"]) if x.state == "auto_matched" and x.counted]
fa2 = collections.Counter(t for f in fbs for t in auto2("feedback", f))
sa2 = collections.Counter(t for s in sms for t in auto2("sample", s))
pa2 = collections.Counter(t for p in st["patterns"] for t in auto2("pattern", p))
da2 = collections.Counter(t for f in feats for t in auto2("feature", f, owner=f["id"]))
print("补建后 自动匹配 feedback", sum(fa2.values()), dict(fa2))
print("补建后 自动匹配 sample", sum(sa2.values()), dict(sa2))
print("补建后 自动匹配 pattern 定义", sum(pa2.values()), dict(pa2))
print("补建后 自动匹配 特征定义", sum(da2.values()), dict(da2))
marked2 = sum(1 for rec in fbs + sms for l in rec.get("lines", []) for x in mentions(text_marks("feedback", {"lines": [l], "note": ""})["body"], "feedback", feats2) if x.state == "marked" and x.counted)
print("补建后 主动引用接上特征的处数", marked2)
