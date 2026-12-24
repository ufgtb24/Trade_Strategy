"""三个补充检查:ETF 同期夏普;把两段对调;按尝试次数抬门槛后,没本事的策略还有多少能混过去。"""
import json, numpy as np, pandas as pd
from scipy.stats import norm
Q = "/tmp/claude-1000/s/723713676067/scratchpad/q/"
z = np.load(Q + "luck.npz"); d = pd.DatetimeIndex(z["dates"]); base = z["base"]; rf = z["rf"][0]
def sh(x): return x.mean(-1) / x.std(-1, ddof=1) * np.sqrt(252)
def etf(s):
    j = json.load(open(Q + f"dl/{s}.json"))["chart"]["result"][0]
    ix = pd.to_datetime(j["timestamp"], unit="s").normalize()
    return pd.Series(j["indicators"]["adjclose"][0]["adjclose"], ix, dtype=float).dropna()
F = pd.read_csv(Q + "dl/kf_F-F_Research_Data_Factors_daily_CSV/F-F_Research_Data_Factors_daily.csv", skiprows=4, header=None, names=["d", "mkt", "smb", "hml", "rf"], on_bad_lines="skip")
F = F[F.d.astype(str).str.strip().str.fullmatch(r"\d{8}")]; rfd = pd.Series(F.rf.astype(float).to_numpy() / 100, pd.to_datetime(F.d.astype(str).str.strip()))
for s in ["SPY", "RSP", "IWM", "QQQ"]:
    p = etf(s); r = (p / p.shift(1) - 1).dropna(); e = r - rfd.reindex(r.index).ffill()
    def one(a, b):
        x = e[a:b].dropna(); c = (1 + r[a:b]).cumprod(); return "夏普 %.2f 年化 %.1f%% 最大回撤 %.0f%%" % (sh(x.to_numpy()), 100 * (c.iloc[-1] ** (252 / len(c)) - 1), 100 * (c / c.cummax() - 1).min())
    print(s, "| 2003-12起:", one("2003-12-01", "2025-12-31"), "| 22-05~24-06:", one("2022-05-01", "2024-06-30"), "| 24-07~25-12:", one("2024-07-01", "2025-12-31"), "| 22-01~25-12:", one("2022-01-01", "2025-12-31"))
    if s == "SPY":
        y = e.groupby(e.index.year).apply(lambda x: sh(x.to_numpy())); print("  SPY 逐年夏普:", y.round(2).to_dict())
i = lambda x: int(np.searchsorted(d, np.datetime64(x))); P1, P2 = slice(i("2022-05-01"), i("2024-07-01")), slice(i("2024-07-01"), len(d) - 1)
rng = np.random.default_rng(1)
print("\n两段对调:在 2024-07~2025-12 上挑,看 2022-05~2024-06")
for nm in "AB":
    x = z[nm].astype(float) - base; e1, e2 = sh(x[:, P2]), sh(x[:, P1])
    for N in (10, 100, 1000):
        ix = rng.integers(0, len(x), (4000, N)); b = ix[np.arange(4000), e1[ix].argmax(1)]
        print(nm, N, "挑选期 %.2f 另一段 %.2f" % (np.median(e1[b]), np.median(e2[b])))
print("\n门槛 = 超额夏普×√年数 ≥ z(1-5%/次数)")
c = z["C"].astype(float) - base; yrs = (P1.stop - P1.start) / 252
for k, N in enumerate((1, 10, 30, 100, 300, 1000)):
    th = norm.isf(.05 / N) / np.sqrt(yrs); s = sh(c[:, k][:, P1]); s2 = sh(c[:, k][:, P2])
    print(f"爬山 {N:4d} 步: 门槛 {th:.2f}; 混过抬高后的门槛 {np.mean(s > th):.1%}; 混过不抬的门槛({norm.isf(.05)/np.sqrt(yrs):.2f}) {np.mean(s > norm.isf(.05)/np.sqrt(yrs)):.1%}; 后一段仍为正 {np.mean(s2 > 0):.0%}")
print("年数", yrs, " 总夏普>1 的爬山结果占比", np.mean(sh((z['C'][:, 5].astype(float) - rf)[:, P1]) > 1), "其后一段总夏普>1:", np.mean(sh((z['C'][:, 5].astype(float) - rf)[:, P2])[sh((z['C'][:, 5].astype(float) - rf)[:, P1]) > 1] > 1))
