#!/usr/bin/env python3
"""只读：子代理开局拿到的常驻说明（两级 CLAUDE.md、不带 paths: 的规则）是父会话的快照，还是磁盘现状。
做法：对 ~/.claude/projects/-home-yu-*/ 下每个父会话转录，取它每次的 instructions 附件（时间, 各文件内容哈希）；
对它的每个子代理，取子代理开局 instructions 附件，与父会话在子代理启动前最近一次显示的版本比；不一致时再看是否等于父会话下一次显示的版本、
两者之间有没有 compact 边界。另对本项目项目 CLAUDE.md 统计「父会话加载后、子代理启动前 git 有提交改动」的强例。
用法：python3 scan_snapshot_inheritance.py
"""
import json, glob, os, hashlib, subprocess, datetime, collections

def t(s): return datetime.datetime.fromisoformat(s.replace('Z', '+00:00')).timestamp()

def seq(path):
    out, comp = [], []
    for line in open(path, errors='replace'):
        try: o = json.loads(line)
        except Exception: continue
        if o.get('type') == 'system' and o.get('subtype') == 'compact_boundary' and o.get('timestamp'):
            comp.append(t(o['timestamp']))
        if o.get('type') == 'attachment' and o['attachment'].get('type') == 'instructions' and o.get('timestamp'):
            u = tuple(sorted((f['path'], hashlib.md5(f['content'].encode()).hexdigest()[:8])
                             for f in o['attachment']['files'] if f['type'] in ('User', 'Project')))
            out.append((t(o['timestamp']), u))
    return out, comp

root = os.path.expanduser('~/.claude/projects')
repo = '/home/yu/PycharmProjects/Trade_Strategy'
commits = [int(l.split()[0]) for l in subprocess.run(['git', '-C', repo, 'log', '--format=%ct', '--', 'CLAUDE.md'],
                                                       capture_output=True, text=True).stdout.split() if l.strip()]
res = collections.Counter(); strong = 0
for parent in glob.glob(f'{root}/-home-yu-*/*.jsonl'):
    subs = glob.glob(parent[:-6] + '/subagents/agent-*.jsonl')
    if not subs: continue
    pseq, pcomp = seq(parent)
    if not pseq: continue
    for s in subs:
        ss, _ = seq(s)
        if not ss: continue
        st, sh = ss[0]; prior = [x for x in pseq if x[0] <= st + 1]
        if not prior: continue
        if sh == prior[-1][1]:
            res['等于父会话最近一次加载的版本'] += 1
            if '/-home-yu-PycharmProjects-Trade-Strategy/' in parent and any(prior[-1][0] < c < st for c in commits):
                strong += 1
            continue
        nxt = [x for x in pseq if x[0] > st]
        comp = any(prior[-1][0] < c < st for c in pcomp)
        res[('不等', '之间有 compact' if comp else '之间无 compact', '等于父会话下一次显示的版本' if nxt and nxt[0][1] == sh else '也不等于下一次')] += 1
for k, v in res.items(): print(v, k)
print('其中本项目、父会话加载后 CLAUDE.md 有提交改动、子代理仍拿旧版（强例）:', strong)
