"""汇总 skill_mechanics_probe.sh 的各臂：init 里的 skill 名单、Skill 工具调用与返回、最终回答、加载过的规则。
用法：python3 summarize_probe.py <输出目录>/logs"""
import json, sys, glob, os
d = sys.argv[1]
WATCH = ('s-', 'c-', 'zp', 'zpack', 'env-note-keeper', 'agent-team')
for f in sorted(glob.glob(f"{d}/*.jsonl")):
    if f.endswith('.instr.jsonl'):
        continue
    arm = os.path.basename(f)[:-6]
    print(f"\n==================== {arm}")
    for line in open(f):
        try:
            o = json.loads(line)
        except Exception:
            continue
        t = o.get('type')
        if t == 'system' and o.get('subtype') == 'init':
            names = [x if isinstance(x, str) else x.get('name') for x in o.get('skills', [])]
            print('init.skills:', [n for n in names if n and n.startswith(WATCH)])
            print('init.plugins:', [p.get('source') for p in o.get('plugins', []) if 'builtin' not in p.get('source', '')])
        elif t == 'assistant':
            for c in o['message'].get('content', []):
                if c.get('type') == 'tool_use':
                    print('TOOL_USE', c['name'], json.dumps(c.get('input'), ensure_ascii=False)[:200])
        elif t == 'user':
            m = o.get('message', {})
            cont = m.get('content')
            if isinstance(cont, list):
                for c in cont:
                    if c.get('type') == 'tool_result':
                        txt = c.get('content')
                        if isinstance(txt, list):
                            txt = ' '.join(x.get('text', '') for x in txt if isinstance(x, dict))
                        print('TOOL_RESULT', ('ERR ' if c.get('is_error') else ''), str(txt)[:300].replace('\n', ' | '))
                    elif c.get('type') == 'text' and ('MARK_' in c.get('text', '') or 'SENT_' in c.get('text', '')):
                        print('USER_TEXT(skill body?)', c['text'][:300].replace('\n', ' | '))
            elif isinstance(cont, str) and ('MARK_' in cont):
                print('USER_STR', cont[:300].replace('\n', ' | '))
        elif t == 'result':
            print('RESULT:', (o.get('result') or '')[:900].replace('\n', ' | '))
    inst = f"{d}/{arm}.instr.jsonl"
    if os.path.exists(inst):
        files = []
        for line in open(inst):
            line = line.strip()
            if line:
                try:
                    o = json.loads(line); files.append(os.path.basename(o.get('file_path', '')) + ':' + o.get('load_reason', ''))
                except Exception:
                    pass
        print('instr:', files)
