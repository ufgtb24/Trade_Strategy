"""给策略注入已知大小的真本事,看三种看法各要多久才认得出来:①前 K 只持仓的净超额 ②同日同波动同成交额配对后的净超额
③整张排名表与后来涨跌的吻合度(先剔除波动/成交额/半年涨幅三种风格)。打分与后来涨跌都先按名次转成正态再混合,避免本事全挤在尾部。"""
import sys, numpy as np
from multiprocessing import Pool
from scipy.stats import norm
from qe_engine import *
import qe_luck as L
I0 = int(np.searchsorted(dates, np.datetime64("2022-05-01")))


def zr(x):
    ok = np.isfinite(x); o = np.full(len(x), np.nan); r = x[ok].argsort().argsort(); o[ok] = norm.ppf((r + .5) / ok.sum()); return o


def one(a):
    seed, strength, h = a[:3]
    p = L.draw(np.random.default_rng(40_000_000 + seed)); p["timing"] = 0; K = a[3]; rng = np.random.default_rng(seed)
    ics, ex, matched = [], [], []; prev = np.array([], int)
    vol = L.F["波动63"]; big = L.F["成交额"]; mom = L.F["涨跌126"]
    for t in range(I0, T - h - 2, h):
        s = 0
        for i, w in zip(p["f"], p["w"]): s = s + w * L.F[L.names[i]][t]
        fut = np.prod(1 + oo[t + 1:t + 1 + h], 0) - 1
        ok = elig[t] & np.isfinite(s) & np.isfinite(vol[t]) & np.isfinite(big[t])
        if ok.sum() < 300: continue
        ix = np.flatnonzero(ok); f = fut[ix]; zf = zr(f); g = zr(np.sqrt(1 - strength ** 2) * zr(s[ix]) + strength * zf)
        X = np.nan_to_num(np.column_stack([np.ones(len(ix)), vol[t][ix], big[t][ix], mom[t][ix], vol[t][ix] ** 2, mom[t][ix] ** 2]))
        Hq, _ = np.linalg.qr(X); rs = lambda y: y - Hq @ (Hq.T @ y)
        ics.append(np.corrcoef(rs(g), rs(zf))[0, 1])
        top = np.argpartition(-g, K - 1)[:K]; cur = ix[top]
        cost = 2 * COST * (1 - len(np.intersect1d(cur, prev)) / K); prev = cur
        ex.append(f[top].mean() - f.mean() - cost)
        cell = np.floor((vol[t][ix] + 1) * 2.499).astype(int) * 5 + np.floor((big[t][ix] + 1) * 2.499).astype(int)
        m = np.bincount(cell, f, 25) / np.maximum(np.bincount(cell, minlength=25), 1)
        matched.append(f[top].mean() - m[cell[top]].mean() - cost)
    return [np.array(v) for v in (ics, ex, matched)]


if __name__ == "__main__":
    n = 260
    for h, K in ((5, 20), (5, 50), (21, 20), (21, 50)):
        base_mean = None
        for st in (0.0, 0.01, 0.02, 0.03, 0.05):
            with Pool(26) as pool: R = pool.map(one, [(s, st, h, K) for s in range(n)], chunksize=4)
            a = np.sqrt(252 / h); out = []
            for k in range(3):
                mu = np.array([r[k].mean() for r in R]); sd = np.array([r[k].std(ddof=1) for r in R]); out.append((mu.mean(), np.median(sd)))
            if base_mean is None: base_mean = [o[0] for o in out]; print(f"\n换仓 {h} 日 持 {K} 只; 没本事时 净超额 年化 {out[1][0]*252/h:+.1%}", flush=True); continue
            irg = [(o[0] - b) / o[1] * a for o, b in zip(out, base_mean)]
            need = [(2.486 / x) ** 2 * 12 for x in irg]
            print(f"  排名吻合度 {st:.2f}: 多赚 年化 {(out[1][0]-base_mean[1])*252/h:+.1%} | 超额夏普 持仓 {irg[1]:.2f} / 配对 {irg[2]:.2f} / 整张排名 {irg[0]:.2f} | 认出来要(月) 持仓 {need[1]:.0f} / 配对 {need[2]:.0f} / 整张排名 {need[0]:.0f}", flush=True)
