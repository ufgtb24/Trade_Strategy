"""盲测清单和真提交动的文件比。真提交是另一个会话做的,改法可能不同,所以「漏」里混着「改法不同」。"""
import json,glob,os,re
L=os.path.dirname(os.path.abspath(__file__))+'/trial-data/'; B=json.load(open(os.path.dirname(os.path.abspath(__file__))+'/bugs.json'))
def cls(p):
    if p=='.test-suite-e2e': return 'gen'
    if '/e2e/' in p: return 'e2e'
    if p.startswith('tests/') or '/tests/' in p: return 'test'
    if p.startswith('.claude/') and p.endswith('.md'): return 'rule'
    return 'src'
def load():
    P={}
    for f in glob.glob(L+'blind*.jsonl'):
        for l in open(f):
            d=json.loads(l); P[d['bug']]=d
    return P
if __name__=='__main__':
    P=load(); tot={}
    for k in sorted(P,key=lambda x:int(x[1:])):
        d=P[k]; real=set(B[k]['files']); fs=(d['list'] or {}).get('files',[])
        yes={f['path'] for f in fs if f['sure']=='yes'}; al={f['path'] for f in fs}
        print(f"== {k} {d['sec']}秒 真{len(real)} 列{len(yes)}+{len(al)-len(yes)}  命中 {len(real&yes)}/{len(real&al)}")
        for c in('src','rule','test','e2e','gen'):
            r={p for p in real if cls(p)==c}; t=tot.setdefault(c,[0,0,0,0,0]); a={p for p in al if cls(p)==c}; y={p for p in yes if cls(p)==c}
            t[0]+=len(r); t[1]+=len(r&y); t[2]+=len(r&a); t[3]+=len(y-r); t[4]+=len(a-r)
            if r-a: print('   漏',c,sorted(os.path.basename(p) if 'questions' not in p else p for p in r-a))
        print('   多',sorted(os.path.basename(p) for p in yes-real),'| maybe 多',sorted(os.path.basename(p) for p in (al-yes)-real))
    print('类别: 真 / 列(肯定) / 列(含 maybe) / 多列(肯定) / 多列(含 maybe)')
    for c,t in tot.items(): print(c,t)
