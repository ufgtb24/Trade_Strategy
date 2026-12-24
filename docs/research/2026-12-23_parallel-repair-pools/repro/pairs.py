"""动手前的几种判法,对着真提交两两之间到底撞不撞,数误判。真撞 = 两件都动的文件里 git 报冲突或后一件落不下去(truth.json)。
新建的文件不会和别人撞(同名除外),照样算进清单比。"""
import json,itertools,collections,os
from compare import load,cls
B=json.load(open('bugs.json')); T=json.load(open('truth.json')); P=load()
import glob
for f in sorted(glob.glob('trial-data/plans/x[1-4]-*.json')):          # 真改的那几件动手前也写了同样的清单
    k=os.path.basename(f)[3:-5]
    try: P.setdefault(k,{'list':json.load(open(f)),'sec':0})
    except Exception: pass
def S(k,maybe): return {f['path'] for f in P[k]['list']['files'] if maybe or f['sure']=='yes'}-{'.test-suite-e2e'}
def U(k): return {u.split(' ')[0].split('(')[0].split('（')[0] for u in P[k]['list'].get('uses',[])}
def rule(s): return any(cls(p)=='rule' for p in s)
def src(s): return {p for p in s if cls(p) in('src','rule')}
R={
'只比文件(肯定的)':lambda a,b:bool(S(a,0)&S(b,0)),
'只比文件(含拿不准的)':lambda a,b:bool(S(a,1)&S(b,1)),
'一边肯定、另一边含拿不准':lambda a,b:bool(S(a,0)&S(b,1) or S(a,1)&S(b,0)),
'只比源文件和规则(肯定的)':lambda a,b:bool(src(S(a,0))&src(S(b,0))),
'文件(肯定)+谁用到谁改的':lambda a,b:bool(S(a,0)&S(b,0) or S(a,0)&U(b) or S(b,0)&U(a)),
'文件(肯定)+都动规则算撞':lambda a,b:bool(S(a,0)&S(b,0)) or rule(S(a,0)) and rule(S(b,0)),
'文件(含拿不准)+都动规则算撞':lambda a,b:bool(S(a,1)&S(b,1)) or rule(S(a,1)) and rule(S(b,1)),
'真提交的文件有没有相同(动手后才知道)':lambda a,b:bool(set(B[a]['files'])&set(B[b]['files'])-{'.test-suite-e2e'}),
}
ks=sorted([k for k in P if k in B],key=lambda x:int(x[1:])); n=0; tr={}
for a,b in itertools.combinations(ks,2):
    v=T.get(f'{a},{b}') or T[f'{b},{a}']
    if v['real']=='同一提交': continue
    tr[a,b]=v['real']
print(len(ks),'件',len(tr),'对;真相:',collections.Counter(tr.values()))
print('判法 | 判成能并行 | 其中真撞 | 判成撞 | 其中真撞 | 其中同文件但 git 自己合得上 | 其中文件都不同')
for name,f in R.items():
    go=[p for p in tr if not f(*p)]; no=[p for p in tr if f(*p)]
    c=collections.Counter(tr[p] for p in no); bad=[p for p in go if tr[p]=='撞']
    print(f"{name} | {len(go)} | {len(bad)} | {len(no)} | {c['撞']} | {c['同文件不撞']} | {c['不同文件']}")
    if bad and '真提交' not in name: print('     漏判:',[(a+b,[os.path.basename(x) for x in (T.get(f'{a},{b}') or T[f'{b},{a}'])['hit']]) for a,b in bad])
