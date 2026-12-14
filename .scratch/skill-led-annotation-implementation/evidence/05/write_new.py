"""一次性核对(compat.md 第 2 节):用新代码往一个临时标注目录写一条题带出的作答或一条回答记录。"""
import sys
from path2_web.annotation import store
adir, which = sys.argv[1], sys.argv[2]
cfg = {"annotation_dir": adir, "machine": "pc"}
REF = {"node": "step", "spans": [["2024-02-26", "2024-02-27"]]}
if which == "asked":
    v = {"id": "f-pc-1", "symbol": "AAPL", "pattern": "new_step", "app_id": "new_step", "app_ver": "v", "start": "2024-03-08",
         "end": "2024-03-08", "target": "point", "source": "asked", "answer": "neg", "reference": REF, "question": "q-pc-1",
         "note": "不该买"}
    op = {"kind": "feedback", "id": "f-pc-1", "base": None, "value": v}
else:
    op = {"kind": "reply", "id": "r-pc-1", "base": None,
          "value": {"id": "r-pc-1", "pattern": "new_step", "question": "q-pc-1", "value": "later"}}
print(store.append_batch(cfg, [op]))
