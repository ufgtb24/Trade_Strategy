"""一次性：okay 版（当天及之前 10 根内无单根派发 K 线）挡掉了几个正样本日（只看 base 本来买到的）。只读。"""
from path2.dag.edges import Child, NegationEdge
from path2.dag.nodes import NodeSpec
from path2.dag.spec import PatternSpec
from path2.dag.engine import analyze as engine_analyze
from path2.atoms.distribution import DistributionDetector
from path2_web.data import read_bars
from path2_web.config import load_config
from path2_web.annotation.store import read_annotations
from path2_apps.new_step.dag_spec import build_pattern
from path2_apps.new_step.params import Params

p = Params.default()
st = read_annotations(load_config())["state"]
pos = [(c["symbol"], s["date"]) for c in st["charts"] for s in c["samples"]
       if s["pattern"] == "new_step" and s["judgment"] == "pos"]
okay_spec = PatternSpec(pattern_id="probe", nodes=build_pattern(p).nodes + (NodeSpec("dist", DistributionDetector()),),
                        edges=(NegationEdge(Child("plateau", "today"), "dist", min_gap=-10, max_gap=0),))
n_base = n_okay = 0
for sym in sorted({s for s, _ in pos}):
    df = read_bars("datasets/pkls_until_20251231", sym).reset_index()
    dates = df["date"].dt.strftime("%Y-%m-%d").tolist()
    b = {dates[h.node_index["plateau"].child("today").start_idx] for h in engine_analyze(build_pattern(p), df, p).hits}
    o = {dates[h.node_index["plateau"].child("today").start_idx] for h in engine_analyze(okay_spec, df, p).hits}
    for s, d in pos:
        if s != sym:
            continue
        n_base += d in b; n_okay += d in o
        print(sym, d, "base买" if d in b else "base不买", "okay买" if d in o else "okay不买")
print(f"正样本 {len(pos)}：base 买到 {n_base}，加单根派发否定边后买到 {n_okay}")
