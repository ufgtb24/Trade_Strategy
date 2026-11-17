"""票 22:用写反馈那一版 new_step(app_ver 1afa716bc5248d4b)算 6 条一天、一段反馈当时那次形状的基准 event 起止。

必须在旧版的临时 worktree 里、用那个 worktree 自己的 .venv 运行(本脚本只 import 那一版的代码):
    cd <旧版 worktree> && .venv/bin/python <本票 worktree>/.scratch/annotation-path2-implementation/evidence/22/old_reference.py <输出 json>

做法(与当前页面新建一天、一段反馈时存 reference 同口径,只是 app 换成旧版;票 18 的 evidence/18/old_reference.py
是整族那一版,这里只把「挑哪些 hit」换掉):
- 跑 app:那一版 path2_web/app_run.py 的 run_app,全历史区间("1900-01-01" 到 TRAIN_END)、label_horizon 20、
  参数取 app 的 load_params()(同 /feedback/status 与 compare 的单股预览);行情经那一版 path2_web/data.py 读
  配置的训练段副本(view_dataset_dir),不读 datasets/pkls;
- 在买的 hit:买点日落在反馈 [start, end] 里的全部 hit,不论哪一族(同当前前端 annotate/feedback.ts 的 hitsBuyingIn
  与 e2e/referenceOf.py 的 range_spans)。买点日 = hit 经 path2.eval 的 _resolve_end_events 取到的买点事件跨度里的
  每一根(同当前 path2_web/app_run.py 的 app_buys、前端 buyDaysOf);
- 基准 event:hit 绑定的事件(node_index)本身及其 child 槽里的直接子段(只下一级)中 node_id 为 step 的,
  同当前 path2_web/app_run.py 的 reference_events(旧版没有这个函数,这里照抄它的取法);
- spans:这些 hit 的基准 event 起止换成日期,去重、按起止排序、不合并(同前端 referenceSpans);范围跨了几次形状
  就几段。
另记每个在买的 hit 的起止、族起点、买点日与落在范围里的买点日,供核对「旧版在那天或那段里确有买点」。
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pandas as pd

import path2_web
import path2_apps.new_step.dag_spec as mod
from path2.eval import _resolve_end_events
from path2_web.app_run import run_app
from path2_web.app_version import app_ver
from path2_web.config import load_config, view_dataset_dir
from path2_web.data import TRAIN_END
from path2_web.snapshot_fingerprint import read_fingerprint

REFERENCE = "step"     # 当前 path2_apps/new_step/mapping.yaml 声明的基准 node
FIRST_DAY = "1900-01-01"   # 全历史区间的起点,同 /feedback/status 与 compare 的单股预览
LABEL_HORIZON = 20        # 区间终点后多带的交易日数,同上
# 6 条一天、一段的反馈:股票、反馈编号、target、start、end(经当前代码的 read_annotations 读出,写入前会再核一次)
FEEDBACK = [
    ("CAPR", "f-pc-104", "point", "2025-12-05", "2025-12-05"),
    ("IZM", "f-pc-101", "point", "2024-04-16", "2024-04-16"),
    ("IXHL", "f-pc-94", "point", "2025-07-25", "2025-07-25"),
    ("TNXP", "f-pc-93", "point", "2024-12-30", "2024-12-30"),
    ("KULR", "f-pc-89", "range", "2024-04-12", "2024-05-20"),
    ("INDO", "f-pc-72", "range", "2022-03-08", "2022-05-03"),
]


def reference_events(events, node: str) -> list:
    """照抄当前 path2_web/app_run.py 的 reference_events:事件本身与 child 槽里的直接子段,按对象身份去重。"""
    seen: dict = {}
    for e in events:
        if e.node_id == node:
            seen.setdefault(id(e), e)
        for slot in e.child_slots().values():
            for c in (slot if isinstance(slot, tuple) else (slot,)):
                if c.node_id == node:
                    seen.setdefault(id(c), c)
    return list(seen.values())


def hits_buying_in(res, day: list, end_node: str, start: str, end: str) -> list[dict]:
    """res.hits 里买点日落在 [start, end] 的那些(按 res.hits 的先后):每个记 hit 序号(在 res.hits 里的下标)、
    起止、基准 event 起止(去重、升序)、全部买点日、落在范围里的买点日。day 是窗口的交易日(下标 → 日期)。
    当前代码上的 check_extraction.py 拿它与当前 app_buys 逐 hit 比,核这份照抄的取法。"""
    out = []
    for i, h in enumerate(res.hits):
        bd = sorted({d for ev in _resolve_end_events(h, end_node) for d in day[ev.start_idx:ev.end_idx + 1]})
        in_range = [d for d in bd if start <= d <= end]
        if not in_range:
            continue
        refs = reference_events(h.node_index.values(), REFERENCE)
        spans = sorted({(day[e.start_idx], day[e.end_idx]) for e in refs})
        out.append({"index": i, "start": day[h.start_idx], "end": day[h.end_idx], "spans": [list(s) for s in spans],
                    "buy_days": bd, "buy_days_in_range": in_range})
    return out


def main(out_path: str) -> None:
    """跑 6 只股票、取各条反馈范围里在买的 hit 的基准 event 起止,写成 out_path(JSON)并打印。

    输出记下代码身份(旧版提交号、旧版已跟踪文件有没有改动、本脚本的 blob id、app_ver)与数据身份(训练段副本的
    配置路径与指纹),不记临时 worktree 的绝对路径。"""
    repo = Path(path2_web.__file__).resolve().parents[1]
    commit = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True,
                            check=True).stdout.strip()
    dirty = subprocess.run(["git", "-C", str(repo), "status", "--porcelain", "--untracked-files=no"],
                           capture_output=True, text=True, check=True).stdout.strip()
    cfg = load_config()
    script_blob = subprocess.run(["git", "hash-object", str(Path(__file__).resolve())], capture_output=True,
                                 text=True, check=True).stdout.strip()
    out = {"commit": commit, "worktree_dirty": dirty, "script_blob": script_blob, "app_ver": app_ver(mod),
           "train_end": TRAIN_END, "view_dataset_dir": cfg["view_dataset_dir"],
           "data_fingerprint": read_fingerprint(view_dataset_dir(cfg)), "reference_node": REFERENCE,
           "feedback": []}
    params = mod.load_params()
    for symbol, fid, target, start, end in FEEDBACK:
        res, win, meta = run_app(mod, cfg, symbol, FIRST_DAY, TRAIN_END, params, LABEL_HORIZON)
        day = pd.to_datetime(win["date"]).dt.strftime("%Y-%m-%d").tolist()
        hits = hits_buying_in(res, day, meta["end_node"], start, end)
        spans = {tuple(s) for h in hits for s in h["spans"]}
        in_range_days = {d for h in hits for d in h["buy_days_in_range"]}
        out["feedback"].append({
            "symbol": symbol, "id": fid, "target": target, "start": start, "end": end, "end_node": meta["end_node"],
            "window": [meta["win_start"], meta["win_end"]], "n_hits_buying_in_range": len(hits), "hits": hits,
            "buy_days_in_range": sorted(in_range_days),
            "reference": {"node": REFERENCE, "spans": [list(s) for s in sorted(spans)]},
        })
    Path(out_path).write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
