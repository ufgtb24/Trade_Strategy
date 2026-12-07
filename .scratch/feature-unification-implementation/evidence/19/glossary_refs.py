"""票 19：核对现行文档里指到 path2/GLOSSARY.md:行号、path2_web/GLOSSARY.md:行号 的各处落在哪个词条上。

OK = 正落在词头行；IN = 落在某个词条的正文行（列出词头所在行）；BAD = 落在空行。
在仓库根目录运行：python3 .scratch/feature-unification-implementation/evidence/19/glossary_refs.py <文件…>
"""
import re,sys
gl={g:open(g,encoding='utf-8').read().split('\n') for g in ['path2/GLOSSARY.md','path2_web/GLOSSARY.md']}
def entry(g,n):
    L=gl[g]
    if n<1 or n>len(L) or not L[n-1].strip(): return None
    k=n
    while k>=1 and L[k-1].strip():
        m=re.match(r'\*\*([^*]+)\*\*[：:]',L[k-1])
        if m: return (k,m.group(1))
        k-=1
    return None
for f in sys.argv[1:]:
    for i,l in enumerate(open(f,encoding='utf-8').read().split('\n'),1):
        for m in re.finditer(r'(path2_web/GLOSSARY\.md|(?<![_\w])path2/GLOSSARY\.md):(\d+)',l):
            g=m.group(1); n=int(m.group(2)); e=entry(g,n)
            tag='OK ' if e and e[0]==n else ('IN ' if e else 'BAD')
            print(f"{tag} {f}:{i} -> {g}:{n} = {e[1] if e else '-'}{'' if not e or e[0]==n else ' (head@'+str(e[0])+')'} || {l[max(0,m.start()-50):m.start()]}")
