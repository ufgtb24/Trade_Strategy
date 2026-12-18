#!/usr/bin/env python3
"""汇总 delivery_probe.sh / compact_probe.sh 的钩子日志与模型自报。只读。
用法：python3 summarize_delivery.py <输出目录>
每臂打印：按需加载（文件 ← 触发文件所在位置，是否在子代理里）、开局加载的文件名、SessionStart/SubagentStart 次数、模型自报的 TOKENS 行；
B 组另外从 ~/.claude/projects/ 读子代理转录，列出子代理开局 instructions 附件与按需加载。
"""
import json, sys, os, glob, re

out = sys.argv[1]

def where(p, arm_dir):
    if not p:
        return '-'
    if '/proj-wt/' in p:
        return 'WT兄弟:' + p.split('/proj-wt/')[1]
    if '/.claude/worktrees/x/' in p:
        return 'WT仓库内:' + p.split('/.claude/worktrees/x/')[1]
    if '/proj/' in p:
        return '主:' + p.split('/proj/')[1]
    return p.replace(os.path.expanduser('~'), '~')

for log in sorted(glob.glob(f'{out}/logs/*.jsonl')):
    arm = os.path.basename(log)[:-6]
    starts, lazy, ss, sub = [], [], [], 0
    for line in open(log):
        line = line.strip()
        if not line:
            continue
        try:
            o = json.loads(line)
        except Exception:
            continue
        ev = o.get('hook_event_name')
        tag = '(子代理)' if o.get('agent_id') else ''
        if ev == 'InstructionsLoaded':
            fp = where(o.get('file_path'), arm)
            if o.get('load_reason') == 'session_start':
                starts.append(fp + tag)
            else:
                lazy.append(f"{fp}←{where(o.get('trigger_file_path'), arm)}[{o.get('load_reason')}]{tag}")
        elif ev == 'SessionStart':
            ss.append(o.get('source'))
        elif ev == 'SubagentStart':
            sub += 1
    ans = '无输出'
    f = f'{out}/logs/{arm}.out.json'
    sid = None
    if os.path.exists(f):
        try:
            d = json.load(open(f))
            sid = d.get('session_id')
            res = (d.get('result') or '').splitlines()
            ans = ([l.strip() for l in res if 'TOKENS:' in l] or ['无 TOKENS 行'])[-1]
        except Exception as e:
            ans = f'读不出: {e}'
    print(f'== {arm}')
    print(f'   开局加载: {sorted(set(starts))}')
    print(f'   按需加载: {lazy or "无"}')
    print(f'   SessionStart: {ss}  SubagentStart 次数: {sub}')
    print(f'   自报: {ans[:300]}')
    if sid and arm.startswith('B_'):
        for sj in glob.glob(os.path.expanduser(f'~/.claude/projects/*/{sid}/subagents/*.jsonl')):
            ins, nested = None, []
            for line in open(sj, errors='replace'):
                try:
                    o = json.loads(line)
                except Exception:
                    continue
                if o.get('type') == 'attachment':
                    a = o['attachment']
                    if a.get('type') == 'instructions' and ins is None:
                        ins = [os.path.basename(x['path']) + ':' + x['type'] for x in a['files']]
                    elif a.get('type') == 'nested_memory':
                        nested.append(os.path.basename(a['path']))
            print(f'   子代理转录 {os.path.basename(sj)}: 开局 {ins}; 按需 {nested or "无"}')
        print(f'   会话目录: {glob.glob(os.path.expanduser(f"~/.claude/projects/*/{sid}*"))}')
