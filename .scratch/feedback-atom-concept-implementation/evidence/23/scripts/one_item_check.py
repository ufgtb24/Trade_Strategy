"""票 23:用票 22 的算法核一次——下一轮「上一轮以来的变化」把标准化这一批归成一项(只读)。"""
import json, sys
from path2_web.config import load_config
from path2_web.annotation.store import read_annotations
from path2_web.annotation import standardized
from path2_web.annotation.revision import _digest_changes
from path2_web.annotation.changes import pattern_changes
from path2_web.annotation.revision import _find_mapping, _registry

cfg = load_config()
rnd = json.load(open(sys.argv[1], encoding="utf-8"))
prev_seen = rnd["snapshot"]["seen"]
m = _find_mapping("new_step", _registry())[0]
session = m["session"]
raw_prev = read_annotations(cfg, as_of=prev_seen)["state"]
state_prev, std = standardized.prior_state(cfg, session, prev_seen, None)
now = read_annotations(cfg)["state"]
print("上一轮定格时的 seen:", prev_seen)
print("两次定格之间的标准化批次:", [(b.batch, b.date, b.table, len(b.records)) for b in std])
raw = pattern_changes(raw_prev, now, "new_step")
norm = pattern_changes(state_prev, now, "new_step")
print(f"不归一化时逐条报的变化 {len(raw)} 条;归一化后 {len(norm)} 条")
for c in norm:
    print("  归一化后仍报:", {k: c[k] for k in ("kind", "id", "change") if k in c})
print()
print("\n".join(_digest_changes(state_prev, now, "new_step", standardized.change_items(std, "new_step"))))
print("旧 issue 到新组:")
for k, v in standardized.issue_map(std, "new_step").items():
    print(" ", k, "->", v.groups, v.places)
