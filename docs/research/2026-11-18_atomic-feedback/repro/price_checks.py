"""一次性：核对带日期 note 里的量级词。只读 datasets/pkls。

1. 列出 GOVX / JZ / CPOP / CYPH 反馈附近的 K 线（看用户写的日期、app 存下的阶跃起止落在哪根）；
2. 按 path2_apps/new_step/plateau.py 里 dump_ratio 的同一公式（最近 10 根内跌掉的部分 / 阶跃整个涨幅，
   按收盘、取对数，对新平台上每天取到当天为止的最大值）算 CPOP、GOVX 在反馈范围里的读数，
   阶跃起点用反馈里存下的基准 event 起止（app 当时那一版的切法）；
3. 另算「从最高收盘累计跌掉的比例」，和上面区分开（两种口径）。
"""
import numpy as np
import pandas as pd

def load(sym):
    df = pd.read_pickle(f"datasets/pkls/{sym}.pkl")
    df.columns = [c.lower() for c in df.columns]
    return df

def bars(sym, a, b):
    print("==", sym)
    print(load(sym).loc[a:b, ["open", "high", "low", "close", "volume"]].round(3).to_string())

def dump_ratio(sym, step_start, step_end, fb_start, fb_end, window=10):
    df = load(sym)
    close = df["close"].to_numpy(); idx = df.index
    s = idx.get_loc(pd.Timestamp(step_start)); e = idx.get_loc(pd.Timestamp(step_end))
    base = close[s - 1]
    peak = close[s:e + 1].max(); dump = None; rows = []
    t_end = idx.get_loc(pd.Timestamp(fb_end))
    for u in range(e + 1, t_end + 1):
        cu = close[u]; peak = max(peak, cu)
        if peak > base:
            recent = close[max(s, u - window):u + 1].max()
            x = np.log(recent / cu) / np.log(peak / base)
            dump = x if dump is None else max(dump, x)
        cum = np.log(peak / cu) / np.log(peak / base)
        if idx[u] >= pd.Timestamp(fb_start) or u == e + 2:
            rows.append((str(idx[u].date()), round(float(cu), 2), round(float(dump), 2), round(float(cum), 2)))
    print(f"== {sym} 阶跃 {step_start}→{step_end} 起点前收盘 {base:.2f}")
    print("  (日期, 收盘, 快速吃掉比例到当天为止的最大值[app 口径], 从最高收盘累计吃掉比例)")
    for r in rows:
        print("  ", r)
    # 从阶跃完成次日到反馈范围末日，累计吃掉比例的最大值与日期（不限于反馈范围）
    peak = close[s:e + 1].max(); best = (None, -1.0)
    for u in range(e + 1, t_end + 1):
        peak = max(peak, close[u])
        cum = np.log(peak / close[u]) / np.log(peak / base)
        if cum > best[1]:
            best = (str(idx[u].date()), float(cum))
    print(f"  阶跃完成后到 {fb_end} 为止，从最高收盘累计吃掉比例最大 {best[1]:.2f}（{best[0]}）")

if __name__ == "__main__":
    bars("GOVX", "2022-07-18", "2022-08-12")
    bars("JZ", "2022-12-28", "2023-01-25")
    bars("CYPH", "2025-09-22", "2025-10-16")
    bars("CPOP", "2024-02-12", "2024-03-01")
    dump_ratio("CPOP", "2024-02-16", "2024-02-21", "2024-02-28", "2024-04-10")
    dump_ratio("GOVX", "2022-07-25", "2022-07-26", "2022-09-09", "2022-09-12")
