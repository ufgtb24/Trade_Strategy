"""候选判法的计算器（研究用，只读）：10 条反馈 × 第 2、3 版，以及票 16「拦什么、放什么」表的合成例子。

判法（全部只比日期；k 是「原范围附近」从范围边界往外数的交易日根数）：
- cur      现行判法 path2_web/annotation/match.py 的 feedback_status（point / range 只看范围；family 另看同一次形状，三态）；
- range    只看范围里还有没有买点（= 现行判法去掉「同一次形状」那一支；k=0 的 near）；
- near(k)  范围前后 k 根以内有买点就算，不论哪次阶跃（「只看原范围附近」）；
- shape(k) 范围里有买点，或「同一次形状」（阶跃与原阶跃共用 K 线）的 hit 在范围前后 k 根以内买；k=inf 时等于现行判法
           的 matched 分支（但没有 lost 这一态）。point / range 没存原阶跃，用第 1 版范围内买的 hit 的阶跃现推（标 *）；
- node(k)  按点出的 node 分作用范围：点了 step 或 old_plat（这一次的形状本身）→ shape(inf)；只点 new_plat / plateau /
           today 或一个都没点（当天状态）→ near(k)。plateau 是整个复合事件，归哪边有歧义，这里归「当天状态」，
           另给 node'(k)：plateau 也算形状。
- pair     「只比处理前后两版」：处理前 = before，处理后 = after，只看范围前后 k 根的窗口里，after 的买点日分四类：
           same（before 同一天也买、而且买它的阶跃与 before 那天的阶跃共用 K 线：原样没改）、
           same_day_other（before 同一天也买，但现在换成别的阶跃在买）、
           moved（before 这天没买，after 买它的阶跃与 before 在窗口里买的阶跃共用 K 线：挪了几根）、
           new（其余：别的阶跃新冒出来的）。打印各类天数；窗口里有任一类即「附近还有残留」。

用法（repo 根目录）：uv run python docs/research/2026-11-17_shift-check-vs-setback/repro/methods.py
输出 repro/methods.json，并打印两张表。
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from types import SimpleNamespace

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))

from path2_web.app_run import AppBuys, app_buys            # noqa: E402
from path2_web.annotation import match                     # noqa: E402
from trajectory import load, ref_of, overlaps              # noqa: E402

KS = (0, 1, 2, 3, 5, 10, 20, math.inf)   # near 只取有限的 k（near(inf) = 整只股票有买点，没意义）
KN = KS[:-1]
KP = (0, 3, 10, 20)
SHAPE_NODES = {"step", "old_plat"}
SHAPE_NODES_P = {"step", "old_plat", "plateau"}


def mark(b: bool) -> str:
    return "M" if b else "·"


class Scene:
    """一条反馈在某一版下要用的量：范围下标、原阶跃、该版每个 hit 的阶跃与买点日。"""

    def __init__(self, fb, buys: AppBuys, ref, derived):
        self.fb, self.buys, self.ref, self.derived = fb, buys, ref, derived
        self.idx = {d: i for i, d in enumerate(buys.dates)}
        self.rs, self.re = self.idx[fb["start"]], self.idx[fb["end"]]

    def dist(self, d):
        i = self.idx.get(d)
        if i is None:
            return math.inf
        return 0 if self.rs <= i <= self.re else (self.rs - i if i < self.rs else i - self.re)

    def near(self, k):
        return any(self.dist(d) <= k for d in self.buys.buy_days)

    def shape(self, k):
        if self.near(0):
            return True
        return any(h.buy_days and any(overlaps(a, s) for a in h.spans for s in self.ref)
                   and any(self.dist(d) <= k for d in h.buy_days) for h in self.buys.hits)

    def node(self, k, shape_nodes):
        return self.shape(math.inf) if set(self.fb.get("nodes") or ()) & shape_nodes else self.near(k)


def pair(fb, before: AppBuys, after: AppBuys, k):
    """只比处理前后两版：窗口 = 范围前后 k 根；返回 {same, same_day_other, moved, new: [日期…]}。"""
    sb, sa = Scene(fb, before, (), False), Scene(fb, after, (), False)
    b_day_steps = {}
    for h in before.hits:
        for d in h.buy_days:
            if sb.dist(d) <= k:
                b_day_steps.setdefault(d, set()).update(h.spans)
    steps_b = {sp for ss in b_day_steps.values() for sp in ss}
    out = {"same": set(), "same_day_other": set(), "moved": set(), "new": set()}
    for h in after.hits:
        for d in h.buy_days:
            if sa.dist(d) > k:
                continue
            if d in b_day_steps:
                cat = "same" if any(overlaps(a, s) for a in h.spans for s in b_day_steps[d]) else "same_day_other"
            elif any(overlaps(a, s) for a in h.spans for s in steps_b):
                cat = "moved"
            else:
                cat = "new"
            out[cat].add(d)
    # 同一天被几个 hit 买时取最「重」的一类：same > same_day_other，moved > new
    out["same_day_other"] -= out["same"]
    out["new"] -= out["moved"]
    return {c: sorted(v) for c, v in out.items()}


def real():
    rp, picked = load()
    ab = {v: {s: AppBuys.from_dict({**b, "dates": rp["dates"][s]}) for s, b in rp["buys"][v].items()}
          for v in ("v1", "v2", "v3")}
    rows = []
    for fid, fb in sorted(picked.items(), key=lambda kv: (kv[1]["symbol"], kv[1]["start"])):
        ref, derived = ref_of(fb, rp)
        for v in ("v2", "v3"):
            sc = Scene(fb, ab[v][fb["symbol"]], ref, derived)
            r = {"id": fid, "symbol": fb["symbol"], "target": fb["target"], "nodes": fb.get("nodes", []),
                 "ver": v, "ref_derived": derived,
                 "cur": match.feedback_status(fb, sc.buys), "range": sc.near(0),
                 "near": {str(k): sc.near(k) for k in KN}, "shape": {str(k): sc.shape(k) for k in KS},
                 "node": {str(k): sc.node(k, SHAPE_NODES) for k in KS},
                 "node_p": {str(k): sc.node(k, SHAPE_NODES_P) for k in KS}, "pair": {}}
            befores = [("v1", "写反馈那版")] + ([("v2", "上一轮那版")] if v == "v3" else [])
            for bv, label in befores:
                for k in KP:
                    r["pair"][f"{bv}->{v}@{k}"] = pair(fb, ab[bv][fb["symbol"]], sc.buys, k)
            rows.append(r)
    return rows


def synthetic():
    """票 16「拦什么、放什么」表的合成例子（tests/path2_web/fixtures/reference_examples.json，只读复用）。"""
    REF = json.loads((ROOT / "tests/path2_web/fixtures/reference_examples.json").read_text(encoding="utf-8"))

    class _Ev:
        def __init__(self, node_id, s, e):
            self.node_id, self.start_idx, self.end_idx, self._slots = node_id, s, e, {}

        def child_slots(self):
            return self._slots

    a = REF["analysis"]
    evs = {e["instance_id"]: _Ev(e["node_id"], e["start_idx"], e["end_idx"]) for e in a["events"]}
    for e in a["events"]:
        evs[e["instance_id"]]._slots = {k: tuple(evs[i] for i in ids) for k, ids in (e.get("child_refs") or {}).items()}
    hits = [SimpleNamespace(start_idx=h["start_idx"], node_index={k: evs[i] for k, i in h["node_index"].items()})
            for h in a["hits"]]
    res = SimpleNamespace(hits=hits, events=tuple(evs[i] for i in a["top"]))
    win = pd.DataFrame({"date": pd.to_datetime(REF["days"])})
    rows = []
    for c in REF["cases"]:
        buys = app_buys(res, win, REF["end_node"], reference=c["declared"])
        fb = {"id": "f-x", **c["feedback"]}
        ref = [tuple(s) for s in (fb.get("reference") or {}).get("spans", [])] \
            if c["declared"] == (fb.get("reference") or {}).get("node") else []
        sc = Scene(fb, buys, ref, False)
        rows.append({"name": c["name"], "row": c["row"], "target": fb["target"], "expect": c["expect"]["status"],
                     "cur": match.feedback_status(fb, buys), "range": sc.near(0),
                     "near": {str(k): sc.near(k) for k in KN}, "shape": {str(k): sc.shape(k) for k in KS}})
    return rows


def main():
    rr, ss = real(), synthetic()
    (HERE / "methods.json").write_text(json.dumps({"real": rr, "synthetic": ss}, ensure_ascii=False, indent=1) + "\n",
                                       encoding="utf-8")
    ks, kn = [str(k) for k in KS], [str(k) for k in KN]
    print("真数据（M = 判为还在买 / 没改好，· = 判为不买了；* = 原阶跃是推出的）")
    print("| 反馈 | 版 | cur | range | near " + " ".join(kn) + " | shape " + " ".join(ks) + " | node " + " ".join(ks)
          + " | node' " + " ".join(ks) + " |")
    for r in rr:
        print(f"| {r['symbol']} {r['id']} {r['target']}{'*' if r['ref_derived'] else ''} {','.join(r['nodes'])} | {r['ver']} "
              f"| {r['cur']} | {mark(r['range'])} | " + " ".join(mark(r['near'][k]) for k in kn)
              + " | " + " ".join(mark(r['shape'][k]) for k in ks)
              + " | " + " ".join(mark(r['node'][k]) for k in ks)
              + " | " + " ".join(mark(r['node_p'][k]) for k in ks) + " |")
    print("\n只比处理前后两版（窗口 = 范围前后 k 根；原样 / 同日换阶跃 / 挪了 / 新冒出 的天数）")
    for r in rr:
        cells = [f"{key}: {len(p['same'])}/{len(p['same_day_other'])}/{len(p['moved'])}/{len(p['new'])}"
                 for key, p in r["pair"].items()]
        print(f"- {r['symbol']} {r['id']} {r['ver']}: " + "; ".join(cells))
    print("\n合成例子（票 16 表各行）")
    print("| 例子 | 表里那行 | 应判 | cur | range | near " + " ".join(kn) + " | shape " + " ".join(ks) + " |")
    for r in ss:
        print(f"| {r['name']} | {r['row']} | {r['expect']} | {r['cur']} | {mark(r['range'])} | "
              + " ".join(mark(r['near'][k]) for k in kn) + " | " + " ".join(mark(r['shape'][k]) for k in ks) + " |")


if __name__ == "__main__":
    main()
