"""真实行情上:同一方向反复调参,等于抽了几次独立的签?调出来的最好成绩留得住吗?按日收益相关能不能认出「旧想法的变体」?
用法(仓库根目录): uv run python <本文件>   约 1 分钟,只读 datasets/pkls_until_20251231,不写文件。"""
import glob,os
import pandas as pd,numpy as np
C,V={},{}
for f in glob.glob('datasets/pkls_until_20251231/*.pkl'):
    d=pd.read_pickle(f);d=d[~d.index.duplicated()];C[os.path.basename(f)[:-4]],V[os.path.basename(f)[:-4]]=d['close'],d['volume']
C,V=pd.DataFrame(C).sort_index(),pd.DataFrame(V).sort_index()
R=C.pct_change(fill_method=None).clip(-.95,3);Rn=R.fillna(0).to_numpy()
DV=(C*V).rolling(20).median();L=((DV>5e6)&(C>5)&(C<1000)).to_numpy()
idx=C.index[C.index>='2022-10-03'];p0=C.index.get_loc(idx[0]);T=len(C)
lg=np.log(C);vol=R.rolling(60,min_periods=40).std()
def run(score,k,hold):
    out=[]
    S=score.to_numpy()
    for p in range(p0,T,hold):
        s=np.where(L[p-1]&np.isfinite(S[p-1]),S[p-1],-np.inf);top=np.argpartition(-s,k)[:k]
        w=np.cumprod(1+Rn[p:p+hold][:,top],axis=0).mean(1);r=w/np.r_[1,w[:-1]]-1;r[0]-=.004;out.append(r)
    return np.concatenate(out)
base=[]
for p in range(p0,T,21):
    s=np.flatnonzero(L[p-1]);w=np.cumprod(1+Rn[p:p+21][:,s],axis=0).mean(1);base.append(w/np.r_[1,w[:-1]]-1)
base=np.concatenate(base)
fam={
 '动量':[(lg.shift(sk)-lg.shift(lb)) for lb in (60,90,120,180,250) for sk in (0,5,21)],
 '短期反转':[-(lg-lg.shift(lb)) for lb in (3,5,10,15,21)],
 '低波动':[-R.rolling(w,min_periods=w//2).std() for w in (20,40,60,120,250)],
 '贴近高点':[C/C.rolling(w,min_periods=w//2).max() for w in (60,120,250)],
 '放量':[(V.rolling(a).mean()/V.rolling(b).mean()) for a in (3,5,10) for b in (60,120)],
}
X={};
for n,ss in fam.items():
    X[n]=np.array([run(s,k,h)-base for s in ss for k in (10,20,40) for h in (10,21,42)])
rng=np.random.default_rng(1)
# 毫无道理的方向:每只股票一个随机分数,按 63 天换一次;调的是"几个随机分数怎么混、选几只、拿多久"
def junk():
    a=[pd.DataFrame(np.repeat(rng.normal(size=(T//63+1,C.shape[1])),63,0)[:T],index=C.index,columns=C.columns) for _ in range(2)]
    return np.array([run(a[0]*np.cos(t)+a[1]*np.sin(t),k,h)-base for t in np.linspace(0,np.pi/2,5) for k in (10,20,40) for h in (10,21,42)])
J=[junk() for _ in range(12)]
ir=lambda x:x.mean(1)/x.std(1)*252**.5
def neff(x):  # 由相关矩阵特征值算等效独立次数
    e=np.linalg.eigvalsh(np.corrcoef(x));e=e.clip(0);return e.sum()**2/(e**2).sum()
print('方向 变体数 平均两两相关 等效独立次数 | 信息比:中位 最好')
for n,x in X.items():
    c=np.corrcoef(x);m=c[np.triu_indices(len(c),1)].mean();print(f'{n} {len(x)} {m:.2f} {neff(x):.1f} | {np.median(ir(x)):+.2f} {ir(x).max():+.2f}')
allx=np.vstack(list(X.values()));
rep=np.array([x[np.argsort(ir(x))[len(x)//2]] for x in X.values()]);c=np.corrcoef(rep);print('不同方向之间(各取中位那个)平均相关',c[np.triu_indices(5,1)].mean().round(2)); print(pd.DataFrame(c,index=X,columns=X).round(2))
b=[(np.median(ir(j)),ir(j).max(),neff(j)) for j in J];b=np.array(b);print('12 个瞎编的方向,每个调 45 次:中位',b[:,0].mean().round(2),' 调到最好',b[:,1].mean().round(2),' 等效独立',b[:,2].mean().round(1),' 12 个方向里最好的',b[:,1].max().round(2))
h=len(base)//2
print('前半段调到最好→后半段同一组参数(信息比)')
for n,x in list(X.items())+[(f'瞎编{i}',j) for i,j in enumerate(J)]:
    a,bb=ir(x[:,:h]),ir(x[:,h:]);i=a.argmax();print(f'  {n}: 前半 {a[i]:+.2f}(中位 {np.median(a):+.2f}) → 后半 {bb[i]:+.2f}(中位 {np.median(bb):+.2f})')

# 认变体:把每个方向的变体随机分两半,各自平均成一条日收益;同方向两半的相关 vs 不同方向的相关
names=list(X)+[f'瞎编{i}' for i in range(len(J))];xs=list(X.values())+J
same=[];hal={}
for n,x in zip(names,xs):
    p=rng.permutation(len(x));a,b=x[p[:len(x)//2]].mean(0),x[p[len(x)//2:]].mean(0);same.append(np.corrcoef(a,b)[0,1]);hal[n]=x.mean(0)
c=np.corrcoef(np.array(list(hal.values())));o=c[np.triu_indices(len(c),1)]
print('同方向两半相关 最低',np.min(same).round(2),' 不同方向相关 最高',o.max().round(2),' 其中真实五类之间最高',c[:5,:5][np.triu_indices(5,1)].max().round(2))
one=[max(np.corrcoef(v,hal[n])[0,1] for v in [x[i]]) for n,x in zip(names,xs) for i in range(len(x))]
print('单个变体与自己方向平均的相关 低于 0.5 的占',(np.array(one)<.5).mean().round(3))
A=np.array([[ir(x[:,:h]).max(),ir(x[:,h:])[ir(x[:,:h]).argmax()],np.median(ir(x[:,h:]))] for x in xs]);print('17 个方向平均:前半最好',A[:,0].mean().round(2),'→ 后半同参数',A[:,1].mean().round(2),';后半中位',A[:,2].mean().round(2))
