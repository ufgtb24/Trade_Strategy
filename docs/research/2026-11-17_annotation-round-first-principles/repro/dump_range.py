"""一次性：按 jsonl 行号区间打印 assistant 文字与 user 文字（不含工具输出），便于核对上下文。
用法: dump_range.py <jsonl> <起行> <止行> [maxchars]"""
import json, sys
path, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
mx = int(sys.argv[4]) if len(sys.argv) > 4 else 3000
for i, line in enumerate(open(path, encoding='utf-8'), 1):
    if i < a: continue
    if i > b: break
    try: d = json.loads(line)
    except Exception: continue
    t = d.get('type')
    if t not in ('user', 'assistant'): continue
    c = d.get('message', {}).get('content')
    parts = c if isinstance(c, list) else [{'type': 'text', 'text': c}] if isinstance(c, str) else []
    for p in parts:
        if not isinstance(p, dict): continue
        if p.get('type') == 'text' and p.get('text', '').strip():
            print(f"[L{i} {t} {d.get('timestamp','')}] {p['text'][:mx]}")
            print('......')
        elif p.get('type') == 'tool_use' and t == 'assistant':
            inp = json.dumps(p.get('input'), ensure_ascii=False)
            print(f"[L{i} TOOL {p.get('name')}] {inp[:400]}")
