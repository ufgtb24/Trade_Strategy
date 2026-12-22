"""对话记录里的回退：每条「回退后重说」让哪些行离开了当前这条线（会话从此不记得）。只读。
用法 branch_loss.py <记录> [行号…]：给了行号就打印那一行往上的祖先链里最近的几条有字的行。"""
import json,sys
f=sys.argv[1]; rows=[json.loads(l) for l in open(f)]
by={o['uuid']:(i,o) for i,o in enumerate(rows,1) if 'uuid' in o}
def text(o):
    c=o.get('message',{}).get('content','')
    if isinstance(c,str): return c
    return ' '.join(x.get('text','') for x in c if isinstance(x,dict) and x.get('type')=='text')
def chain(u):
    out=[]
    while u and u in by: i,o=by[u]; out.append(i); u=o.get('parentUuid') or o.get('logicalParentUuid')
    return out
if len(sys.argv)>2:
    for n in map(int,sys.argv[2:]):
        c=chain(rows[n-1].get('uuid')); k=0; print('行',n,'祖先链长',len(c))
        for i in c[1:]:
            t=text(rows[i-1]).strip()
            if t: print('  ',i,rows[i-1].get('timestamp','')[5:16],rows[i-1]['type'],t[:110].replace('\n',' ')); k+=1
            if k>5: break
else:
    last=[o for o in rows if 'uuid' in o and o.get('type') in('user','assistant') and not o.get('isSidechain')][-1]
    live=set(chain(last['uuid']))
    print('最后一行往上还在这条线上的:',len(live),'/ 全部',len(by))
    dead=[]
    for i,o in enumerate(rows,1):
        if o.get('uuid') and i not in live and not o.get('isSidechain'):
            t=text(o).strip()
            if t and not o.get('isMeta') and not t.startswith('<system') : dead.append((i,o))
    for i,o in dead: print(i,o.get('timestamp','')[5:16],'他' if o['type']=='user' else '会话',text(o).strip()[:130].replace('\n',' '))
