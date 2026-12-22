"""只读:一段对话手上的 annotation-round 正文是哪次调的;整份文件里最后一次 与 现在这条线上最后一次 各是哪行。"""
import json,sys,os,glob
def load(f):
    out=[]
    for i,l in enumerate(open(f,encoding='utf-8',errors='replace'),1):
        try:d=json.loads(l)
        except: continue
        d['_n']=i; out.append(d)
    return out
def body(d,name='annotation-round'):
    if d.get('type')!='user' or not d.get('isMeta'): return None
    c=(d.get('message') or {}).get('content'); t=c if isinstance(c,str) else ''.join(b.get('text','') for b in c or [] if b.get('type')=='text')
    h,_,r=t.partition('\n'); return r.strip() if h.startswith('Base directory for this skill:') and h.rstrip().endswith('/skills/'+name) else None
def chain(L):
    by={d['uuid']:d for d in L if d.get('uuid')}
    leaf=None
    for d in L:
        if d.get('type')=='last-prompt' and d.get('leafUuid') in by: leaf=by[d['leafUuid']]
    tail=[d for d in L if d.get('uuid') and d.get('type') in('user','assistant','system','attachment') and not d.get('isSidechain')][-1]
    out=[];cur=tail;seen=set()
    while cur and cur['uuid'] not in seen:
        seen.add(cur['uuid']); out.append(cur); p=cur.get('parentUuid') or cur.get('logicalParentUuid'); cur=by.get(p)
    return out[::-1],leaf,tail
disk=open('/home/yu/PycharmProjects/Trade_Strategy/.claude/skills/annotation-round/SKILL.md',encoding='utf-8').read().split('---\n',2)[2].strip()
for f in sys.argv[1:]:
    L=load(f); allb=[(d['_n'],d.get('timestamp','')[:19],len(body(d))) for d in L if body(d)]
    ch,leaf,tail=chain(L); on={d['_n'] for d in ch}; bb=[d for d in ch if body(d)]
    print(os.path.basename(f)[:8],'行',len(L),'线上',len(on),'压缩',sum(d.get('subtype')=='compact_boundary' for d in L),'整份里调过',allb,'| 现在这条线上',[d['_n'] for d in bb],'| 尾',tail['_n'],'last-prompt叶',leaf and leaf['_n'],'| 与磁盘相同',bool(bb) and disk in body(bb[-1]))
