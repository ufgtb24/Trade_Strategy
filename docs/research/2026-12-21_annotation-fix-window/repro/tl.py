"""按时间线打印一份对话记录:谁、类型、正文截断。用法 tl.py <jsonl> [从第几行]"""
import json,sys
for n,l in enumerate(open(sys.argv[1],encoding='utf-8'),1):
    if n<=int(sys.argv[2] if len(sys.argv)>2 else 0): continue
    d=json.loads(l); t=d.get('type'); ts=(d.get('timestamp') or '')[11:23]
    if t in('user','assistant'):
        c=d['message']['content']; o=d.get('origin'); 
        for b in ([{'type':'text','text':c}] if isinstance(c,str) else c):
            k=b['type']; x=b.get('text') or b.get('thinking') or json.dumps(b.get('input') or b.get('content') or '',ensure_ascii=False)
            if k=='thinking': continue
            print(n,ts,t,k,b.get('name',''),(json.dumps(o,ensure_ascii=False) if o else ''),('META' if d.get('isMeta') else ''),'|',x[:int(sys.argv[3]) if len(sys.argv)>3 else 500].replace('\n','⏎'))
    elif t in('queue-operation','system'): print(n,ts,t,d.get('operation') or d.get('subtype'),'|',str(d.get('content'))[:300].replace('\n','⏎'))
