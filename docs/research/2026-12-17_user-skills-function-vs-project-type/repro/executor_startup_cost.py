"""每个实施票执行者开工的固定上下文成本（只读会话转录）。
对每份 agent-aticket-*.jsonl：取第一次 API 调用的输入总量（系统提示 + 工具 + 清单 + CLAUDE.md/规则 + 派发 prompt），
以及第一次发出认领锁（ticket_lock.py … acquire … claim）那次调用的输入总量（此时已读完 ticket-agent.md、tracker 入口、实施票规则、票与 spec）。
用法：python3 executor_startup_cost.py <项目转录目录>...
"""
import json, glob, os, sys, statistics
def tot(u): return u.get('input_tokens',0)+u.get('cache_creation_input_tokens',0)+u.get('cache_read_input_tokens',0)
for d in sys.argv[1:]:
    fs = glob.glob(os.path.join(d, '**', 'agent-aticket-*.jsonl'), recursive=True)
    base, claim = [], []
    for f in fs:
        first = None; cl = None
        for line in open(f, encoding='utf-8', errors='ignore'):
            try: r = json.loads(line)
            except Exception: continue
            m = r.get('message') or {}
            if r.get('type') != 'assistant' or not m.get('usage'): continue
            t = tot(m['usage'])
            if first is None: first = t
            for b in m.get('content') or []:
                if isinstance(b, dict) and b.get('type') == 'tool_use':
                    c = json.dumps(b.get('input'), ensure_ascii=False)
                    if 'acquire' in c and 'claim' in c and cl is None:
                        cl = t
            if cl is not None: break
        if first: base.append(first)
        if cl: claim.append(cl)
    print(os.path.basename(d.rstrip('/')), 'executors', len(fs), 'with-claim', len(claim))
    if base: print('  first-call input tokens: median', statistics.median(base), 'min', min(base), 'max', max(base))
    if claim: print('  at-claim input tokens:   median', statistics.median(claim), 'min', min(claim), 'max', max(claim))
