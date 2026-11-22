"""票 07：JZ 阶跃按 app 的切法（01-04→01-11）和用户原话（01-05→01-13）各数根数与放量根数，
口径照第 3 轮会话量法：放量 = 当天量 > 旧平台（2022-12-12～2023-01-03，look.py 显示的 old_plat）平均量的 2 倍。"""
import pandas as pd
df = pd.read_pickle('datasets/pkls/JZ.pkl')
old = df.loc['2022-12-12':'2023-01-03', 'volume'].mean()
for name, a, b in [('app', '2023-01-04', '2023-01-11'), ('用户原话', '2023-01-05', '2023-01-13')]:
    seg = df.loc[a:b]
    print(f'{name} {a}→{b}: {len(seg)} 根，放量 {(seg.volume > 2 * old).sum()} 根（旧平台均量 {old:.0f}）')
