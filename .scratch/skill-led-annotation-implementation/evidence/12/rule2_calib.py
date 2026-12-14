"""一次性核对(compat.md 第 3 节):拿标注副本里两条现有的特征定义,当成会话起草的稿子过一遍规则二,看拦下哪些字。

    python rule2_calib.py <标注副本目录> <new_step 的 mapping.yaml>
派发:当成从零新建(旧定义为空),看哪些字既不在出处原话里、也没标会话加;
大涨转下跌:同样从零新建一次(出处写的「旧定义」此时不成立),再以它写之前的那句旧定义为底过一次。
"""
import sys

from path2_web.annotation import draft as D
from path2_web.annotation.store import read_annotations

r = read_annotations({"annotation_dir": sys.argv[1], "machine": "pc"})
st, hist = r["state"], r["name_history"]["by_name"]
ledger = D.ledger_rows([f"new_step={sys.argv[2]}"])
for name in ("派发", "大涨转下跌"):
    f = next(x for x in st["features"] if x["name"] == name)
    part = {"target": "feature", "name": name + "_x", "feature": None, "base": "",
            "definition": f["definition"], "pieces": []}
    print("==", name, "(从零新建)")
    for p in D.problems(part, st, history=hist, ledger=ledger):
        print("  ", p)
f = next(x for x in st["features"] if x["name"] == "大涨转下跌")
part = {"target": "feature", "name": "大涨转下跌", "feature": f["id"],
        "base": "先出现一波大涨，然后下跌，使得派发风险变大", "definition": f["definition"], "pieces": []}
print("== 大涨转下跌(以旧定义为底):", D.problems(part, st, history=hist, ledger=ledger))
