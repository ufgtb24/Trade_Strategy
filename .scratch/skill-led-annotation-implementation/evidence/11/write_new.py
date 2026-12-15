"""一次性核对(compat.md 第 2 节):用新代码往临时标注目录写一条逐天的回答记录(页面上改判 / 答逐天题),或往临时轮次
目录摆一道逐天题。用法:python write_new.py <目录> page|answer|question"""
import sys
from path2_web.annotation import questions as Q
from path2_web.annotation import store
d, which = sys.argv[1], sys.argv[2]
if which == "question":
    q = {"type": Q.DAY, "symbol": "AAPL", "date": "2024-03-11", "feedback": "f-pc-1", "marked": ["2024-03-08", "2024-03-08"],
         "lines": [{"body": "阶跃放量不够", "nodes": ["step"]}], "features": [{"id": "w-pc-1", "name": "放量", "definition": "量大"}]}
    print(Q.place(d, "new_step", q, machine="pc")["id"])
else:
    v = {"id": "r-pc-1", "pattern": "new_step", "question": None if which == "page" else "q-pc-1", "value": "upheld",
         "feedback": "f-pc-1", "date": "2024-03-11"}
    print(store.append_batch({"annotation_dir": d, "machine": "pc"}, [{"kind": "reply", "id": "r-pc-1", "base": None, "value": v}]))
