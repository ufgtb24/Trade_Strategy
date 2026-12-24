"""独立方案用到的几个数:① 纯随机选股能碰运气到多好 ② 复权价泄漏 ③ 跑多久才分得清本事和运气。
用法(仓库根目录): uv run python <本文件>   只读 datasets/pkls_until_20251231,不写文件。"""
import glob, os
from math import sqrt
from statistics import NormalDist
import numpy as np, pandas as pd

C, V = {}, {}
for f in glob.glob('datasets/pkls_until_20251231/*.pkl'):
    d = pd.read_pickle(f); d = d[~d.index.duplicated()]; s = os.path.basename(f)[:-4]
    C[s], V[s] = d['close'], d['volume']
C, V = pd.DataFrame(C).sort_index(), pd.DataFrame(V).sort_index()
print('股票数', C.shape[1], ' 2025-12-15 前就停了的', int((C.apply(lambda s: s.last_valid_index()) < pd.Timestamp('2025-12-15')).sum()))
R = C.pct_change(fill_method=None).clip(-.95, 3); DV = (C*V).rolling(20).median()
HOLD = 21; idx = C.index[C.index >= '2022-01-03']; pos = [C.index.get_loc(d) for d in idx[::HOLD]]
Rn = R.fillna(0).to_numpy()

def basket(cols_of):
    """每 21 个交易日按 cols_of(前一日行号) 等权重建,期内拿着不动;返回日收益。"""
    out, n = [], []
    for p in pos:
        s = cols_of(p-1); n.append(len(s))
        w = np.cumprod(1+Rn[p:p+HOLD][:, s], axis=0).mean(axis=1); out.append(w/np.r_[1, w[:-1]]-1)
    return np.concatenate(out), np.mean(n)

liq = (DV > 5e6).to_numpy(); P = C.to_numpy()
print('\n② 复权价分档(日成交额中位 > 500 万美元),2022-2025 年化')
for lo, hi in ((0, 5), (5, 20), (20, 100), (100, 300), (300, 1000), (1000, 1e15)):
    m = liq & (P > lo) & (P <= hi); r, n = basket(lambda q: np.flatnonzero(m[q]))
    print(f'  {lo}~{hi:g}: {(1+r).prod()**(252/len(r))-1:+.1%}  平均 {n:.0f} 只')
b = C.loc['2022-06-01'].sort_values(ascending=False).head(3); print('  2022-06-01 复权价最高:', {k: f'{v:.3g}' for k, v in b.items()})

print('\n① 随机选 10 只、每 21 天换一次、单边成本 0.2%')
L = liq & (P > 5); base, _ = basket(lambda q: np.flatnonzero(L[q])); rng = np.random.default_rng(0)
def rnd():
    r, _ = basket(lambda q: rng.choice(np.flatnonzero(L[q]), 10, replace=False)); r[::HOLD] -= .004; return r
M = np.array([rnd() for _ in range(2000)]); ann = lambda x: x.mean(1)/x.std(1)*sqrt(252)
sh, ir = ann(M), ann(M-base)
for n in (1, 10, 100, 1000):
    a, c = (np.median([rng.choice(x, n).max() for _ in range(400)]) for x in (sh, ir))
    print(f'  试 {n} 次取最好:夏普 {a:.2f},相对同池等权的信息比 {c:.2f}')
cut = int(np.searchsorted(idx.values, np.datetime64('2025-01-01'))); s1, s2 = ann(M[:, :cut]), ann(M[:, cut:]); t = np.argsort(-s1)[:20]
print(f'  前三年最好的 20 个:夏普 {s1[t].mean():.2f} → 2025 年 {s2[t].mean():.2f}(全体 {s2.mean():.2f})')

print('\n③ 真实信息比 → 跑 T 月后 [单侧 5% 显著的把握 / 累计领先基准的概率]'); N = NormalDist()
for x in (0, .5, 1, 1.5):
    print(f'  {x}:', '  '.join(f'{m}月 {1-N.cdf(1.645-x*sqrt(m/12)):.0%}/{N.cdf(x*sqrt(m/12)):.0%}' for m in (3, 6, 12, 60, 324)))
print('  80% 把握认出所需最低信息比:', {f'{y}年': round(2.487/sqrt(y), 2) for y in (1, 4.25, 6, 27)})
