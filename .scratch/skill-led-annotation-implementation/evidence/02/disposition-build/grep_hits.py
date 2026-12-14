import os, subprocess
os.chdir(os.path.dirname(os.path.abspath(__file__)))
ROOT = subprocess.run(['git', 'rev-parse', '--show-toplevel'], capture_output=True, text=True, check=True).stdout.strip()
import re, sys, json, collections
base=ROOT+'/.scratch/'
files={'AP2':base+'annotation-path2/spec.md','FAC':base+'feedback-atom-concept/spec.md','FU':base+'feature-unification/spec.md'}
lines={k:open(v,encoding='utf-8').read().split('\n') for k,v in files.items()}
MARK=re.compile(r'用户(?:.{0,6}?)(?:定(?!义)|认(?!出|得|为)|选(?!项)|决定|拍板|同意|批准|点头|过目|改定)|批准|点头|过目|改定|(?:20\d\d-)?\d{1,2}-\d{1,2} ?(?:用户)?(?:定|拍板)(?!义)|用户作答|用户答')
def mark(s): return bool(MARK.search(s))
def heading(k,i):
    for j in range(i,-1,-1):
        if lines[k][j].startswith('#'): return j+1, lines[k][j]
    return 0,''
out=collections.OrderedDict()
for row in open('phrases.tsv',encoding='utf-8'):
    rid,ph=row.rstrip('\n').split('\t'); phs=ph.split('|')
    hits=[]
    for k in files:
        found={}
        for p in phs:
            for i,l in enumerate(lines[k]):
                if p in l: found.setdefault(i,[]).append(p)
        for i in sorted(found):
            hl,ht=heading(k,i)
            near=any(mark(lines[k][j]) for j in range(max(0,i-2),min(len(lines[k]),i+3)) if j!=i)
            hits.append(dict(f=k,ln=i+1,ph=found[i],lm=mark(lines[k][i]),near=near,hl=hl,hm=mark(ht),ht=ht[:60]))
    out[rid]=dict(phs=phs,hits=hits)
json.dump(out,open('hits.json','w'),ensure_ascii=False,indent=0)
tot=0; distinct=set(); marked=set()
for rid,v in out.items():
    n=len(v['hits']); tot+=n
    for h in v['hits']:
        distinct.add((h['f'],h['ln']))
        if h['lm']: marked.add((h['f'],h['ln']))
    print(rid,n,'M' if any(h['lm'] for h in v['hits']) else '', ' '.join(f"{h['f']}:{h['ln']}{'*' if h['lm'] else ''}" for h in v['hits'])[:300])
print('total',tot,'distinct',len(distinct),'marked distinct',len(marked))
