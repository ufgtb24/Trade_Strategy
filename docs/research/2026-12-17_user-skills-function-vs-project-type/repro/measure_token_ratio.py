"""估算中文文档的 token/字 比例：在会话转录里找「读整份文件」的工具结果，
用前后两次 API 调用的输入总量之差减去上一次输出，近似得到该工具结果的 token 数。
只读 ~/.claude/projects 下的转录，不联网。用法：python3 measure_token_ratio.py <jsonl>...
"""
import json, sys, re

def total_in(u):
    return (u.get('input_tokens', 0) + u.get('cache_creation_input_tokens', 0)
            + u.get('cache_read_input_tokens', 0))

for path in sys.argv[1:]:
    rows = [json.loads(l) for l in open(path, encoding='utf-8') if l.strip()]
    # 依次收集：assistant(usage, id) 与 user(tool_result)
    seq = []
    for r in rows:
        m = r.get('message') or {}
        if r.get('type') == 'assistant' and m.get('usage'):
            seq.append(('a', m.get('id'), m['usage']))
        elif r.get('type') == 'user':
            c = m.get('content')
            if isinstance(c, list):
                for b in c:
                    if b.get('type') == 'tool_result':
                        cc = b.get('content')
                        if isinstance(cc, list):
                            cc = ''.join(x.get('text', '') for x in cc if isinstance(x, dict))
                        seq.append(('t', None, cc or ''))
    # 合并同一 message id 的多条 assistant 记录（流式分块），保留最后一条 usage
    calls = []  # (usage, results_after)
    for kind, mid, val in seq:
        if kind == 'a':
            if calls and calls[-1][0] == mid and not calls[-1][2]:
                calls[-1] = (mid, val, [])
            else:
                calls.append((mid, val, []))
        elif calls:
            calls[-1][2].append(val)
    for i in range(len(calls) - 1):
        mid, u, res = calls[i]
        if len(res) != 1:
            continue
        txt = res[0]
        if len(txt) < 4000:
            continue
        nxt = calls[i + 1][1]
        delta = total_in(nxt) - total_in(u) - u.get('output_tokens', 0)
        cjk = len(re.findall(r'[\u4e00-\u9fff\u3000-\u303f\uff00-\uffef]', txt))
        other = len(txt) - cjk
        head = txt[:60].replace('\n', ' ')
        print(f'{path.split("/")[-1][:30]}\tchars={len(txt)}\tcjk={cjk}\tother={other}\tdelta_tok={delta}\ttok/char={delta/len(txt):.2f}\t{head}')
