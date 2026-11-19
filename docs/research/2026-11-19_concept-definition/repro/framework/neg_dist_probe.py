"""一次性：现有 path2 能不能把「单根派发（公共 dist detector）」以否定边挂到 new_step 上，以及挂错端点时的前瞻陷阱。

只读：行情经 path2_web.data.read_bars 读训练段副本（≤ 2025-12-31）；不改任何正式代码，在脚本里临时拼 PatternSpec。

三版：
  base : new_step 原样（default params）
  okay : + node dist(DistributionDetector 默认参数) + NegationEdge(Child("plateau","today"), "dist", min_gap=-K, max_gap=0)
         = 当天及之前 K 根内没有单根派发 K 线（逐日重判，setback 式）
  trap : + NegationEdge(Child("plateau","step"), "dist", min_gap=0, max_gap=K2)
         = 阶跃之后 K2 根内没有派发根 —— 窗口可能伸到当天之后，读到当天还不知道的派发根（前瞻）
报：每版买点天数；trap 比 okay/base 多挡掉的天里，有几天挡它的派发根全部在当天之后。
"""
import sys

from path2.dag.edges import Child, NegationEdge
from path2.dag.nodes import NodeSpec
from path2.dag.spec import PatternSpec
from path2.dag.engine import analyze as engine_analyze
from path2.atoms.distribution import DistributionDetector
from path2_web.data import read_bars

from path2_apps.new_step.dag_spec import build_pattern
from path2_apps.new_step.params import Params

K, K2 = 10, 30
SYMS = sys.argv[1:] or ["IXHL", "CAPR", "TNXP", "KULR", "QBTS", "RGTI", "GEVO", "INDO", "SMX", "CRNC", "DXYZ"]
DATA = "datasets/pkls_until_20251231"


def variant(p, extra_edges):
    base = build_pattern(p)
    nodes = base.nodes + (NodeSpec("dist", DistributionDetector()),)
    return PatternSpec(pattern_id="new_step_probe", nodes=nodes, edges=tuple(extra_edges))


def buy_days(res):
    return {h.node_index["plateau"].child("today").start_idx for h in res.hits}


p = Params.default()
tot = {"base": 0, "okay": 0, "trap": 0, "trap_future_only": 0}
for sym in SYMS:
    df = read_bars(DATA, sym).reset_index()
    base = buy_days(engine_analyze(build_pattern(p), df, p))
    okay_spec = variant(p, [NegationEdge(Child("plateau", "today"), "dist", min_gap=-K, max_gap=0)])
    trap_spec = variant(p, [NegationEdge(Child("plateau", "step"), "dist", min_gap=0, max_gap=K2)])
    okay = buy_days(engine_analyze(okay_spec, df, p))
    trap = buy_days(engine_analyze(trap_spec, df, p))
    dists = sorted(e.start_idx for e in DistributionDetector().detect(df))
    # trap 挡掉、base 有的天：挡它的派发根是不是全在当天之后
    res_base = engine_analyze(build_pattern(p), df, p)
    by_day = {}
    for h in res_base.hits:
        pe = h.node_index["plateau"]
        by_day.setdefault(pe.child("today").start_idx, []).append(pe.child("step").end_idx)
    future_only = 0
    for t in base - trap:
        ends = by_day[t]
        blockers = [d for d in dists if any(0 <= d - e <= K2 for e in ends)]
        if blockers and all(d > t for d in blockers):
            future_only += 1
    tot["base"] += len(base); tot["okay"] += len(okay); tot["trap"] += len(trap)
    tot["trap_future_only"] += future_only
    print(f"{sym:6s} base={len(base):3d} okay={len(okay):3d} trap={len(trap):3d} "
          f"trap 挡掉里只被当天之后派发根挡的={future_only}")
print("合计", tot)
