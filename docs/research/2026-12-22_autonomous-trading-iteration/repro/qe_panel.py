"""把本机 5768 只日线拼成 日期×股票 的宽表(npz),供本目录其他实验共用。只读 datasets/。"""
import sys, glob, os
import numpy as np, pandas as pd
from multiprocessing import Pool

SRC = "/home/yu/PycharmProjects/Trade_Strategy/datasets/pkls_until_20251231"
OUT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/claude-1000/s/723713676067/scratchpad/q/panel.npz"


def load(p):
    d = pd.read_pickle(p)
    d = d[~d.index.duplicated(keep="last")]
    return os.path.basename(p)[:-4], d[["open", "high", "low", "close", "volume"]].astype("float64")


if __name__ == "__main__":
    files = sorted(glob.glob(SRC + "/*.pkl"))
    with Pool(16) as pool:
        rows = pool.map(load, files, chunksize=50)
    cal = load(SRC + "/AAPL.pkl")[1].index
    syms = [s for s, _ in rows]
    out = {}
    for f in ["open", "high", "low", "close", "volume"]:
        out[f] = np.column_stack([d[f].reindex(cal).to_numpy() for _, d in rows]).astype("float32")
    np.savez(OUT, dates=cal.to_numpy(), syms=np.array(syms), **out)
    print(out["close"].shape, cal[0], cal[-1])
