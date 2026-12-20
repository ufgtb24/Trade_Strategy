import json,sys
# 打印一份会话记录的要点：时间、角色、文字/工具、用量
for l in open(sys.argv[1],encoding='utf-8'):
    try:e=json.loads(l)
    except: continue
    t=(e.get('timestamp') or '')[11:23]; ty=e.get('type'); m=e.get('message') or {}
    if ty=='assistant':
        u=m.get('usage') or {}
        s=f"in={u.get('input_tokens')} cr={u.get('cache_read_input_tokens')} cw={u.get('cache_creation_input_tokens')} out={u.get('output_tokens')}"
        for b in m.get('content',[]):
            if b['type']=='text': print(t,'助手:',b['text'][:600],'|',s)
            elif b['type']=='tool_use': print(t,'工具:',b['name'],json.dumps(b['input'],ensure_ascii=False)[:300],'|',s)
    elif ty=='user':
        c=m.get('content')
        if isinstance(c,str): print(t,'用户:',c[:500].replace('\n',' '),'meta' if e.get('isMeta') else '')
        else:
            for b in c or []:
                if b.get('type')=='text': print(t,'用户:',b['text'][:500].replace('\n',' '),'meta' if e.get('isMeta') else '')
                elif b.get('type')=='tool_result': print(t,'结果:',json.dumps(b.get('content'),ensure_ascii=False)[:260])
    elif ty in('system','attachment','queue-operation'):
        print(t,ty,e.get('subtype') or (e.get('attachment') or {}).get('type') or e.get('operation'),str(e.get('content') or '')[:200])
