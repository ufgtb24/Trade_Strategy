"""票 07：按第 3 轮定格时刻（as_of pc=321）和现在各读一遍 f-pc-107～110，比较原话、点出的 node、基准 event 起止有没有变。
只经 read_annotations 读标注。"""
import json, yaml
from path2_web.annotation.store import read_annotations
cfg = yaml.safe_load(open('configs/path2_web.yaml'))
IDS = ['f-pc-107', 'f-pc-108', 'f-pc-109', 'f-pc-110']
def grab(r):
    out = {}
    for c in r['state']['charts']:
        for f in c.get('feedback') or []:
            if f.get('id') in IDS:
                out[f['id']] = {'symbol': c.get('symbol'), **{k: f.get(k) for k in ('note', 'nodes', 'start', 'end', 'reference', 'target')}}
    return out
then, now = grab(read_annotations(cfg, as_of={'pc': 321})), grab(read_annotations(cfg))
for i in IDS:
    print(i, then[i]['symbol'], '原样未改' if then[i] == now.get(i) else f'改过：{json.dumps(now.get(i), ensure_ascii=False)}')
    print('  定格时:', json.dumps(then[i], ensure_ascii=False))
