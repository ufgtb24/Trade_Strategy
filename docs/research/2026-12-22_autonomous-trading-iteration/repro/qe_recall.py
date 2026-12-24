"""模型记忆测验:两个没有任何数据的模型,凭记忆为两段行情各挑 25 组因子、30 只股票。用真实行情打分,比随机挑好多少。"""
import json, sys, numpy as np
from qe_engine import *
import qe_luck as L
P = {"A": slice(*np.searchsorted(dates, np.array(["2022-05-01", "2024-07-01"], "datetime64[ns]"))),
     "B": slice(int(np.searchsorted(dates, np.datetime64("2024-07-01"))), T - 1)}
rng = np.random.default_rng(5)
ref = {k: [] for k in "AB"}
for s in range(1500):
    p = L.draw(np.random.default_rng(20_000_000 + s)); p["timing"] = 0
    r, _ = L.evalB(p)
    for k in "AB": ref[k].append(sharpe((r - base)[P[k]]))
ref = {k: np.array(v) for k, v in ref.items()}
print("随机因子 超额夏普中位/90分位/最高: 甲段 %.2f/%.2f/%.2f 乙段 %.2f/%.2f/%.2f" % tuple(f(ref[k]) for k in "AB" for f in (np.median, lambda x: np.quantile(x, .9), np.max)))
for i in (1, 2):
    J = json.load(open(f"recall_{i}.json")); print(f"\n模型 {i}")
    for tag in "AB":
        e = {k: [] for k in "AB"}
        for c in J[tag]:
            p = dict(f=[L.names.index(x) for x in c["f"]], w=c["w"], K=c["K"], h=c["h"], off=0, timing=0)
            r, _ = L.evalB(p)
            for k in "AB": e[k].append(sharpe((r - base)[P[k]]))
        print(f"  为{'甲乙'['AB'.index(tag)]}段挑的 25 组:", " ".join(f"在{'甲乙'['AB'.index(k)]}段 中位 {np.median(e[k]):+.2f} (胜过随机的 {np.mean(ref[k] < np.median(e[k])):.0%}) 最好 {max(e[k]):+.2f}" + ("  |" if k == "A" else "") for k in "AB"))
        tk = [t.replace(".", "-") for t in J["tickers_" + tag]]; ix = [int(np.flatnonzero(syms == t)[0]) for t in tk if t in syms]
        out = []
        for k in "AB":
            r = oo[P[k]][:, ix].mean(1); out.append(f"在{'甲乙'['AB'.index(k)]}段 年化 {r.mean()*252:+.0%} 夏普 {sharpe(r - rf[0]):.2f} 超额夏普 {sharpe(r - base[P[k]]):.2f}")
        print(f"    点名的 {len(ix)}/{len(tk)} 只股票等权:", " | ".join(out))
