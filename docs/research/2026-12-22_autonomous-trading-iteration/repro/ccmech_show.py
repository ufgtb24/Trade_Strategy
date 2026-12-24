import json,sys
for l in open(sys.argv[1]):
    try: d=json.loads(l)
    except: print('RAW',l[:200]); continue
    t=d.get('type'); par='  [sub]' if d.get('parent_tool_use_id') else ''
    if t=='assistant':
        for c in d['message']['content']:
            if c['type']=='text': print(par,'TEXT:',c['text'][:400].replace('\n',' '))
            elif c['type']=='tool_use': print(par,'TOOL:',c['name'],json.dumps(c['input'],ensure_ascii=False)[:260])
    elif t=='user':
        c=d['message']['content']
        if isinstance(c,str): print(par,'USER:',c[:500].replace('\n',' '))
        else:
            for x in c:
                if x['type']=='tool_result': print(par,'  RESULT:',str(x.get('content'))[:260].replace('\n',' '))
                elif x['type']=='text': print(par,'USER:',x['text'][:500].replace('\n',' '))
    elif t=='system':
        st=d.get('subtype')
        if st=='init': print('INIT',d['session_id'],d.get('model'),d.get('permissionMode'),'tools=',','.join(d.get('tools',[])))
        else: print('SYS',st,json.dumps({k:v for k,v in d.items() if k not in('type','subtype','session_id','uuid')},ensure_ascii=False)[:400])
    elif t=='result': print('RESULT',d.get('subtype'),'turns',d.get('num_turns'),'cost',round(d.get('total_cost_usd',0),4),str(d.get('result'))[:300].replace('\n',' '))
    elif t!='stream_event': print('OTHER',t,json.dumps(d,ensure_ascii=False)[:300])
