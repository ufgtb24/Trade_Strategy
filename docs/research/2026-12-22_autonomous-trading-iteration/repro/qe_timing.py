"""①冻结时先申明用哪把尺子(打分表 / 持仓):误放守不守得住 ②择时策略用「仓位偏离自己平均仓位的那部分赚没赚」这把尺子,误放率与分辨力。几秒。
择时用 SPY 2003-12~2025-12;没本事 = 把真实择时规则的仓位序列在时间上错开一截(保留进出频率,打断和涨跌的对应)。"""
import json, numpy as np, pandas as pd
from scipy.stats import norm
Q = "/tmp/claude-1000/s/723713676067/scratchpad/q/"; rng = np.random.default_rng(0); TH = norm.isf(.05 / 12)
z = np.load(Q + "exam.npz"); print("一、先申明尺子(开发段里哪把分高申明哪把),门槛都是 %.2f,12 次里误放" % TH)
for k in ("打分类 没本事", "形态类 没本事"):
    x = z[k][:, 0]
    for per in (20, 300):
        f = []
        for d, c in ((0, 1), (1, 0)):
            ix = rng.integers(0, len(x), (3000, 12, per)); v = x[ix][..., d, :2].reshape(3000, 12, -1); j = v.argmax(2); s = np.take_along_axis(ix, (j // 2)[..., None], 2)[..., 0]; f.append((x[s, c, j % 2] > TH).any(1).mean())
        print(f"  {k} 每次先试 {per}: {f[0]:.0%} / {f[1]:.0%}")
j = json.load(open(Q + "dl/SPY.json"))["chart"]["result"][0]; p = pd.Series(j["indicators"]["adjclose"][0]["adjclose"], pd.to_datetime(j["timestamp"], unit="s").normalize(), dtype=float).dropna()
r = (p / p.shift(1) - 1).fillna(0); T = len(r); R = r.to_numpy() - .015 / 252; cut = int(np.searchsorted(p.index, np.datetime64("2016-01-01"))); START = 260
def rule():
    k = rng.integers(0, 4); n = int(rng.choice([10, 20, 50, 100, 150, 200, 250])); q = p.rolling(n)
    if k == 0: w = p > q.mean()
    elif k == 1: w = p > p.shift(n)
    elif k == 2: w = r.rolling(n).std() < r.rolling(250, min_periods=100).std() * rng.uniform(.7, 1.3)
    else: w = p.rolling(max(5, n // 5)).mean() > q.mean()
    if rng.random() < .25: w = ~w
    if rng.random() < .3: w = w & (p > p.rolling(int(rng.choice([50, 100, 200]))).mean())
    return w.shift(1, fill_value=False).to_numpy().astype(float)      # 昨收定今天仓位
def tt(w, a, b, inj=0.):
    x = (w[a:b] - w[a:b].mean()) * R[a:b] - np.abs(np.diff(w[a - 1:b])) * .0005; n = len(x) // 10; y = x[:n * 10].reshape(n, 10).sum(1); return y.mean() / y.std(ddof=1) * np.sqrt(n) if y.std() > 0 else 0.
W = [rule() for _ in range(3000)]; W = [w for w in W if .1 < w[START:].mean() < .9]
real = np.array([(tt(w, START, cut), tt(w, cut, T)) for w in W])
sh = np.array([(tt(v, START, cut), tt(v, cut, T)) for w in W for v in [np.r_[w[:START], np.roll(w[START:], int(rng.integers(300, T - START - 300)))]]])
print("\n二、择时尺子:规则数", len(W)); print("  错开后(没本事) 离散 %.2f/%.2f 单次过 %.2f 的 %.2f%%" % (*sh.std(0), TH, 100 * np.mean(sh > TH)))
for lab, x in (("错开后(没本事)", sh), ("真实的均线/动量/波动规则", real)):
    for per in (20, 300):
        ix = rng.integers(0, len(x), (3000, 12, per)); s = np.take_along_axis(ix, x[ix, 0].argmax(2)[..., None], 2)[..., 0]; print(f"  {lab}: 每次先在 2005-2015 试 {per} 个挑最好,拿 2016-2025 考,12 次里过 {(x[s, 1] > TH).any(1).mean():.0%}; 送检那次平均把握值 {x[s, 1].mean():+.2f}")
print("  真实规则两段相关 %.2f" % np.corrcoef(real.T)[0, 1])
w = (p > p.rolling(200).mean()).shift(1, fill_value=False).to_numpy().astype(float); print("  SPY 高于 200 日均线才持有: 2005-2015 %.2f, 2016-2025 %.2f" % (tt(w, START, cut), tt(w, cut, T)))
print("\n三、用持仓尺子(含择时)时,真实超额夏普 → 11 年送检单次过第一条:", {s: f"{norm.sf(TH - s * 11 ** .5):.0%}" for s in (.5, .75, 1, 1.5)})
