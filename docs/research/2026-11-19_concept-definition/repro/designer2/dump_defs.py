"""只读：列出当前标注状态里的特征（词 + 定义）、pattern 定义，以及每个特征被框用了几次。"""
import yaml, json
from collections import Counter
from path2_web.annotation.store import read_annotations

cfg = yaml.safe_load(open('configs/path2_web.yaml'))
st = read_annotations(cfg)['state']
print('state keys:', list(st.keys()))
for k, v in st.items():
    if isinstance(v, dict):
        print(k, len(v))
    elif isinstance(v, list):
        print(k, 'list', len(v))

print(json.dumps(st['features'], ensure_ascii=False, indent=1))
print(json.dumps(st['patterns'], ensure_ascii=False, indent=1))
c = st['charts'][0]
print('chart keys:', list(c.keys()))
# 每个特征被框用的次数、反馈 note
use = Counter()
notes = []
for ch in st['charts']:
    for b in ch.get('boxes', []):
        for key in ('feature', 'features'):
            v = b.get(key)
            if isinstance(v, str): use[v] += 1
            elif isinstance(v, list):
                for x in v: use[x if isinstance(x, str) else x.get('feature')] += 1
        for a in b.get('attrs', []) or []:
            use[a if isinstance(a, str) else str(a)] += 1
print('feature use:', use)
