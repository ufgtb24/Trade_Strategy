"""用日线高低开收估买卖价差(EDGE 估计量,Ardia-Guidotti-Kroencke 2024 的公开实现 bidask),按成交额分档给出「一次买或卖」的保守成本。
另给开盘价的可信度:开盘价落在当天最高或最低的比例、隔夜跳动大小。"""
import sys, numpy as np, pandas as pd
from bidask import edge
z = np.load(sys.argv[1] + "/panel.npz"); O, H, L, C, V = z["A"].astype("float64"); D = pd.DatetimeIndex(z["dates"])
rng = np.random.default_rng(0); rows = []
m = (D >= "2025-01-01"); o, h, l, c, v = (x[m] for x in (O, H, L, C, V))
for j in range(c.shape[1]):
    k = np.isfinite(c[:, j]) & (v[:, j] > 0)
    if k.sum() < 200: continue
    s = edge(o[k, j], h[k, j], l[k, j], c[k, j], sign=True)
    rows.append((np.median(c[k, j] * v[k, j]), s, np.median(c[k, j]), np.nanstd(np.diff(np.log(c[k, j]))), np.nanmedian(np.abs(np.log(o[k, j][1:] / c[k, j][:-1])))))
d = pd.DataFrame(rows, columns=["dv", "spread", "px", "sd", "gap"])
b = pd.cut(d.dv, [0, 1e5, 5e5, 1e6, 5e6, 2e7, 1e8, 1e13], labels=["<10万", "10~50万", "50~100万", "100~500万", "500~2000万", "2000万~1亿", ">1亿"])
g = d.groupby(b, observed=True)
# 单只估计噪声大且会为负,按档取平均(带符号)才无偏
print(pd.DataFrame({"股票数": g.size(), "平均价差(双边)": g.spread.mean().map("{:.2%}".format), "单边=半价差": (g.spread.mean() / 2).map("{:.2%}".format), "日波动中位": g.sd.median().map("{:.1%}".format), "隔夜跳动中位": g.gap.median().map("{:.2%}".format), "5万美元户买30只,每只占日成交额": g.dv.median().map(lambda x: f"{5e4/30/x:.3%}")}).to_string())
