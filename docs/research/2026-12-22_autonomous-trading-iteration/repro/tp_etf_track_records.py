"""从 Yahoo 取因子基金复权收盘,算真实只做多因子的年化/夏普(减 BIL)/最大回撤,并存 etf.pkl。用法: python 本脚本 <临时目录>;Yahoo 直连 403,需走环境里的代理。"""
import sys,json,subprocess,numpy as np,pandas as pd,time
S={}
for s in "SPY RSP IWM MTUM QUAL USMV VLUE SPLV PDP AVUV COWZ QVAL QMOM IWC SPMO BIL".split():
    u=f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?period1=1230768000&period2=1798000000&interval=1d&events=div%2Csplit"
    o=subprocess.run(["curl","-sS","-m","30","-A","Mozilla/5.0",u],capture_output=True,text=True).stdout
    try:
        r=json.loads(o)["chart"]["result"][0]; S[s]=pd.Series(r["indicators"]["adjclose"][0]["adjclose"],pd.to_datetime(r["timestamp"],unit="s").normalize())
    except Exception as e: print(s,"fail",o[:100])
    time.sleep(.5)
D=pd.DataFrame(S); D.to_pickle(sys.argv[1]+"/etf.pkl"); print(D.index[-1])
def st(p):
    r=p.pct_change().dropna(); rf=D.BIL.reindex(p.index).pct_change().reindex(r.index).fillna(0); y=len(r)/252
    return f"{(p.iloc[-1]/p.iloc[0])**(1/y)-1:+.1%}/夏普{(r-rf).mean()/r.std()*252**.5:.2f}/回撤{(p/p.cummax()-1).min():.0%}"
for a,b,cols in [("2013-08-01","2026-12-22","SPY RSP IWM MTUM QUAL USMV VLUE SPLV PDP".split()),("2017-01-03","2026-12-22","SPY MTUM SPMO QUAL USMV VLUE COWZ QVAL QMOM IWM".split()),("2021-10-04","2025-12-31",list(S)),("2026-01-02","2026-12-22",list(S))]:
    print(a,b)
    for c in cols:
        p=D[c].loc[a:b].dropna(); print("  ",c,st(p))
