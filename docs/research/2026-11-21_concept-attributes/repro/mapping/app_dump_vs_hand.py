"""一次性（只读）：同一条痕迹「冲高后吃掉阶跃涨幅大半」，app 里在役的 no_dump 尺子 vs 票 01 手工尺子 v2，
在票 01 的 8 处各读出多少。app 侧经 annotation-round 的 look.py（现工作区 app）取 plateau 候选 / hit 的
dump_ratio、keep_ratio、pullback 实测值；手工侧照 .scratch/feedback-atom-concept/scripts/01-recognize-v2.py 的口径重算。

用法：uv run python docs/research/2026-11-21_concept-attributes/repro/mapping/app_dump_vs_hand.py
"""
import re, subprocess, sys
import numpy as np
import pandas as pd
from path2_web.app_run import load_bars
from path2_web.config import load_config
from path2_web.data import TRAIN_END

DAYS = [("IXHL", "2025-08-29"), ("TNXP", "2024-12-30"), ("IXHL", "2025-07-25"), ("LUMN", "2024-08-09"),
        ("LUMN", "2024-08-12"), ("IZM", "2024-04-16"), ("CAPR", "2025-12-05"), ("GOVX", "2022-09-09"),
        ("JZ", "2023-02-17"), ("GOVX", "2024-08-20"), ("GOVX", "2024-09-17")]
cfg = load_config()


def hand(sym, a, b, day):
    """票 01 v2：峰值 = 阶跃内 max(close, open)；底 = 起点前一天收盘；价格直线；峰值后到当天任一天收盘最多吃掉几成。"""
    df = load_bars(cfg, sym)
    df = df[df.index <= pd.Timestamp(TRAIN_END)]
    c = df["close"]; top = df[["open", "close"]].max(axis=1)
    ia, ib, iday = (df.index.get_loc(pd.Timestamp(x)) for x in (a, b, day))
    if iday <= ib:
        return None
    base = c.iloc[ia - 1]
    ipk = int(np.argmax(top.iloc[ia:ib + 1].values)) + ia
    pk = top.iloc[ipk]
    eat = (pk - c.iloc[ipk:iday + 1]) / (pk - base)
    # 对照：同一口径改成对数
    eat_ln = (np.log(pk) - np.log(c.iloc[ipk:iday + 1])) / (np.log(pk) - np.log(base))
    return eat.max(), eat_ln.max()


STEP = re.compile(r"step (\d{4}-\d\d-\d\d)(?:～(\d{4}-\d\d-\d\d))?[;\]]")


def report(sym, day, a, b, raw):
    h = hand(sym, a, b, day)
    hs = "-" if h is None else f"{h[0]:.0%}（对数 {h[1]:.0%}）"
    print(f"{sym} {day} | 阶跃 {a}～{b} | app dump_ratio {raw} (门槛 0.7) | 手工 v2 最多吃掉 {hs} (门槛过半)")


for sym, day in DAYS:
    out = subprocess.run([sys.executable, ".claude/skills/annotation-round/scripts/look.py", "new_step", sym, day, day,
                          "--no-bars"], capture_output=True, text=True).stdout
    lines = out.splitlines()
    hit_seg = {}                       # 买点表：| 买点日 | hit 起点 | 各段 |
    for ln in lines:
        m = re.match(r"\| (\d{4}-\d\d-\d\d) \| \d{4}-\d\d-\d\d \| plateau ", ln)
        if m and (ms := STEP.search(ln)):
            hit_seg[m.group(1)] = (ms.group(1), ms.group(2) or ms.group(1))
    any_row = False
    for i, ln in enumerate(lines):
        if not (ln.startswith("| ") and "no_dump" in ln):
            continue
        head = [h.strip() for h in ln.strip("|").split("|")]
        jd = next(k for k, h in enumerate(head) if "no_dump" in h)
        is_hit = head[0] == "买点日"
        for row in lines[i + 2:]:
            if not row.startswith("| "):
                break
            cells = [x.strip() for x in row.strip("|").split("|")]
            raw = cells[jd].replace("✗", "").strip()
            if is_hit:
                seg = hit_seg.get(cells[0])
                if seg:
                    report(sym, day, seg[0], seg[1], raw + "（app 当天买）"); any_row = True
            else:
                ms = STEP.search(cells[1])
                if ms:
                    report(sym, day, ms.group(1), ms.group(2) or ms.group(1), raw); any_row = True
    if not any_row:
        print(f"{sym} {day} | app 这天没有 plateau 事件（阶跃还没完成，或连候选都没切出）")
