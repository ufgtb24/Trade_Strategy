"""独立复核:复权价里藏不藏未来?取 2022-07~2025-11 每月末,日成交额中位 > 500 万美元的股票按「复权价」分档看下月收益;
再向 Yahoo 要拆股记录,把价格还原成当天真实看到的价,重新分档。约一分钟。"""
import json, subprocess, numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor
from qe_engine import *
import os
P = C; ms = [i for i in range(WARM, T - 22) if dates[i].month != dates[i + 1].month]
ever = np.flatnonzero((elig[ms] & (P[ms] > 100)).any(0)); low = np.flatnonzero((elig[ms] & (P[ms] <= 100)).any(0))
rng = np.random.default_rng(0); samp = np.r_[ever, rng.choice(np.setdiff1d(low, ever), 350, replace=False)]
fn = Q + "splits.json"
if not os.path.exists(fn):
    def get(s):
        r = subprocess.run(["curl", "-s", "-m", "20", "-A", "Mozilla/5.0", f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?period1=1640995200&period2=1767225600&interval=1mo&events=split"], capture_output=True, text=True).stdout
        try: j = json.loads(r)["chart"]["result"][0]; return s, [(e["date"], e["numerator"] / e["denominator"]) for e in j.get("events", {}).get("splits", {}).values()]
        except Exception: return s, None
    with ThreadPoolExecutor(12) as ex: json.dump(dict(ex.map(get, syms[samp])), open(fn, "w"))
sp = json.load(open(fn)); ok = np.array([i for i in samp if sp.get(syms[i]) is not None]); print("要到拆股记录", len(ok), "/", len(samp), " 其中合过股", sum(any(k < 1 for _, k in sp[syms[i]]) for i in ok))
fac = np.ones((T, S))
for i in ok:
    for d, k in sp[syms[i]]: fac[dates < pd.Timestamp(d, unit="s").normalize(), i] *= k      # 之后每拆 k 股,当天真实价 = 复权价 × k
raw = P * fac
def table(price, cols, lab):
    print(lab)
    for lo, hi in ((0, 5), (5, 20), (20, 100), (100, 300), (300, 1000), (1000, 1e15)):
        r, n = [], []
        for t in ms:
            m = elig[t, cols] & (price[t, cols] > lo) & (price[t, cols] <= hi); n.append(m.sum())
            if m.sum() >= 3: r.append((np.prod(1 + np.clip(oo[t + 1:t + 22][:, cols[m]], -.9, 3), 0) - 1).mean() - (np.prod(1 + np.clip(oo[t + 1:t + 22][:, elig[t]], -.9, 3), 0) - 1).mean())
        r = np.array(r); print(f"  {lo}~{hi:g} 美元: 平均 {np.mean(n):.0f} 只, 比整池每月 {r.mean():+.1%} (±{r.std(ddof=1)/np.sqrt(len(r)):.1%}), 月数 {len(r)}" if len(r) > 10 else f"  {lo}~{hi:g}: 平均 {np.mean(n):.1f} 只,太少")
table(P, np.arange(S), "全部股票,按复权价分档"); table(P, ok, "有拆股记录的样本,按复权价分档"); table(raw, ok, "同一批样本,按当天真实价分档")
hi = [(syms[i], float(np.nanmax(P[ms, i] * elig[ms, i])), float(np.nanmax(raw[ms, i] * elig[ms, i]))) for i in ok]; hi.sort(key=lambda x: -x[1]); print("复权价最离谱的:", [(a, f"{b:.3g}", f"{c:.3g}") for a, b, c in hi[:6]])
rs = np.array([any(k < 1 and pd.Timestamp(d, unit='s') > dates[ms[0]] for d, k in sp[syms[i]]) for i in ok]); print("样本中 2022-07 后合过股的占比: 复权价曾 >300 的 %.0f%%, 其余 %.0f%%" % (100 * rs[[j for j, i in enumerate(ok) if np.nanmax(P[ms, i] * elig[ms, i]) > 300]].mean(), 100 * rs[[j for j, i in enumerate(ok) if np.nanmax(P[ms, i] * elig[ms, i]) <= 300]].mean()))
