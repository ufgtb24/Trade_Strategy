"""给合成稿挑错用的三项检验,约一分钟。先跑过 qe_panel.py、qe_fetch.sh。从 repro/ 里 uv run python indep_check_final.py
甲 申明「对照是 SPY」的空子:没有择时也没有选股本事,只押一种风格,把握值能到多少  乙 模型记忆帮忙时,两道关合起来放过多少
丙 铺开一轮并行 4 张卡片时,轮次配额怎么分(玩具模型,接 indep_breadth_depth_toy.py 的假设)"""
import json,contextlib,io,numpy as np,pandas as pd
from scipy.stats import norm
D='/tmp/claude-1000/s/723713676067/scratchpad/q/dl/'
def px(n):
    j=json.load(open(D+n+'.json'))['chart']['result'][0];return pd.Series(j['indicators']['adjclose'][0]['adjclose'],index=pd.to_datetime(j['timestamp'],unit='s').normalize(),dtype=float).dropna().pct_change().dropna()
def tb(x,b=10): x=np.asarray(x);n=len(x)//b;y=x[:n*b].reshape(n,b).sum(1);return y.mean()/y.std(ddof=1)*np.sqrt(n)
P={n:px(n) for n in ('SPY','QQQ','RSP','IWM')};S=P['SPY']
print('甲 持仓尺子(组合 - 平均仓位×SPY),2016~2025')
for lab,r in (('一直满仓拿 QQQ',P['QQQ']),('假想三倍纳指基金(日收益×3,扣年费 1% 和两份 2.1% 的借钱成本)',P['QQQ']*3-.052/252),('假想两倍标普基金(扣年费 1% 和一份借钱成本)',S*2-.031/252)):
    x=pd.concat([r,S],axis=1).dropna()['2016':'2025'];e=x.iloc[:,0]-x.iloc[:,1];sh=lambda y:(y.mean()-.021/252)/y.std()*252**.5;print(f'  {lab}: 把握值 {tb(e):.2f}, 前后两半 {tb(e[:len(e)//2]):.2f}/{tb(e[len(e)//2:]):.2f}, 夏普 {sh(x.iloc[:,0]):.2f} 对 SPY {sh(x.iloc[:,1]):.2f}')
from qe_engine import *
spy=P['SPY'];so=spy.reindex(dates).fillna(0).to_numpy()
dv=np.where(elig,DV,-1);vol=pd.DataFrame(C).pct_change(fill_method=None).rolling(63).std().to_numpy();vol=np.where(elig&np.isfinite(vol),vol,-1)
cc=np.clip(np.nan_to_num(C[1:]/C[:-1]-1),-.5,.5);cc=np.vstack([np.zeros(S_:=C.shape[1]),cc])
def hold(key,K,h=21):
    out=np.zeros(T);p=None
    for t in range(WARM,T-1):
        if (t-WARM)%h==0: p=np.argsort(-key[t])[:K]
        out[t+1]=cc[t+1][p].mean()
    return out[WARM+1:]
b=np.array([cc[t][elig[t-1]].mean() if elig[t-1].any() else 0 for t in range(1,T)])[WARM:]
for lab,k in (('成交额最大的 10 只',dv),('成交额最大的 30 只',dv)):
    r=hold(k,int(lab.split(' ')[1]));print(f'  2022-04~2025 {lab}: 对 SPY {tb(r-so[WARM+1:]):.2f}, 对整池等权 {tb(r-b):.2f}')
with contextlib.redirect_stdout(io.StringIO()): import qe_final_gates as G
G.rng=np.random.default_rng(1)
p1={s:G.check(s,11)[1].mean() for s in (0,.25,.38)}
def live(thr,M=24,s=0.):
    a,b=G.pair((G.n,M//3));q=np.arange(1,M//3+1)/4;t=np.cumsum(s*G.A/4+a/2,1)/np.sqrt(q);g=np.cumsum(s/4+b/2,1);p=(t>thr)&(g>0);k=t<-1.28;p[:,0]=k[:,0]=False
    fp=np.where(p.any(1),p.argmax(1),99);fk=np.where(k.any(1),k.argmax(1),99);return (fp<fk).mean()
print('\n乙 真实本事为 0,但记忆让它在送检段显得有 X 的超额夏普(quant-eval 量到 0.26、0.38,两份答卷)')
for s,p in p1.items():
    print(f'  X={s}: 单次过送检 {p:.1%}, 12 次里至少一次 {1-(1-p)**12:.0%}')
    for thr in (1.28,1.6,1.9,2.1):
        l=live(thr); n=200000;k=np.random.default_rng(2).binomial(12,p,n);k=np.minimum(k,5)
        allv=1-np.mean((1-l)**k);one=np.mean(k>0)*l;print(f'     实时门槛 {thr}: 5 个各算各的,误判达成 {allv:.0%}; 只认第一个(主候选) {one:.0%}')
print('  真本事单独过实时关(0.5/1):',{t:f'{live(t,s=.5):.0%}/{live(t,s=1.):.0%}' for t in (1.28,1.6,1.9,2.1)})
rng=np.random.default_rng(0)
P0=dict(K=12,p_good=.1,g=.5,s=.25,h=.2,sE=.25,line=.55)
def sim(q,cards,Pm,units=100,N=1500):
    P={**P0,**Pm};good=0;nd=0
    for _ in range(N):
        d=[];u=0
        while u<units:
            r=rng.random()
            if r<q or not any(x[3]<3 for x in d):
                for _ in range(cards):
                    u+=1
                    if rng.random()<np.exp(-len(d)/P['K']): d.append([rng.normal(P['g'],.15) if rng.random()<P['p_good'] else rng.normal(-.3,.2),rng.normal(0,P['s']),abs(rng.normal(0,P['h'])),0,0.])
            else:
                u+=1;x=max((x for x in d if x[3]<3),key=lambda x:x[0]+x[4]+x[1]);x[3]+=1;x[4]+=(x[2]-x[4])/2
        nd+=len(d);o=sorted(d,key=lambda x:-(x[0]+x[4]+x[1]))[:12];ok=[x[0]+x[4] for x in o if x[0]+x[4]+rng.normal(0,P['sE'])>P['line']];good+=bool(ok) and ok[0]>.2
    return good/N,nd/N
print('\n丙 同样的额度(一张卡片 = 一轮深挖 = 1 份,共 100 份),铺开轮占比 q:挑出好策略的机会 [平均真正不同的方向数]')
for lab,Pm in (('默认',{}),('深挖很有用',dict(h=.4)),('深挖几乎没用',dict(h=.05)),('点子很快枯竭',dict(K=5))):
    print(f'  {lab}: '+'  '.join(f'一轮 {c} 张 q={q}: {a:.0%}[{n:.0f}]' for c,q in ((1,.55),(4,.55),(4,.35),(4,.25),(4,.15)) for a,n in (sim(q,c,Pm),)))
