"""核对:只要有「今天口径的全复权价」和「当日真实收盘价」两列,就能还原站在任意一天 t 看到的复权历史。
做法:截到 t 的复权价(d) = 全复权价(d) × 真实价(t) ÷ 全复权价(t)。与「从真实价出发,只用 t 及以前发生的拆股和分红逐笔算」比对。
数据:Sharadar 免费样例(道指 30 只、近 5 年)。"""
import io, subprocess, numpy as np, pandas as pd
def get(tb, q):
    u = f"https://api.sharadar.com/v1.0/data/{tb}?api_key=test-api-key&format=csv&from=2022-01-01&{q}"
    return pd.read_csv(io.StringIO(subprocess.run(["curl", "--noproxy", "*", "-sS", "-m", "60", u], capture_output=True, text=True).stdout))
for s in ["NVDA", "WMT", "KO", "MMM"]:
    p = get("stocks", f"ticker={s}").sort_values("date").set_index("date"); a = get("actions", f"ticker={s}")
    a = a[a.action.isin(["split", "dividend", "spinoffdividend"])]
    worst = 0
    for t in ["2023-06-30", "2024-02-20", "2024-06-06", "2025-06-30"]:
        t = p.index[p.index <= t][-1]; h = p.loc[:t]
        asof = h.closeadj * h.closeunadj.iloc[-1] / h.closeadj.iloc[-1]
        f = pd.Series(1.0, h.index); un = h.closeunadj
        for _, e in a[(a.date <= t) & (a.date > h.index[0])].iterrows():
            prev = h.index[h.index < e.date][-1]
            if e.action == "split": k = 1 / e.value
            else:
                k = 1 - e.value * (h.closeunadj[prev] / h.close[prev]) / un[prev]  # 分红按今天的拆股口径给,换回当日口径
            f.loc[:prev] *= k
        worst = max(worst, float((asof / (un * f) - 1).abs().max()))
    print(s, "事件", a.groupby("action").size().to_dict(), f"四个观察日最大相对差 {worst:.2e}", "| 拆股前一天 真实价/今天口径价 =", round(float((p.closeunadj / p.close).max()), 3))
