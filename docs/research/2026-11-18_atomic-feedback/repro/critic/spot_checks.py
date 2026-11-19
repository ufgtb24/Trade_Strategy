"""一次性只读抽查（critic B 段）：经 read_annotations(as_of=...) 截取重放，核对 evidence 的几条历史计数；
再读训练段行情核对 GOVX、JZ 的阶跃 K 线。不写任何文件。从仓库根运行。"""
import pandas as pd
import yaml
from path2_web.annotation.store import read_annotations

cfg = yaml.safe_load(open('configs/path2_web.yaml'))
full = read_annotations(cfg)
print('machines:', full['machines'])


def fb_at(seq):
    st = read_annotations(cfg, as_of={'pc': seq})['state']
    return {f['id']: (ch['symbol'], f) for ch in st['charts'] for f in (ch.get('feedback') or [])}


# 1. JZ f-pc-108 的 nodes 在 309~312 的变化
for seq in (308, 309, 310, 311, 312):
    d = fb_at(seq)
    f = d.get('f-pc-108')
    print(seq, 'JZ', None if f is None else (f[1].get('nodes'), f[1]['note'][:30].replace('\n', '/')))

# 2. 第 2 轮定格(299)时有哪些反馈；306~314 新增了哪些
a = fb_at(299)
print('as_of 299 反馈:', sorted(a))
b = fb_at(314)
print('299 之后新增:', sorted(set(b) - set(a)))

# 3. i-pc-2 / i-pc-3 的来历：266~270、289
for seq in (266, 267, 269, 270, 288, 289):
    d = fb_at(seq)
    row = {k: (v[0], v[1].get('issue'), v[1]['note'][:18]) for k, v in d.items() if k in ('f-pc-93', 'f-pc-94', 'f-pc-95', 'f-pc-101', 'f-pc-104')}
    print(seq, row)

# 4. K 线
for sym, s, e in (('GOVX', '2022-07-20', '2022-08-05'), ('JZ', '2022-12-28', '2023-01-18')):
    df = pd.read_pickle(f'datasets/pkls_until_20251231/{sym}.pkl')
    df.index = pd.to_datetime(df.index)
    sub = df.loc[s:e]
    cols = [c for c in sub.columns if c.lower() in ('open', 'high', 'low', 'close', 'volume')]
    out = sub[cols].copy()
    out['chg%'] = (sub[[c for c in cols if c.lower() == 'close'][0]].pct_change() * 100).round(1)
    print(sym)
    print(out.to_string())
