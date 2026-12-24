"""考场用哪把尺子、送检段怎么切。约一分钟。
尺子:①打分表把握值 ②持仓减同日同类(波动×成交额 25 格)的平均,误差按时间算 ③随机替身名次(股票在全池里随机换) ④同类替身名次(只在同一格里换)。
③④ 用正态近似算名次(等价于做无穷多个替身)。策略:打分类(常见因子乱配)与形态类(两三个条件同时满足才有看法,其余为 0)。"""
import sys, time, numpy as np
from multiprocessing import Pool
from scipy.stats import norm
from qe_engine import *
import qe_luck as L
I0 = int(np.searchsorted(dates, np.datetime64("2022-05-01"))); CUT = int(np.searchsorted(dates, np.datetime64("2024-07-01")))
rngS = np.random.default_rng(77); HALF = rngS.random(S) < .5
vol, dvr = L.F["波动63"], L.F["成交额"]
oow = np.clip(oo, -.5, .5)


def zr(x): r = x.argsort().argsort(); return norm.ppf((r + .5) / len(x))


def prep(h):
    out = []
    for t in range(I0 - 1, T - h - 1, h):
        ix = np.flatnonzero(elig[t] & np.isfinite(vol[t]) & np.isfinite(dvr[t])); f = np.prod(1 + oow[t + 1:t + 1 + h][:, ix], 0) - 1
        v, d = vol[t][ix], dvr[t][ix]; cell = np.minimum((v + 1) * 2.5, 4).astype(int) * 5 + np.minimum((d + 1) * 2.5, 4).astype(int)
        sets = []
        for m in (np.ones(len(ix), bool), HALF[ix], ~HALF[ix]):
            q, _ = np.linalg.qr(np.column_stack([np.ones(m.sum()), v[m], d[m], v[m] ** 2, d[m] ** 2]))
            n = np.bincount(cell[m], minlength=25); mu = np.bincount(cell[m], f[m], 25) / np.maximum(n, 1); va = np.bincount(cell[m], f[m] ** 2, 25) / np.maximum(n, 1) - mu ** 2
            sets.append((m, q, mu, va, f[m].mean(), f[m].var()))
        out.append((t, ix, f, zr(f), cell, sets))
    return out


PRE = {h: prep(h) for h in (5, 10, 21)}


def evaluate(score, h, K, binary, rho=0., toponly=False, seed=0):
    """返回 [口径: 全部/甲半/乙半] × [前段/后段/全程] × [四把尺子] 的数,以及每期持仓超额"""
    rng = np.random.default_rng(seed); rows = []
    for t, ix, f, zf, cell, sets in PRE[h]:
        s = np.nan_to_num(score(t)[ix], nan=-9.)
        if rho: s = np.sqrt(1 - rho ** 2) * zr(s + 1e-9 * rng.random(len(s))) + rho * zf
        line = [t]
        for m, q, mu, va, fm, fv in sets:
            sm, fmv, c = s[m], f[m], cell[m]
            if binary and not rho: pick = np.flatnonzero(sm > 0); pick = rng.permutation(pick)[:K]; g = (sm > 0).astype(float)
            else:
                pick = np.argpartition(-sm, K - 1)[:K]; g = zr(sm)
                if toponly:                       # 只有最前面 K 只有本事,其余名次打乱
                    g = zr(rng.random(len(sm))); g[pick] = 3.
                if binary: g = np.zeros(len(sm)); g[pick] = 1.
            if len(pick) < 5: line += [0, 0, 0, 0, 0]; continue
            e = g - q @ (q.T @ g); a = np.abs(e).sum(); tab = 2 * (e @ fmv) / a if a > 1e-9 else 0.
            k = len(pick); line += [tab, (fmv[pick] - mu[c[pick]]).mean(), va[c[pick]].sum() / k ** 2, fmv[pick].mean() - fm, fv / k]
        rows.append(line)
    r = np.array(rows); g = max(1, 10 // h); out = np.zeros((3, 3, 4))
    for i in range(3):
        for j, mk in enumerate((r[:, 0] < CUT, r[:, 0] >= CUT, r[:, 0] > 0)):
            y = r[mk][:, 1 + 5 * i:6 + 5 * i]; n = len(y) // g; b = y[:n * g].reshape(n, g, 5).sum(1)
            t = lambda x: x.mean() / x.std(ddof=1) * np.sqrt(n) if x.std() > 1e-12 else 0.
            out[i, j] = [t(b[:, 0]), t(b[:, 1]), y[:, 3].sum() / np.sqrt(y[:, 4].sum() + 1e-18), y[:, 1].sum() / np.sqrt(y[:, 2].sum() + 1e-18)]
    return out


def dense(rng):
    p = L.draw(rng); return (lambda t: sum(w * L.F[L.names[i]][t] for i, w in zip(p["f"], p["w"]))), p["h"], p["K"]


def sparse(rng):
    k = rng.integers(2, 4); fs = rng.choice(len(L.names), k, replace=False); lo = rng.choice([-1, 1], k); cut = rng.uniform(.2, .75, k)
    def s(t):
        ok = np.ones(S, bool)
        for i, a, c in zip(fs, lo, cut): ok &= np.nan_to_num(a * L.F[L.names[i]][t], nan=-9.) > c
        return ok.astype(float)
    return s, int(rng.choice([5, 10, 21])), 50


def job(a):
    kind, seed = a; rng = np.random.default_rng(60_000_000 + seed + (10 ** 7 if "形态" in kind else 0))
    if kind == "打分类 没本事": s, h, K = dense(rng); return evaluate(s, h, K, False, seed=seed)
    if kind == "形态类 没本事": s, h, K = sparse(rng); return evaluate(s, h, K, True, seed=seed)
    s, _, _ = dense(rng); h, K = 5, 50
    if kind == "整张表都有本事 交整张表": return evaluate(s, h, K, False, .02, seed=seed)
    if kind == "只最前面有本事 交整张表": return evaluate(s, h, K, False, .02, True, seed)
    if kind == "只最前面有本事 交0和1": return evaluate(s, h, K, True, .02, seed=seed)


if __name__ == "__main__":
    t0 = time.time(); kinds = [("打分类 没本事", 3000), ("形态类 没本事", 3000), ("整张表都有本事 交整张表", 260), ("只最前面有本事 交整张表", 260), ("只最前面有本事 交0和1", 260)]
    with Pool(26) as pool: R = {k: np.array(pool.map(job, [(k, s) for s in range(n)], chunksize=5)) for k, n in kinds}
    np.savez(Q + "exam.npz", **{k: v for k, v in R.items()}); print("用时 %.0f 秒" % (time.time() - t0))
    nm = ["打分表", "持仓减同类(按时间)", "随机替身名次", "同类替身名次"]; rng = np.random.default_rng(0); Z = norm.isf(.05 / 12)
    print("\n一、误放:单次过 2.64 的比例(该是 0.42%%);12 次送检里至少误放一次(该 ≤5%%),送检前先在前段从 20 个里挑最好的,拿后段考;再把两段对调")
    for k in ("打分类 没本事", "形态类 没本事"):
        x = R[k][:, 0]
        for i, a in enumerate(nm):
            one = np.mean(x[:, :2, i] > Z); fam = []
            for d, c in ((0, 1), (1, 0)):
                ix = rng.integers(0, len(x), (3000, 12, 20)); b = np.take_along_axis(ix, x[ix, d, i].argmax(2)[..., None], 2)[..., 0]; fam.append((x[b, c, i] > Z).any(1).mean())
            print(f"  {k} {a}: t 离散 {x[:, :2, i].std():.2f} 单次 {one:.2%}  12 次里误放 {fam[0]:.0%} / {fam[1]:.0%}")
    print("\n二、认出真本事(全程 3.6 年):平均把握值")
    for k in list(R)[2:]: print(f"  {k}: " + " | ".join(f"{a} {v:.2f}" for a, v in zip(nm, R[k][:, 0, 2].mean(0))))
    print("\n三、任选其一(打分表 或 持仓减同类,各用 5%%/12/2 的门槛 %.2f)" % norm.isf(.05 / 24))
    Z2 = norm.isf(.05 / 24)
    for k in ("打分类 没本事", "形态类 没本事"):
        x = R[k][:, 0]; fam = []
        for d, c in ((0, 1), (1, 0)):
            ix = rng.integers(0, len(x), (3000, 12, 20)); sc = np.maximum(x[ix, d, 0], x[ix, d, 1]); b = np.take_along_axis(ix, sc.argmax(2)[..., None], 2)[..., 0]; fam.append(((x[b, c, 0] > Z2) | (x[b, c, 1] > Z2)).any(1).mean())
        print(f"  {k}: 12 次里误放 {fam[0]:.0%} / {fam[1]:.0%}; 两把尺子相关 {np.corrcoef(x[:, 2, 0], x[:, 2, 1])[0, 1]:.2f}")
    print("\n四、切法:在甲半股票的前段挑(20 选 1),考①乙半股票同一段 ②全部股票的后一段 ③两份都要过;12 次里误放")
    for k in ("打分类 没本事", "形态类 没本事"):
        for i in (0, 1, 2):
            x = R[k]; ix = rng.integers(0, len(x), (3000, 12, 20)); b = np.take_along_axis(ix, x[ix, 1, 0, i].argmax(2)[..., None], 2)[..., 0]
            p1, p2 = x[b, 2, 0, i] > Z, x[b, 0, 1, i] > Z; r1 = np.corrcoef(x[:, 1, 0, i], x[:, 2, 0, i])[0, 1]; r2 = np.corrcoef(x[:, 0, 0, i], x[:, 0, 1, i])[0, 1]
            print(f"  {k} {nm[i]}: 乙半同段 {p1.any(1).mean():.0%} 换时间 {p2.any(1).mean():.0%} 都过 {(p1 & p2).any(1).mean():.0%} | 相关 两半同段 {r1:+.2f} 跨时间 {r2:+.2f}")
