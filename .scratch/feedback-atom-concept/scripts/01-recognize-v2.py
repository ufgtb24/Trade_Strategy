"""票 01 第 3 步 v2（2026-11-21 用户纠正后）：峰值钉在阶跃那一段里，不随当天变（只读）。

v1 的错：峰值取「拉升起点到当天的最高收盘」，阶跃结束后的反弹会被当成峰值（GOVX 2024 的 08-21、TNXP 的 12-20、IZM 的 04-16）。
v2：峰值钉在阶跃（拉升起止）内。11-21 先取最高 high（用户原话「最高点只能是 08-19 的 high」），随后用户折中为「峰值用 max(close,open)」，即实体顶，上影线不算吃掉；现取它，另列 high、收盘两种作对照。
底 = 阶跃起点前一天收盘。比例 =（峰值 - 收盘）/（峰值 - 底），按价格直线算。
门槛（会话默认，待验证）：站在当天往回看，峰值后到当天任一天收盘吃掉过半就算派发，不限时间。
描述：首次过半用了几个交易日；单日最大跌幅占涨幅几成。
"""
import importlib.util, pathlib
import numpy as np
import pandas as pd
from path2_web.app_run import load_bars
from path2_web.config import load_config
from path2_web.data import TRAIN_END

_v1 = pathlib.Path(__file__).with_name("01-recognize.py")
_src = _v1.read_text(encoding="utf-8")
CASES = eval(_src[_src.index("CASES = [") + len("CASES = "):_src.index("]\n\ncfg") + 1])
CASES += [
    ("9 GOVX 2024 买点", "app 08-12~08-19", "GOVX", "2024-08-12", "2024-08-19", "2024-08-20"),
    ("9 GOVX 2024 买点", "app 08-12~08-19", "GOVX", "2024-08-12", "2024-08-19", "2024-09-17"),
]

cfg = load_config()
print("处 | 切法 | 当天 | 底 | 峰值实体顶(日) | 当天吃掉 | 到当天最多吃掉(日) | 首次过半用几天 | 单日最大吃掉(日) | 对照 high 峰值 当天/最多 | 对照 收盘峰值 当天/最多")
for name, cut, sym, a, b, day in CASES:
    df = load_bars(cfg, sym)
    df = df[df.index <= pd.Timestamp(TRAIN_END)]
    c, h = df["close"], df["high"]
    top = df[["open", "close"]].max(axis=1)
    ia, ib, iday = (df.index.get_loc(pd.Timestamp(x)) for x in (a, b, day))
    base = c.iloc[ia - 1]
    ipk = int(np.argmax(top.iloc[ia:ib + 1].values)) + ia
    pk = top.iloc[ipk]
    iph = int(np.argmax(h.iloc[ia:ib + 1].values)) + ia
    ph = h.iloc[iph]
    eat_h = (ph - c.iloc[iph:iday + 1]) / (ph - base)
    ipc = int(np.argmax(c.iloc[ia:ib + 1].values)) + ia
    pc = c.iloc[ipc]
    after = c.iloc[ipk:iday + 1]
    eat = (pk - after) / (pk - base)
    over = eat[eat > 0.5]
    first = f"{df.index.get_loc(over.index[0]) - ipk}天({over.index[0]:%m-%d})" if len(over) else "-"
    drops = (c.shift(1) - c).iloc[ipk + 1:iday + 1] / (pk - base)
    big = f"{drops.max():.0%}({drops.idxmax():%m-%d})" if len(drops) else "-"
    eat_c = (pc - c.iloc[ipc:iday + 1]) / (pc - base)
    print(f"{name} | {cut} | {day[5:]} | {base:.2f} | {pk:.2f}({df.index[ipk]:%m-%d}) | {eat.iloc[-1]:.0%} | "
          f"{eat.max():.0%}({eat.idxmax():%m-%d}) | {first} | {big} | {eat_h.iloc[-1]:.0%}/{eat_h.max():.0%} | {eat_c.iloc[-1]:.0%}/{eat_c.max():.0%}")
