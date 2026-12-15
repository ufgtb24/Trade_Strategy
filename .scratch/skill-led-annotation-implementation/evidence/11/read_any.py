"""一次性核对(compat.md 第 2 节):用当前 sys.path 上的代码读一个标注目录(read_annotations)或轮次目录(questions.read),
打印读出的要点或异常。用法:python read_any.py ann|rounds <目录>"""
import sys
from path2_web.annotation import questions as Q
from path2_web.annotation import store
kind, d = sys.argv[1], sys.argv[2]
try:
    if kind == "ann":
        r = store.read_annotations({"annotation_dir": d, "machine": "pc"})
        print("读出:", [(x["value"], x.get("question"), x.get("feedback"), x.get("date")) for x in r["state"].get("replies", [])])
    else:
        r = Q.read(d, "new_step")
        print("读出:", [(q["id"], q["type"]) for q in r.questions], "problems:", getattr(r, "problems", None))
except Exception as e:
    print(f"EXC {type(e).__name__}: {e}")
