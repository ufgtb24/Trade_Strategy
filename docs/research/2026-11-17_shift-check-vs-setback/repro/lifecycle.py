"""10 条反馈的生命周期原始数据（研究用，只读）。

1. 修改记录：标注只经 read_annotations 读。对每个批次序号 n（pc 机器 1..through）用 as_of={pc: n} 重放，
   比较前后两个状态里这 10 条反馈的值，记下每次新建 / 改动（改了哪些键、app_ver 前后值）/ 删除，
   以及那次修改的引用（revs，含批次文件时间戳）。
2. 各版状态：用 repro/replay.json 的第 1、2、3 版 AppBuys，按**现行**判法 match.feedback_status 算（整族反馈
   用标注里现存的 reference；那 4 条的 reference 是 2026-11-17 票 18 才补上的，所以第 1、2 版这一列是
   「拿今天的判法回头算」，不是当时页面上显示的），另给范围里的买点天数。
用法（repo 根目录）：uv run python docs/research/2026-11-17_shift-check-vs-setback/repro/lifecycle.py
输出 repro/lifecycle.md。
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3]))
sys.path.insert(0, str(HERE))

from path2_web.app_run import AppBuys                     # noqa: E402
from path2_web.annotation import match                    # noqa: E402
from path2_web.annotation.store import read_annotations   # noqa: E402
from path2_web.config import load_config                  # noqa: E402
from trajectory import load                               # noqa: E402


def feedback_of(state, ids):
    out = {}
    for c in state["charts"]:
        for f in c.get("feedback", []):
            if f["id"] in ids:
                out[f["id"]] = {**f, "symbol": c["symbol"]}
    return out


def main():
    cfg = load_config()
    rp, picked = load()
    ids = set(picked)
    through = read_annotations(cfg)["machines"]["pc"]["through"]
    prev, hist = {}, {i: [] for i in ids}
    for n in range(1, through + 1):
        r = read_annotations(cfg, as_of={"pc": n})
        cur = feedback_of(r["state"], ids)
        for i in ids:
            a, b = prev.get(i), cur.get(i)
            if a == b:
                continue
            ref = r["revs"].get("feedback", {}).get(i)
            if a is None:
                hist[i].append((n, ref, "新建", f"app_ver {b['app_ver']}"))
            elif b is None:
                hist[i].append((n, ref, "删除", ""))
            else:
                keys = sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))
                extra = f"app_ver {a['app_ver']} → {b['app_ver']}" if "app_ver" in keys else f"app_ver 不变（{b['app_ver']}）"
                hist[i].append((n, ref, "改 " + "、".join(keys), extra))
        prev = cur

    L = ["# 10 条反馈的生命周期（原始数据）", "", "由 `repro/lifecycle.py` 生成。", "",
         "## 修改记录（read_annotations 按批次序号逐个重放）", "",
         "| 反馈 | 批次序号 | 修改引用（批次文件时间戳） | 动作 | 版本指纹 |", "|---|---|---|---|---|"]
    order = sorted(ids, key=lambda i: (picked[i]["symbol"], picked[i]["start"]))
    for i in order:
        for n, ref, act, extra in hist[i]:
            L.append(f"| {picked[i]['symbol']} {i} | {n} | {ref} | {act} | {extra} |")
    L += ["", "## 各版状态（现行判法回头算；范围里买点天数）", "",
          "| 反馈 | 第 1 版 | 第 2 版 | 第 3 版 |", "|---|---|---|---|"]
    for i in order:
        fb = picked[i]
        cells = []
        for v in ("v1", "v2", "v3"):
            b = AppBuys.from_dict({**rp["buys"][v][fb["symbol"]], "dates": rp["dates"][fb["symbol"]]})
            k = sum(fb["start"] <= d <= fb["end"] for d in b.buy_days)
            cells.append(f"{match.feedback_status(fb, b)}（范围里 {k} 天）")
        L.append(f"| {fb['symbol']} {i} {fb['target']} | " + " | ".join(cells) + " |")
    (HERE / "lifecycle.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
