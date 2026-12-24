"""打分表这把尺子该剔除哪些风格?比三种做法:剔三种(波动/成交额/半年涨幅)、剔两种(波动/成交额)、都不剔只对冲大盘。
量:①注入排名吻合度 0.02 的真本事后,纸面多空组合与前 50 只持仓各得多高的夏普 ②没注入时 t 值的离散(该约 1)与两段相关 ③纯动量策略在各尺子下的 t。"""
import numpy as np
from multiprocessing import Pool
from qe_engine import *
import qe_luck as L
from qe_power import zr
from qe_rank import tt, I0, I1, oow
ST = {"波动": L.F["波动63"], "成交额": L.F["成交额"], "半年涨幅": L.F["涨跌126"]}
VAR = {"剔三种": ("波动", "成交额", "半年涨幅"), "剔两种": ("波动", "成交额"), "只对冲大盘": ()}


def paths(score, h, rho, K=50):
    out = {k: np.zeros(T) for k in VAR}; hold = np.zeros(T); W = {}; hw = np.zeros(S)
    for t in range(I0 - 1, T - 1):
        if (t - I0 + 1) % h == 0:
            s = score(t); ok = elig[t] & np.isfinite(s)
            for v in ST.values(): ok = ok & np.isfinite(v[t])
            ix = np.flatnonzero(ok); g = zr(s[ix])
            if rho and t + 1 + h < T: g = zr(np.sqrt(1 - rho ** 2) * g + rho * zr(np.prod(1 + oo[t + 1:t + 1 + h][:, ix], 0)))
            for k, vs in VAR.items():
                X = [np.ones(len(ix))]
                for v in vs: X += [ST[v][t][ix], ST[v][t][ix] ** 2]
                q, _ = np.linalg.qr(np.column_stack(X)); e = g - q @ (q.T @ g); w = np.zeros(S); w[ix] = 2 * e / np.abs(e).sum(); W[k] = w
            hw = np.zeros(S); hw[ix[np.argpartition(-g, K - 1)[:K]]] = 1 / K
        for k in VAR: out[k][t + 1] = W[k] @ oow[t + 1]
        hold[t + 1] = hw @ oow[t + 1]
    b = base[I0:T - 1]; r = [out[k][I0:T - 1] for k in VAR]
    r = [x - (np.cov(x, b)[0, 1] / b.var(ddof=1)) * (b - b.mean()) - 0 * b for x in r]      # 去掉随大盘起伏的部分(只去波动,均值另减)
    r = [x - (np.cov(out[k][I0:T - 1], b)[0, 1] / b.var(ddof=1)) * b.mean() for x, k in zip(r, VAR)]
    return np.array(r + [hold[I0:T - 1] - b])


def one(a):
    seed, rho, h = a; p = L.draw(np.random.default_rng(50_000_000 + seed))
    return paths(lambda t: sum(w * L.F[L.names[i]][t] for i, w in zip(p["f"], p["w"])), h, rho)


if __name__ == "__main__":
    n = 312; P1 = slice(0, I1 - I0); P2 = slice(I1 - I0, None); nm = list(VAR) + ["只看持仓"]
    for h in (5, 21):
        with Pool(26) as pool: Z = np.array(pool.map(one, [(s, 0, h) for s in range(n)])); Y = np.array(pool.map(one, [(s, .02, h) for s in range(n)]))
        d = (Y.mean(-1) - Z.mean(-1)).mean(0); sd = np.median(Y.std(-1), 0); ir = d / sd * np.sqrt(252)
        print(f"\n换仓 {h} 日, 注入 0.02:", " | ".join(f"{k} 夏普 {x:.2f}(是持仓的 {x/ir[3]:.1f} 倍)" for k, x in zip(nm, ir)))
        t = tt(Z); t1, t2 = tt(Z[:, :, P1]), tt(Z[:, :, P2])
        print("  没注入时: " + " | ".join(f"{k} t 离散 {t[:, i].std():.2f} 两段相关 {np.corrcoef(t1[:, i], t2[:, i])[0, 1]:+.2f}" for i, k in enumerate(nm)))
        for f in ("涨跌126", "涨跌126隔21", "波动63"):
            m = paths(lambda t: (-1 if f == "波动63" else 1) * L.F[f][t], h, 0); print(f"  纯{'低波动' if f=='波动63' else f}: " + " | ".join(f"{k} t={x:+.2f}" for k, x in zip(nm, tt(m))))
