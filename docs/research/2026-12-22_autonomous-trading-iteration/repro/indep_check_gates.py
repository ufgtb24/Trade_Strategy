"""接着挑 quant-eval 的错(不需要大内存,几十秒):
甲 误差按 10 天一块:用 1998-2026 的公开因子日收益看长块要不要放大  乙 股票池比 SPY 差多少(SPY 那一条误杀)  丙 几个版本同时在虚拟盘里,没本事也有一个过关的机会
要先跑过 qe_fetch.sh。"""
import json,re,io,numpy as np,pandas as pd
D='/tmp/claude-1000/s/723713676067/scratchpad/q/dl/'
t=open(D+'kf_F-F_Research_Data_Factors_daily_CSV/F-F_Research_Data_Factors_daily.csv',encoding='latin1').read().splitlines()
r=[l.split(',') for l in t if re.match(r'\s*\d{8}\s*,',l)];f=pd.DataFrame([[float(x) for x in l[1:5]] for l in r],index=pd.to_datetime([l[0].strip() for l in r]),columns=['大盘','小减大','便宜减贵','现金'])/100
def vr(x,b,a=10):
    x=np.asarray(x)-np.mean(x);n=len(x)//b*b;y=x[:n].reshape(-1,b).sum(1);z=x[:len(x)//a*a].reshape(-1,a).sum(1);return (y.var()/b)/(z.var()/a)
print('甲 长块方差 ÷ 10 天块方差(1=不用放大;误差应乘它的平方根)')
for lab,g in (('1998 起',f['1998':]),('1963 起',f['1963':])):
    for c in ('小减大','便宜减贵'): print(f'  {lab} {c}:',{f'{b} 天':round(vr(g[c],b),2) for b in (21,63,126,252)})
def mon(p,first=True):
    L=open(p,encoding='latin1').read().splitlines();o=[]
    for l in L:
        if re.match(r'\s*\d{6}\s*,',l): o.append([float(x) for x in l.split(',')])
        elif o and first and not l.strip(): break
    a=np.array(o);return pd.DataFrame(a[:,1:]/100,index=pd.to_datetime([str(int(x)) for x in a[:,0]],format='%Y%m'))
m=mon(D+'kf_10_Portfolios_Prior_12_2_CSV/10_Portfolios_Prior_12_2.csv');s=mon(D+'kf_10_Portfolios_Prior_1_0_CSV/10_Portfolios_Prior_1_0.csv')
for lab,x in (('动量(最强减最弱,月)',m[9]-m[0]),('反转(最弱减最强,月)',s[0]-s[9])):
    for st in ('1998','1963'): y=x[st:];print(f'  {st} 起 {lab}: 12 个月块 ÷ 1 个月块 {vr(y,12,1):.2f}, 6 个月块 {vr(y,6,1):.2f}')
def px(n):
    j=json.load(open(D+n+'.json'))['chart']['result'][0];return pd.Series(j['indicators']['adjclose'][0]['adjclose'],index=pd.to_datetime(j['timestamp'],unit='s').normalize()).dropna().pct_change().dropna()
print('\n乙 夏普(扣 2% 现金)');P={n:px(n) for n in ('SPY','RSP','MDY','IWM')}
for a,b in (('2016','2026'),('2004','2015'),('2022-05','2025-12')):
    print(f'  {a}~{b}:',{n:round(float(((x:=v[a:b])-.02/252).mean()/x.std()*252**.5),2) for n,v in P.items()})
rng=np.random.default_rng(0);n=100000
def anyp(mm,thr,s=0.,rho=0.,A=2.,M=24):
    q=np.arange(1,M//3+1)/4;c=rng.normal(size=(n,1,len(q)));a=np.sqrt(rho)*c+np.sqrt(1-rho)*rng.normal(size=(n,mm,len(q)));b=.5*a+np.sqrt(.75)*rng.normal(size=a.shape)
    t=np.cumsum(s*A/4+a/2,2)/np.sqrt(q);g=np.cumsum(s/4+b/2,2);p=(t>thr)&(g>0);k=t<-1.28;p[:,:,0]=k[:,:,0]=False
    fp=np.where(p.any(2),p.argmax(2),99);fk=np.where(k.any(2),k.argmax(2),99);return (fp<fk).any(1).mean()
print('\n丙 24 个月内「至少一个过关」');
for r in (0.,.3): print(f'  全都没本事, 版本间相关 {r}:',{f'{k} 个':f'{anyp(k,1.28,rho=r):.0%}' for k in (1,2,3,5)})
print('  门槛抬到多少,5 个没本事的才回到 1 个的水平:',{th:f'{anyp(5,th,rho=.3):.0%}' for th in (1.28,1.6,1.9,2.1,2.3)})
print('  代价:一个真本事(超额夏普 0.5 / 1)单独过关',{th:f'{anyp(1,th,.5):.0%}/{anyp(1,th,1.):.0%}' for th in (1.28,1.9,2.1,2.3)})
import contextlib,io as _io
with contextlib.redirect_stdout(_io.StringIO()): import qe_final_gates as G
from scipy.stats import norm
def chk(s,Y,gap,N=12):
    a,b=G.pair((G.n,2));h=Y/2;r=s*G.A*h+a*np.sqrt(h);g=s*h+b*np.sqrt(h);ok=(r.sum(1)/np.sqrt(Y)>norm.isf(.05/N))&(r>0).all(1)&(g.sum(1)/Y-.15>0)
    return (ok&(g.sum(1)/Y*.5-gap+G.rng.normal(size=G.n)*.1/np.sqrt(Y/10)>0)).mean()
print('\n乙2 送检 11 年单次通过率(套用 qe_final_gates 的假设,只改「股票池夏普比 SPY 低多少」)')
for gap in (0,.15,.25,.35): print(f'  低 {gap}:',{s:f'{chk(s,11,gap):.0%}' for s in (.25,.5,.75,1)})
Z=np.load('/tmp/claude-1000/s/723713676067/scratchpad/q/exam.npz');W=3.6
with contextlib.redirect_stdout(_io.StringIO()): import qe_exam_read as X
print('\n丁 门槛按各自那一类废策略校准(而不是两类取最严),80% 把握认出「只最前面有本事 交0和1」要几年')
for i,a in enumerate(X.nm):
    o=[]
    for k in X.J:
        th=max(np.quantile(X.fam(X.R[k],d,c,i,None,20),.95) for d,c in (((0,0),(0,1)),((0,1),(0,0))));t=X.R['只最前面有本事 交0和1'][:,0,2,i];o.append(f'{k[:3]}门槛 {th:.2f} → {W*((th+.84*t.std())/t.mean())**2:.0f} 年')
    print(f'  {a}:',' | '.join(o))
