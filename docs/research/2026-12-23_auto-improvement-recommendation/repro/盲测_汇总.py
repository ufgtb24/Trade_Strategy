"""汇总盲测输出:每遍的推荐原文、用时、花费、读了哪些材料、有没有读到目录外面。用法:python3 盲测_汇总.py <输出目录>"""
import json, sys, glob, os, collections
for f in sorted(glob.glob(sys.argv[1] + '/*.jsonl')):
    r = None; tools = collections.Counter(); files = []; denied = 0; model = set()
    for l in open(f):
        d = json.loads(l)
        if d['type'] == 'assistant':
            model.add(d['message'].get('model'))
            for b in d['message']['content']:
                if b['type'] == 'tool_use':
                    tools[b['name']] += 1; i = b['input']; files.append(i.get('file_path') or i.get('path') or i.get('pattern') or '')
        if d['type'] == 'result': r = d
    top = collections.Counter('/'.join(x.split('/blind/')[-1].split('/')[1:3]) for x in files)
    print('=' * 20, os.path.basename(f)[:-6], model)
    if not r: print('没有结果'); continue
    u = r['usage']
    print(f"用时 {r['duration_ms']/1000:.0f}s 回合 {r['num_turns']} 花费 ${r['total_cost_usd']:.2f} 输出 {u['output_tokens']} 工具 {dict(tools)} 被拒 {len(r.get('permission_denials', []))} {r['subtype']}")
    print('读过', dict(top.most_common(14))); print(r['result'])
