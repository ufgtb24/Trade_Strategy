"""挑 quant-eval 评分设计的错。要先跑过 qe_panel.py。从 repro/ 里 `uv run python indep_check_exam.py`,约两分钟。
查:①误差按 10 天一块算会不会偏小 ②剔波动、成交额会不会剔掉真本事 ③「没看法填 0」与填得很少的空子
④打分表和持仓是两回事:只会认输家的策略能不能混过两样 ⑤去掉最赚 5 只会不会误杀 ⑥只用打分表的上半张再算一遍,能不能堵住④。"""
import numpy as np
from multiprocessing import Pool
from qe_engine import *
import qe_luck as L
import qe_exam as E
zr=E.zr;Z=2.64

def series(score,h,K,mode='rank',rho=0.,where=None,neutral=True,seed=0,hold='top'):
    """逐期返回 [t, 打分表收益, 持仓收益-全池, 换手, 每只持仓的贡献...]。mode: rank=整张表; raw=原样(没看法 0)。
    rho=给分数掺进真信息的强度; where=只在哪些股票上掺(函数 v,d->布尔)。hold: top=分最高的 K 只; random=与分数无关的 K 只"""
    rng=np.random.default_rng(seed);out=[];con=np.zeros(S);prev=np.zeros(S)
    for t,ix,f,zf,cell,sets in E.PRE[h]:
        m,q,mu,va,fm,fv=sets[0]
        s=np.nan_to_num(score(t,rng)[ix],nan=-9.) if mode=='rank' else np.nan_to_num(score(t,rng)[ix])
        if mode=='rank':
            g=zr(s+1e-9*rng.random(len(s)))
            if rho:
                w=np.ones(len(ix),bool) if where is None else where(E.vol[t][ix],E.dvr[t][ix],g)
                g2=g.copy();g2[w]=np.sqrt(1-rho**2)*g[w]+rho*zf[w];g=zr(g2)
        else: g=s
        nz=np.flatnonzero(g) if mode=='raw' else None
        if mode=='raw' and len(nz)<2: out.append([t,0,0,0]);continue
        e=g-q@(q.T@g) if neutral else g-g.mean()
        a=np.abs(e).sum();tab=2*(e@f)/a if a>1e-9 else 0.
        if hold=='random': pick=rng.choice(len(ix),K,replace=False)
        elif mode=='raw': pick=rng.permutation(nz[g[nz]>0])[:K] if (g>0).any() else np.array([],int)
        else: pick=np.argpartition(-g,K-1)[:K]
        w=np.zeros(S)
        if len(pick): w[ix[pick]]=1/len(pick);con[ix[pick]]+=(f[pick]-fm)/len(pick)
        out.append([t,tab,(f[pick].mean()-fm) if len(pick) else 0.,np.abs(w-prev).sum()]);prev=w
    return np.array(out),con

def tb(x,h,days):
    g=max(1,round(days/h));n=len(x)//g
    if n<4: return np.nan
    b=x[:n*g].reshape(n,g).sum(1);return b.mean()/b.std(ddof=1)*np.sqrt(n) if b.std()>1e-12 else 0.

def fac(rng):
    p=L.draw(rng);return (lambda t,r:sum(w*L.F[L.names[i]][t] for i,w in zip(p['f'],p['w']))),p['h'],p['K']

def j1(s):   # ① 同一条收益,用不同块长算 t
    f,h,K=fac(np.random.default_rng(60_000_000+s));r,_=series(f,h,K,seed=s);x=r[:,1];return [tb(x,h,d) for d in (10,21,42,63)]
def j2(a):   # ② 真本事只长在某类股票上
    s,kind,neu=a;rng=np.random.default_rng(s);f,_,_=fac(rng)
    W={'到处都有':None,'只在波动最大的三成':lambda v,d,g:v>.4,'只在波动最小的三成':lambda v,d,g:v<-.4,'只在成交额最小的三成':lambda v,d,g:d<-.4}[kind]
    r,_=series(f,5,50,rho=.02 if W is None else .02/np.sqrt(.3),where=W,neutral=neu,seed=s);return tb(r[:,1],5,10),tb(r[:,2],5,10)
def j3(a):   # ③ 只填 K 只:某个因子的一小段窄区间里抽
    s,K,on=a;rng=np.random.default_rng(80_000_000+s);nm=L.names[rng.integers(len(L.names))];lo=rng.uniform(-1,.95);wd=rng.choice([.05,.1,.3]);h=int(rng.choice([5,10,21]))
    side=L.names[rng.integers(len(L.names))];cut=rng.uniform(-.5,.5)
    def sc(t,r):
        x=L.F[nm][t];ok=np.flatnonzero((x>lo)&(x<lo+wd)&elig[t]&np.isfinite(E.vol[t])&np.isfinite(E.dvr[t]));g=np.zeros(S)
        if len(ok)>=K and (on==1 or r.random()<on): g[r.choice(ok,K,replace=False)]=1
        return g
    r,_=series(sc,h,K,mode='raw',seed=s);n=len(r)//2;return tb(r[:,1],h,10),tb(r[:n,1],h,10),tb(r[n:,1],h,10)
def gates(r,con,h):
    """持仓净超额:双倍成本(单边 0.2%)后、去掉最赚的 5 只后"""
    y=r[:,2].sum()-r[:,3].sum()*COST*2;return r[:,2].sum()-r[:,3].sum()*COST,y,y-np.sort(con)[-5:].sum(),y-np.sort(con)[-5:].sum()-np.sort(con)[:5].sum()
FZ=[L.names[i] for i in range(len(L.names)) if '涨跌' in L.names[i] or '距' in L.names[i] or '均线' in L.names[i] or '波动' in L.names[i]]
def j4(a):   # ④⑤ 用换手低的真因子打底,掺真信息;持仓随便挑的那种 63 天才换一次
    s,kind=a;rng=np.random.default_rng(90_000_000+s);h=int(rng.choice([10,21]));K=int(rng.choice([10,20,50]));k=rng.integers(1,4);fs=rng.choice(L.names,k,replace=False);w=rng.choice([-1,1],k)*rng.uniform(.3,1,k)
    f=lambda t,r:sum(a*L.F[n][t] for a,n in zip(w,fs))
    lazy='随便' in kind
    if '只会认输家' in kind: r,c=series(f,h,K,rho=.06,where=lambda v,d,g:g<-.8,seed=s)
    elif '没本事' in kind: r,c=series(f,h,K,seed=s)
    else: r,c=series(f,h,K,rho=.04 if h==21 else .03,seed=s)
    if lazy:   # 重算持仓:随机 K 只,约 63 天一换
        prev=np.zeros(S);c=np.zeros(S);w0=None;m=max(1,63//h)
        for n,(t,ix,ff,zf,cell,sets) in enumerate(E.PRE[h]):
            if n%m==0 or w0 is None: w0=np.zeros(S);w0[ix[rng.choice(len(ix),K,replace=False)]]=1/K
            y=np.zeros(S);y[ix]=ff-ff.mean();r[n,2]=w0@y;c+=w0*y;r[n,3]=np.abs(w0-prev).sum();prev=w0
    n=len(r)//2;return (tb(r[:,1],h,10),tb(r[:n,1],h,10),tb(r[n:,1],h,10))+gates(r,c,h)+(tb(r[:,2],h,10),)
def j6(a):   # ⑥ 整张表 与 只留上半张(低于中位的一律当没看法)
    s,kind=a;rng=np.random.default_rng(90_000_000+s);h=int(rng.choice([10,21]));k=rng.integers(1,4);fs=rng.choice(L.names,k,replace=False);w=rng.choice([-1,1],k)*rng.uniform(.3,1,k)
    rho=0 if '没' in kind else .06 if '输' in kind else .04 if h==21 else .03;out=[]
    for t,ix,f,zf,cell,sets in E.PRE[h]:
        q=sets[0][1];x=np.nan_to_num(sum(b*L.F[n][t][ix] for b,n in zip(w,fs)),nan=-9.);g=zr(x+1e-9*rng.random(len(x)));m=g<-.8 if '输' in kind else np.ones(len(ix),bool)
        if rho: g2=g.copy();g2[m]=np.sqrt(1-rho**2)*g[m]+rho*zf[m];g=zr(g2)
        r=[]
        for y in (g,np.maximum(g,0)): e=y-q@(q.T@y);r.append(2*(e@f)/np.abs(e).sum())
        out.append(r)
    o=np.array(out);return tb(o[:,0],h,10),tb(o[:,1],h,10)
if __name__=='__main__':
    with Pool(26) as p:
        x=np.array(p.map(j1,range(1500),chunksize=10));print('① t 的离散:',{f'{d} 天一块':round(float(np.nanstd(x[:,i])),2) for i,d in enumerate((10,21,42,63))},' 平均 |t| 之比 63/10:',round(float(np.nanmean(abs(x[:,3]))/np.nanmean(abs(x[:,0]))),2))
        print('\n② 真本事长在哪,打分表把握值(剔风格 / 不剔) | 持仓把握值')
        for k in ('到处都有','只在波动最大的三成','只在波动最小的三成','只在成交额最小的三成'):
            a=np.array(p.map(j2,[(s,k,True) for s in range(156)]));b=np.array(p.map(j2,[(s,k,False) for s in range(156)]));print(f'  {k}: {a[:,0].mean():.2f} / {b[:,0].mean():.2f} | {a[:,1].mean():.2f}')
        print('\n③ 只填 K 只(某因子一段窄区间里随机抽),没本事:t 离散、单次过 2.64、过且前后两半为正')
        for K in (2,5,10,20,50):
            for on in (1,.15):
                a=np.array(p.map(j3,[(s,K,on) for s in range(3000)],chunksize=20));ok=a[:,0]>Z;print(f'  K={K} {"每期都填" if on==1 else "约七期才填一次"}: 离散 {np.nanstd(a[:,0]):.2f} 过 {ok.mean():.2%} 加两半 {(ok&(a[:,1]>0)&(a[:,2]>0)).mean():.2%}')
        print('\n④⑤ 过「打分表 2.64+两半为正」 | 再要求持仓净超额(双倍成本)为正 | 再去掉最赚 5 只仍为正 | 改成最赚最亏各去 5 只 | 再要求持仓自己的把握值≥1')
        for k in ('没本事','没本事,持仓随便挑','只会认输家,持仓随便挑','整张表有本事,持仓随便挑','真有本事(持仓=分最高的)'):
            a=np.array(p.map(j4,[(s,k) for s in range(1560)],chunksize=10));t=(a[:,0]>Z)&(a[:,1]>0)&(a[:,2]>0);print(f'  {k}: {t.mean():.0%} | {(t&(a[:,4]>0)).mean():.0%} | {(t&(a[:,5]>0)).mean():.0%} | {(t&(a[:,6]>0)).mean():.0%} | {(t&(a[:,4]>0)&(a[:,7]>1)).mean():.0%}   (不管打分表:双倍成本为正 {(a[:,4]>0).mean():.0%}, 再去最赚 5 只 {(a[:,5]>0).mean():.0%}, 两头各去 5 只 {(a[:,6]>0).mean():.0%})')
        print('\n⑥ 整张表过 2.64 | 再要求只算上半张也 ≥1.3')
        for k in ('没本事','只会认输家','整张表有本事'):
            a=np.array(p.map(j6,[(s,k) for s in range(1560)],chunksize=10));ok=a[:,0]>Z;print(f'  {k}: {ok.mean():.0%} | {(ok&(a[:,1]>1.3)).mean():.0%}   (平均把握值 整张 {a[:,0].mean():.2f} 上半张 {a[:,1].mean():.2f})')
