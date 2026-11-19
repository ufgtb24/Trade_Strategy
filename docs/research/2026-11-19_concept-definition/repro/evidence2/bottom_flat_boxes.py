"""一次性：「底部平稳」4 个框的描述性读数（n=4，只作描述，不是阈值研究）。只读。
- 框长（交易日数）；框止与 app 当前切法下阶跃起点的距离（阶跃起点由 look.py 读出，手抄在 STEP 里）；
- 定义三条各取一个直白读数：
  ① 长期相对低位：框止收盘在此前 250 根收盘区间里的位置（0 = 最低，1 = 最高）；
  ② 波动变小：框内日对数收益绝对值中位数 ÷ 框前同长度一段的；另报按价格（|Δclose| 中位数）的同比，因 11-05 研究发现两把尺子方向可相反；
  ③ 水平不变：框内首尾收盘对数变化，对照框前同长度一段的首尾对数变化。
用法：uv run python bottom_flat_boxes.py
"""
import numpy as np
from path2_web.config import load_config
from path2_web.app_run import load_bars

BOXES = [("CRNC", "b-pc-42", "2024-05-08", "2024-11-19"), ("KULR", "b-pc-85", "2023-12-06", "2024-03-13"),
         ("KULR", "b-pc-79", "2024-04-11", "2024-11-12"), ("DXYZ", "b-pc-100", "2024-08-26", "2024-11-05")]
# app 当前版（指纹 32dd64edf923d266）下、框后最近一个被买的 hit 的阶跃起点（look.py 读出）
STEP = {"b-pc-42": "2024-11-20", "b-pc-85": "2024-03-20", "b-pc-79": "2024-11-20", "b-pc-100": "2024-11-04"}

cfg = load_config()
for sym, bid, s, e in BOXES:
    df = load_bars(cfg, sym)
    idx = df.index if not "date" in df.columns else df["date"]
    dates = [str(x)[:10] for x in idx]
    i0, i1 = dates.index(s), dates.index(e)
    L = i1 - i0 + 1
    c = df["close"].to_numpy(float)
    st = dates.index(STEP[bid])
    lo = max(0, i1 - 249)
    win = c[lo:i1 + 1]
    pos = (c[i1] - win.min()) / (win.max() - win.min())
    r = np.abs(np.diff(np.log(c)))
    dpx = np.abs(np.diff(c))
    p0 = max(1, i0 - L)
    vol_ratio = np.median(r[i0:i1]) / np.median(r[p0 - 1:i0 - 1]) if i0 - p0 > 5 else float("nan")
    px_ratio = np.median(dpx[i0:i1]) / np.median(dpx[p0 - 1:i0 - 1]) if i0 - p0 > 5 else float("nan")
    drift_in = np.log(c[i1] / c[i0])
    drift_pre = np.log(c[i0] / c[p0]) if i0 - p0 > 5 else float("nan")
    print(f"{sym} {bid} {s}→{e}: 框长 {L} 根；框前对照段 {i0 - p0} 根；框止→阶跃起点 {st - i1:+d} 根（阶跃起点 {STEP[bid]}）；"
          f"①位置 {pos:.2f}；②波动比（百分比尺子）{vol_ratio:.2f}、（价格尺子）{px_ratio:.2f}；"
          f"③框内首尾 {drift_in:+.2f}、框前同长 {drift_pre:+.2f}（对数）")

# 补：框内按时间四等分的收盘（看框起点是不是包着下跌的尾巴）
for sym, bid, s, e in BOXES:
    df = load_bars(cfg, sym)
    dates = [str(x)[:10] for x in df.index]
    i0, i1 = dates.index(s), dates.index(e)
    L = i1 - i0 + 1
    c = df["close"]
    pts = [i0, i0 + L // 4, i0 + L // 2, i0 + 3 * L // 4, i1]
    q = c.iloc[i0 + L // 4:i1 + 1].to_numpy(float)
    print(sym, bid, "四等分收盘", [(dates[i], round(float(c.iloc[i]), 2)) for i in pts],
          f"；去掉前 1/4 后首尾对数变化 {np.log(q[-1] / q[0]):+.2f}")
