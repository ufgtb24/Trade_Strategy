"""一次性只读：从会话最后一条记录沿 parentUuid 回溯出「活的分支」，列出其上 type=user 的文字消息（去掉队友消息、
压缩摘要、图片占位），并标出不在活分支上的用户消息（被用户回退重发掉的草稿）。
用法: live_user_msgs.py <jsonl> <输出路径>"""
import json, sys
path, out = sys.argv[1], sys.argv[2]
recs, order = {}, []
for i, line in enumerate(open(path, encoding='utf-8'), 1):
    try:
        d = json.loads(line)
    except Exception:
        continue
    if d.get('uuid'):
        recs[d['uuid']] = (i, d); order.append(d['uuid'])
def text_of(d):
    c = d.get('message', {}).get('content')
    if isinstance(c, str):
        return c
    if isinstance(c, list):
        ts = [x.get('text', '') for x in c if isinstance(x, dict) and x.get('type') == 'text']
        return '\n'.join(ts) if ts else None
    return None
def is_user_text(d):
    if d.get('type') != 'user' or d.get('isMeta'):
        return False
    t = text_of(d)
    if not t or t.startswith('[Image') or t.startswith('<teammate-message') or t.startswith('Another Claude session') \
       or t.startswith('<task-notification') or t.startswith('<local-command') or '<system-reminder>' in t[:40]:
        return False
    return True
# 活分支：从最后一条往回
live = set(); u = order[-1]
while u in recs:
    live.add(u); u = recs[u][1].get('parentUuid')
# 压缩边界：compact 之后的 parentUuid 可能断开，补上每段末尾回溯（logicalParentUuid）
for u0 in reversed(order):
    i, d = recs[u0]
    lp = d.get('logicalParentUuid')
    if u0 in live and lp in recs:
        v = lp
        while v in recs and v not in live:
            live.add(v); v = recs[v][1].get('parentUuid')
with open(out, 'w', encoding='utf-8') as f:
    for u0 in order:
        i, d = recs[u0]
        if not is_user_text(d):
            continue
        t = text_of(d)
        tag = 'LIVE' if u0 in live else 'DRAFT(被回退)'
        if 'This session is being continued' in t[:80]:
            t = '[压缩摘要，略]'
        f.write(f"L{i}\t{d.get('timestamp','')}\t{tag}\t{t}\n----\n")
print('done')
