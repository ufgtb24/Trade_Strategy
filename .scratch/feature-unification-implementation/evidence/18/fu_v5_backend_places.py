"""票 18 对 FU-V5 特征定义那一项的页面复核,后端这一半:在 fu_v5_page_count.spec.ts 保存之后另存的那份标注上,用会话的口径
(path2_web/annotation/feature_checks.py 的 by_feature,会话摘要「按特征分组」一节的数据)列出特征定义里的各处引用
(主人、第几行、行里第几个字起、字、指的特征名),和页面上读出的各处逐处比对,打印结论。只经 read_annotations 读那份
拷贝,不写任何东西;不打印定义原文。

跑法:uv run python <本文件> <保存之后的标注目录拷贝> <页面那一半的 JSON> <pattern>
"""
import collections
import json
import sys

from path2_web.annotation import feature_checks
from path2_web.annotation.store import read_annotations

r = read_annotations({"annotation_dir": sys.argv[1]})
st = r["state"]
history = (r.get("name_history") or {}).get("by_name") or None
names = {f["id"]: f["name"] for f in st["features"]}
bf = feature_checks.by_feature(st, sys.argv[3], history=history)
backend = sorted((p.record.rid, p.line, p.at, p.text, names[p.fids[0]], p.state)
                 for g in bf.groups for p in g.places if p.record.kind == "feature_definition")
page = json.load(open(sys.argv[2]))
front = sorted((p["owner_id"], p["line"], p["at"], p["text"], p["feature"], p["state"]) for p in page["page_places"])
by_feature = collections.Counter(x[4] for x in backend)
print(json.dumps({
    "backend_count": len(backend), "page_count": len(front),
    "backend_by_feature": dict(sorted(by_feature.items())),
    "page_by_feature": dict(sorted(page["page_count_by_feature"].items())),
    "only_backend": [list(x[:3]) + [x[4]] for x in backend if x not in front],
    "only_page": [list(x[:3]) + [x[4]] for x in front if x not in backend],
    "same_place_by_place": backend == front,
    "places": [{"owner": x[0], "line": x[1], "at": x[2], "feature": x[4]} for x in backend],
}, ensure_ascii=False, indent=1))
