"""随机策略实验的公共部分:读宽表、定股票池、预算常见因子、把一套随机参数变成每日净收益。
口径:t 日收盘后用当时已知数据打分,t+1 日开盘成交,每 h 个交易日换一次仓,等权,单边成本 COST。只做多。"""
import warnings; warnings.filterwarnings("ignore")
import os
import numpy as np, pandas as pd
Q = "/tmp/claude-1000/s/723713676067/scratchpad/q/"
COST = 0.0010           # 单边成本(待验证)
MIN_DV = 5e6            # 近 20 日成交额中位数下限(美元)
WARM = 130              # 因子最长回看

z = np.load(Q + "panel.npz", allow_pickle=True)
dates = pd.DatetimeIndex(z["dates"]); syms = z["syms"].astype(str)
O, H, L, C, V = [z[k].astype("float64") for k in ["open", "high", "low", "close", "volume"]]
q = C[1:] / C[:-1]
bad = ((q > 10) | (q < .1)).any(0) & ~np.isin(syms, ["TPST", "DRUG"])
fi = pd.DataFrame
DV = fi(C * V).rolling(20, min_periods=20).median().to_numpy()
age = np.isfinite(C).cumsum(0)
elig = (DV > MIN_DV) & (age > WARM) & np.isfinite(C) & ~bad
keep = elig.any(0)
O, H, L, C, V, DV, elig, syms = [x[:, keep] for x in (O, H, L, C, V, DV, elig)] + [syms[keep]]
T, S = C.shape
oo = np.zeros((T, S)); oo[:-1] = O[1:] / O[:-1] - 1          # oo[t] = t 日开盘到 t+1 日开盘
oo[~np.isfinite(oo)] = 0.0
# 设环境变量 QE_COST=tier 时按日成交额分档:>2000 万美元 0.15%,其余 0.25%(trading-path 的建议值)
CV = np.where(DV > 2e7, .0015, .0025) if os.environ.get("QE_COST") == "tier" else np.full((T, S), COST)
rf = np.full(T, 0.04 / 252)                                   # 现金利率粗取 4%/年
# 同池平均:每天把当时合格的股票等权买一份(不计成本),当「随便买」对照
base = np.array([oo[t][elig[t - 1]].mean() if t > 0 and elig[t - 1].any() else 0 for t in range(T)])


def ranks(x):
    """每天在合格股票里排名,映射到 -1~1;不合格为 nan"""
    x = np.where(elig & np.isfinite(x), x, np.nan)
    r = fi(x).rank(axis=1).to_numpy()
    n = np.nanmax(r, axis=1, keepdims=True)
    return (2 * (r - 1) / np.maximum(n - 1, 1) - 1).astype("float32")


def build():
    c, h, l, v = fi(C), fi(H), fi(L), fi(V); r = c.pct_change(fill_method=None); f = {}
    for n in (3, 5, 10, 21, 42, 63, 126): f[f"涨跌{n}"] = c / c.shift(n) - 1
    f["涨跌126隔21"] = c.shift(21) / c.shift(126) - 1
    f["涨跌63隔5"] = c.shift(5) / c.shift(63) - 1
    for n in (10, 21, 63): f[f"波动{n}"] = r.rolling(n).std()
    for a, b in ((3, 21), (5, 63), (1, 21)): f[f"量比{a}/{b}"] = v.rolling(a).mean() / v.rolling(b).mean()
    for n in (21, 63, 126): f[f"距高点{n}"] = c / h.rolling(n).max()
    for n in (21, 63, 126): f[f"距低点{n}"] = c / l.rolling(n).min()
    for a, b in ((5, 21), (10, 63), (21, 126)): f[f"均线{a}/{b}"] = c.rolling(a).mean() / c.rolling(b).mean()
    f["最大单日21"] = r.rolling(21).max(); f["最小单日21"] = r.rolling(21).min()
    f["偏度63"] = r.rolling(63).skew()
    f["收盘位置5"] = ((c - l) / (h - l)).rolling(5).mean()
    f["跳空21"] = (fi(O) / c.shift(1) - 1).rolling(21).mean()
    f["成交额"] = fi(DV)
    f["成交额变化"] = fi(DV) / fi(DV).shift(63)
    f["上涨日占比21"] = (r > 0).astype(float).rolling(21).mean()
    return {k: ranks(x.to_numpy()) for k, x in f.items()}


mkt_c = np.cumprod(1 + base)


def run(score_fn, K, h, off, timing=0):
    """score_fn(t)->对全部股票的分(nan=不可买);返回每日净收益(开盘到开盘)与年换手"""
    ret = np.zeros(T); w = np.zeros(S); turn = 0.0
    ma = fi(mkt_c).rolling(timing).mean().to_numpy()[:, 0] if timing else None
    for t in range(WARM, T - 1):              # t 日收盘打分,t+1 开盘换仓
        cost = 0.0
        if (t - WARM - off) % h == 0 and t >= WARM + off:
            s = score_fn(t); tgt = np.zeros(S)
            if not (timing and mkt_c[t - 1] < ma[t - 1]):
                ok = np.flatnonzero(np.isfinite(s) & elig[t])
                if len(ok) >= K:
                    top = ok[np.argpartition(-s[ok], K - 1)[:K]]; tgt[top] = 1.0 / K
            d = np.abs(tgt - w); turn += d.sum(); cost = d @ CV[t]; w = tgt
        g = w * (1 + oo[t + 1]); inv = w.sum()
        pr = (w * oo[t + 1]).sum() + (1 - inv) * rf[t + 1]
        ret[t + 1] = pr - cost
        w = g / (1 + pr)
    return ret, turn / ((T - WARM) / 252)


def sharpe(x): 
    s = x.std(ddof=1); return x.mean() / s * np.sqrt(252) if s > 0 else 0.0
