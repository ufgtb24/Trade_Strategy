"""把本机 5768 个 pkl 拼成「日期 × 股票」的矩阵,存到 scratchpad 供测速与摸底用。只读 datasets/。"""
import glob, os, sys, time
import numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor

SRC = "datasets/pkls_until_20251231"
OUT = sys.argv[1]

def load(f):
    d = pd.read_pickle(f)
    d = d[~d.index.duplicated()]
    return os.path.basename(f)[:-4], d.index.values.astype("datetime64[D]"), d[["open","high","low","close","volume"]].to_numpy("float32")

if __name__ == "__main__":
    t = time.time()
    fs = sorted(glob.glob(f"{SRC}/*.pkl"))
    with ProcessPoolExecutor(16) as ex:
        rs = list(ex.map(load, fs, chunksize=64))
    dates = np.unique(np.concatenate([r[1] for r in rs]))
    A = np.full((5, len(dates), len(rs)), np.nan, "float32")
    for j, (_, ix, v) in enumerate(rs):
        A[:, np.searchsorted(dates, ix), j] = v.T
    np.savez(f"{OUT}/panel.npz", A=A, dates=dates, syms=np.array([r[0] for r in rs]))
    print("矩阵", A.shape, f"{A.nbytes/1e6:.0f} MB, 用时 {time.time()-t:.1f}s")
    n = pd.Series([len(r[1]) for r in rs]); first = pd.Series([r[1][0] for r in rs]); last = pd.Series([r[1][-1] for r in rs])
    print("首日分布", first.astype("datetime64[ns]").dt.to_period("Y").value_counts().sort_index().to_dict())
    print("末日分布", last.value_counts().sort_index().tail(8).to_dict())
    c = A[3]
    print("每年底有价的股票数", {str(d): int(np.isfinite(c[i]).sum()) for i, d in enumerate(dates) if i in (0, 250, 500, 750, 1000, len(dates)-1)})
