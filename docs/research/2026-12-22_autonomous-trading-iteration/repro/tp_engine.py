"""最小组合回测原型:一份策略函数,回测与「每天跑一次」共用。

约定:策略函数 decide(view, t) 只看得到第 t 天收盘及以前的数据,返回「目标持仓比例」;
第 t+1 天开盘按目标调仓,成本按成交额的 cost_bps 扣;停在手里的票按收盘计价。
"""
import time
import numpy as np
from numba import njit


@njit(cache=True)
def simulate(op, cl, W, rebal, cost, cash0):
    """W[k] = 第 rebal[k] 天收盘后定的目标比例;次日开盘成交。返回每日净值、换手、成交笔数。"""
    T, N = cl.shape
    sh = np.zeros(N); last = np.zeros(N); cash = cash0
    nav = np.full(T, np.nan); turn = np.zeros(T); nt = 0; k = 0
    for t in range(T):
        # 开盘:执行昨天收盘定的目标
        if k < len(rebal) and rebal[k] == t - 1:
            eq = cash
            for i in range(N):
                if sh[i] > 0:
                    p = op[t, i]
                    if np.isfinite(p): last[i] = p
                    eq += sh[i] * last[i]
            for i in range(N):
                p = op[t, i]
                if not np.isfinite(p): continue          # 当天没开盘价:不成交,留着
                tgt = W[k, i] * eq / p if p > 0 else 0.0
                d = tgt - sh[i]
                if d != 0.0:
                    v = abs(d) * p
                    if v < 1.0: continue
                    cash -= d * p + v * cost; sh[i] = tgt; turn[t] += v / eq; nt += 1
            k += 1
        eq = cash
        for i in range(N):
            if sh[i] > 0:
                if np.isfinite(cl[t, i]): last[i] = cl[t, i]
                eq += sh[i] * last[i]
        nav[t] = eq
    return nav, turn, nt


class View:
    """第 t 天收盘时看得到的数据窗。策略只能通过它取数,所以回测和实盘拿到的是同一种东西。"""
    def __init__(self, A, t): self._A, self.t = A, t
    def hist(self, field, n): return self._A[field][self.t - n + 1: self.t + 1]


def universe(v, min_dv=5e6, min_px=5.0):
    c, vol = v.hist("close", 20), v.hist("volume", 20)
    dv = np.nan_to_num(np.median(c * vol, axis=0)); ok = np.isfinite(v.hist("close", 252)).all(0)
    return ok & (dv > min_dv) & (c[-1] > min_px)


def top(score, ok, n):
    s = np.where(ok & np.isfinite(score), score, -np.inf); w = np.zeros(len(s))
    j = np.argpartition(-s, n)[:n]; j = j[np.isfinite(s[j])]; w[j] = 1 / n
    return w


def mom_12_1(v, n=30):
    c = v.hist("close", 252); return top(c[-21] / c[0] - 1, universe(v), n)
def low_vol(v, n=30):
    c = v.hist("close", 127); return top(-np.nanstd(np.diff(np.log(c), axis=0), axis=0), universe(v), n)
def reversal_1w(v, n=30):
    c = v.hist("close", 252); return top(-(c[-1] / c[-6] - 1), universe(v), n)
def everything(v):
    ok = universe(v); return ok / max(ok.sum(), 1)


def run(A, decide, every=21, start=252, cost_bps=15.0):
    T = len(A["close"]); rb = np.arange(start, T - 1, every)
    W = np.stack([decide(View(A, t)) for t in rb])
    nav, turn, nt = simulate(A["open"], A["close"], W, rb, cost_bps / 1e4, 1e5)
    return dict(nav=nav[start:], turn=turn, nt=nt, W=W, rb=rb)


def stats(nav):
    r = np.diff(nav) / nav[:-1]; yr = len(r) / 252; pk = np.maximum.accumulate(nav)
    return dict(年化=nav[-1] ** (1/yr) / nav[0] ** (1/yr) - 1, 夏普=r.mean() / r.std() * 252 ** .5, 最大回撤=(nav / pk - 1).min())


if __name__ == "__main__":
    import sys
    z = np.load(sys.argv[1] + "/panel.npz"); raw = z["A"]
    A = {k: raw[i].astype("float64") for i, k in enumerate(["open", "high", "low", "close", "volume"])}
    run(A, mom_12_1)  # 触发编译
    for name, f in [("全部可买等权(基线)", everything), ("12-1 动量前30", mom_12_1), ("低波动前30", low_vol), ("一周反转前30", reversal_1w)]:
        for every in (21, 5):
            t = time.time(); o = run(A, f, every); dt = time.time() - t; s = stats(o["nav"])
            print(f"{name:12s} 每{every:2d}日调仓 用时{dt:5.2f}s  年化{s['年化']:+.1%} 夏普{s['夏普']:.2f} 回撤{s['最大回撤']:.0%} 年换手{o['turn'].sum()/ (len(o['nav'])/252):.0f}倍 笔数{o['nt']}")
    # 一份代码的检验:把数据真的截断到第 t 天再跑策略,目标必须和回测里那天一模一样
    o = run(A, mom_12_1); bad = 0
    for k, t in enumerate(o["rb"]):
        cut = {f: a[: t + 1].copy() for f, a in A.items()}
        bad += not np.array_equal(mom_12_1(View(cut, t)), o["W"][k])
    print(f"截断重放:{len(o['rb'])} 个调仓日,不一致 {bad} 个")
