"""票 19 真数据核一次接通(一次性核对,随 app 改版、账本改动会变,不进例子文件)。

1. 真的反馈状态接口:用当前配置(标注目录只读,经 read_annotations;行情读训练段副本)起后端,GET /feedback/status
   取 new_step 那个 pattern 的全部反馈;new_step 的 mapping 会话段里 QBTS f-pc-92 记了 2025-05-08、05-09「还算」,
   应得朱红(matched、red)。
2. 同一条反馈换三种账本直接喂判法(match.feedback_check,买点经 path2_web/app_run.py 的 run_app / app_buys 取,
   全历史区间、label_horizon 20,同接口):现账本 → matched;没有记录 → unjudged;两天记「不算」→ unmatched
   (同一次形状上再没别的日子在买时)。
不写任何东西;outputs_root 指向临时目录。

    .venv/bin/python .scratch/annotation-path2-implementation/evidence/19/real_data_check.py
"""
import json
import tempfile

from fastapi.testclient import TestClient

from path2_web.annotation import match
from path2_web.annotation.store import read_annotations
from path2_web.app import create_app
from path2_web.app_run import app_buys, run_app
from path2_web.app_version import app_ver
from path2_web.config import load_config
from path2_web.data import TRAIN_END
from path2_web.discovery import PatternRegistry
from path2_web.mapping import read_mappings


def main():
    FID, SYMBOL = "f-pc-92", "QBTS"
    cfg = load_config()
    registry = PatternRegistry()
    [m] = [m for m in read_mappings(registry) if m["app"] == "new_step"]
    assert m["problem"] is None and m["session_problem"] is None, m
    verdicts = (m["session"] or {}).get("verdicts") or {}
    out = {"new_step_app_ver": app_ver(registry.get("new_step")), "pattern": m["pattern"],
           "ledger_verdicts": verdicts}

    with tempfile.TemporaryDirectory() as tmp:
        client = TestClient(create_app(outputs_root=tmp, use_thread_pool=True))
        body = client.get("/feedback/status", params={"pattern": m["pattern"]}).json()
    out["endpoint"] = {"app": body["app"], "app_ver": body["app_ver"], "reason": body["reason"],
                       "items": body["items"]}
    item = next(i for i in body["items"] if i["id"] == FID)
    out["qbts_endpoint_ok"] = item["status"] == "matched" and item["red"] is True

    state = read_annotations(cfg)["state"]
    [fb] = [f for c in state["charts"] if c["symbol"] == SYMBOL for f in c.get("feedback", []) if f["id"] == FID]
    mod = registry.get("new_step")
    res, win, meta = run_app(mod, cfg, SYMBOL, "1900-01-01", TRAIN_END, mod.load_params(), 20)
    buys = app_buys(res, win, meta["end_node"], reference=m["reference"])
    two = ["2025-05-08", "2025-05-09"]
    ledgers = {"current": verdicts.get(FID), "none": None, "cleared_two": {"upheld": [], "cleared": two}}
    want = {"current": "matched", "none": "unjudged", "cleared_two": "unmatched"}
    out["feedback"] = {k: fb.get(k) for k in ("start", "end", "target", "family_start", "reference", "note", "nodes")}
    out["by_ledger"] = {}
    for k, v in ledgers.items():
        status, days = match.feedback_check(fb, buys, v)
        out["by_ledger"][k] = {"verdict": v, "status": status, "days": days, "want": want[k], "ok": status == want[k]}
    out["all_ok"] = out["qbts_endpoint_ok"] and all(r["ok"] for r in out["by_ledger"].values())
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
