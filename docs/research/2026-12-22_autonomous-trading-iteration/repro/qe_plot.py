"""三张给用户看的图。蓝对橘(冷暖相反),文字一律黑色。"""
import json, numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from scipy.stats import norm
Q = "/tmp/claude-1000/s/723713676067/scratchpad/q/"; OUT = "../图/"
BL, OR, G = "#1F5F9E", "#E07B1A", "#E2E2DE"
from matplotlib import font_manager as fm
for w in ("Regular", "Bold"): fm.fontManager.addfont(f"/usr/share/fonts/opentype/noto/NotoSansCJK-{w}.ttc")
plt.rcParams.update({"font.family": "Noto Sans CJK JP", "axes.unicode_minus": False, "font.size": 13, "text.color": "black", "axes.labelcolor": "black", "xtick.color": "black", "ytick.color": "black"})
def clean(ax):
    for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color("#999"); ax.grid(axis="y", color=G, lw=1); ax.set_axisbelow(True); ax.tick_params(length=0)
def sh(x): return x.mean(-1) / x.std(-1, ddof=1) * np.sqrt(252)

# 图1 运气
z = np.load(Q + "luck.npz"); d = pd.DatetimeIndex(z["dates"]); base = z["base"]
i = lambda x: int(np.searchsorted(d, np.datetime64(x))); P1, P2 = slice(i("2022-05-01"), i("2024-07-01")), slice(i("2024-07-01"), len(d) - 1)
Ns = [1, 10, 30, 100, 300, 1000]; c = z["C"].astype(float) - base; a = z["A"].astype(float) - base
rng = np.random.default_rng(0); a1, a2 = sh(a[:, P1]), sh(a[:, P2]); rows = []
qA = {}
for N in Ns:
    ix = rng.integers(0, len(a), (4000, N)); b = ix[np.arange(4000), a1[ix].argmax(1)]; qA[N] = (np.percentile(a1[b], [5, 50, 95]), np.percentile(a2[b], [5, 50, 95]))
qC = {N: (np.percentile(sh(c[:, k][:, P1]), [5, 50, 95]), np.percentile(sh(c[:, k][:, P2]), [5, 50, 95])) for k, N in enumerate(Ns)}
fig, ax = plt.subplots(1, 2, figsize=(13, 6), sharey=True)
for A, q, t in ((ax[0], qC, "自动改进：改一处，成绩更好就留下"), (ax[1], qA, "纯随机抽 20 只股票，挑成绩最好的")):
    clean(A); A.axhline(0, color="#555", lw=1.5, ls=(0, (6, 4)))
    for j, col, lab in ((0, OR, "挑选用的那段（2022-05～2024-06）"), (1, BL, "后面没见过的那段（2024-07～2025-12）")):
        m = np.array([q[N][j] for N in Ns]); A.fill_between(Ns, m[:, 0], m[:, 2], color=col, alpha=.14, lw=0); A.plot(Ns, m[:, 1], color=col, lw=2.5, marker="o", ms=8, mec="white", mew=2, label=lab)
        A.annotate(f"{m[-1,1]:+.1f}", (1000, m[-1, 1]), xytext=(10, 0), textcoords="offset points", va="center", fontsize=15, fontweight="bold")
        rows += [dict(图=t, 段=lab, 次数=N, 中位=round(v[1], 2), 低5=round(v[0], 2), 高5=round(v[2], 2)) for N, v in zip(Ns, m)]
    A.set_xscale("log"); A.set_xticks(Ns, [str(n) for n in Ns]); A.minorticks_off(); A.set_xlim(.9, 2000); A.set_title(t, fontsize=14, loc="left"); A.set_xlabel("试了多少次")
ax[0].set_ylabel("超额夏普（扣成本后，跟同一天整池平均比）"); ax[0].text(1, .06, "跟随便买一样", fontsize=11)
h, l = ax[0].get_legend_handles_labels(); fig.legend(h, l, loc="upper left", bbox_to_anchor=(.055, .915), ncol=2, frameon=False)
fig.suptitle("没有本事的策略，试得越多「成绩」越好，换一段时间就打回原形", x=.06, ha="left", fontsize=18, fontweight="bold"); fig.text(.06, .015, "线=中位数，色带=九成结果落在里面。本机 5766 只日线，左图从随机配的常见因子起步、208 条独立的改进过程，右图 1 万个随机策略；单边成本 0.1%。", fontsize=10.5)
fig.subplots_adjust(left=.075, right=.97, top=.80, bottom=.14, wspace=.06); fig.savefig(OUT + "图1_运气能挑出多高的夏普.png", dpi=150); pd.DataFrame(rows).to_csv(OUT + "图1_数据.csv", index=False)

# 图2 幸存者偏差
s = json.load(open(Q + "survivor.json"))
items = [("全体等权", "全体股票"), ("小(纽交所最小30%以下)", "小股票"), ("大股票里过去一年中间", "大股票里\n涨跌居中的"), ("大股票里过去一年跌最多30%", "大股票里\n过去一年跌最多的"), ("过去一年跌得最惨一组", "全体里过去一年\n跌得最惨的十分之一"), ("上个月跌得最惨一组", "全体里上个月\n跌得最惨的十分之一")]
fig, A = plt.subplots(figsize=(13, 6)); clean(A); x = np.arange(len(items)); w = .17
for off, k, col, lab in ((-w / 2 - .01, "local", OR, "本机数据（只有活到 2025 年底的股票）"), (w / 2 + .01, "crsp", BL, "含退市股的数据（同样买法）")):
    v = [s[a][k] for a, _ in items]; A.bar(x + off, v, w, color=col, label=lab)
    for xi, vi in zip(x + off, v): A.text(xi + (-.02 if k == "local" else .02), vi + (.5 if vi >= 0 else -.5), (f"{vi:+.0f}%" if abs(vi) >= .5 else "0%"), ha="center", va="bottom" if vi >= 0 else "top", fontsize=11.5)
A.axhline(0, color="#555", lw=1); A.set_xticks(x, [b for _, b in items]); A.set_ylabel("平均每年收益"); A.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%"); A.set_ylim(-16, 20)
for xi, (a, _) in zip(x, items): A.text(xi, 18.6, f"虚高 {s[a]['diff']:.0f}（±{s[a]['diff_se']:.0f}）", ha="center", fontsize=12, fontweight="bold" if s[a]["diff"] > 3 else "normal")
A.legend(loc="upper left", bbox_to_anchor=(0, 1.10), ncol=2, frameon=False); fig.suptitle("缺了退市的股票，抄底类买法会白捡一大截；大股票里基本不受影响", x=.06, ha="left", fontsize=18, fontweight="bold")
fig.text(.06, .015, "每月等权再平衡，不计成本。含退市股的数据来自 Ken French 数据库（CRSP）；2021-11～2025-12，按过去一年分组的从 2022-11 起。大小用成交额近似。", fontsize=10.5)
fig.subplots_adjust(left=.075, right=.97, top=.82, bottom=.19); fig.savefig(OUT + "图2_缺退市股抬高多少.png", dpi=150)

# 图3 实时要跑多久
m = np.arange(1, 25); fig, ax = plt.subplots(1, 2, figsize=(13, 5.8), sharey=True)
for A, sv, t in ((ax[0], .5, "本事不错（超额夏普 0.5；巴菲特四十年约 0.64）"), (ax[1], 1., "本事很强（超额夏普 1）")):
    clean(A)
    for amp, col, lab in ((2.0, BL, "看整张打分表（每只股票的分数对不对）"), (1, OR, "只看持仓赚没赚")):
        y = norm.sf(1.645 - sv * amp * np.sqrt(m / 12)); A.plot(m, y, color=col, lw=2.5, label=lab)
        for k in (6, 12, 24): A.plot(k, y[k - 1], "o", color=col, ms=9, mec="white", mew=2); A.annotate(f"{y[k-1]:.0%}", (k, y[k - 1]), xytext=(0, 10) if col == BL else (0, -22), textcoords="offset points", ha="center", fontsize=12)
    A.axhline(.8, color="#555", lw=1.5, ls=(0, (6, 4))); A.text(1, .815, "八成把握", fontsize=11); A.set_xticks([1, 3, 6, 12, 18, 24]); A.set_ylim(0, 1.05); A.set_xlabel("实时虚拟盘跑了几个月"); A.set_title(t, fontsize=14, loc="left")
ax[0].yaxis.set_major_formatter(lambda v, _: f"{v:.0%}"); ax[0].set_ylabel("真有本事的策略，被认出来的概率")
h, l = ax[0].get_legend_handles_labels(); fig.legend(h, l, loc="upper left", bbox_to_anchor=(.055, .915), ncol=2, frameon=False)
fig.suptitle("几个月的虚拟盘，只看赚没赚几乎什么都证明不了", x=.06, ha="left", fontsize=18, fontweight="bold"); fig.text(.06, .015, "按「没本事的只有 5% 会混过去」定的门槛推算。打分表比持仓灵敏约 2 倍，来自本机数据上注入已知本事的实验（每周换仓、持 50 只）。", fontsize=10.5)
fig.subplots_adjust(left=.075, right=.97, top=.79, bottom=.15, wspace=.06); fig.savefig(OUT + "图3_实时要跑多久.png", dpi=150)

# 图4 广撒还是深挖
rec = json.load(open(Q + "bfs.json")); W = [r["world"] for r in rec]; hows = [("240 个方向各试 1 次, 取最好", "240 个方向\n各试 1 次"), ("48 个方向各 5 次, 取最好", "48 个方向\n各调 5 次"), ("6 个方向各调 40 次, 取最好", "6 个方向\n各调 40 次"), ("6 个方向各调 40 次, 看中位选方向、交中间那组", "6 个方向各调 40 次\n只认中间那组")]
fig, ax = plt.subplots(1, 2, figsize=(13, 5.8), sharey=True)
for A, wn, t in ((ax[0], "甲 都没本事", "所有方向都没本事"), (ax[1], "乙 一成有本事", "十个方向里有一个真有本事")):
    clean(A); A.axhline(0, color="#555", lw=1)
    for off, k, col, lab in ((-.1, "dev", OR, "挑选用的那段"), (.1, "out", BL, "后面没见过的那段")):
        v = [next(r[k] for r in rec if r["world"] == wn and r["how"] == h) for h, _ in hows]; A.bar(np.arange(4) + off, v, .18, color=col, label=lab)
        for x, y in enumerate(v): A.text(x + off * 1.15, y + (.04 if y >= 0 else -.04), (f"{y:+.1f}" if abs(y) >= .05 else "0"), ha="center", va="bottom" if y >= 0 else "top", fontsize=12)
    if wn[0] == "乙":
        for x, (h, _) in enumerate(hows): A.text(x, 2.12, f"挑中真货 {next(r['skilled'] for r in rec if r['world'] == wn and r['how'] == h):.0%}", ha="center", fontsize=11.5)
    A.set_xticks(range(4), [b for _, b in hows], fontsize=11); A.set_title(t, fontsize=14, loc="left"); A.set_ylim(-.8, 2.3)
ax[0].set_ylabel("超额夏普（扣成本后）"); h, l = ax[0].get_legend_handles_labels(); fig.legend(h, l, loc="upper left", bbox_to_anchor=(.055, .915), ncol=2, frameon=False)
fig.suptitle("同样 240 次：真货少的时候，多换方向远胜死磕几个", x=.06, ha="left", fontsize=18, fontweight="bold"); fig.text(.06, .015, "本机日线，挑选段 2022-05～2024-06，后一段 2024-07～2025-12。没本事 = 把因子和股票的对应关系打乱；真有本事 = 打乱后注入很小的预测力。各抽 600 次取中位。", fontsize=10.5)
fig.subplots_adjust(left=.075, right=.97, top=.79, bottom=.19, wspace=.06); fig.savefig(OUT + "图4_广撒还是深挖.png", dpi=150)
