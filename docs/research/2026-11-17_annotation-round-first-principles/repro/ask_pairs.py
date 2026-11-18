"""一次性：抽出会话里 AskUserQuestion 的题目与用户回答（tool_result），带 jsonl 行号。"""
import json, sys
path = sys.argv[1]
asks = {}
for i, line in enumerate(open(path, encoding='utf-8'), 1):
    try:
        d = json.loads(line)
    except Exception:
        continue
    m = d.get('message', {})
    c = m.get('content')
    if not isinstance(c, list):
        continue
    for part in c:
        if not isinstance(part, dict):
            continue
        if part.get('type') == 'tool_use' and part.get('name') == 'AskUserQuestion':
            asks[part['id']] = (i, d.get('timestamp'), part.get('input'))
        if part.get('type') == 'tool_result' and part.get('tool_use_id') in asks:
            li, ts, inp = asks[part['tool_use_id']]
            print(f"=== ASK L{li} {ts}")
            for q in inp.get('questions', []):
                print('Q:', q.get('question', '')[:1200])
                for o in q.get('options', []):
                    print('   -', o.get('label'), '|', (o.get('description') or '')[:300])
            rc = part.get('content')
            if isinstance(rc, list):
                rc = ' '.join(x.get('text', '') for x in rc if isinstance(x, dict))
            print(f"--- RESULT L{i} {d.get('timestamp')}:", str(rc)[:2000])
            print()
