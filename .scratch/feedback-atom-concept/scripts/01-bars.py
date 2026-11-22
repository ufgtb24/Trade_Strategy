"""票 01：打印几处的逐日 K 线（训练段，只读），供照清单逐处认痕迹。"""
import sys
import pandas as pd
from path2_web.app_run import load_bars
from path2_web.config import load_config
from path2_web.data import TRAIN_END

cfg = load_config()
for arg in sys.argv[1:]:
    sym, a, b = arg.split(",")
    df = load_bars(cfg, sym)
    df = df[(df.index >= pd.Timestamp(a)) & (df.index <= pd.Timestamp(b)) & (df.index <= pd.Timestamp(TRAIN_END))]
    print(f"== {sym} {a}~{b}")
    prev = None
    for d, r in df.iterrows():
        chg = "" if prev is None else f"{(r.close / prev - 1) * 100:+6.1f}%"
        print(f"{d:%Y-%m-%d} o{r.open:9.3f} h{r.high:9.3f} l{r.low:9.3f} c{r.close:9.3f} {chg:>8} v{r.volume:>12.0f}")
        prev = r.close
