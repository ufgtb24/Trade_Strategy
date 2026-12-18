"""数各项目会话转录里真实发出的工具调用（只读 ~/.claude/projects）。
解析每行 jsonl 的 tool_use：Bash 命令按正则计数（跳过本身在扫描转录的命令），工具名按子串计数。
剔除本次 agent team 的转录目录（EXCLUDE），避免把盘点自己的命令算进去。
输出：每项（调用次数，出现在几份转录里）。
用法：cd ~/.claude/projects && python3 count_tool_calls.py
"""
import os, glob, re, json

EXCLUDE = 'a36e16b3-ef85-4cb1-aab3-9509a6241f9a'
PROJECTS = ['-home-yu-PycharmProjects-Trade-Strategy', '-home-yu-Projects2023-ShapeFormer',
            '-home-yu-PycharmProjects-Tiger', '-home-yu-Projects2023-ulab-ai-bracket-removal-lite']
CMD = {'run_suite': r'run_suite\.py', 'select_tests': r'select_tests\.py', 'worktree_prep': r'worktree_prep\.sh',
       'only-gpu': r'--only-gpu', 'PT_TICKET': r'PT_TICKET=', 'capped/slice': r'capped\.sh|claude-work\.slice|systemd-run'}
TOOL = {'pw_screenshot': 'browser_take_screenshot', 'pw_navigate': 'browser_navigate'}

for p in PROJECTS:
    files = [f for f in glob.glob(os.path.join('.', p, '**', '*.jsonl'), recursive=True) if EXCLUDE not in f]
    cmd = {k: [0, set()] for k in CMD}
    tc = {k: [0, set()] for k in TOOL}
    for f in files:
        for line in open(f, encoding='utf-8', errors='ignore'):
            if '"tool_use"' not in line:
                continue
            try:
                r = json.loads(line)
            except Exception:
                continue
            for b in (r.get('message') or {}).get('content') or []:
                if not isinstance(b, dict) or b.get('type') != 'tool_use':
                    continue
                n = b.get('name', '')
                for k, v in TOOL.items():
                    if v in n:
                        tc[k][0] += 1; tc[k][1].add(f)
                if n == 'Bash':
                    c = (b.get('input') or {}).get('command', '')
                    if 'projects' in c and 'jsonl' in c:
                        continue
                    for k, v in CMD.items():
                        if re.search(v, c):
                            cmd[k][0] += 1; cmd[k][1].add(f)
    print(p, 'files', len(files),
          {k: (v[0], len(v[1])) for k, v in cmd.items()},
          {k: (v[0], len(v[1])) for k, v in tc.items()})
