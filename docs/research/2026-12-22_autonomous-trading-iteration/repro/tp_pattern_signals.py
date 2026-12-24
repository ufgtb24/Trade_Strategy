"""跑三个现有 app(现役参数),把每次命中的第一个买点日存成 (股票, 日期) 表。只读 datasets/。"""
import glob, importlib, os, sys, time
import pandas as pd
from concurrent.futures import ProcessPoolExecutor
SRC = "datasets/pkls_until_20251231"; APPS = ["bottom_burst", "bb_v1", "new_step"]

def one(f):
    from path2.eval import _resolve_end_events
    sym = os.path.basename(f)[:-4]; df0 = pd.read_pickle(f); out = []
    for a in APPS:
        m = importlib.import_module(f"path2_apps.{a}"); p = m.load_params(); end = m.eval_meta(p)["end_node"]
        df = df0.reset_index()
        try: res = m.analyze(df, p)
        except Exception as e: out.append((a, sym, None, repr(e)[:80])); continue
        days = {min(ev.sample_bar_indices()) for h in res.hits for ev in _resolve_end_events(h, end)}
        out += [(a, sym, df["date"].iloc[i], "") for i in sorted(days)]
    return out

if __name__ == "__main__":
    t = time.time(); fs = sorted(glob.glob(f"{SRC}/*.pkl"))
    if len(sys.argv) > 2: fs = fs[:: int(sys.argv[2])]
    with ProcessPoolExecutor(24) as ex: rows = [r for rs in ex.map(one, fs, chunksize=16) for r in rs]
    d = pd.DataFrame(rows, columns=["app", "sym", "date", "err"]); d.to_pickle(sys.argv[1] + "/signals.pkl")
    print(d[d.err != ""].groupby("app").err.agg(["size", "first"])); print(d[d.err == ""].groupby("app").agg(买点=("sym", "size"), 股票=("sym", "nunique"))); print(f"{time.time()-t:.0f}s")
