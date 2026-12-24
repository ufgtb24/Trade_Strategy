"""玩具模型:轮次怎么分给「开新方向」与「深挖」。假设都写在 P 里,看结论对假设敏不敏感。
方向真本事 q:大多数没用,少数有用;浅试一轮看到 q+噪声(同一方向的噪声不会因为多调参而消失);
深挖一轮:真能长一点(逐次减半),同时可以挑参数把噪声往上挑(rule='best')或只看中位(rule='median')。
最后按看到的成绩排名,前 12 个送考(封存数据,独立噪声),过线算通过。"""
import numpy as np
rng=np.random.default_rng(0)
def sim(share,rule,stop,P,B=60,N=4000,exams=12):
    good=bad=0;best=[]
    for _ in range(N):
        q=[];n=[];head=[];lift=[];dep=[];luck=[]
        def new():
            if rng.random()>np.exp(-len(q)/P['K']): return   # 自以为新,其实是旧想法的变体:这一轮白花
            g=rng.random()<P['p_good'];q.append(rng.normal(P['g'],.15) if g else rng.normal(-.3,.2))
            n.append(rng.normal(0,P['s']));head.append(abs(rng.normal(0,P['h'])));lift.append(0.);dep.append(0);luck.append(0.)
        new()
        for b in range(1,B):
            obs=[q[i]+lift[i]+n[i]+(luck[i] if rule=='best' else 0) for i in range(len(q))]
            alive=[i for i in range(len(q)) if dep[i]<stop]
            sh=share if not callable(share) else share(b/B)
            if rng.random()<sh or not alive: new();continue
            i=max(alive,key=lambda j:obs[j]);dep[i]+=1
            lift[i]+=(head[i]-lift[i])/2
            luck[i]=max(luck[i],P['s']*P['t']*rng.normal(0,1,15).max())
        obs=np.array([q[i]+lift[i]+n[i]+(luck[i] if rule=='best' else 0) for i in range(len(q))]);true=np.array(q)+np.array(lift)
        ok=[true[i] for i in np.argsort(-obs)[:exams] if true[i]+rng.normal(0,P['sE'])>P['line']]
        if ok:
            f=ok[0]; good+=f>.2;bad+=f<=.0;best.append(f)
    return good/N,bad/N,np.mean(best) if best else np.nan
base=dict(K=12,p_good=.1,g=.5,s=.25,h=.2,t=.6,sE=.25,line=.55)
cases={'默认(新点子到十来个就开始重复)':{},'点子不会枯竭':dict(K=1e9),'点子很快枯竭':dict(K=5),'深挖几乎没用':dict(h=.05),'深挖很有用':dict(h=.4),'好方向更少(3%)':dict(p_good=.03),'噪声更大(4 年数据)':dict(s=.5,sE=.5,line=1.1)}
sch={'10%':.1,'30%':.3,'50%':.5,'70%':.7,'100%':1.,'先80%后30%':lambda t:.8 if t<.4 else .3}
for name,c in cases.items():
    P={**base,**c};print(name)
    for rule,stop in (('best',99),('median',99),('median',3),('median',6)):
        print(f'  {"看最好" if rule=="best" else "看中位"},'+('不设止损' if stop==99 else f'{stop} 轮封顶')+': '+'  '.join('新%s:%.0f%%/%.1f%%'%(k,*[100*y for y in sim(v,rule,stop,P,N=2500)[:2]]) for k,v in sch.items()))
