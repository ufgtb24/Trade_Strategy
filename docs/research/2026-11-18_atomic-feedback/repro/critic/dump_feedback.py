"""一次性只读脚本（critic 用）：经 read_annotations 读当前标注，列出全部反馈（charts[].feedback）与带 note 的样本。
不写任何文件。从仓库根运行：uv run python docs/research/2026-11-18_atomic-feedback/repro/critic/dump_feedback.py
"""
import collections
import yaml
from path2_web.annotation.store import read_annotations

cfg = yaml.safe_load(open('configs/path2_web.yaml'))
st = read_annotations(cfg)['state']
places = [(ch['symbol'], f) for ch in st['charts'] for f in (ch.get('feedback') or [])]
print('处数(反馈条数):', len(places))
notes = collections.Counter(f['note'] for _, f in places)
print('不同的 note 份数:', len(notes))
issues = collections.Counter(f.get('issue') for _, f in places)
print('issue 分布(None=没共享):', dict(issues))
nn = collections.Counter(len(f.get('nodes') or []) for _, f in places)
print('点出的 node 个数分布(处):', dict(nn))
multi_span = [(s, f['id'], f['reference']['spans']) for s, f in places
              if f.get('reference') and len(f['reference']['spans']) > 1]
print('存了多段基准 event 起止的处:', multi_span)
for s, f in places:
    print('==', s, f['id'], f['target'], f['start'], '->', f['end'], 'nodes=', f.get('nodes'),
          'issue=', f.get('issue'), 'ref=', f.get('reference'))
    print(f['note'])
print('\n带 note 的样本:')
for ch in st['charts']:
    for smp in ch.get('samples', []):
        if smp.get('note'):
            print(ch['symbol'], smp['date'], smp['judgment'], '|', smp['note'])
