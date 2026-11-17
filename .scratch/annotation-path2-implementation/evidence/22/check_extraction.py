"""票 22:核 old_reference.py 照抄的取法——在当前代码上,它挑出的 hit、买点日、基准 event 起止与当前 app_buys 逐 hit 相同。

在本票 worktree 根目录、用本 worktree 的 .venv 运行(只跑 app,不读也不写标注目录):
    .venv/bin/python <本文件> <输出 json>

old_reference.py 在旧版里跑,旧版没有 app_buys / reference_events,取法是照当前代码抄的;抄错的起止会永久留在
用户标注里、页面上看不出。这里把同一份 hits_buying_in 放到当前代码上跑 6 只股票,和当前 path2_web/app_run.py 的
app_buys(页面单股预览与 /feedback/status 用的那一份;票 21 已逐例核过它与前端 referenceSpansIn 同口径)比:
- 挑出的 hit:hits_buying_in 的 hit 序号,等于 app_buys.hits 里买点日落在 [start, end] 的那些的下标
  (同 e2e/referenceOf.py 的 range_spans);
- 每个 hit 的买点日、基准 event 起止逐个相等;
- 汇总的起止等于 referenceOf.py 的 range_spans 取法;
- 当前版在这段里可能一个都不买,所以另把全历史当一段,6 只股票上全部在买的 hit 逐个比一遍(all_hits_same)。
比的是当前版的 new_step(形状和旧版不同没关系,核的是取法);全部相等 all_ok 为 true,否则以非 0 退出。
"""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pandas as pd

from path2_web.app_run import app_buys, run_app
from path2_web.app_version import app_ver
from path2_web.config import load_config, view_dataset_dir
from path2_web.data import TRAIN_END
from path2_web.discovery import PatternRegistry
from path2_web.snapshot_fingerprint import read_fingerprint

HERE = Path(__file__).resolve().parent
APP = "new_step"
ALL_DAYS = ("0000-01-01", "9999-12-31")   # 把全历史当成一段:窗口里每个在买的 hit 都落在里面


def _old_module():
    """按文件路径载入同目录的 old_reference.py(它不在包里)。"""
    spec = importlib.util.spec_from_file_location("old_reference", HERE / "old_reference.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def main(out_path: str) -> None:
    """逐条反馈比两种取法,写 out_path(JSON)并打印;不全等就以非 0 退出。"""
    old = _old_module()
    mod = PatternRegistry().get(APP)
    cfg, params = load_config(), mod.load_params()
    git = lambda *a: subprocess.run(["git", "-C", str(HERE), *a], capture_output=True, text=True,  # noqa: E731
                                    check=True).stdout.strip()
    out = {"code": {"commit": git("rev-parse", "HEAD"),
                    "tracked_changes": git("status", "--porcelain", "--untracked-files=no"),
                    "old_reference_blob": git("hash-object", str(HERE / "old_reference.py")),
                    "script_blob": git("hash-object", str(Path(__file__).resolve()))},
           "app_ver": app_ver(mod), "view_dataset_dir": cfg["view_dataset_dir"],
           "data_fingerprint": read_fingerprint(view_dataset_dir(cfg)), "rows": []}
    for symbol, fid, _target, start, end in old.FEEDBACK:
        res, win, meta = run_app(mod, cfg, symbol, old.FIRST_DAY, TRAIN_END, params, old.LABEL_HORIZON)
        day = pd.to_datetime(win["date"]).dt.strftime("%Y-%m-%d").tolist()
        copied = old.hits_buying_in(res, day, meta["end_node"], start, end)
        buys = app_buys(res, win, meta["end_node"], reference=old.REFERENCE)
        current = [(i, hb) for i, hb in enumerate(buys.hits) if any(start <= d <= end for d in hb.buy_days)]
        same_hits = [h["index"] for h in copied] == [i for i, _ in current]
        same_each = same_hits and all(
            h["buy_days"] == list(hb.buy_days) and h["spans"] == [list(s) for s in hb.spans]
            for h, (_, hb) in zip(copied, current))
        copied_spans = sorted({tuple(s) for h in copied for s in h["spans"]})
        range_spans = sorted({tuple(sp) for _, hb in current for sp in hb.spans})
        # 当前版在这段里可能一个 hit 都不买(两边都空也算相等),所以另把全历史当一段,逐 hit 比全部在买的 hit
        every = old.hits_buying_in(res, day, meta["end_node"], ALL_DAYS[0], ALL_DAYS[1])
        buying = [(i, hb) for i, hb in enumerate(buys.hits) if hb.buy_days]
        all_hits_same = [h["index"] for h in every] == [i for i, _ in buying] and all(
            h["buy_days"] == list(hb.buy_days) and h["spans"] == [list(s) for s in hb.spans]
            for h, (_, hb) in zip(every, buying))
        out["rows"].append({"symbol": symbol, "id": fid, "range": [start, end], "n_hits_in_range": len(copied),
                            "same_hits": same_hits, "same_buy_days_and_spans": same_each,
                            "same_range_spans": copied_spans == range_spans,
                            "range_spans": [list(s) for s in range_spans],
                            "n_hits_buying_all_history": len(every), "all_hits_same": all_hits_same})
    out["all_ok"] = all(r["same_hits"] and r["same_buy_days_and_spans"] and r["same_range_spans"]
                        and r["all_hits_same"] for r in out["rows"])
    Path(out_path).write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")
    print(json.dumps(out, ensure_ascii=False, indent=1))
    if not out["all_ok"]:
        sys.exit("照抄的取法与当前 app_buys 不一致(见输出)")


if __name__ == "__main__":
    main(sys.argv[1])
