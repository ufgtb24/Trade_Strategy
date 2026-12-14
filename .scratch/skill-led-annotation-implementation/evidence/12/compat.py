"""一次性核对(compat.md):用当前 sys.path 上的 path2_web 做一件事,把结果打印出来;stderr 先打一行用的是哪份 path2_web。

    python compat.py dump    <标注目录> [drafted_legacy 批次…]  read_annotations 的整个结果(去掉 fingerprint)的 sha256、
                                                               状态里 drafted 的条数(或打印异常)
    python compat.py drafted <标注目录>                       会话代写一批:给 new_step 的定义末尾加一行,带标记 q-pc-9001
    python compat.py approve <标注目录>                       写一条起草题的回答记录(value approve)
    python compat.py place   <轮次目录>                       摆一道起草题(pattern new_step 加一行)
    python compat.py read    <轮次目录>                       读题:每道题的题号与题型,读不出的文件逐条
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
    if sys.argv[3:]:
        cfg["drafted_legacy"] = sys.argv[3:]
    try:
        r = store.read_annotations(cfg)
        r.pop("fingerprint")
        s = json.dumps(r, ensure_ascii=False, sort_keys=False)
        print(hashlib.sha256(s.encode()).hexdigest(), "drafted", len(r["state"].get("drafted", [])))
        for d in r["state"].get("drafted", []):
            print("  ", d["batch"], d["question"], d["kind"], d["id"])
    except Exception as e:  # noqa: BLE001 —— 核对的就是报不报错
        print(f"EXC {type(e).__name__}: {e}")
elif cmd == "drafted":
    from path2_web.annotation import store
    r = store.read_annotations(cfg)
    p = next(x for x in r["state"]["patterns"] if x["name"] == "new_step")
    v = {**p, "definition": p["definition"] + "\n会话代写的一行"}
    v.pop("definition_lines", None)
    print(store.append_batch(cfg, [{"kind": "pattern", "id": "new_step", "base": r["revs"]["pattern"]["new_step"],
                                    "value": v}], drafted="q-pc-9001"))
elif cmd == "approve":
    from path2_web.annotation import store
    r = store.read_annotations(cfg)
    rid = f"r-pc-{r['next_seq']}"
    print(store.append_batch(cfg, [{"kind": "reply", "id": rid, "base": None,
                                    "value": {"id": rid, "pattern": "new_step", "question": "q-pc-9001",
                                              "value": "approve"}}]))
elif cmd == "place":
    from path2_web.annotation import questions as Q
    part = {"target": "pattern", "name": "new_step", "base": "甲", "definition": "甲\n乙", "pieces": [{"new": "乙"}],
            "sources": ["对话 2026-12-14「乙」"], "added": []}
    print(Q.place(where, "new_step", {"type": "draft", "topic": "核对用", "parts": [part]}, machine="pc")["id"])
elif cmd == "read":
    from path2_web.annotation import questions as Q
    r = Q.read(where)
    print(json.dumps({"questions": [[q["id"], q["type"]] for q in r.questions], "problems": r.problems},
                     ensure_ascii=False))
