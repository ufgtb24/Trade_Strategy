"""design:照 ov_measured.py 的抖法,按每段日子拆开、并去掉 12-18 后台自动拆出来的那 9 件再算。一次性。python3 design_去掉12-18.py"""
import sys; import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode=True
import ov_measured as O, policy_sim2 as P, multiprocessing as mp, statistics as st
def seg(a):
    seed,ov,kw=a; ds=O.shake(seed); R=[]
    for xs,h in ds:
        R.append([(lambda r:(r["看"],r["用"],r["n"],r["等开工"],r["等过5分"]))(P.run(xs,k,**{**x,"OV":ov,"hits":h,**kw})) for _,k,x in O.N])
    return R
if __name__=="__main__":
    with mp.Pool(8) as pool:
        for lab,kw in [("真实节奏",{}),("一起说",dict(GAP=0))]:
            rs=pool.map(seg,[(i,.5,kw) for i in range(200)],5); print(lab)
            for d,name in enumerate(P.DAYS):
                print("  ",name,"  ".join(f"{O.N[j][0]} {st.mean(r[d][j][0] for r in rs):.1f}/{st.mean(r[d][j][1] for r in rs):.1f} 等开工{st.mean(r[d][j][3] for r in rs):.1f} 过5分{st.mean(r[d][j][4] for r in rs):.1f}件" for j in range(3) if j!=1))
            for lab2,sel in [("去掉 12-18",range(1,5))]:
                f=lambda j,k: st.mean(sum(r[d][j][k]*r[d][j][2] for d in sel)/sum(r[d][j][2] for d in sel) for r in rs)
                print("  ",lab2,"  ".join(f"{O.N[j][0]} {f(j,0):.1f}/{f(j,1):.1f}" for j in range(4)))
