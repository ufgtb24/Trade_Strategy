"""样机（只读）：从一段标注对话的记录里捞「会话说过是工具的毛病 / 答应过要修 / 用 ❓ 问过，之后没有记进清单」的话。
用法 unlisted.py <对话记录> [起始时刻 UTC ISO]。文件里连他回退掉的也在，所以不怕回退。"""
import json,re,sys
PAT=re.compile(r'❓|工具的毛病|(这个|那个)毛病|回「好」，?我就[^。]{0,24}|我就(修|一起改|删掉)')
since=sys.argv[2] if len(sys.argv)>2 else ''
seen=set(); n=0
for i,l in enumerate(open(sys.argv[1]),1):
    o=json.loads(l)
    if o.get('type')!='assistant' or o.get('timestamp','')<since: continue
    blocks=o['message'].get('content',[])
    for b in blocks:
        if b.get('type')!='text': continue
        for s in b['text'].split('\n'):
            if PAT.search(s) and (i,s) not in seen:
                seen.add((i,s)); n+=1; print(i,o['timestamp'][5:16],s.strip()[:150])
print('共',n,'行')
