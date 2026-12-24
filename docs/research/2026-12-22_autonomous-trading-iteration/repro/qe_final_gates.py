"""按定稿规则推演:送检关(整张排名 t≥2.64、前后两半都为正、持仓净超额在双倍成本下仍为正、净夏普高过 SPY)→ 实时关(第 6 月起每季度看,排名 t≥1.28 且持仓净超额为正,t≤-1.28 淘汰,最多 24 月)。
假设推演,不是历史实测。假设:排名证据=持仓超额夏普×2.0;两者误差相关 0.5;翻倍成本吃掉 0.15 超额夏普;整池夏普比 SPY 低 0.15、持仓每 1 超额夏普抬高总夏普 0.5。"""
import numpy as np
from scipy.stats import norm
rng = np.random.default_rng(0); n = 200000; A = 2.0; rho = .5
def pair(size): a = rng.normal(size=size); return a, rho * a + np.sqrt(1 - rho ** 2) * rng.normal(size=size)
def check(s, Y, N=12):
    a, b = pair((n, 2)); h = Y / 2
    r = s * A * h + a * np.sqrt(h); g = s * h + b * np.sqrt(h)
    ok = (r.sum(1) / np.sqrt(Y) > norm.isf(.05 / N)) & (r > 0).all(1) & (g.sum(1) / Y - .15 > 0)
    return ok, ok & (g.sum(1) / Y * .5 - .15 + rng.normal(size=n) * .1 / np.sqrt(Y / 10) > 0)
def live(s, M):
    a, b = pair((n, M // 3)); q = np.arange(1, M // 3 + 1) / 4
    t = np.cumsum(s * A / 4 + a / 2, 1) / np.sqrt(q); g = np.cumsum(s / 4 + b / 2, 1)
    p = ((t > 1.28) & (g > 0)); k = t < -1.28; p[:, 0] = k[:, 0] = False
    fp = np.where(p.any(1), p.argmax(1), 99); fk = np.where(k.any(1), k.argmax(1), 99); return fp < fk, fk < fp
print("送检关:真实超额夏普 → 单次通过率(不含 SPY 条件 / 含)")
for Y, lab in ((2.4, "只用现有+2026 数据 2.4 年"), (11, "含退市股 2016-2026 共 11 年")):
    print(lab, {s: "%.1f%% / %.1f%%" % tuple(100 * x.mean() for x in check(s, Y)) for s in (0, .25, .5, .75, 1, 1.5)})
print("实时关:通过 / 淘汰")
for M in (6, 12, 24): print(M, "月", {s: "%.0f%% / %.0f%%" % tuple(100 * x.mean() for x in live(s, M)) for s in (-.3, 0, .25, .5, .75, 1, 1.5)})
