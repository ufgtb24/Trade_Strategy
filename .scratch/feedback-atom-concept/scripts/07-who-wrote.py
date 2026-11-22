"""票 07：查 new_step 第 3 轮（2026-11-19-1）的处理清单、报告、账本各由哪个会话在何时写入。
只读 ~/.claude/projects 下的会话记录，输出写入/编辑这几个文件的工具调用（会话、时间、工具、文件）。"""
import json, glob, os, sys
targets = sys.argv[1:] or ['2026-11-19-1.plan.md', '2026-11-19-1.report.md', '2026-11-19-1.after.md']
d = os.path.expanduser('~/.claude/projects/-home-yu-PycharmProjects-Trade-Strategy')
for f in glob.glob(d + '/*.jsonl'):
    sid = os.path.basename(f)[:8]
    for line in open(f, errors='ignore'):
        if not any(t in line for t in targets):
            continue
        try:
            o = json.loads(line)
        except Exception:
            continue
        msg = o.get('message') or {}
        if o.get('type') != 'assistant':
            continue
        for c in msg.get('content') or []:
            if not isinstance(c, dict) or c.get('type') != 'tool_use':
                continue
            inp = c.get('input') or {}
            s = json.dumps(inp, ensure_ascii=False)
            hit = [t for t in targets if t in s]
            if not hit:
                continue
            name = c.get('name')
            if name in ('Write', 'Edit', 'MultiEdit') or (name == 'Bash' and any(k in inp.get('command', '') for k in ('>', 'write', 'tee', 'sed -i'))):
                print(sid, o.get('timestamp'), name, hit, (inp.get('file_path') or inp.get('command', ''))[:160].replace('\n', ' '))
