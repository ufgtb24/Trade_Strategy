"""数一数:2022-01 在美国交易所挂牌的普通股,有多少只不在本机数据里(已退市/被并购/改名)。
名单来自 nasdaqtrader.com 的 nasdaqtraded.txt 在 web.archive.org 的存档(2022-01-29、2025-11-24)。"""
import re, sys, numpy as np, pandas as pd
D = "/tmp/claude-1000/s/723713676067/scratchpad/q/"


def rd(p):
    d = pd.read_csv(p, sep="|", dtype=str, keep_default_na=False)
    d = d[d["Nasdaq Traded"] == "Y"]
    d = d[(d["ETF"] != "Y") & (d["Test Issue"] != "Y")]
    d["name"] = d["Security Name"]
    n = d["name"].str.lower()
    bad = n.str.contains(r"warrant|unit|right|preferred|depositary shares?,? each representing.*(?:preferred|interest)|notes|debenture|% |bond|trust preferred|etn|fund\b")
    typ = n.str.contains(r"common|ordinary|class [a-c]|american depositary|ads|shares|stock")
    spac = n.str.contains(r"acquisition|blank check|merger corp|spac\b")
    d["kind"] = np.where(bad | ~typ, "other", np.where(spac, "spac", "stock"))
    return d


def core(name):
    s = re.split(r" - |common stock|class [a-c]|ordinary|american depositary", name.lower())[0]
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    s = re.sub(r"\b(inc|corp|corporation|ltd|limited|plc|co|company|holdings?|group|the|n v|s a|lp|l p|trust|sa|nv|ag|international)\b", " ", s)
    return " ".join(s.split())


a = rd(D + "dl/nt_20220129.txt"); b = rd(D + "dl/nt_20251124.txt")
z = np.load(D + "panel.npz", allow_pickle=True)
have = set(z["syms"].tolist())
norm = lambda s: s.replace(".", "-").replace("$", "-P")
a["sym"] = a["Symbol"].map(norm); b["sym"] = b["Symbol"].map(norm)
bn = set(b["name"].map(core)) - {""}
print("2022-01-29 名单:", a.groupby("kind").size().to_dict())
for k in ["stock", "spac"]:
    x = a[a.kind == k].copy()
    x["in_local"] = x.sym.isin(have)
    x["renamed"] = ~x.in_local & x["name"].map(core).isin(bn)
    x["still_listed"] = x.sym.isin(set(b.sym))
    gone = x[~x.in_local & ~x.renamed & ~x.still_listed]
    print(k, "总", len(x), "| 本机有同代码", int(x.in_local.sum()), "| 改了代码但公司还在", int(x.renamed.sum()),
          "| 2025-11 已从名单消失且本机没有", len(gone), f"({len(gone)/len(x):.1%})")
    if k == "stock":
        print(gone.sample(25, random_state=1)[["Symbol", "name"]].to_string())
        gone[["Symbol", "name", "Listing Exchange"]].to_csv(D + "gone.csv", index=False)
        ex = x.assign(gone=x.index.isin(gone.index)).groupby("Listing Exchange").gone.agg(["size", "sum", "mean"]); print(ex)
