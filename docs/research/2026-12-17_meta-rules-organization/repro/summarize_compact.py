#!/usr/bin/env python3
"""汇总 compact_probe.sh：钩子事件时间线、每步自报、转录里 compact 边界之后的附件。只读。
用法：python3 summarize_compact.py <输出目录>
"""
import json, sys, os, glob

out = sys.argv[1]
for c in ('nocompact', 'compact'):
    log = f'{out}/logs/{c}.jsonl'
    if not os.path.exists(log):
        continue
    print(f'==================== {c}')
    for line in open(log):
        line = line.strip()
        if not line:
            continue
        try:
            o = json.loads(line)
        except Exception:
            continue
        ev = o.get('hook_event_name')
        if ev == 'STEP':
            print(f'  --- {o["step"]}')
        elif ev == 'InstructionsLoaded':
            fp = (o.get('file_path') or '').replace(os.path.expanduser('~'), '~').split('/proj/')[-1]
            tr = (o.get('trigger_file_path') or '').split('/proj/')[-1]
            print(f'  IL {o.get("load_reason"):16s} {fp}' + (f' ← {tr}' if tr else ''))
        elif ev == 'SessionStart':
            print(f'  SessionStart source={o.get("source")}')
        elif ev == 'PostToolUse':
            print(f'  PostToolUse {o.get("tool_name")}')
    for step in ('s3', 's4'):
        f = f'{out}/logs/{c}.{step}.json'
        try:
            res = json.load(open(f)).get('result') or ''
        except Exception as e:
            res = f'读不出: {e}'
        lines = [l.strip() for l in res.splitlines() if l.strip().startswith(('TOKENS:', 'FILES:'))]
        print(f'  自报 {step}: {lines or res[:300]}')
    sid = open(f'{out}/logs/{c}.sid').read().strip()
    tr = glob.glob(os.path.expanduser(f'~/.claude/projects/*/{sid}.jsonl'))
    if not tr:
        print('  无转录'); continue
    print(f'  转录: {tr[0]}')
    after = False
    for line in open(tr[0], errors='replace'):
        try:
            o = json.loads(line)
        except Exception:
            continue
        if o.get('type') == 'system' and 'compact' in str(o.get('subtype', '')):
            after = True
            print(f'  [compact 边界] subtype={o.get("subtype")} meta={str(o.get("compactMetadata", ""))[:120]}')
            continue
        if o.get('isCompactSummary'):
            msg = o.get('message', {}).get('content')
            txt = msg if isinstance(msg, str) else json.dumps(msg, ensure_ascii=False)
            toks = sorted(set(w.strip('`*.,，。:：()（）"\'') for w in txt.split() if '_TOKEN' in w))
            print(f'  [摘要] 长度 {len(txt)}，摘要里出现的标识符 {toks}')
            continue
        if after and o.get('type') == 'attachment':
            a = o['attachment']; t = a.get('type')
            if t == 'instructions':
                print(f'  边界后 instructions: {[os.path.basename(x["path"]) for x in a["files"]]}')
            elif t == 'nested_memory':
                print(f'  边界后 nested_memory: {a.get("path", "").split("/proj/")[-1].replace(os.path.expanduser("~"), "~")}')
            elif t in ('hook_additional_context',):
                print(f'  边界后 hook 注入: {a.get("content")}')
            elif t in ('skill_listing', 'environment', 'date', 'model', 'deferred_tools_delta', 'session_context', 'credential_org', 'advisor_tool', 'prompt_snapshot', 'hook_success', 'command_permissions', 'agent_listing_delta', 'mcp_instructions_delta', 'output_style'):
                pass
            else:
                print(f'  边界后附件 {t}: {json.dumps(a, ensure_ascii=False)[:260]}')
    print(f'  会话目录: {glob.glob(os.path.expanduser(f"~/.claude/projects/*/{sid}*"))}')
