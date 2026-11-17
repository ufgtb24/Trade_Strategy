"""票 20 真数据核一次逐天材料(一次性核对,随 app 改版、账本改动会变,不进测试)。

1. QBTS f-pc-92 不传逐天判断时,「还没评的日子」应是 2025-05-08、05-09,离范围 +31、+32 根(决策票 17「起因」);
   日子与判法 match.feedback_check 的 unjudged 相同。
2. 按 new_step 的 mapping 会话段现在的账本(conditions、verdicts、基准 node),把全部 picked 反馈的逐天材料按改版
   报告的写法出一遍(revision._unjudged_section),并逐条核「列出的日子 = feedback_check 的 unjudged」。
买点经 path2_web/app_run.py 的 run_app / app_buys 取(全历史区间、label_horizon 20,同改版报告)。标注只经
read_annotations 读;不写任何东西。

    .venv/bin/python .scratch/annotation-path2-implementation/evidence/20/real_data_check.py
"""
import json
import subprocess
from pathlib import Path

from path2_web.annotation import match, revision
from path2_web.annotation.store import read_annotations
from path2_web.app_run import app_buys, run_app
from path2_web.app_version import app_ver
from path2_web.config import load_config
from path2_web.data import TRAIN_END
from path2_web.discovery import PatternRegistry
from path2_web.mapping import read_mappings


def main():
    QBTS_FID, QBTS_WANT = "f-pc-92", [["2025-05-08", 31], ["2025-05-09", 32]]
    cfg = load_config()
    registry = PatternRegistry()
    [m] = [m for m in read_mappings(registry) if m["app"] == "new_step"]
    assert m["problem"] is None and m["session_problem"] is None, m
    session = m["session"] or {}
    verdicts, conds = session.get("verdicts") or {}, session.get("conditions") or []
    mod = registry.get("new_step")
    state = read_annotations(cfg)["state"]
    picked = {f["id"]: {**f, "symbol": c["symbol"]} for c in state["charts"] for f in c.get("feedback", [])
              if f.get("pattern") == m["pattern"] and f.get("source") == "picked"}
    buys = {}
    for sym in sorted({f["symbol"] for f in picked.values()}):
        res, win, meta = run_app(mod, cfg, sym, revision.FIRST_DAY, TRAIN_END, mod.load_params(), revision.LABEL_HORIZON)
        buys[sym] = app_buys(res, win, meta["end_node"], reference=m["reference"])

    git = ["git", "-C", str(Path(__file__).resolve().parent)]
    out = {"code_commit": subprocess.run([*git, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip(),
           "worktree_dirty": bool(subprocess.run([*git, "status", "--porcelain", "--untracked-files=no"],
                                                 capture_output=True, text=True).stdout.strip()),
           "new_step_app_ver": app_ver(mod), "pattern": m["pattern"], "reference": m["reference"],
           "ledger_verdicts": verdicts}
    q = picked[QBTS_FID]
    q_days = [[d, n] for d, n in revision._unjudged_days(q, buys[q["symbol"]], None)]
    out["qbts_no_verdict"] = {"days": q_days, "want": QBTS_WANT, "ok": q_days == QBTS_WANT,
                              "judge": match.feedback_check(q, buys[q["symbol"]], None)[1]["unjudged"]}

    per_fb, same = {}, True
    for fid, fb in sorted(picked.items()):
        got = [d for d, _ in revision._unjudged_days(fb, buys[fb["symbol"]], verdicts.get(fid))]
        want = match.feedback_check(fb, buys[fb["symbol"]], verdicts.get(fid))[1]["unjudged"]
        same &= got == want
        if got:
            per_fb[fid] = {"symbol": fb["symbol"], "target": fb["target"], "unjudged": got}
    out["with_current_ledger"] = per_fb
    out["same_days_as_judge"] = same

    def link(symbol, date):
        return revision._link("http://localhost:5171/", m["pattern"], symbol, date)
    order = sorted(picked, key=lambda i: (picked[i]["symbol"], picked[i]["start"], i))
    out["rendered"] = revision._unjudged_section(link, picked, buys, verdicts, conds, m["reference"], order)
    out["all_ok"] = out["qbts_no_verdict"]["ok"] and same
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
