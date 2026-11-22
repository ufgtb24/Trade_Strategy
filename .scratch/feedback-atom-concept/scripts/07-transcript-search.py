"""票 07：在第 3 轮 annotation-round 会话（cfa5dfbd，2026-11-19）的记录里，找 JZ 附近提到 01-05 / 01-12 / 01-13 的地方，
判断那一轮有没有注意到用户写的阶跃（01-05→01-13）和 app 的切法（01-04→01-11）不同。查正文、思考、工具调用参数。"""
import json, os, re
f = os.path.expanduser('~/.claude/projects/-home-yu-PycharmProjects-Trade-Strategy/cfa5dfbd-b84d-4f8f-abf8-59942e5edccc.jsonl')
pat = re.compile(r'01-1[23]|01-05')
for line in open(f, errors='ignore'):
    try:
        o = json.loads(line)
    except Exception:
        continue
    if o.get('type') != 'assistant' or not o.get('timestamp', '').startswith('2026-11-19'):
        continue
    for c in o['message'].get('content') or []:
        t = c.get('text') or c.get('thinking') or (json.dumps(c.get('input'), ensure_ascii=False) if c.get('type') == 'tool_use' else '')
        for m in re.finditer('JZ', t or ''):
            seg = t[max(0, m.start() - 150):m.start() + 250]
            if pat.search(seg):
                print(o['timestamp'], c.get('type'), '|', seg.replace('\n', ' '), '\n')
