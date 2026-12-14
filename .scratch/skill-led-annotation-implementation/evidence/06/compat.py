"""一次性核对(compat.md):用当前 sys.path 上的 path2_web 做一件事,把结果打印出来;stderr 先打一行用的是哪份 path2_web。

    python compat.py dump  <标注目录> <训练段行情目录>   read_annotations 的整个结果按 JSON 打印(或打印异常)
    python compat.py reply <标注目录>                    写一条选择题的回答记录(value choice、option b、附话)
    python compat.py place <轮次目录>                    摆一道不带图的选择题(reading)
    python compat.py read  <轮次目录>                    读题:每道题的题号与题型,读不出的文件逐条
"""
import json
import sys

import path2_web

print(f"path2_web = {path2_web.__file__}", file=sys.stderr)
cmd, where = sys.argv[1], sys.argv[2]
if cmd == "dump":
    from path2_web.annotation import store
    from path2_web.config import load_config
    cfg = {**load_config(), "annotation_dir": where, "machine": "pc", "view_dataset_dir": sys.argv[3]}
    try:
        print(json.dumps(store.read_annotations(cfg), ensure_ascii=False, sort_keys=False))
    except Exception as e:  # noqa: BLE001 —— 核对的就是报不报错
        print(f"EXC {type(e).__name__}: {e}")
elif cmd == "reply":
    from path2_web.annotation import store
    op = {"kind": "reply", "id": "r-pc-1", "base": None,
          "value": {"id": "r-pc-1", "pattern": "new_step", "question": "q-pc-1", "value": "choice", "option": "b",
                    "note": "按横盘里看"}}
    print(store.append_batch({"annotation_dir": where, "machine": "pc"}, [op]))
elif cmd == "place":
    from path2_web.annotation import questions as Q
    print(Q.place(where, "new_step", {"type": "reading", "topic": "你 11-17 说的「上方有前高」", "text": "前高按哪段看？",
                                      "options": ["按阶跃冲高时看", "按之前的下跌横盘里看"], "recommendation": "a"},
                  machine="pc"))
elif cmd == "read":
    from path2_web.annotation import questions as Q
    r = Q.read(where)
    print(json.dumps({"questions": [[q["id"], q["type"]] for q in r.questions], "problems": r.problems},
                     ensure_ascii=False))
