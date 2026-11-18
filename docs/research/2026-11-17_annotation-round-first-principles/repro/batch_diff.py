"""一次性只读：逐批重放 pc 298~305，列出每一批对 new_step 的样本、反馈、定义改了什么（只读 read_annotations）。"""
import json
from path2_web.config import load_config
from path2_web.annotation.store import read_annotations
cfg = load_config()
def snap(n):
    st = read_annotations(cfg, as_of={'pc': n})['state']
    d = {}
    for p in st['patterns']:
        if p['name'] == 'new_step':
            d['DEF'] = p.get('definition')
    for ch in st['charts']:
        for s in ch.get('samples', []):
            if s.get('pattern') == 'new_step':
                d[s['id']] = json.dumps(s, ensure_ascii=False, sort_keys=True)
        for f in ch.get('feedback', []) or []:
            if f.get('pattern') == 'new_step':
                d[f['id']] = json.dumps(f, ensure_ascii=False, sort_keys=True)
    feats = {f['id']: json.dumps(f, ensure_ascii=False, sort_keys=True) for f in st['features']}
    boxes = sum(len(ch.get('boxes', [])) for ch in st['charts'])
    return d, feats, boxes
prev = None
for n in range(296, 306):
    cur = snap(n)
    if prev is not None:
        d0, f0, b0 = prev; d1, f1, b1 = cur
        ch = [k for k in sorted(set(d0) | set(d1)) if d0.get(k) != d1.get(k)]
        fch = [k for k in sorted(set(f0) | set(f1)) if f0.get(k) != f1.get(k)]
        print(f'batch {n}: new_step 对象变化 {ch}  特征变化 {fch}  框数 {b0}->{b1}')
        for k in ch:
            a, b = d0.get(k), d1.get(k)
            if k == 'DEF':
                print('   DEF now:', (b or '')[-200:])
            else:
                ka = set(json.loads(a)) if a else set(); kb = set(json.loads(b)) if b else set()
                diffkeys = [x for x in kb | ka if (json.loads(a).get(x) if a else None) != (json.loads(b).get(x) if b else None)]
                print('   ', k, 'changed keys', diffkeys)
    prev = cur
