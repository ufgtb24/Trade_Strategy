"""① 同期:本机幸存者等权 vs 真实可买的等权/小盘基金;② 把矩阵放大到 28 年 × 2 万只,测一次回测要几秒。"""
import sys, time, numpy as np, pandas as pd
sys.path.insert(0, __file__.rsplit("/", 1)[0]); from tp_engine import *
S = sys.argv[1]; z = np.load(S + "/panel.npz"); raw = z["A"]; D = pd.DatetimeIndex(z["dates"])
A = {k: raw[i].astype("float64") for i, k in enumerate(["open", "high", "low", "close", "volume"])}
etf = pd.read_pickle(S + "/etf.pkl")
def small(v):
    c, vol = v.hist("close", 20), v.hist("volume", 20); dv = np.nan_to_num(np.median(c * vol, axis=0)); ok = np.isfinite(v.hist("close", 252)).all(0) & (dv > 5e5) & (dv < 2e7); return ok / ok.sum()
for nm, f in [("成交额>500万且>5美元", everything), ("成交额50万~2000万", small)]:
    o = run(A, f, 21, cost_bps=0); print("本机等权", nm, {k: round(float(v), 3) for k, v in stats(o["nav"]).items()})
for s in ["SPY", "RSP", "IWM", "IWC"]:
    print(s, {k: round(float(v), 3) for k, v in stats(etf[s].loc[D[252]:D[-1]].dropna().to_numpy()).items()})
del A
T, N = 7000, 20000
rt, rn = -(-T // raw.shape[1]), -(-N // raw.shape[2])
big = {k: np.tile(raw[i], (rt, rn))[:T, :N] for i, k in ((0, "open"), (3, "close"), (4, "volume"))}
print("放大后内存 %.1f GB(开/收/量三张,单精度)" % (sum(a.nbytes for a in big.values()) / 1e9))
run(big, mom_12_1, 21)
for every in (21, 5):
    t = time.time(); o = run(big, mom_12_1, every); print(f"28 年 × 2 万只,每 {every} 日调仓:{time.time()-t:.1f}s")
