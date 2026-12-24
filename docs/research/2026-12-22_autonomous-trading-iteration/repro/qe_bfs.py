"""广撒 对 深挖:同样 240 次尝试怎么花。方向=一组因子及其正负;调参=回看长度换邻近档、权重、持仓数、换仓间隔。约一分钟。
三个世界:甲 谁都没本事(每个方向把因子和股票的对应关系打乱);乙 十个方向里有一个真有本事(排名吻合度 0.02),其余同甲;丙 真实因子。
成绩=扣成本超额夏普;前段挑、后段看。末尾量「旋钮挪一档,一圈的中位数也要过」多拦下多少。"""
import sys, time, numpy as np
from multiprocessing import Pool
from scipy.stats import norm
from qe_engine import *
import qe_luck as L
P1 = slice(int(np.searchsorted(dates, np.datetime64("2022-05-01"))), int(np.searchsorted(dates, np.datetime64("2024-07-01")))); P2 = slice(P1.stop, T - 1)
FAM = [["涨跌3", "涨跌5", "涨跌10"], ["涨跌21", "涨跌42"], ["涨跌63", "涨跌126", "涨跌126隔21", "涨跌63隔5"], ["波动10", "波动21", "波动63"], ["量比3/21", "量比5/63", "量比1/21"], ["距高点21", "距高点63", "距高点126"],
       ["距低点21", "距低点63", "距低点126"], ["均线5/21", "均线10/63", "均线21/126"], ["最大单日21"], ["最小单日21"], ["偏度63"], ["收盘位置5"], ["跳空21"], ["成交额"], ["成交额变化"], ["上涨日占比21"]]
D, M, DS = 416, 40, 104
FUT = {h: np.array([np.prod(1 + oo[t + 1:t + 1 + h], 0) - 1 if t + 1 + h < T else np.zeros(S) for t in range(T)], dtype="float32") for h in (5, 10, 21)}


def zr(x, ok):
    ix = np.flatnonzero(ok); o = np.full(len(x), np.nan); n = len(ix); o[ix[x[ix].argsort()]] = PP[n]; return o


PP = {n: norm.ppf((np.arange(n) + .5) / n) for n in np.unique(elig[WARM:].sum(1))}
ZF = {h: np.array([zr(FUT[h][t], elig[t]) if t >= WARM else np.zeros(S) for t in range(T)], dtype="float32") for h in (5, 10, 21)}


def one(a):
    d, skill, perm = a; rng = np.random.default_rng(70_000_000 + d); k = rng.integers(1, 4); fam = rng.choice(len(FAM), k, replace=False); sg = rng.choice([-1, 1], k); out = []; pi = np.random.default_rng(90_000_000 + d).permutation(S) if perm else np.arange(S)
    for m in range(M):
        f = [FAM[j][rng.integers(len(FAM[j]))] for j in fam]; w = sg * rng.uniform(.3, 1, k); K = int(rng.choice([10, 20, 30, 50])); h = int(rng.choice([5, 10, 21]))
        def s(t):
            x = sum(a * L.F[g][t] for a, g in zip(w, f)); x = np.nan_to_num(x[pi], nan=-9.) if perm else x
            if skill: x = np.sqrt(1 - .02 ** 2) * zr(np.nan_to_num(x, nan=-9.), elig[t]) + .02 * ZF[h][t]
            return x
        out.append(run(s, K, h, 0)[0].astype("float32"))
    return np.array(out)


if __name__ == "__main__":
    t0 = time.time()
    with Pool(26) as pool:
        X = np.array(pool.map(one, [(d, False, True) for d in range(D)], chunksize=2)); Y = np.array(pool.map(one, [(d, True, True) for d in range(DS)], chunksize=1)); W = np.array(pool.map(one, [(d, False, False) for d in range(D)], chunksize=2))
    sh = lambda x: x.mean(-1) / x.std(-1, ddof=1) * np.sqrt(252); b32 = base.astype("float32"); eX, eY, eW = X - b32, Y - b32, W - b32; rng = np.random.default_rng(0)
    REC = []; B = [sh(eY[..., P1]), sh(eY[..., P2])]
    for lab, e in (("打乱后(没本事)", eX), ("真有本事", eY), ("真实因子", eW)): print(lab, "超额夏普 中位 前/后 %.2f/%.2f" % (np.median(sh(e[..., P1])), np.median(sh(e[..., P2]))))
    for lab, e in (("打乱后", eX), ("真实因子", eW)):
        c = np.corrcoef(e[:60, :, P1].reshape(60 * M, -1)); I = np.repeat(np.arange(60), M); same = I[:, None] == I[None]; np.fill_diagonal(same, False); print(lab, "日超额相关: 同方向不同参数 %.2f, 不同方向 %.2f" % (c[same].mean(), c[I[:, None] != I[None]].mean()))
    for world, p, e0 in (("甲 都没本事", 0., eX), ("乙 一成有本事", .1, eX), ("丙 真实因子", 0., eW)):
        A = [sh(e0[..., P1]), sh(e0[..., P2])]; ex1, ex2 = [e0[..., P1], eY[..., P1]], [e0[..., P2], eY[..., P2]]
        print("\n世界", world, "(同样 240 次)")
        for lab, nd, nm, how in (("240 个方向各试 1 次, 取最好", 240, 1, "best"), ("48 个方向各 5 次, 取最好", 48, 5, "best"), ("6 个方向各调 40 次, 取最好", 6, 40, "best"), ("6 个方向各调 40 次, 看中位选方向、交中间那组", 6, 40, "med"), ("48 个方向各 5 次, 看中位选方向、交中间那组", 48, 5, "med"), ("48 个方向各 5 次, 中位最好的 5 个方向合起来", 48, 5, "combo"), ("240 个方向各 1 次, 最好的 5 个合起来", 240, 1, "combo")):
            r = []
            for _ in range(600):
                ds = rng.choice(D, nd, replace=False); sk = rng.random(nd) < p; dk = np.where(sk, ds % DS, 0); ms = rng.integers(0, M, (nd, nm)) if nm < M else np.tile(np.arange(M), (nd, 1))
                s1 = np.where(sk[:, None], B[0][dk[:, None], ms], A[0][ds[:, None], ms]); s2 = np.where(sk[:, None], B[1][dk[:, None], ms], A[1][ds[:, None], ms])
                if how == "best": i, j = np.unravel_index(s1.argmax(), s1.shape); r.append((s1[i, j], s2[i, j], sk[i]))
                else:
                    med = np.median(s1, 1); mid = np.abs(s1 - med[:, None]).argmin(1)
                    if how == "med": i = med.argmax(); r.append((s1[i, mid[i]], s2[i, mid[i]], sk[i]))
                    else:
                        o = np.argsort(-med)[:5]; g = lambda E: np.mean([E[int(sk[i])][dk[i] if sk[i] else ds[i], ms[i, mid[i]]] for i in o], 0); r.append((sh(g(ex1)), sh(g(ex2)), sk[o].mean()))
            r = np.array(r); REC.append(dict(world=world, how=lab, dev=float(np.median(r[:, 0])), out=float(np.median(r[:, 1])), skilled=float(r[:, 2].mean()))); print(f"  {lab}: 挑选期 {np.median(r[:, 0]):+.2f} → 后一段 {np.median(r[:, 1]):+.2f} [最差一成 {np.quantile(r[:, 1], .1):+.2f}] 后段为正 {np.mean(r[:, 1] > 0):.0%}" + (f", 挑中的里真有本事 {r[:, 2].mean():.0%}" if p else ""))
    print("\n旋钮挪一档:前段调到最好的那组,后段为正 / 且整片参数中位也为正")
    for lab, e in (("没本事", eX), ("真有本事", eY), ("真实因子", eW)):
        a1, a2 = sh(e[..., P1]), sh(e[..., P2]); c = a2[np.arange(len(a1)), a1.argmax(1)]; m = np.median(a2, 1); print(f"  {lab}: {np.mean(c > 0):.0%} / {np.mean((c > 0) & (m > 0)):.0%}; 前段最好 {np.median(a1.max(1)):+.2f} → 后段同一组 {np.median(c):+.2f}, 后段整片中位 {np.median(m):+.2f}")
    print("\n都有本事时,合起来值不值:随机挑方向、交中间那组,后段超额夏普 中位 [最差一成] 为正")
    a1 = sh(eY[..., P1]); mid = np.abs(a1 - np.median(a1, 1)[:, None]).argmin(1); G = eY[np.arange(DS), mid][:, P2]; dee = eY[np.arange(DS), a1.argmax(1)][:, P2]
    for lab, v in (("单个,中间那组", sh(G)), ("单个,调 40 次取最好", sh(dee)), ("3 个合起来", np.array([sh(G[rng.choice(DS, 3, replace=False)].mean(0)) for _ in range(800)])), ("5 个合起来", np.array([sh(G[rng.choice(DS, 5, replace=False)].mean(0)) for _ in range(800)]))): print(f"  {lab}: {np.median(v):+.2f} [{np.quantile(v, .1):+.2f}] {np.mean(v > 0):.0%}")
    import json; json.dump(REC, open(Q + "bfs.json", "w"), ensure_ascii=False)
    print("用时 %.0f 秒" % (time.time() - t0))
