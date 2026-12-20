import json,sys,base64
f,no,out=sys.argv[1],int(sys.argv[2]),sys.argv[3]
for i,l in enumerate(open(f),1):
    if i==no:
        e=json.loads(l); k=0
        for b in e['message']['content']:
            if isinstance(b,dict) and b.get('type')=='image':
                k+=1; open(f'{out}_{k}.png','wb').write(base64.b64decode(b['source']['data'])); print(f'{out}_{k}.png')
        break
