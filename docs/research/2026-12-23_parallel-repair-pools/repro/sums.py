"""盲测清单对真提交,去掉真提交新建的文件(新文件不会和别人撞)以后还漏多少。"""
import json,subprocess
from compare import load,cls,B
R='/home/yu/PycharmProjects/Trade_Strategy'; P=load(); T={}
def existed(p,c): return subprocess.run(['git','-C',R,'cat-file','-e',f'{c}:{p}'],capture_output=True).returncode==0
tot=0; secs=[]
for k,d in P.items():
    old={p for p in B[k]['files'] if existed(p,B[k]['commits'][0]+'^1')}; al={f['path'] for f in d['list']['files']}; y={f['path'] for f in d['list']['files'] if f['sure']=='yes'}
    secs.append((k,d['sec']))
    for c in('src','rule','test','e2e','gen'):
        o={p for p in old if cls(p)==c}; t=T.setdefault(c,[0,0,0]); t[0]+=len(o); t[1]+=len(o-y); t[2]+=len(o-al)
    m={p for p in old-al if cls(p) in('src','rule')}
    if m: print(k,'漏的旧源文件/规则:',[p.split('/')[-1]+f"({B[k]['files'][p]}行)" for p in m])
print('类别 [真动的旧文件, 肯定清单漏, 含拿不准仍漏]',T); import statistics as s; v=[x for _,x in secs]; print('查一件',len(v),'次 中位',s.median(v),'范围',min(v),max(v),secs)
