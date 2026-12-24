"""派一个代理多花几分钟换成实测档(0 / 0.5 / 1 分),和原来估的 2 分对照。一次性。python3 ov_measured.py
单跑一遍真实时刻会跳:差半分钟就可能赶不上那一批,平均差出三四分钟。所以另把每件的到达挪动 ±3 分钟、查改时长乘 0.8～1.25,抖 200 遍取平均(四种排法用同一套抖动)。"""
import random, statistics as st, multiprocessing as mp
import policy_sim2 as P
N = [("一条线", "line", {}), ("按需派", "fan", dict(self1=1)), ("一律派", "fan", {}), ("几个窗口", "wins", {})]
S = [("真实节奏", {}), ("他 2 分钟就回", dict(L=2)), ("他 150 分钟才回", dict(L=150)), ("来得密一倍", dict(GAP=.5)), ("每件查改 12 分钟", dict(K=1.5)), ("每件查改 20 分钟", dict(K=2.5)), ("每段日子的几件一起说", dict(GAP=0)), ("测试减半", dict(TK=.5)), ("测试加倍", dict(TK=2))]
OVS = (0, .5, 1, 2)
def shake(seed):
    if seed is None: return [(xs, P.HITS[d]) for d, xs in P.DAYS.items()]
    r = random.Random(seed); out = []
    for d, xs in P.DAYS.items():
        q = {}
        for n, (a, w, c) in xs.items(): m = P.M(a) + r.uniform(-3, 3) + 10; q[n] = (f"{int(m // 60):02}:{m % 60:.2f}", w * r.uniform(.8, 1.25), c)
        out.append((q, P.HITS[d]))
    return out
P.M = lambda s: int(s[:2]) * 60 + float(s[3:])
def one(a):
    seed, ov, kw = a; ds = shake(seed); R = []
    for _, k, x in N:
        rs = [P.run(xs, k, **{**x, "OV": ov, "hits": h, **kw}) for xs, h in ds]; n = sum(r["n"] for r in rs)
        R.append((sum(r["看"] * r["n"] for r in rs) / n, sum(r["用"] * r["n"] for r in rs) / n, sum(r["叫"] for r in rs), sum(r["测"] for r in rs)))
    return R
if __name__ == "__main__":
    with mp.Pool(8) as pool:
        for ov in OVS:
            print(f"\n== 派一个多花 {ov} 分  能看/能用/叫他/大测试;括号里是比一条线早(-)晚(+)几分钟能看、200 遍里有几成更早")
            for lab, kw in S:
                exact = one((None, ov, kw)); rs = pool.map(one, [(i, ov, kw) for i in range(200)], 10)
                print(f"  {lab}")
                for j, (a, *_ ) in enumerate(N):
                    m = [st.mean(r[j][k] for r in rs) for k in range(4)]; d = [r[j][0] - r[0][0] for r in rs]; u = [r[j][1] - r[0][1] for r in rs]
                    print(f"    {a:5} 真实时刻 {exact[j][0]:5.1f}/{exact[j][1]:5.1f}/{exact[j][2]}/{exact[j][3]}   抖 200 遍 {m[0]:5.1f}/{m[1]:5.1f}/{m[2]:.0f}/{m[3]:.0f}" + (f"  (能看 {st.mean(d):+.1f},早的 {sum(x < 0 for x in d) / 2:.0f}%;能用 {st.mean(u):+.1f})" if j else ""))
