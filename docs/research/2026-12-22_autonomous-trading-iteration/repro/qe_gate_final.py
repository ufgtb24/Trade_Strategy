"""定稿口径的两道关推演(取代 qe_final_gates / qe_gate_knobs 的表)。约十秒。
假设:打分表证据 = 持仓超额夏普 ×2,两者误差相关 0.5;相邻参数误差相关 0.85;成本翻倍吃掉 0.15;股票池夏普比 SPY 低 GAP(用 ETF 实测),每 1 超额夏普抬高总夏普 0.5;本事不衰减。
「沾记忆」= 没真本事,但模型记得送检段,在那段白得 0.3 的超额夏普(实测两份答卷 0.26 与 0.38)。没算「两头各去 5 只」「上半张表」。"""
import json, numpy as np, pandas as pd
from scipy.stats import norm
Q = "/tmp/claude-1000/s/723713676067/scratchpad/q/dl/"; r = np.random.default_rng(0); n = 200000; TH = norm.isf(.05 / 12)
def etf(s):
    j = json.load(open(Q + s + ".json"))["chart"]["result"][0]; p = pd.Series(j["indicators"]["adjclose"][0]["adjclose"], pd.to_datetime(j["timestamp"], unit="s").normalize(), dtype=float).dropna(); x = p.pct_change(fill_method=None)["2016":"2025"] - .021 / 252
    return x.mean() / x.std() * 252 ** .5
e = {s: round(etf(s), 2) for s in ("SPY", "RSP", "MDY", "IWM")}; print("2016-2025 夏普:", e, "比 SPY 低:", {k: round(e["SPY"] - v, 2) for k, v in e.items()})
def check(s, Y, gap, A=2.):
    h = Y / 2; z0 = np.sqrt(.85) * r.normal(size=(n, 1, 2)) + np.sqrt(.15) * r.normal(size=(n, 7, 2)); z = s * A * h + z0 * np.sqrt(h); rho = .5 if A > 1 else .999
    g = (s * h + (rho * z0[:, 0] + np.sqrt(1 - rho ** 2) * r.normal(size=(n, 2))) * np.sqrt(h)).sum(1) / Y; t = z.sum(2) / np.sqrt(Y)
    a = (t[:, 0] > TH) & (z[:, 0] > 0).all(1) & (g > .15) & (np.median(t, 1) > TH) & (np.median(z, 1) > 0).all(1); return a.mean(), (a & (g * .5 - gap + r.normal(size=n) * .1 / np.sqrt(Y / 10) > 0)).mean()
def live(s, c, M=24, A=2., k=1, cor=.3):
    q = np.arange(1, M // 3 + 1) / 4; m = 60000
    a = np.sqrt(cor) * r.normal(size=(m, 1, len(q))) + np.sqrt(1 - cor) * r.normal(size=(m, k, len(q))); b = .5 * a + np.sqrt(.75) * r.normal(size=a.shape)
    t = np.cumsum(s * A / 4 + a / 2, 2) / np.sqrt(q); g = np.cumsum(s / 4 + b / 2, 2); p = (t > c) & (g > 0); d = t < -1.3; p[..., 0] = d[..., 0] = False
    f = lambda x: np.where(x.any(2), x.argmax(2), 99); return (f(p) < f(d)).any(1).mean()
print("\n单次送检通过(四条,股票池比 SPY 低 0.17 / 0.25 / 0.31;括号=不要 SPY 那条)")
for Y in (11, 2.4):
    for s in (0, .3, .5, .75, 1, 1.5): x = [check(s, Y, g) for g in (.17, .25, .31)]; print(f"  {Y} 年 {s}: " + " / ".join(f"{v[1]:.1%}" for v in x) + f"  ({x[0][0]:.1%})")
print("\n虚拟盘 24 个月内过关:主候选 1.3 | 陪跑门槛"); 
for s in (0, .5, 1): print(f"  {s}: 主候选 1.3 {live(s, 1.3):.0%} | 1.6 {live(s, 1.6):.0%} | 2.1 {live(s, 2.1):.0%} | 2.6 {live(s, 2.6):.0%}")
print("  没本事:5 个都按 1.3 至少一个过 %.0f%%; 4 个陪跑按 2.6 至少一个过 %.0f%%; 按 2.1 %.0f%%" % (100 * live(0, 1.3, k=5), 100 * live(0, 2.6, k=4), 100 * live(0, 2.1, k=4)))
L0 = live(0, 1.3)
for lab, s in (("记忆不起作用", 0), ("沾记忆 0.3", .3)):
    for g in (.17, .31): p = check(s, 11, g)[1]; print(f"  {lab}, 池比 SPY 低 {g}: 12 次里混过送检 {1 - (1 - p) ** 12:.0%}, 再过虚拟盘主候选 {(1 - (1 - p) ** 12) * L0:.1%}")
