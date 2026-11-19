"""只读：所有反馈与样本 note 的原文（带股票、范围、nodes、issue），以及 issue 原文。"""
import yaml, json
from path2_web.annotation.store import read_annotations
cfg = yaml.safe_load(open('configs/path2_web.yaml'))
st = read_annotations(cfg)['state']
print('top-level keys again:', list(st.keys()))
for c in st['charts']:
    for f in c.get('feedback', []):
        print('F', c['symbol'], f['id'], f['start'], f['end'], 'nodes=', f.get('nodes'), 'issue=', f.get('issue'), '\n   note=', repr(f.get('note')))
    for s in c.get('samples', []):
        if s.get('note'):
            print('S', c['symbol'], s['id'], s['date'], s['judgment'], repr(s['note']))
