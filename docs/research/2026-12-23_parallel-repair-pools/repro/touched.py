"""从 watch.log 算:清单几时写好、第一处改动几时出现、最后一个源文件几时第一次被动到、几时提交。单位:从这件开工起的分钟。"""
import json,collections
from compare import cls
W='/home/yu/.cache/parallel-repair-trial/log/'; st={}
for l in open(W+'fix.jsonl'):
    d=json.loads(l); st.setdefault(d['dir'].rstrip('/').split('/')[-1],[]).append(d)
ev=collections.defaultdict(list)
for l in open(W+'watch.log'):
    t,x,plan,n,fs=l.rstrip('\n').split('|',4); ev[x].append((int(t),plan.split(),int(n),set(fs.split())))
for x,ds in st.items():
    if x.startswith('s') : continue
    t0=ds[0]['start']; E=ev[x]; base=E[0][3]; seen=set(); firstsrc=lastsrc=lastany=None; plan=next((t for t,p,n,f in E if p),None)
    for t,p,n,f in E:
        if x=='x4' and t<ds[1]['start']+15: base=f; continue
        new={q for q in f-seen-base if not q.startswith('.plan')}; seen|=new
        if new: lastany=t
        if any(cls(q) in('src','rule') for q in new): firstsrc=firstsrc or t; lastsrc=t
    m=lambda t:None if t is None else round((t-t0)/60,1)
    print(x,ds[0]['bug'],'清单',m(plan),'首个源文件改动',m(firstsrc),'最后一个新源文件',m(lastsrc),'最后一个新文件',m(lastany),'完',m(ds[-1]['end']))
