"""幸存者偏差实测:同一口径的等权组合,本机数据(只含活到 2025 年底的) 减 Ken French 数据(含退市股,来自 CRSP)。
口径:美国普通股(剔除存托凭证/优先股/权证/基金/SPAC),月度等权再平衡,2022-11~2025-12 可做动量分组,全体等权从 2021-11 起。"""
import re, json, numpy as np, pandas as pd
D = "/tmp/claude-1000/s/723713676067/scratchpad/q/"
z = np.load(D + "panel.npz", allow_pickle=True)
dates = pd.DatetimeIndex(z["dates"]); syms = z["syms"].astype(str)
C = pd.DataFrame(z["close"], index=dates, columns=syms).astype("float64")


def rd(p):
    d = pd.read_csv(p, sep="|", dtype=str, keep_default_na=False)
    d = d[(d["Nasdaq Traded"] == "Y") & (d["Test Issue"] != "Y")]
    n = d["Security Name"].str.lower()
    bad = (d["ETF"] == "Y") | n.str.contains(r"warrant|unit|right|preferred|depositary|\bads\b|\badr\b|notes|debenture|% |bond|etn|fund\b|ordinary|acquisition|blank check")
    good = n.str.contains(r"common")
    return pd.DataFrame({"sym": d["Symbol"].str.replace(".", "-"), "ex": d["Listing Exchange"], "ok": good & ~bad})


names = pd.concat([rd(D + "dl/nt_20251124.txt"), rd(D + "dl/nt_20240616.txt"), rd(D + "dl/nt_20220129.txt")]).drop_duplicates("sym").set_index("sym")
use = [s for s in syms if s in names.index and names.ok[s]]
# 坏点:单日涨到 10 倍以上或跌到 1/10 以下的,绝大多数是反向拆股没复权好(先跌 95% 次日涨 20 倍);整只剔除。
# TPST(2023-10-11)与 DRUG(2024-10-15)是真涨的,保留。
q = C[use].div(C[use].shift(1)); badq = ((q > 10) | (q < .1)).any() & ~pd.Series([u in ("TPST", "DRUG") for u in use], index=use)
print("剔除价格坏点股票:", int(badq.sum())); use = [u for u in use if not badq[u]]
print("本机里的美国普通股:", len(use))
M = C[use].resample("ME").last()
# 当月最后一天必须有价
R = (M / M.shift(1) - 1)
nyse = names.ex.reindex(use) == "N"


def kf(path, start_mark, end_blank=True):
    lines = open(path, errors="ignore").read().splitlines()
    i = next(k for k, l in enumerate(lines) if start_mark.lower() in l.lower())
    hdr = [h.strip() for h in lines[i + 1].split(",")][1:]
    rows = {}
    for l in lines[i + 2:]:
        p = l.split(",")
        if len(p) < 3 or not re.fullmatch(r"\s*\d{6}\s*", p[0]): break
        rows[pd.Timestamp(p[0].strip() + "01") + pd.offsets.MonthEnd(0)] = [float(x) for x in p[1:]]
    return pd.DataFrame(rows, index=hdr).T


P = D + "dl/kf_%s_CSV/%s.csv"
f = lambda n: P % (n, n)
def allq(path):
    ew = kf(path, "Equal Weight"); nf = kf(path, "Number of Firms")
    return ew, nf


def ann(x): return x.mean() * 12
def sh(x): return x.mean() / x.std() * np.sqrt(12)


L = open(f("F-F_Research_Data_Factors")).read().splitlines()
fr = {pd.Timestamp(l[:6] + "01") + pd.offsets.MonthEnd(0): [float(x) for x in l.split(",")[1:]] for l in L if re.match(r"\d{6},", l)}
fr = pd.DataFrame(fr, index=["mkt", "smb", "hml", "rf"]).T
res = {}
# 1) 全体等权
ew, nf = allq(f("Portfolios_Formed_on_ME"))
dec = [c for c in ew.columns if "Dec" in c or c in ("Lo 10", "Hi 10")]
print(ew.columns.tolist())
dec = ew.columns[-10:].tolist()
tot = (ew[dec] * nf[dec]).sum(axis=1) / nf[dec].sum(axis=1)
loc = R.mean(axis=1) * 100
j = pd.concat([loc.rename("local"), tot.rename("crsp")], axis=1).loc["2021-11":"2025-12"].dropna()
print("家数 本机/CRSP 2022-01:", int(R.loc["2022-01"].notna().sum(axis=1).iloc[0]), int(nf[dec].loc["2022-01"].sum(axis=1).iloc[0]), " 2025-12:", int(R.loc["2025-12"].notna().sum(axis=1).iloc[0]), int(nf[dec].loc["2025-12"].sum(axis=1).iloc[0]))
def rep(tag, a, b):
    d = a - b
    r = fr.rf.reindex(a.index)
    o = dict(local=ann(a), crsp=ann(b), diff=ann(d), diff_se=d.std() * 12 / np.sqrt(len(d)), sharpe_local=sh(a - r), sharpe_crsp=sh(b - r), months=len(d), corr=a.corr(b))
    res[tag] = o
    print(f"{tag:14s} 本机年化 {o['local']:6.1f}%  含退市股 {o['crsp']:6.1f}%  差 {o['diff']:+5.1f} ±{o['diff_se']:.1f}  夏普 {o['sharpe_local']:.2f} vs {o['sharpe_crsp']:.2f}  相关 {o['corr']:.3f}  月数 {o['months']}")
rep("全体等权", j.local, j.crsp)
print((j.groupby(j.index.year).sum()).round(1).assign(diff=lambda x: x.local - x.crsp))
# 2) 过去 12-2 月涨跌分十组(纽交所断点)、上月涨跌分十组
def groups(sig, name, file):
    ewk, _ = allq(f(file))
    out = pd.DataFrame(index=R.index, columns=range(10), dtype=float)
    for t in R.index[1:]:
        s = sig.loc[t]; r = R.loc[t]
        ok = s.notna() & r.notna()
        if ok.sum() < 500: continue
        br = np.nanquantile(s[ok & nyse], np.arange(.1, 1, .1))
        g = np.searchsorted(br, s[ok].to_numpy(), side="left")
        out.loc[t] = [r[ok][g == k].mean() * 100 for k in range(10)]
    out = out.dropna()
    for k, lab in [(0, "跌得最惨一组"), (1, "第2组"), (4, "第5组"), (8, "第9组"), (9, "涨得最多一组")]:
        idx = out.index.intersection(ewk.index)
        rep(name + lab, out.loc[idx, k], ewk.loc[idx].iloc[:, k])
groups(M.shift(2) / M.shift(13) - 1, "过去一年", "10_Portfolios_Prior_12_2")
groups(M.shift(1) / M.shift(2) - 1, "上个月", "10_Portfolios_Prior_1_0")
json.dump(res, open(D + "survivor.json", "w"), ensure_ascii=False, indent=1)
# 3) 按大小分层(近似):本机没有市值,用成交额名次代替,按 CRSP 每层的家数切同样多的比例
VOL = pd.DataFrame(z["volume"], index=dates, columns=syms).astype("float64")[use]
DVm = (VOL * C[use]).resample("ME").median()
g3 = {"小(纽交所最小30%以下)": "Lo 30", "中(中间40%)": "Med 40", "大(最大30%)": "Hi 30"}
sz = pd.DataFrame(index=R.index, columns=list(g3), dtype=float)
for t0, t in zip(R.index[:-1], R.index[1:]):
    r = R.loc[t]; s = DVm.loc[t0]; ok = r.notna() & s.notna()
    if ok.sum() < 500 or t not in nf.index: continue
    pct = s[ok].rank(pct=True); n = nf.loc[t, ["Lo 30", "Med 40", "Hi 30"]]; c1 = n.iloc[0] / n.sum(); c2 = c1 + n.iloc[1] / n.sum()
    for k, (a, b) in zip(g3, ((0, c1), (c1, c2), (c2, 1.01))): sz.loc[t, k] = r[ok][(pct > a) & (pct <= b)].mean() * 100
sz = sz.dropna().loc["2021-12":]
for k, v in g3.items(): rep(k, sz[k], ew.loc[sz.index, v])
# 4) 动量多空(涨最多一组 减 跌最惨一组)
ls = {}
for nm, a, b in (("过去一年", M.shift(2) / M.shift(13) - 1, "10_Portfolios_Prior_12_2"), ("上个月", M.shift(1) / M.shift(2) - 1, "10_Portfolios_Prior_1_0")):
    o = res[nm + "涨得最多一组"]; u = res[nm + "跌得最惨一组"]
    print(nm, "涨最多减跌最惨: 本机 %+.1f%%/年  含退市股 %+.1f%%/年" % (o["local"] - u["local"], o["crsp"] - u["crsp"]))
json.dump(res, open(D + "survivor.json", "w"), ensure_ascii=False, indent=1)
# 5) 只看大一半(纽交所市值中位数以上)里的涨跌分组:流动性好的池子里,抄底还白捡多少
for nm, sig, file in (("过去一年", M.shift(2) / M.shift(13) - 1, "6_Portfolios_ME_Prior_12_2"), ("上个月", M.shift(1) / M.shift(2) - 1, "6_Portfolios_ME_Prior_1_0")):
    e6, n6 = allq(f(file)); big = e6.columns[3:6]; out = pd.DataFrame(index=R.index, columns=big, dtype=float)
    for t0, t in zip(R.index[:-1], R.index[1:]):
        if t not in n6.index: continue
        r = R.loc[t]; s = DVm.loc[t0]; g = sig.loc[t]; ok = r.notna() & s.notna() & g.notna()
        if ok.sum() < 500: continue
        n = n6.loc[t]; share = n[big].sum() / n.sum(); pick = ok & (s[ok].rank(pct=True).reindex(s.index) > 1 - share)
        br = np.nanquantile(g[ok & nyse], [.3, .7]); k = np.searchsorted(br, g[pick].to_numpy())
        out.loc[t] = [r[pick][k == i].mean() * 100 for i in range(3)]
    out = out.dropna()
    for i, lab in enumerate(("跌最多30%", "中间", "涨最多30%")): rep("大股票里" + nm + lab, out.iloc[:, i], e6.loc[out.index, big[i]])
json.dump(res, open(D + "survivor.json", "w"), ensure_ascii=False, indent=1)
