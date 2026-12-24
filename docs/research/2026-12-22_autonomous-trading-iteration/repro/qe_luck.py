"""造几千个没有本事的策略,存下每日收益。A=每次换仓纯随机抽股;B=常见因子随机配、随机参数;C=B 上爬山(只看挑选期)。"""
import sys, time, numpy as np
from multiprocessing import Pool
from qe_engine import *
F = build(); names = list(F)
IS = slice(int(np.searchsorted(dates, np.datetime64("2022-05-01"))), int(np.searchsorted(dates, np.datetime64("2024-07-01"))))


def draw(rng):
    k = rng.integers(1, 4)
    return dict(f=[int(x) for x in rng.choice(len(names), k, replace=False)], w=[float(x) for x in rng.choice([-1, 1], k) * rng.uniform(.3, 1, k)],
                K=int(rng.choice([10, 20, 30, 50])), h=int(rng.choice([5, 10, 21])), off=int(rng.integers(0, 5)),
                timing=int(rng.choice([0, 0, 0, 21, 63])))


def mutate(p, rng):
    p = {k: (list(v) if isinstance(v, list) else v) for k, v in p.items()}; c = rng.integers(0, 6)
    if c == 0: p["f"][rng.integers(len(p["f"]))] = int(rng.integers(len(names)))
    elif c == 1: p["w"] = [float(x * rng.uniform(.5, 1.6)) for x in p["w"]]
    elif c == 2: p["K"] = int(rng.choice([10, 20, 30, 50]))
    elif c == 3: p["h"] = int(rng.choice([5, 10, 21]))
    elif c == 4: p["timing"] = int(rng.choice([0, 0, 21, 63]))
    elif len(p["f"]) < 5: p["f"].append(int(rng.integers(len(names)))); p["w"].append(float(rng.choice([-1, 1]) * rng.uniform(.3, 1)))
    else: p["f"].pop(); p["w"].pop()
    return p


def evalB(p):
    def s(t):
        x = 0
        for i, w in zip(p["f"], p["w"]): x = x + w * F[names[i]][t]
        return x
    return run(s, p["K"], p["h"], p["off"], p["timing"])


def A(seed):
    rng = np.random.default_rng(10_000_000 + seed)
    r, tu = run(lambda t: rng.random(S), 20, 5, int(rng.integers(0, 5)))
    return r.astype("float32"), tu


def B(seed):
    p = draw(np.random.default_rng(20_000_000 + seed)); r, tu = evalB(p); return r.astype("float32"), tu


def climb(seed, steps=1000):
    rng = np.random.default_rng(30_000_000 + seed); p = draw(rng); r, _ = evalB(p); best = sharpe((r - base)[IS]); path = [r.astype("float32")]
    for _ in range(steps):
        q = mutate(p, rng); r2, _ = evalB(q); s = sharpe((r2 - base)[IS])
        if s > best: p, r, best = q, r2, s
        path.append(r.astype("float32"))
    return np.array(path)[[0, 10, 30, 100, 300, steps]]


if __name__ == "__main__":
    n = int(sys.argv[1]); chains = int(sys.argv[2]); t0 = time.time()
    print("股票数", S, "每日合格数", elig[WARM:].sum(1)[[0, 200, 500, -1]], flush=True)
    r, tu = A(0); print("单个用时", time.time() - t0, flush=True)
    with Pool(26) as pool:
        a = pool.map(A, range(n), chunksize=8); print("A", time.time() - t0, flush=True)
        b = pool.map(B, range(n), chunksize=8); print("B", time.time() - t0, flush=True)
        c = pool.map(climb, range(chains), chunksize=1); print("C", time.time() - t0, flush=True)
    np.savez(Q + "luck.npz", dates=dates.to_numpy(), base=base, rf=rf, A=np.array([x[0] for x in a]), At=np.array([x[1] for x in a]),
             B=np.array([x[0] for x in b]), Bt=np.array([x[1] for x in b]), C=np.array(c))
