"""现有 app 的买点当成真组合来买:次日开盘买、持 H 日开盘卖,和「同日、同波动、同成交额」的普通股票比。

对照:每个交易日把可买的票按 (20 日波动 5 档 × 20 日成交额 5 档) 分 25 格,取同格全部股票同样持有的平均收益。
误差:买点成绩先按买入日平均,再按月分块自助(同一个月的买点一起抽),避免把扎堆的买点当成独立证据。
"""
import sys, numpy as np, pandas as pd
S = sys.argv[1]; z = np.load(S + "/panel.npz"); A = z["A"].astype("float64"); O, H_, L, C, V = A; D = pd.DatetimeIndex(z["dates"]); syms = {s: i for i, s in enumerate(z["syms"])}
T, N = C.shape; COST = 0.0015 * 2
ret = np.vstack([np.full((1, N), np.nan), np.diff(np.log(C), axis=0)])
vol = pd.DataFrame(ret).rolling(20).std().to_numpy(); dv = pd.DataFrame(C * V).rolling(20).median().to_numpy()
ok = np.isfinite(vol) & (dv > 1e6)
def q5(x): return np.ceil(pd.DataFrame(np.where(ok, x, np.nan)).rank(axis=1, pct=True).to_numpy() * 5)
cell = (q5(vol) - 1) * 5 + (q5(dv) - 1)
sig = pd.read_pickle(S + "/signals.pkl"); sig = sig[sig.err == ""]; rng = np.random.default_rng(0)
print("可买 = 20 日成交额中位 > 100 万美元;成本双边共 0.30%")
for H in (5, 20, 40):
    f = np.full((T, N), np.nan); f[: T - 1 - H] = O[1 + H:] / O[1: T - H] - 1
    f = np.clip(f, -1, 5)
    base = np.full((T, 25), np.nan)
    for t in range(T):
        m = np.isfinite(cell[t]) & np.isfinite(f[t])
        if m.sum() > 200:
            c = cell[t, m].astype(int); base[t] = np.bincount(c, f[t, m], 25) / np.maximum(np.bincount(c, minlength=25), 1)
    # 空对照:每个 app 的买点换成同日同格随机一只,多出的部分应当贴着 0;不贴 0 就是尺子歪了
    for a, g in [*sig.groupby("app"), *[("空对照", None)]]:
        if g is None:
            tt = rng.integers(252, T - 1 - H, 6000); jj = np.array([rng.choice(np.flatnonzero(np.isfinite(cell[t]) & np.isfinite(f[t]))) for t in tt])
            g = pd.DataFrame(dict(date=D[tt], sym=z["syms"][jj]))
        ti = D.get_indexer(pd.DatetimeIndex(g.date)); si = g.sym.map(syms).to_numpy()
        m = ok[ti, si] & np.isfinite(f[ti, si]); ti, si = ti[m], si[m]
        r = f[ti, si]; b = base[ti, cell[ti, si].astype(int)]
        d = pd.DataFrame(dict(t=ti, r=r, x=r - b)); day = d.groupby("t")[["r", "x"]].mean(); mon = D[day.index].to_period("M")
        gs = [v.x.to_numpy() for _, v in day.groupby(mon)]
        bs = np.array([np.concatenate([gs[i] for i in rng.integers(0, len(gs), len(gs))]).mean() for _ in range(2000)])
        yr = day.groupby(D[day.index].year).x.mean()
        print(f"持{H:2d}日 {a:12s} 买点{len(d):6d} 平均每笔扣费后{r.mean()-COST:+.2%} 中位{np.median(r)-COST:+.2%} | 比对照多(按日平均){day.x.mean():+.2%} [{np.quantile(bs,.025):+.2%},{np.quantile(bs,.975):+.2%}] | 逐年", " ".join(f"{y}:{v:+.1%}" for y, v in yr.items()))
