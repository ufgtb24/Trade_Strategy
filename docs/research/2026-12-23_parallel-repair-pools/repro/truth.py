"""17 件真毛病两两比:真提交动的文件有没有相同、把两件从同一个起点各自改再合,git 会不会报冲突。
做法:取后修的那件 j 之前的提交,把先修的 i 的改动撤掉(撤不掉 = 之间的代码已经离不开 i,记 dep),再在那上面单独落 j;落得下 = 两件互不相扰。
机器生成的 .test-suite-e2e 单列,不算源文件。"""
import json,subprocess,itertools,os
ROOT='/home/yu/PycharmProjects/Trade_Strategy'; B=json.load(open('bugs.json'))
def g(*a): 
    r=subprocess.run(['git','-C',ROOT,'-c','core.quotepath=off',*a],capture_output=True,text=True); return r.returncode,r.stdout
order=['B1','B3','B4','B5','B6','B7','B8','B9','B10','B11','B12','B13','B14','B15','B16','B17','B18']
GEN={'.test-suite-e2e'}
def mt(base,ours,theirs):
    rc,o=g('merge-tree','--write-tree','--name-only','--no-messages',f'--merge-base={base}',ours,theirs)
    assert rc in(0,1),a_err(ours,theirs); L=o.strip().splitlines(); return L[0],[x for x in L[1:] if x]
def a_err(*x): return 'merge-tree 失败 '+repr(x)
def commit(tree):
    e=dict(os.environ,GIT_AUTHOR_NAME='x',GIT_AUTHOR_EMAIL='x@invalid',GIT_COMMITTER_NAME='x',GIT_COMMITTER_EMAIL='x@invalid')
    return subprocess.run(['git','-C',ROOT,'commit-tree','-m','x',tree],capture_output=True,text=True,env=e,check=True).stdout.strip()
def rel(i,j):
    """把 i 的各提交从 j 的第一个提交之前撤掉,再把 j 的各提交落上去。用克隆来做,免得往主目录写对象。"""
    first=B[j]['commits'][0]; cur=first+'^1'; dep=set(); conf=set()
    for c in reversed(B[i]['commits']):
        if c in B[j]['commits']: return 'same',{'同一个提交'}
        t,x=mt(c,cur,c+'^1'); dep|=set(x); cur=commit(t)
    prev=None
    for c in B[j]['commits']:
        t,x=mt(c+'^1',cur,c); conf|=set(x); cur=commit(t)
    return ('dep' if dep-GEN else 'conf' if conf-GEN else 'gen' if (conf|dep)&GEN else 'ok'), (dep|conf)
if __name__=='__main__':
    ROOT=os.environ['TRIAL_DIR']+'/truth.git'
    if not os.path.exists(ROOT): subprocess.run(['git','clone','-q','--bare','--no-hardlinks','/home/yu/PycharmProjects/Trade_Strategy',ROOT],check=True)
    out={}
    for i,j in itertools.combinations(order,2):
        si=set(B[i]['files'])-GEN; sj=set(B[j]['files'])-GEN; sh=si&sj
        k,x=rel(i,j); out[f'{i},{j}']={'shared':sorted(sh),'shared_src':sorted(p for p in sh if '/tests/' not in p and 'tests/' not in p and '/e2e/' not in p),'git':k,'where':sorted(x)}
    json.dump(out,open('truth.json','w'),ensure_ascii=False,indent=1)
    import collections
    c=collections.Counter((('同文件' if v['shared'] else '不同文件'),v['git']) for v in out.values()); print(c)
    for k,v in out.items():
        pass
    # 只看两件都动的文件:git 报的冲突落在别的文件上,是中间的提交造成的,不算这两件互相撞
    for k,v in out.items():
        sh=set(v['shared']); hit=sorted(sh&set(v['where'])); v['hit']=hit
        v['real']='同一提交' if v['git']=='same' else '撞' if hit else '同文件不撞' if sh else '不同文件'
    json.dump(out,open('truth.json','w'),ensure_ascii=False,indent=1)
    print(collections.Counter(v['real'] for v in out.values()))
    for k,v in out.items():
        if v['real']=='同文件不撞': print(k,[os.path.basename(p) for p in v['shared']])
