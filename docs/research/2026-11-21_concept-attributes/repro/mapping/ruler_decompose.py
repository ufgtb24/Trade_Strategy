"""一次性（只读）：把 app 的派发尺子（plateau.py 的 dump_ratio）逐项换成票 01 手工尺子的一样，看分歧出在哪一项。
V0 复刻 app：对数；分子从最近 10 根内最高收盘量起；分母峰值 = [s, u] 最高收盘（含新平台）；u 从阶跃完成次日起。
逐项只换一样：直线 / 不设窗口（分子从分母峰值量起）/ 峰值只在阶跃内 / 峰值用实体顶 / u 从峰值那根起（含阶跃内峰后各根）。
手工 = 五样全换（票 01 v2）。阶跃起止取现工作区 app 的切法（见 mapping.md 附表 A、B）。
"""
import numpy as np
import pandas as pd
from path2_web.app_run import load_bars
from path2_web.config import load_config
from path2_web.data import TRAIN_END

CASES = [("IXHL f-pc-90", "IXHL", "2025-07-14", "2025-07-24", "2025-08-29"),
         ("TNXP f-pc-93", "TNXP", "2024-12-12", "2024-12-17", "2024-12-30"),
         ("IXHL f-pc-94", "IXHL", "2025-07-14", "2025-07-24", "2025-07-25"),
         ("LUMN 08-09", "LUMN", "2024-08-06", "2024-08-07", "2024-08-09"),
         ("LUMN 08-12", "LUMN", "2024-08-06", "2024-08-07", "2024-08-12"),
         ("CAPR f-pc-104", "CAPR", "2025-11-26", "2025-12-03", "2025-12-05"),
         ("GOVX 2022", "GOVX", "2022-07-28", "2022-08-01", "2022-09-09"),
         ("JZ f-pc-108", "JZ", "2023-01-04", "2023-01-11", "2023-02-17"),
         ("GOVX 2024-08-20", "GOVX", "2024-08-12", "2024-08-19", "2024-08-20"),
         ("GOVX 2024-09-17", "GOVX", "2024-08-12", "2024-08-19", "2024-09-17"),
         ("正样本 INDO", "INDO", "2022-01-27", "2022-01-27", "2022-02-04"),
         ("正样本 DXYZ", "DXYZ", "2024-11-05", "2024-11-11", "2024-11-15"),
         ("正样本 RGTI", "RGTI", "2024-11-21", "2024-11-25", "2024-11-29")]
cfg = load_config()


def ruler(df, s, e, t, log=True, window=10, scope="to_u", price="close", from_peak=False):
    c = df["close"].values
    p = df[["open", "close"]].max(axis=1).values if price == "body" else c
    base = c[s - 1]
    f = np.log if log else (lambda x: x)
    ipk_step = s + int(np.argmax(p[s:e + 1]))
    start = ipk_step if from_peak else e + 1
    best = None
    for u in range(start, t + 1):
        hi = e if scope == "step" else u
        pk = p[s:hi + 1].max()
        if pk <= base:
            continue
        ref = c[max(s, u - window):u + 1].max() if window else pk
        v = (f(ref) - f(c[u])) / (f(pk) - f(base))
        best = v if best is None else max(best, v)
    return best


VARS = [("V0 复刻app", {}), ("直线", {"log": False}), ("不设窗口", {"window": None}),
        ("峰值只在阶跃内", {"scope": "step"}), ("峰值用实体顶", {"price": "body"}), ("u从峰值起", {"from_peak": True}),
        ("手工(五样全换)", {"log": False, "window": None, "scope": "step", "price": "body", "from_peak": True})]
print("处 | " + " | ".join(v for v, _ in VARS))
for name, sym, a, b, day in CASES:
    df = load_bars(cfg, sym)
    df = df[df.index <= pd.Timestamp(TRAIN_END)]
    s, e, t = (df.index.get_loc(pd.Timestamp(x)) for x in (a, b, day))
    print(name + " | " + " | ".join(f"{ruler(df, s, e, t, **kw):.2f}" for _, kw in VARS))

# 第二张表：从手工尺子出发，每次只退回 app 的一样（看去掉哪一样，手工的判法就变回 app 的）
HAND = {"log": False, "window": None, "scope": "step", "price": "body", "from_peak": True}
BACK = [("手工", {}), ("退回对数", {"log": True}), ("退回10根窗口", {"window": 10}), ("退回峰值含新平台", {"scope": "to_u"}),
        ("退回收盘峰值", {"price": "close"}), ("退回u从完成次日起", {"from_peak": False})]
print()
print("处 | " + " | ".join(v for v, _ in BACK))
for name, sym, a, b, day in CASES:
    df = load_bars(cfg, sym)
    df = df[df.index <= pd.Timestamp(TRAIN_END)]
    s, e, t = (df.index.get_loc(pd.Timestamp(x)) for x in (a, b, day))
    print(name + " | " + " | ".join(f"{ruler(df, s, e, t, **{**HAND, **kw}):.2f}" for _, kw in BACK))
