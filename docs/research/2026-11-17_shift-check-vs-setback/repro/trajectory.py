"""10 条反馈（source=picked）在第 1、2、3 版下的「挪动轨迹」（研究用，只读）。

输入：repro/replay.json（replay_versions.py 产出）+ 经 read_annotations 读到的反馈。
输出：repro/trajectory.json，并在终端打印逐条轨迹。

每条反馈的「现场」= 它的日期范围 [start, end]（整族反馈的范围就是写它那一版这一族买点日的首尾）。
「原阶跃」：整族反馈用存下的 reference.spans；point / range 没存，用第 1 版在范围里买的那些 hit 的阶跃现推一份
（标 derived=True，是推出的，不是存下的）。

每个版本里，每个有买点日的 hit 记一行原始量：
- family：hit 起点；spans：它的阶跃起止；buy_days：买点日；
- dist：每个买点日离范围几个交易日（范围里为 0，范围前为负、范围后为正，按交易日根数算）；
- after_step：每个买点日离这个 hit 的阶跃终点几个交易日；
- same_shape：它的阶跃和原阶跃共用 K 线（票 16 的认法）；
- v1_bought：每个买点日在第 1 版里有没有被买、由哪几次阶跃买（None = 第 1 版这天没买，是改版新放出来的）；
  打印时标「v1同形状买」（第 1 版买这天的阶跃与本 hit 的阶跃共用 K 线）/「v1别的阶跃买」/「v1没买」。
只收 |dist| ≤ NEAR_MAX 的 hit，或 same_shape 的 hit（不论多远）。

用法（repo 根目录）：uv run python docs/research/2026-11-17_shift-check-vs-setback/repro/trajectory.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT))

from path2_web.config import load_config                 # noqa: E402
from path2_web.annotation.store import read_annotations  # noqa: E402
from path2_web.annotation import revision as rv           # noqa: E402

NEAR_MAX = 20          # 附近：离范围 20 个交易日以内的 hit 都列出来（k 取几都能事后算）
VERS = ("v1", "v2", "v3")


def overlaps(a, b) -> bool:
    return a[0] <= b[1] and b[0] <= a[1]


def load():
    rp = json.loads((HERE / "replay.json").read_text(encoding="utf-8"))
    st = read_annotations(load_config())["state"]
    _, fbs = rv._pattern_objects(st, "new_step")
    picked = {k: v for k, v in fbs.items() if v["source"] == "picked"}
    return rp, picked


def ref_of(fb, rp):
    """原阶跃：存下的（family）或第 1 版范围内买的 hit 的阶跃（point / range，推出的）。"""
    if fb["target"] == "family" and fb.get("reference"):
        return [tuple(s) for s in fb["reference"]["spans"]], False
    b = rp["buys"]["v1"][fb["symbol"]]
    spans = sorted({tuple(sp) for h in b["hits"] if any(fb["start"] <= d <= fb["end"] for d in h["buy_days"])
                    for sp in h["spans"]})
    return spans, True


def trajectory(fb, rp):
    sym = fb["symbol"]
    dates = rp["dates"][sym]
    idx = {d: i for i, d in enumerate(dates)}
    rs, re_ = idx[fb["start"]], idx[fb["end"]]
    ref, derived = ref_of(fb, rp)

    def dist(d):
        i = idx[d]
        return 0 if rs <= i <= re_ else (i - rs if i < rs else i - re_)

    v1_by_day = {}
    for h in rp["buys"]["v1"][sym]["hits"]:
        for d in h["buy_days"]:
            v1_by_day.setdefault(d, set()).update(tuple(sp) for sp in h["spans"])
    out = {"id": fb["id"], "symbol": sym, "target": fb["target"], "start": fb["start"], "end": fb["end"],
           "nodes": fb.get("nodes", []), "issue": fb.get("issue"), "note": fb.get("note"),
           "ref": ref, "ref_derived": derived, "range_len": re_ - rs + 1, "versions": {}}
    for v in VERS:
        b = rp["buys"][v][sym]
        rows = {}
        for h, fam in zip(b["hits"], rp["hit_starts"][v][sym]):
            if not h["buy_days"]:
                continue
            spans = tuple(tuple(sp) for sp in h["spans"])
            same = any(overlaps(a, s) for a in spans for s in ref)
            near = [d for d in h["buy_days"] if abs(dist(d)) <= NEAR_MAX]
            if not (same or near):
                continue
            key = (fam, spans)
            r = rows.setdefault(key, {"family": fam, "spans": [list(s) for s in spans], "same_shape": same,
                                      "buy_days": set()})
            r["buy_days"].update(h["buy_days"] if same else near)
        lst = []
        for r in rows.values():
            days = sorted(r["buy_days"])
            step_end = idx[max(s[1] for s in r["spans"])] if r["spans"] else None
            lst.append({**r, "buy_days": days, "dist": [dist(d) for d in days],
                        "after_step": [idx[d] - step_end if step_end is not None else None for d in days],
                        "v1_bought": [sorted(list(map(list, v1_by_day[d]))) if d in v1_by_day else None for d in days]})
        lst.sort(key=lambda r: (r["buy_days"][0], r["family"]))
        out["versions"][v] = lst
    return out


def fmt_days(r):
    parts = []
    for d, k, a, v1 in zip(r["buy_days"], r["dist"], r["after_step"], r["v1_bought"]):
        tag = "·v1没买" if v1 is None else (
            "·v1同形状买" if any(overlaps(x, s) for x in v1 for s in r["spans"]) else "·v1别的阶跃买")
        parts.append(f"{d[5:]}({'+' if k > 0 else ''}{k};阶跃后{a}{tag})")
    return " ".join(parts)


def main():
    rp, picked = load()
    res = []
    for fid, fb in sorted(picked.items(), key=lambda kv: (kv[1]["symbol"], kv[1]["start"])):
        t = trajectory(fb, rp)
        res.append(t)
        print(f"\n## {t['symbol']} {t['id']} {t['target']} {t['start']}～{t['end']}（{t['range_len']} 根） nodes={t['nodes']} "
              f"原阶跃={t['ref']}{'（推出的）' if t['ref_derived'] else '（存下的）'}")
        for v in VERS:
            for r in t["versions"][v]:
                print(f"  {v} 族{r['family']} 阶跃{[tuple(s) for s in r['spans']]} {'同形状' if r['same_shape'] else '别的阶跃'}: "
                      f"{fmt_days(r)}")
    (HERE / "trajectory.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("\n写出", HERE / "trajectory.json")


if __name__ == "__main__":
    main()
