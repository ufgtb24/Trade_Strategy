"""只读：列出 new_step 的全部反馈记录（经 read_annotations），供 evidence.md 盘点用。"""
import json
from path2_web.config import load_config
from path2_web.annotation.store import read_annotations
from path2_web.annotation import revision as rv

cfg = load_config()
st = read_annotations(cfg)['state']
samples, fbs = rv._pattern_objects(st, 'new_step')
for fid, fb in sorted(fbs.items(), key=lambda kv: (kv[1]['symbol'], kv[1]['start'])):
    print(json.dumps(fb, ensure_ascii=False))
