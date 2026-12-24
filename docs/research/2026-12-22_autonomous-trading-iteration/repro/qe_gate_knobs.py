"""第一关四条全算上(含第 4 条:7 组参数的中位数也过第 1 条)的单次通过率。推演,假设同 qe_final_gates.py;相邻参数的误差相关取 0.85 与 0.6。没算「去掉最赚的 5 只」。几秒。"""
import numpy as np
from scipy.stats import norm
r = np.random.default_rng(0); n = 200000; TH = norm.isf(.05 / 12)
for Y in (11, 2.4):
    for s in (0, .5, 1):
        out = []
        for c in (.85, .6):
            h = Y / 2; e = np.sqrt(c) * r.normal(size=(n, 1, 2)) + np.sqrt(1 - c) * r.normal(size=(n, 7, 2)); z = s * 2 * h + e * np.sqrt(h)   # 7 组参数 × 前后两半
            g = (s * h + (.5 * e[:, 0] + np.sqrt(.75) * r.normal(size=(n, 2))) * np.sqrt(h)).sum(1) / Y; t = z.sum(2) / np.sqrt(Y)
            ok = (t[:, 0] > TH) & (z[:, 0] > 0).all(1) & (g > .15) & (g * .5 - .15 + r.normal(size=n) * .1 / np.sqrt(Y / 10) > 0)
            out += [ok.mean(), (ok & (np.median(t, 1) > TH) & (np.median(z, 1) > 0).all(1)).mean()]
        print(f"{Y} 年 真实超额夏普 {s}: 前三条/四条 相关0.85 {out[0]:.1%}/{out[1]:.1%}; 相关0.6 {out[2]:.1%}/{out[3]:.1%}")
