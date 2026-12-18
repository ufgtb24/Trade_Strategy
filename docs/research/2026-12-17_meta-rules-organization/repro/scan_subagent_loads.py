#!/usr/bin/env python3
"""只读扫描 ~/.claude/projects/*/<会话>/subagents/ 下的子代理转录，按代理类型汇总「开局加载了哪些说明文件」。

证据来源：转录里的 attachment 记录——
  instructions   开局常驻的说明文件清单（path / type: User|Project|Local|AutoMem|Managed）
  nested_memory  运行中按需加载的说明文件（带 paths: 的规则、子目录 CLAUDE.md）
  skill_listing  skill 清单
  environment    工作目录、是否 worktree
用法：python3 scan_subagent_loads.py [--since YYYY-MM-DD] [--detail]
不写任何文件，只打印。
"""
import json, glob, os, sys, collections, datetime

since = None
detail = '--detail' in sys.argv
if '--since' in sys.argv:
    since = datetime.datetime.fromisoformat(sys.argv[sys.argv.index('--since') + 1]).timestamp()

root = os.path.expanduser('~/.claude/projects')
rows = []
for meta in glob.glob(f'{root}/*/*/subagents/*.meta.json'):
    jl = meta[:-len('.meta.json')] + '.jsonl'
    if not os.path.exists(jl):
        continue
    if since and os.path.getmtime(jl) < since:
        continue
    try:
        m = json.load(open(meta))
    except Exception:
        continue
    instr, nested, skl, env, first_user = None, [], False, None, None
    for line in open(jl, errors='replace'):
        try:
            o = json.loads(line)
        except Exception:
            continue
        if o.get('type') == 'attachment':
            a = o.get('attachment', {})
            t = a.get('type')
            if t == 'instructions' and instr is None:
                instr = [(f.get('path'), f.get('type')) for f in a.get('files', [])]
            elif t == 'nested_memory':
                nested.append(a.get('path'))
            elif t == 'skill_listing':
                skl = True
            elif t == 'environment' and env is None:
                env = a.get('snapshot', {})
    kind = m.get('taskKind') or ('fork' if m.get('isFork') else 'subagent')
    rows.append(dict(project=meta.split('/')[-4], agentType=m.get('agentType'), kind=kind,
                     desc=(m.get('description') or '')[:40], instr=instr, nested=nested, skl=skl,
                     cwd=(env or {}).get('workingDirectory'), isWorktree=(env or {}).get('isWorktree')))

def summarize(r):
    if r['instr'] is None:
        return 'NO_INSTRUCTIONS_ATTACHMENT'
    types = collections.Counter(t for _, t in r['instr'])
    has_user_md = any(p and p.endswith('/.claude/CLAUDE.md') and t == 'User' for p, t in r['instr'])
    has_proj_md = any(t == 'Project' and p and p.endswith('CLAUDE.md') for p, t in r['instr'])
    return f"userMD={int(has_user_md)} projMD={int(has_proj_md)} AutoMem={types.get('AutoMem',0)} User={types.get('User',0)} Project={types.get('Project',0)}"

agg = collections.defaultdict(collections.Counter)
for r in rows:
    agg[(r['agentType'], r['kind'])][summarize(r) + f" skill_listing={int(r['skl'])}"] += 1
for k in sorted(agg, key=lambda x: (str(x[0]), str(x[1]))):
    print(k)
    for s, n in agg[k].most_common():
        print(f'    {n:4d}  {s}')
if detail:
    for r in rows:
        ins = r['instr']
        proj = '-' if ins is None else ','.join(os.path.basename(p) for p, t in ins if t == 'Project') or 'none'
        print(f"{r['project'][:40]:40s} {str(r['agentType'])[:22]:22s} {r['kind'][:12]:12s} proj=[{proj}] cwd={r['cwd']} wt={r['isWorktree']} nested={[os.path.basename(x or '') for x in r['nested']][:6]}")
