"""「意见组合」这把尺子的体检:把策略对全池每只股票的看法变成一个多空对冲的纸面组合(剔除波动/成交额两种风格;半年涨幅不剔,免得动量类策略按定义就过不了),看它每天赚不赚。
查两件事:没本事时误报率对不对;前一段的好成绩在后一段还剩多少(与只看持仓的超额夏普对照)。"""
import sys, numpy as np
from multiprocessing import Pool
from scipy.stats import norm
from qe_engine import *
import qe_luck as L
from qe_power import zr
I0 = int(np.searchsorted(dates, np.datetime64("2022-05-01"))); I1 = int(np.searchsorted(dates, np.datetime64("2024-07-01")))
RAW = {k: L.F[k] for k in ("波动63", "成交额", "涨跌126")}
oow = np.clip(oo, -.5, .5)      # 单日涨跌截到 ±50%,免得一只妖股决定一切


def op(score_fn, h, off, neutral=True):
    out = np.zeros(T); w = None
    for t in range(I0 - 1, T - 1):
        if (t - I0 - off) % h == 0 or w is None:
            s = score_fn(t); ok = elig[t] & np.isfinite(s) & np.isfinite(RAW["波动63"][t]) & np.isfinite(RAW["涨跌126"][t]); ix = np.flatnonzero(ok); g = zr(s[ix])
            if neutral:
                v, b, m = [RAW[k][t][ix] for k in RAW]
                X, _ = np.linalg.qr(np.column_stack([np.ones(len(ix)), v, b, v * v, b * b])); g = g - X @ (X.T @ g)
            w = np.zeros(S); n = np.abs(g).sum(); w[ix] = 2 * g / n if n > 1e-9 else 0
        out[t + 1] = w @ oow[t + 1]
    return out


def B(seed):
    p = L.draw(np.random.default_rng(20_000_000 + seed)); p["timing"] = 0
    f = lambda t: sum(w * L.F[L.names[i]][t] for i, w in zip(p["f"], p["w"]))
    r, _ = L.evalB(p)
    return op(f, p["h"], p["off"]).astype("float32"), r.astype("float32")


def A(seed):
    rng = np.random.default_rng(10_000_000 + seed); return op(lambda t: rng.random(S), 5, 0).astype("float32")


def tt(x):
    """t 值,用 10 天为一块粗略消掉相邻日相关"""
    n = x.shape[-1] // 10; y = x[..., :n * 10].reshape(*x.shape[:-1], n, 10).sum(-1); return y.mean(-1) / y.std(-1, ddof=1) * np.sqrt(n)


if __name__ == "__main__":
    n = int(sys.argv[1])
    with Pool(26) as pool:
        a = np.array(pool.map(A, range(n // 2), chunksize=4)); b = pool.map(B, range(n), chunksize=4)
    o = np.array([x[0] for x in b]); h = np.array([x[1] for x in b])
    np.savez(Q + "rank.npz", a=a, o=o, h=h)
    P1, P2 = slice(I0, I1), slice(I1, T - 1); ALL = slice(I0, T - 1)
    print("纯随机打分: t 值离散 %.2f; |t|>1.96 占 %.1f%%(该是 5%%)" % (tt(a[:, ALL]).std(), 100 * np.mean(np.abs(tt(a[:, ALL])) > 1.96)))
    e = h - base
    for nm, x in (("整张排名", o), ("只看持仓(超额)", e)):
        t1, t2 = tt(x[:, P1]), tt(x[:, P2]); s2 = sharpe
        print(f"{nm}: 前段 t 离散 {t1.std():.2f} 后段 {t2.std():.2f} 两段相关 {np.corrcoef(t1, t2)[0,1]:.2f}")
        rng = np.random.default_rng(3)
        for N in (10, 100, 1000):
            ix = rng.integers(0, n, (4000, N)); k = ix[np.arange(4000), t1[ix].argmax(1)]
            z2 = x[k][:, P2]; print(f"   试 {N:4d} 次挑最好: 前段 t {np.median(t1[k]):.2f}(门槛 {norm.isf(.05/N):.2f}) 后段 t {np.median(t2[k]):+.2f} 后段仍为正 {np.mean(t2[k]>0):.0%}")
    t1, t2 = tt(o[:, P1]), tt(o[:, P2]); rng = np.random.default_rng(9); C = 4000
    for N in (100, 1000):
        ix = rng.integers(0, n, (C, N)); k = ix[np.arange(C), t1[ix].argmax(1)]; p1 = t1[k] > norm.isf(.05 / N)
        print(f"没本事的策略 试 {N} 次: 第一关(门槛随次数抬)放过 {p1.mean():.1%}; 再加留出段一次性检查(t>1.64)放过 {np.mean(p1 & (t2[k] > 1.64)):.2%}; 若第一关不抬门槛(t>1.64)放过 {np.mean(t1[k] > 1.64):.0%}, 加留出 {np.mean((t1[k] > 1.64) & (t2[k] > 1.64)):.1%}")
    print("2000 倍样本里 t1 超过 3.29/3.89 的比例: %.3f%% / %.3f%% (正态该是 0.050%% / 0.005%%)" % (100 * np.mean(t1 > 3.29), 100 * np.mean(t1 > 3.89)))
