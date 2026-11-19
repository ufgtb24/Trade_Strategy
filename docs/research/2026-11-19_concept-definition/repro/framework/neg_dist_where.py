"""一次性：neg_dist_positives 挡掉的正样本日，挡它的派发根落在阶跃内还是阶跃之后；
换成只数「阶跃结束之后到当天」的派发根，13 个 base 买到的正样本日里还挡几个。不挂边、直接按 hit 的子段算。只读。"""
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
n_base = n_win10 = n_after = n_after10 = 0
for sym in sorted({s for s, _ in pos}):
    df = read_bars("datasets/pkls_until_20251231", sym).reset_index()
    dates = df["date"].dt.strftime("%Y-%m-%d").tolist()
    dist = sorted(e.start_idx for e in DistributionDetector().detect(df))
    hits = {}
    for h in engine_analyze(build_pattern(p), df, p).hits:
        pe = h.node_index["plateau"]
        st_ = pe.child("step")
        hits.setdefault(pe.child("today").start_idx, []).append((st_.start_idx, st_.end_idx))
    for s, d in pos:
        if s != sym or d not in dates:
            continue
        t = dates.index(d)
        if t not in hits:
            continue
        n_base += 1
        for (a, e) in hits[t]:
            w10 = [x for x in dist if t - 10 <= x <= t]
            after = [x for x in dist if e < x <= t]
            where = ["阶跃内" if a <= x <= e else ("阶跃前" if x < a else "阶跃后") for x in w10]
            print(sym, d, f"阶跃 {dates[a]}~{dates[e]}", "近10根派发根:", [dates[x] for x in w10], where,
                  "| 阶跃后到当天:", [dates[x] for x in after])
        n_win10 += any(any(t - 10 <= x <= t for x in dist) for _ in hits[t])
        n_after += all(any(e < x <= t for x in dist) for (a, e) in hits[t])
        n_after10 += all(any(max(e + 1, t - 10) <= x <= t for x in dist) for (a, e) in hits[t])
print(f"base 买到的正样本日 {n_base}；近 10 根有派发根 {n_win10}；阶跃结束后到当天有派发根 {n_after}；"
      f"两者同时（阶跃后且近 10 根） {n_after10}")
