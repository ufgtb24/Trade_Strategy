import json, sys
path = sys.argv[1]
out = []
with open(path) as f:
    for i, line in enumerate(f, 1):
        try:
            d = json.loads(line)
        except Exception:
            continue
        t = d.get('type')
        ts = d.get('timestamp', '')[:19]
        msg = d.get('message') or {}
        content = msg.get('content')
        if isinstance(content, str):
            out.append(f"{i}\t{ts}\t{t}\tTEXT\t{content[:200]!r}")
            continue
        if not isinstance(content, list):
            continue
        for c in content:
            ct = c.get('type')
            if ct == 'text':
                out.append(f"{i}\t{ts}\t{t}\ttext\t{c['text'][:200]!r}")
            elif ct == 'tool_use':
                inp = c.get('input', {})
                s = inp.get('command') or inp.get('file_path') or inp.get('description') or json.dumps(inp, ensure_ascii=False)
                out.append(f"{i}\t{ts}\t{t}\ttool_use:{c.get('name')}\t{str(s)[:200]!r}")
            elif ct == 'tool_result':
                cc = c.get('content')
                if isinstance(cc, list):
                    cc = ' '.join(x.get('text', '') for x in cc if isinstance(x, dict))
                out.append(f"{i}\t{ts}\t{t}\tresult\t{str(cc)[:150]!r}")
print('\n'.join(out))
