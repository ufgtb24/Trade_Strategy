"""一次性核对(compat.md):用当前 sys.path 上的 path2_web 做一件事,把结果打印出来;stderr 先打一行用的是哪份 path2_web。

    python compat.py dump   <标注目录>             read_annotations 的整个结果(去掉 fingerprint)的 sha256(或打印异常)
    python compat.py wrong  <标注目录>             写一条「不对」的回答记录(value wrong,question 是说明编号 x-pc-9001)
    python compat.py answers <标注目录> <轮次目录>  questions.answers 读出的作答条数与各题号(只新代码有 wrong 的跳过)
    python compat.py remark <轮次目录>             往轮次目录 new_step 下写一条其余说明(贴在图 CRNC 2025-01-02 旁)
    python compat.py read   <轮次目录>             读题:题号与题型、读不出的文件;新代码另读说明
"""
import hashlib
import json
import sys

import path2_web

print(f"path2_web = {path2_web.__file__}", file=sys.stderr)
cmd, where = sys.argv[1], sys.argv[2]
cfg = {"annotation_dir": where, "machine": "pc"}
if cmd == "dump":
    from path2_web.annotation import store
    try:
        r = store.read_annotations(cfg)
        r.pop("fingerprint")
        print(hashlib.sha256(json.dumps(r, ensure_ascii=False).encode()).hexdigest(),
              "replies", len(r["state"].get("replies", [])))
    except Exception as e:  # noqa: BLE001 —— 核对的就是报不报错
        print(f"EXC {type(e).__name__}: {e}")
elif cmd == "wrong":
    from path2_web.annotation import store
    r = store.read_annotations(cfg)
    rid = f"r-pc-{r['next_seq']}"
    print(store.append_batch(cfg, [{"kind": "reply", "id": rid, "base": None,
                                    "value": {"id": rid, "pattern": "new_step", "question": "x-pc-9001",
                                              "value": "wrong"}}]))
elif cmd == "answers":
    from path2_web.annotation import questions as Q
    from path2_web.annotation import store
    try:
        got = Q.answers(store.read_annotations(cfg), Q.read(sys.argv[3]).questions)
        print(len(got), sorted(k[1] for k in got))
    except Exception as e:  # noqa: BLE001
        print(f"EXC {type(e).__name__}: {e}")
elif cmd == "remark":
    from path2_web.annotation import remarks as RA
    f = RA.Facts(pattern="new_step")
    print(RA.write(where, "new_step", {"kind": "remark", "round": "2026-12-14-1", "symbol": "CRNC",
                                       "date": "2025-01-02", "text": "核对用的一句"}, f, machine="pc")["id"])
elif cmd == "read":
    from path2_web.annotation import questions as Q
    r = Q.read(where)
    out = {"questions": [[q["id"], q["type"]] for q in r.questions], "problems": r.problems}
    try:
        from path2_web.annotation import remarks as RA
        n = RA.read(where, "new_step")
        out["remarks"] = [x["id"] for x in n.remarks]
        out["remark_problems"] = n.problems
    except ImportError:
        out["remarks"] = "(这份代码没有说明)"
    print(json.dumps(out, ensure_ascii=False))
