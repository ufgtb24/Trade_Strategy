"""动手前自己写的清单,和自己最后真动的文件比(同一个代理,所以没有「改法不同」这一层)。"""
import json,subprocess,glob,os
from compare import cls
W='/home/yu/.cache/parallel-repair-trial'; g=lambda d,*a:subprocess.run(['git','-C',d,'-c','core.quotepath=off',*a],capture_output=True,text=True).stdout
B=json.load(open('bugs.json')); rows=[]
for d in sorted(glob.glob(W+'/para/wt/x*'))+[W+'/seq/wt/s1']:
    for h in g(d,'log','--format=%H',open(d+'/../../base').read().strip()+'..HEAD').split():
        ids=[k for k in B if B[k]['id'] in g(d,'log','-1','--format=%B',h)]
        for k in ids:
            f=f'{d}/.plan/{k}.json'
            if not os.path.exists(f): continue
            p=json.load(open(f))['files']; new=set(g(d,'diff','--name-only','--diff-filter=A',h+'^',h).split('\n')); real=set(g(d,'diff','--name-only',h+'^',h).split('\n'))-{''}
            y={x['path'] for x in p if x['sure']=='yes'}; a={x['path'] for x in p}
            print(f"{os.path.basename(d)} {k}: 真动 {len(real)}(新建 {len(real&new)}) 列 {len(y)}+{len(a-y)};没列到的旧文件 {sorted((cls(x),x) for x in real-a-new)};只写了拿不准的 {sorted((cls(x),os.path.basename(x)) for x in (real&a)-y)};没列到的新文件 {sorted(os.path.basename(x) for x in (real&new)-a)};肯定却没动 {sorted(os.path.basename(x) for x in y-real)}")
