"""一次性核对(legacy.md):标记出现之前会话代写的批次,照账本「已写进定义」与写定义脚本的提交认出的三批,写进配置
drafted_legacy 之后读出的样子。只读一份标注副本与 mapping,不写任何文件。

    python legacy.py <标注副本目录> <new_step 的 mapping.yaml>
打印:三批各改了哪个定义(写之前 / 之后的字数);定义逐行出处(会话代写的行);和 mapping 会话段最近一次定格比,
「上一轮以来的变化」里单列成 drafted 的项与其余项。
"""
import sys

import yaml

from path2_web.annotation import authorship, changes, store

LEGACY = ["pc-20261117T092851.171Z-301",       # 账本 plateau.no_overhead 行「2026-11-17 已写进定义」(pattern new_step)
          "pc-20261202T100841.960Z-323",       # 账本「2026-12-02 已写进定义（特征 派发）」
          "upc-20261212T100331.947Z-23"]       # 账本「2026-12-12 已写进定义（特征 大涨转下跌）」
adir, mapping = sys.argv[1], sys.argv[2]
cfg = {"annotation_dir": adir, "machine": "pc", "drafted_legacy": LEGACY}
st = store.read_annotations(cfg)["state"]
names = {f["id"]: f["name"] for f in st["features"]}
print("== drafted(配置点名的旧批次)")
for d in st["drafted"]:
    print(f"  {d['batch']}  {d['kind']} {d['id']} {names.get(d['id'], '')}  定义 "
          f"{len((d['before'] or {}).get('definition') or '')} 字 → {len(d['after'].get('definition') or '')} 字")
print("== 定义逐行出处(会话代写的行号,从 1 数)")
for (kind, oid), tags in authorship.line_authors(st).items():
    rows = [i + 1 for i, t in enumerate(tags) if t]
    print(f"  {kind} {oid} {names.get(oid, '')}: 共 {len(tags)} 行,会话代写 {rows}")
seen = (yaml.safe_load(open(mapping, encoding="utf-8"))["session"]["snapshot"]["seen"])
old = store.read_annotations(cfg, as_of=seen)["state"]
items = changes.pattern_changes(old, st, "new_step")
print(f"== 和最近一次定格 {seen} 比")
for c in items:
    if c["kind"] == "drafted":
        print(f"  drafted {c['id']} {c['target']} {c['of']} {names.get(c['of'], '')}: "
              f"{[x['change'] for x in c['items']]}")
other = [(c["kind"], c["id"], c["change"]) for c in items if c["kind"] != "drafted"]
print(f"  其余 {len(other)} 项;其中定义相关:{[x for x in other if x[0] in ('pattern', 'feature')]}")
plain = changes.pattern_changes(store.read_annotations({**cfg, 'drafted_legacy': []}, as_of=seen)["state"],
                                store.read_annotations({**cfg, 'drafted_legacy': []})["state"], "new_step")
print(f"== 不配置旧批次时同一比较:定义相关 "
      f"{[(c['kind'], c['id'], c['change']) for c in plain if c['kind'] in ('pattern', 'feature')]}")
