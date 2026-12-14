import json, sys
path = sys.argv[1]
want = set(int(x) for x in sys.argv[2].split(','))
lim = int(sys.argv[3]) if len(sys.argv) > 3 else 4000
with open(path) as f:
    for i, line in enumerate(f, 1):
        if i not in want: continue
        d = json.loads(line)
        msg = d.get('message') or {}
        content = msg.get('content')
        print(f"===== line {i} {d.get('type')} {d.get('timestamp','')}")
        if isinstance(content, str):
            print(content[:lim]); continue
        for c in content or []:
            ct = c.get('type')
            if ct == 'text': print('[text]', c['text'][:lim])
            elif ct == 'tool_use': print('[tool_use]', c.get('name'), json.dumps(c.get('input'), ensure_ascii=False)[:lim])
            elif ct == 'tool_result':
                cc = c.get('content')
                if isinstance(cc, list): cc = ' '.join(x.get('text','') for x in cc if isinstance(x, dict))
                print('[result]', str(cc)[:lim])
