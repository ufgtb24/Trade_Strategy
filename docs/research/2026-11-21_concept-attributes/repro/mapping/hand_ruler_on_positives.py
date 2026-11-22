"""一次性（只读）：票 01 用户定下的派发量法（峰值 = 阶跃内 max(close,open)、底 = 起点前一天收盘、价格直线、
不限时间、截到当天、会话默认门槛过半）放到 new_step 的正样本日上，会不会把正样本认成派发。
对照 app 在役 no_dump 的 dump_ratio（门槛 0.7）。阶跃取现工作区 app 在样本日（或容差内最近买点日）hit 的 step 段。
标注经 read_annotations 读；app 经 look.py 跑。
"""
import re, subprocess, sys
import numpy as np
import pandas as pd
from path2_web.app_run import load_bars
from path2_web.config import load_config
from path2_web.data import TRAIN_END
from path2_web.annotation.store import read_annotations

cfg = load_config()
st = read_annotations(cfg)["state"]
pos = []
for ch in st["charts"]:
    for s in ch.get("samples", []):
        if s.get("pattern") == "new_step" and s.get("judgment") in ("pos", "positive"):
            pos.append((ch["symbol"], s["date"], s["id"]))
pos.sort()


def hand(sym, a, b, day):
    df = load_bars(cfg, sym)
    df = df[df.index <= pd.Timestamp(TRAIN_END)]
    c = df["close"]; top = df[["open", "close"]].max(axis=1)
    ia, ib, iday = (df.index.get_loc(pd.Timestamp(x)) for x in (a, b, day))
    if iday <= ib:
        return float("nan")
    base = c.iloc[ia - 1]
    ipk = int(np.argmax(top.iloc[ia:ib + 1].values)) + ia
    pk = top.iloc[ipk]
    return float(((pk - c.iloc[ipk:iday + 1]) / (pk - base)).max())


for sym, day, sid in pos:
    d0 = pd.Timestamp(day)
    lo, hi = (d0 - pd.Timedelta(days=6)).strftime("%Y-%m-%d"), (d0 + pd.Timedelta(days=6)).strftime("%Y-%m-%d")
    out = subprocess.run([sys.executable, ".claude/skills/annotation-round/scripts/look.py", "new_step", sym, lo, hi,
                          "--no-bars"], capture_output=True, text=True).stdout
    lines = out.splitlines()
    segs = {}
    for ln in lines:
        m = re.match(r"\| (\d{4}-\d\d-\d\d) \| (\d{4}-\d\d-\d\d) \| plateau .*?step (\d{4}-\d\d-\d\d)(?:～(\d{4}-\d\d-\d\d))?;", ln)
        if m:
            segs[m.group(1)] = (m.group(3), m.group(4) or m.group(3))
    dumps = {}
    for i, ln in enumerate(lines):
        if ln.startswith("| 买点日 |") and "no_dump" in ln:
            head = [h.strip() for h in ln.strip("|").split("|")]
            jd = next(k for k, h in enumerate(head) if "no_dump" in h)
            for row in lines[i + 2:]:
                if not row.startswith("| "):
                    break
                cells = [x.strip() for x in row.strip("|").split("|")]
                dumps[cells[0]] = cells[jd].replace("✗", "").strip()
            break
    if not segs:
        print(f"{sid} {sym} {day} | 容差内 app 没买")
        continue
    buy = min(segs, key=lambda x: abs(pd.Timestamp(x) - d0))
    a, b = segs[buy]
    h = hand(sym, a, b, buy)
    flag = "认成派发" if h > 0.5 else "-"
    print(f"{sid} {sym} 样本 {day} 买点 {buy} | 阶跃 {a}～{b} | 手工 v2 最多吃掉 {h:.0%} {flag} | app dump_ratio {dumps.get(buy, '?')}")
