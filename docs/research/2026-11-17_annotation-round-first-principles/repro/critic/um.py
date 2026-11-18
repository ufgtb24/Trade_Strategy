import json,sys
for path in sys.argv[1:]:
    for line in open(path):
        try: d=json.loads(line)
        except: continue
        if d.get('type')!='user': continue
        if d.get('isMeta') or d.get('isSidechain'): continue
        m=d.get('message',{})
        c=m.get('content')
        texts=[]
        if isinstance(c,str): texts=[c]
        elif isinstance(c,list):
            for x in c:
                if isinstance(x,dict) and x.get('type')=='text': texts.append(x['text'])
        for t in texts:
            if t.startswith('<') and ('system-reminder' in t[:40] or 'command-' in t[:40] or 'local-command' in t[:40] or 'task-notification' in t[:40] or 'teammate-message' in t[:30]): continue
            if 'tool_use_id' in t: continue
            print('##', d.get('timestamp','')[:19], path[-14:-6])
            print(t[:1500])
            print()
