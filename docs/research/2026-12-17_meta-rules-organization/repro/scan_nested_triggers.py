#!/usr/bin/env python3
"""只读扫描子代理转录：每次按需加载说明文件（nested_memory）之前最近一次工具调用读的是哪个路径。
用于看在兄弟 worktree 里干活的执行者（cwd 在主目录）有没有因为读 worktree 里的文件而加载到带 paths: 的规则。
用法：python3 scan_nested_triggers.py <agentType 正则> [项目目录名子串]
"""
import json, glob, os, sys, re, collections
pat = re.compile(sys.argv[1])
projsub = sys.argv[2] if len(sys.argv) > 2 else ''
root = os.path.expanduser('~/.claude/projects')
loads = collections.Counter()
reads_outside = collections.Counter()
n_agents = 0
for meta in glob.glob(f'{root}/*{projsub}*/*/subagents/*.meta.json'):
    m = json.load(open(meta))
    if not pat.search(str(m.get('agentType'))):
        continue
    n_agents += 1
    cwd = None
    last = None
    for line in open(meta[:-10] + '.jsonl', errors='replace'):
        try:
            o = json.loads(line)
        except Exception:
            continue
        if o.get('type') == 'attachment':
            a = o['attachment']
            if a.get('type') == 'environment' and cwd is None:
                cwd = a['snapshot'].get('workingDirectory')
            if a.get('type') == 'nested_memory':
                loads[(os.path.basename(a['path']), 'user' if '/.claude/rules/' in a['path'] and a['path'].startswith(os.path.expanduser('~/.claude')) else 'proj', str(last)[:90])] += 1
        if o.get('type') == 'assistant':
            for c in o.get('message', {}).get('content', []) or []:
                if isinstance(c, dict) and c.get('type') == 'tool_use':
                    inp = c.get('input', {})
                    tgt = inp.get('file_path') or inp.get('command') or ''
                    last = (c.get('name'), tgt)
                    if c.get('name') in ('Read', 'Edit', 'Write') and cwd and tgt and not tgt.startswith(cwd + '/'):
                        reads_outside[os.path.dirname(tgt).split('/')[4] if tgt.count('/') > 4 else tgt] += 1
print('agents:', n_agents)
print('== 按需加载（文件, 层级, 之前最近一次工具调用）')
for k, v in loads.most_common(40):
    print(v, k)
print('== Read/Edit/Write 在 cwd 之外的目标（按第 5 段路径聚合）')
for k, v in reads_outside.most_common(15):
    print(v, k)
