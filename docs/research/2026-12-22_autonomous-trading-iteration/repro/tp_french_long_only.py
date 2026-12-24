"""Ken French 数据库(免费,底层是含退市股的 CRSP):只做多、买每种思路最好的一成股票,和全市场比。毛收益,未扣成本。
两种加权:按市值(大票为主)、等权(小票为主)。用法: python 本脚本 <下载目录>"""
import io, subprocess, sys, zipfile, re, numpy as np, pandas as pd
D = sys.argv[1]; B = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/"
def get(n):
    f = f"{D}/{n}.zip"
    try: z = zipfile.ZipFile(f)
    except Exception:
        subprocess.run(["curl", "--noproxy", "*", "-sSL", "-m", "90", "-A", "generic-research-client/1.0", "-o", f, B + n + ".zip"], check=True); z = zipfile.ZipFile(f)
    return z.read(z.namelist()[0]).decode("latin1")
def blocks(txt):
    """拆出各段月度表:{段标题: DataFrame}"""
    out, title, rows, head = {}, "", [], None
    for ln in txt.splitlines() + [""]:
        c = [x.strip() for x in ln.split(",")]
        if re.fullmatch(r"\d{6}", c[0]): rows.append(c); continue
        if rows: out[title] = pd.DataFrame([r[1:] for r in rows], index=pd.PeriodIndex([r[0] for r in rows], freq="M"), columns=head[1:]).astype(float).replace([-99.99, -999], np.nan) / 100; rows = []
        if len(c) > 1 and c[0] == "": head = c
        elif ln.strip(): title = ln.strip()
    return out
ff = next(iter(blocks(get("F-F_Research_Data_Factors_CSV")).values())); mkt, rf = ff["Mkt-RF"] + ff["RF"], ff["RF"]
sets = {"动量": ("10_Portfolios_Prior_12_2_CSV", "Hi PRIOR"), "一月反转": ("10_Portfolios_Prior_1_0_CSV", "Lo PRIOR"), "盈利能力": ("Portfolios_Formed_on_OP_CSV", "Hi 10"),
        "低波动": ("Portfolios_Formed_on_VAR_CSV", "Lo 10"), "价值": ("Portfolios_Formed_on_BE-ME_CSV", "Hi 10"), "少扩张": ("Portfolios_Formed_on_INV_CSV", "Lo 10")}
def st(r, a, b="2026-12"):
    r = r.loc[a:b].dropna(); x = r - rf.reindex(r.index); w = (1 + r).cumprod()
    return f"{w.iloc[-1]**(12/len(r))-1:+6.1%} / {x.mean()/x.std()*12**.5:4.2f} / {(w/w.cummax()-1).min():4.0%}"
print("数据截至", mkt.index[-1], " 每格:年化 / 夏普 / 最大回撤")
P = ["1990-01", "2006-01", "2016-01"]
print("全市场(市值加权)      ", " | ".join(st(mkt, a) for a in P))
for nm, (f, col) in sets.items():
    b = blocks(get(f)); ks = list(b)
    vw = next(k for k in ks if "alue" in k and "onthly" in k); ew = next(k for k in ks if "qual" in k and "onthly" in k)
    for lab, k in (("市值加权", vw), ("等权  ", ew)): print(f"{nm:5s}最好一成 {lab}", " | ".join(st(b[k][col], a) for a in P))
print("\n比全市场多出多少(算术年化 ± 2 倍标准误),市值加权")
for nm, (f, col) in sets.items():
    b = blocks(get(f)); r = b[next(k for k in b if "alue" in k and "onthly" in k)][col]
    print(f"{nm:5s}", " | ".join(f"{(d := (r - mkt).loc[a:].dropna()).mean()*12:+.1%} ±{2*d.std()*12/len(d)**.5:.1%}" for a in P))
print("\n只用开发段 1998-01~2015-12(给模型看的版本,不碰送检段),市值加权:年化 / 夏普 / 最大回撤 | 比全市场多(±2 倍标准误)")
a, z_ = "1998-01", "2015-12"; print("全市场  ", st(mkt, a, z_))
for nm, (f, col) in sets.items():
    b = blocks(get(f)); r = b[next(k for k in b if "alue" in k and "onthly" in k)][col]; d = (r - mkt).loc[a:z_].dropna()
    print(f"{nm:5s}", st(r, a, z_), f"| {d.mean()*12:+.1%} ±{2*d.std()*12/len(d)**.5:.1%}")
