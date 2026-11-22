"""票 01 第 3 步：照清单第 1、2 种，在各处拉升之后、截到当天量「吃掉拉升涨幅的比例」（只读）。

比例（对数）= (ln 峰值收盘 - ln 当日收盘) / (ln 峰值收盘 - ln 拉升起点前一天收盘)，峰值取拉升起点到该日的最高收盘；另列按价格直线算的比例 (峰值收盘 - 当日收盘) / (峰值收盘 - 起点前一天收盘)。
第 1 种看峰值后 10 个交易日内的最大比例（「几天之内」= 10 天，待验证）；第 2 种看当天的比例与峰值离当天几天。
同时量到当天后 15 根，只为标「当天之后才看得见」。
"""
import numpy as np
import pandas as pd
from path2_web.app_run import load_bars
from path2_web.config import load_config
from path2_web.data import TRAIN_END

CASES = [  # (处, 拉升按哪种切法, 股票, 拉升起, 拉升止, 当天)
    ("1 IXHL f-pc-90", "app 现版 07-14~07-24", "IXHL", "2025-07-14", "2025-07-24", "2025-08-29"),
    ("2 TNXP f-pc-93", "app 现版 12-12~12-17", "TNXP", "2024-12-12", "2024-12-17", "2024-12-30"),
    ("2 TNXP f-pc-93", "写反馈时 app 12-19", "TNXP", "2024-12-19", "2024-12-19", "2024-12-30"),
    ("3 IXHL f-pc-94", "app 现版 07-14~07-24", "IXHL", "2025-07-14", "2025-07-24", "2025-07-25"),
    ("3 IXHL f-pc-94", "写反馈时 app 07-18~07-21", "IXHL", "2025-07-18", "2025-07-21", "2025-07-25"),
    ("4 LUMN f-pc-95", "app 08-06~08-07", "LUMN", "2024-08-06", "2024-08-07", "2024-08-09"),
    ("4 LUMN f-pc-95", "app 08-06~08-07 到族末", "LUMN", "2024-08-06", "2024-08-07", "2024-10-02"),
    ("5 IZM f-pc-101", "写反馈时 app 04-08~04-10", "IZM", "2024-04-08", "2024-04-10", "2024-04-16"),
    ("6 CAPR f-pc-104", "app 现版 11-26~12-03", "CAPR", "2025-11-26", "2025-12-03", "2025-12-05"),
    ("6 CAPR f-pc-104", "写反馈时 app 12-03", "CAPR", "2025-12-03", "2025-12-03", "2025-12-05"),
    ("7 GOVX f-pc-107", "你写的 07-25~08-01", "GOVX", "2022-07-25", "2022-08-01", "2022-09-09"),
    ("7 GOVX f-pc-107", "app 07-25~07-26", "GOVX", "2022-07-25", "2022-07-26", "2022-09-09"),
    ("7 GOVX f-pc-107", "app 07-28~08-01", "GOVX", "2022-07-28", "2022-08-01", "2022-09-09"),
    ("8 JZ f-pc-108", "你写的 01-05~01-13", "JZ", "2023-01-05", "2023-01-13", "2023-02-17"),
    ("8 JZ f-pc-108", "app 01-04~01-11", "JZ", "2023-01-04", "2023-01-11", "2023-02-17"),
]

cfg = load_config()
print("处 | 切法 | 起点前收 | 峰值收(日) | 峰后10天内最大比例(日) | 当天比例 | 峰值离当天 | 当天后15根内最大比例(日) | 按价格直线算")
for name, cut, sym, a, b, day in CASES:
    df = load_bars(cfg, sym)
    df = df[df.index <= pd.Timestamp(TRAIN_END)]
    c = df["close"]
    ia = df.index.get_loc(pd.Timestamp(a)); iday = df.index.get_loc(pd.Timestamp(day))
    base = c.iloc[ia - 1]

    def scan(i_last):
        seg = c.iloc[ia:i_last + 1]
        ipk = int(np.argmax(seg.values)) + ia
        pk = c.iloc[ipk]
        span = np.log(pk) - np.log(base)
        win = c.iloc[ipk:min(ipk + 10, i_last) + 1]
        r = (np.log(pk) - np.log(win)) / span
        return ipk, pk, r.max(), r.idxmax(), (np.log(pk) - np.log(c.iloc[i_last])) / span

    ipk, pk, r10, d10, rday = scan(iday)
    lin = lambda x: (pk - x) / (pk - base)
    win = c.iloc[ipk:min(ipk + 10, iday) + 1]
    l10, lday = lin(win).max(), lin(c.iloc[iday])
    ia2 = min(iday + 15, len(c) - 1)
    seg2 = c.iloc[iday + 1:ia2 + 1]
    span = np.log(pk) - np.log(base)
    after = ((np.log(pk) - np.log(seg2)) / span) if len(seg2) else pd.Series(dtype=float)
    am = f"{after.max():.2f}({after.idxmax():%m-%d})" if len(after) else "-"
    print(f"{name} | {cut} | {base:.3f} | {pk:.3f}({df.index[ipk]:%m-%d}) | {r10:.2f}({d10:%m-%d}) | {rday:.2f} | {iday - ipk} | {am} | 直线: 10天内{l10:.2f} 当天{lday:.2f}")
