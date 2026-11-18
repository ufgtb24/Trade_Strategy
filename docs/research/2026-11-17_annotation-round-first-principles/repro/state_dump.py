"""一次性只读：经 read_annotations 读 new_step 的样本、反馈、定义；对比两轮定格时（as_of）与现在。"""
import json
from collections import Counter
from path2_web.config import load_config
from path2_web.annotation.store import read_annotations
cfg = load_config()
def show(as_of, tag):
    r = read_annotations(cfg, as_of=as_of)
    st = r['state']
    print('=====', tag, 'machines', r.get('machines'))
    for p in st['patterns']:
        if p['name'] == 'new_step':
            print('DEF:', (p.get('definition') or '')[:2000])
    sm = []; fb = []
    for ch in st['charts']:
        for s in ch.get('samples', []):
            if s.get('pattern') == 'new_step':
                sm.append((ch['symbol'], s['date'], s['judgment'], s['id'], (s.get('note') or '')[:40]))
        for f in ch.get('feedback', []) or []:
            if f.get('pattern') == 'new_step':
                fb.append((f['id'], ch['symbol'], f['start'], f['end'], f['target'], f.get('nodes'), f.get('issue'), (f.get('note') or '')[:60], bool(f.get('reference'))))
    print('samples', len(sm), Counter(x[2] for x in sm))
    for x in sm: print('  S', x)
    print('feedback', len(fb))
    for x in fb: print('  F', x)
snap_r1 = json.load(open('outputs/annotation_rounds/new_step/2026-11-16-1.json'))['snapshot']
show(snap_r1['seen'], 'R1/R2 定格（seen 相同）')
show(None, 'NOW')
