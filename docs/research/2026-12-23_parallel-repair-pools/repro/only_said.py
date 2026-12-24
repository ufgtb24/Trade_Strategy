"""31 件里只留某几种来历的,按 ov_measured.py 的抖法重算(派一个多花半分,200 遍)。一次性。python3 only_said.py
来历(回放.md「逐件」、本文件夹 取证.md 第 2、9 节):AUTO=后台自动修的;NOTED=他提了、当时只记没修;NEVER=没动手的。"""
import sys; sys.dont_write_bytecode = True
import ov_measured as O, policy_sim2 as P, multiprocessing as mp, statistics as st
D = list(P.DAYS); AUTO = {(D[0], x) for x in ("A1", "A2", "A3")} | {(D[1], "A5")}; NOTED = {(D[2], x) for x in ("B1", "B3", "B4")}; NEVER = {(D[4], "D4")}
ALL = {(d, n) for d in D for n in P.DAYS[d]}
SETS = [("全部", ALL), ("design:去掉整个 12-18", {x for x in ALL if x[0] != D[0]}), ("只去掉后台自动修的 4 件", ALL - AUTO), ("只留他说了改、当时就动手的", ALL - AUTO - NOTED - NEVER), ("同上,只要 12-20 起", {x for x in ALL - AUTO - NOTED - NEVER if x[0] in D[2:]})]
def one(a):
    seed, keep, kw = a; R = []
    ds = [({n: v for n, v in xs.items() if (d, n) in keep}, h) for d, (xs, h) in zip(D, O.shake(seed))]; ds = [x for x in ds if x[0]]
    for _, k, x in O.N:
        rs = [P.run(xs, k, **{**x, "OV": .5, "hits": h, **kw}) for xs, h in ds]; n = sum(r["n"] for r in rs)
        R.append([sum(r[q] * r["n"] for r in rs) / n for q in ("看", "用", "等开工")] + [sum(r["等过5分"] for r in rs)])
    return R
if __name__ == "__main__":
    with mp.Pool(8) as pool:
        for lab, keep in SETS:
            print(f"\n{lab}: {len(keep)} 件")
            for l2, kw in (("真实节奏", {}), ("每段日子的几件一起说", dict(GAP=0)), ("每件查改 20 分钟", dict(K=2.5))):
                rs = pool.map(one, [(i, keep, kw) for i in range(200)], 10)
                print(f"  {l2:12}" + "  ".join(f"{a[0]} {st.mean(r[j][0] for r in rs):.1f}/{st.mean(r[j][1] for r in rs):.1f}(等开工过5分 {st.mean(r[j][3] for r in rs):.1f} 件)" for j, a in enumerate(O.N)))
        keep = SETS[3][1]                                       # 当场动手的 23 件,一起说;再假定互不相干(不撞文件)
        for d in P.DAYS: P.DAYS[d] = {n: (a, w, "") for n, (a, w, c) in P.DAYS[d].items()}
    with mp.Pool(8) as pool:
        for l2, kw in (("真实节奏", {}), ("一起说", dict(GAP=0))):
            rs = pool.map(one, [(i, keep, kw) for i in range(200)], 10)
            print(f"\n23 件、假定都不撞,{l2}: " + "  ".join(f"{a[0]} {st.mean(r[j][0] for r in rs):.1f}/{st.mean(r[j][1] for r in rs):.1f}(过5分 {st.mean(r[j][3] for r in rs):.1f})" for j, a in enumerate(O.N)))
