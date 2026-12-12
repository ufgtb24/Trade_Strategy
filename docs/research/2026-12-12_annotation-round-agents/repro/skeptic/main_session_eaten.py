"""临时：照用户口径量「吃掉阶跃涨幅几成」。峰值=阶跃里 max(open,close) 的最高；基准=阶跃前一天收盘；
eaten_u = ln(峰值/close_u)/ln(峰值/基准)，u 从阶跃后第一天到当天取最大。另给 10 根窗口版（只算最近 10 根内的跌幅）。"""
import sys, math, pandas as pd
sys.path.insert(0, "/tmp/claude-1000/s/874442984737/scratchpad")
from bars import bars
rows = [l.split() for l in sys.stdin if l.strip()]
for name, sym, s, e, t in rows:
    df = bars(sym); df = df.set_index(pd.to_datetime(df["date"]))
    i_s = df.index.get_indexer([pd.Timestamp(s)])[0]; i_e = df.index.get_indexer([pd.Timestamp(e)])[0]; i_t = df.index.get_indexer([pd.Timestamp(t)])[0]
    base = df["close"].iloc[i_s-1]
    peak = max(df["open"].iloc[i_s:i_e+1].max(), df["close"].iloc[i_s:i_e+1].max())
    H = (peak-base)
    cum = 0.0; win = 0.0
    for u in range(i_e+1, i_t+1):
        c = df["close"].iloc[u]
        cum = max(cum, (peak-c)/H)
        rec = max(peak if u-10 <= i_e else 0, df["close"].iloc[max(i_e+1, u-10):u+1].max())
        win = max(win, (rec-c)/H)
    print(f"{name:22s} 阶跃 {s}～{e} 当天 {t}: 累计吃掉 {cum:.2f}  10根内吃掉 {win:.2f}")
