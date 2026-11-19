"""只读：底部平稳（w-pc-8）的框被哪些样本收为成员框；new_step 正样本里有几张收了底部平稳。"""
import yaml
from path2_web.annotation.store import read_annotations
cfg = yaml.safe_load(open('configs/path2_web.yaml'))
st = read_annotations(cfg)['state']
box_feat = {}
for c in st['charts']:
    for b in c.get('boxes', []):
        box_feat[b['id']] = (c['symbol'], b['feature'], b['start'], b['end'], b.get('attrs'))
pos = 0; with_bottom = 0
for c in st['charts']:
    for s in c.get('samples', []):
        feats = [box_feat[m][1] for m in s.get('members', []) if m in box_feat]
        if s['pattern'] == 'new_step' and s['judgment'] == 'pos':
            pos += 1
            if 'w-pc-8' in feats: with_bottom += 1
        print(c['symbol'], s['id'], s['date'], s['pattern'], s['judgment'], feats)
print('new_step 正样本', pos, '其中收了底部平稳框的', with_bottom)
