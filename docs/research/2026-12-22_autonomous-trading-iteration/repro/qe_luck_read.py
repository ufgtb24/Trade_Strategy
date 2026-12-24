import numpy as np, pandas as pd
Q = "/tmp/claude-1000/s/723713676067/scratchpad/q/"
z = np.load(Q + "luck.npz"); d = pd.DatetimeIndex(z["dates"]); base = z["base"]; rf = z["rf"]
i0, i1, i2 = [int(np.searchsorted(d, np.datetime64(x))) for x in ("2022-05-01", "2024-07-01", "2026-01-01")]
P1, P2 = slice(i0, i1), slice(i1, i2 - 1)
def sh(x): return x.mean(-1) / x.std(-1, ddof=1) * np.sqrt(252)
rng = np.random.default_rng(0)
print("同池平均(不计成本) 夏普 挑选期 %.2f 后一段 %.2f" % (sh((base - rf)[P1]), sh((base - rf)[P2])))
for nm in "AB":
    x = z[nm].astype("float64")
    tot1, tot2 = sh((x - rf)[:, P1]), sh((x - rf)[:, P2]); e1, e2 = sh((x - base)[:, P1]), sh((x - base)[:, P2])
    print(f"\n{nm}: n={len(x)} 年换手 {np.median(z[nm+'t']):.0f} 倍; 总夏普 两段中位 {np.median(tot1):.2f}/{np.median(tot2):.2f} 离散 {tot1.std():.2f}/{tot2.std():.2f}; 超额夏普 中位 {np.median(e1):.2f}/{np.median(e2):.2f} 离散 {e1.std():.2f}/{e2.std():.2f}; 两段相关 总{np.corrcoef(tot1,tot2)[0,1]:.2f} 超额{np.corrcoef(e1,e2)[0,1]:.2f}")
    for N in (1, 10, 100, 1000):
        ix = rng.integers(0, len(x), (4000, N))
        for lab, s1, s2 in (("总夏普", tot1, tot2), ("超额夏普", e1, e2)):
            b = ix[np.arange(4000), s1[ix].argmax(1)]
            q = lambda v: "%.2f [%.2f,%.2f]" % tuple(np.percentile(v, [50, 5, 95]))
            print(f"  试{N:5d}次 {lab:5s} 最好那个 挑选期 {q(s1[b])}  后一段 {q(s2[b])}")
c = z["C"].astype("float64"); print("\nC 爬山", c.shape)
for k, n in enumerate((0, 10, 30, 100, 300, 1000)):
    y = c[:, k]
    q = lambda v: "%.2f [%.2f,%.2f]" % tuple(np.percentile(v, [50, 5, 95]))
    print(n, "超额夏普 挑选期", q(sh((y - base)[:, P1])), "后一段", q(sh((y - base)[:, P2])), "| 总夏普", q(sh((y - rf)[:, P1])), "后一段", q(sh((y - rf)[:, P2])))
