"""只读：底部平稳、触底放量等特征落在哪些股票、哪些框上，这些框是不是正样本的成员框；以及反馈 note 原文。"""
import yaml, json
from path2_web.annotation.store import read_annotations
cfg = yaml.safe_load(open('configs/path2_web.yaml'))
st = read_annotations(cfg)['state']
ch = st['charts'][0]
print('box keys:', list(ch['boxes'][0].keys()) if ch['boxes'] else None)
print('sample keys:', list(ch['samples'][0].keys()) if ch['samples'] else None)
fb = next((c['feedback'] for c in st['charts'] if c['feedback']), None)
print('feedback keys:', list(fb[0].keys()) if fb else None)
for c in st['charts']:
    for b in c['boxes']:
        print(c['symbol'], json.dumps(b, ensure_ascii=False))
