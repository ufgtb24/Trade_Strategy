import json,sys
path=sys.argv[1]; t0=sys.argv[2]; t1=sys.argv[3]
for line in open(path):
    try: d=json.loads(line)
    except: continue
    ts=d.get('timestamp','')
    if not (t0<=ts<=t1): continue
    if d.get('isSidechain'): continue
    m=d.get('message',{})
    c=m.get('content')
    if d.get('type')=='assistant' and isinstance(c,list):
        for x in c:
            if x.get('type')=='text' and len(x['text'])>200:
                print('## A',ts[:19]); print(x['text'][:3500]); print()
    if d.get('type')=='user':
        if isinstance(c,str): print('## U',ts[:19]); print(c[:600]); print()
        elif isinstance(c,list):
            for x in c:
                if isinstance(x,dict) and x.get('type')=='text' and not x['text'].startswith('<'):
                    print('## U',ts[:19]); print(x['text'][:600]); print()
