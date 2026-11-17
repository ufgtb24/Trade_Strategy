"""defender 一次性：当前工作区 app 下，4 条整族反馈的状态、同一次形状上还在买的日子离反馈范围多远(交易日)。
只读：标注经 read_annotations；行情经 run_app(读 view_dataset_dir = datasets/pkls_until_20251231)。"""
import bisect
from path2_web.annotation import match
from path2_web.annotation.revision import _run_all, _find_mapping, _registry, _pattern_objects
from path2_web.annotation.store import read_annotations
from path2_web.config import load_config

cfg = load_config()
reg = _registry()
m, mod = _find_mapping("new_step", reg)
state = read_annotations(cfg)["state"]
_, fbs = _pattern_objects(state, "new_step")
fam = {k: v for k, v in fbs.items() if v["target"] == "family"}
buys, missing = _run_all(mod, cfg, {v["symbol"] for v in fam.values()}, m["reference"])
for fid, fb in sorted(fam.items()):
    b = buys[fb["symbol"]]
    st = match.feedback_status(fb, b)
    dates = list(b.dates)
    def idx(d):
        return bisect.bisect_left(dates, d)
    s, e = idx(fb["start"]), idx(fb["end"])
    print(f"{fid} {fb['symbol']} 范围 {fb['start']}~{fb['end']} 存下 {fb['reference']['spans']} 状态 {st}")
    print("   note:", fb.get("note"))
    for i in match.same_shape_hits(fb, b):
        h = b.hits[i]
        for d in h.buy_days:
            k = idx(d)
            off = 0 if s <= k <= e else (k - e if k > e else k - s)
            print(f"   同一次形状 hit#{i} 基准 {h.spans} 买 {d} 离范围 {off:+d} 根")
