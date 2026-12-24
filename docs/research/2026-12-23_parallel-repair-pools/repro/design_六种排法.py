import sys; import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode=True
import ov_measured as O, multiprocessing as mp, statistics as st
O.N=O.N[:1]+[("按需派","fan",dict(self1=1)),("一律派","fan",{}),("几个窗口","wins",{}),("各测各合","each",{}),("撞了等换上","fanq",{})]
if __name__=="__main__":
    with mp.Pool(8) as pool:
        for ov in (.5,1):
            for lab,kw in [O.S[0],O.S[6],O.S[5]]:
                rs=pool.map(O.one,[(i,ov,kw) for i in range(200)],5)
                print(ov,lab,"  ".join(f"{a[0]} {st.mean(r[j][0] for r in rs):.1f}/{st.mean(r[j][1] for r in rs):.1f}/{st.mean(r[j][2] for r in rs):.0f}/{st.mean(r[j][3] for r in rs):.0f}" for j,a in enumerate(O.N)),flush=True)
