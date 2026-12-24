"""用真实行情量「先在开发段挑、再送检 20 次」的实际误放率;以及实时阶段按季度反复看会多放过多少。"""
import numpy as np
from scipy.stats import norm
from qe_engine import *
from qe_rank import tt, I0, I1
z = np.load(Q + "rank.npz"); o, h, a = z["o"].astype(float), z["h"].astype(float), z["a"].astype(float); e = h - base
P1, P2 = slice(I0, I1), slice(I1, T - 1); rng = np.random.default_rng(0)
print("纯随机 t 超过 2.81/3.29: %.3f%% %.3f%% (正态 0.25%% 0.05%%)" % (100*np.mean(tt(a[:, P1]) > 2.81), 100*np.mean(tt(a[:, P1]) > 3.29)))
for lab, D, C in (("开发=前段 送检=后段", P1, P2), ("开发=后段 送检=前段", P2, P1)):
    t1, t2, x2 = tt(o[:, D]), tt(o[:, C]), sharpe
    e2 = tt(e[:, C]); n = len(o)
    for per in (20, 300):                                   # 每次送检前在开发段试 per 个,送最好的
        ix = rng.integers(0, n, (4000, 12, per)); k = np.take_along_axis(ix, t1[ix].argmax(2)[..., None], 2)[..., 0]
        g1 = (t2[k] > norm.isf(.05 / 12)); g2 = g1 & (e2[k] > 0); g0 = t2[k] > 1.645
        print(f"{lab} 每送检前试 {per:3d} 个: 12 次里至少误放一次——门槛2.64 {g1.any(1).mean():.1%}; 再要求持仓净超额为正 {g2.any(1).mean():.1%}; 不抬门槛(1.64) {g0.any(1).mean():.1%}; 送检策略后来的超额为正 {np.mean(e2[k]>0):.0%}")
print("\n实时阶段: 第 6 个月起每季度看一次,最多看到第 M 月,任一次达标即放行")
S0 = 200000; inc = rng.normal(size=(S0, 8)) * .5                   # 每季度一份,8 个季度
for c in (1.28, 1.64, 2.0):
    for M in (12, 24):
        row = []
        for s in (0, .5, 1, 1.5):
            w = np.cumsum(inc + s * 2.0 * .25, 1); q = np.arange(1, 9) / 4; t = w / np.sqrt(q)
            row.append(f"s={s}: {np.mean((t[:, 1:M // 3] > c).any(1)):.0%}")
        print(f"门槛 t>{c} 看到 {M} 月:", "  ".join(row))
