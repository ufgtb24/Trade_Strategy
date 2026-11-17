"""方案乙第 2 稿的判红法（designer 指定；研究用，只读），在第 3 版真数据上跑三例。

判红法（designer 原文）：
- 范围里有买点 → 红（放行清单管不到范围里）；
- 否则，取同一次形状（match.same_shape_hits）上范围外的买点日，减掉放行清单里的日子，还剩 → 红；
- 剩不下 → 不红；
- 其余照现行 feedback_status（point / range、认不出同一次形状的 lost 都不动）。
不红时写出现行 feedback_status 的非 matched 状态；同一次形状上的买点全被放行时写 unmatched（放行）。

三例：
1. 第 3 版 QBTS f-pc-92，放行清单 = [2025-05-08, 2025-05-09]：应不红；
2. 同一条，人为在当前买点里加一天 2025-03-28，算作同一次形状（阶跃 03-11～03-17）上的一个 hit，清单不变：应红；
3. 第 3 版其余 3 条整族反馈，清单为空：应与 J0 相同。
用法（repo 根目录）：uv run python docs/research/2026-11-17_shift-check-vs-setback/repro/whitelist_rule.py
输出 repro/whitelist_rule.md。
"""
from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3]))
sys.path.insert(0, str(HERE))

from path2_web.app_run import AppBuys, HitBuys          # noqa: E402
from path2_web.annotation import match                  # noqa: E402
from trajectory import load                             # noqa: E402


def judge(fb, buys: AppBuys, allow) -> tuple[str, str]:
    """返回 (结论, 说明)。结论：红 / 不红（并写状态）。"""
    j0 = match.feedback_status(fb, buys)
    in_range = [d for d in buys.buy_days if fb["start"] <= d <= fb["end"]]
    if in_range:
        return "红", f"范围里有买点 {', '.join(in_range)}"
    if fb["target"] != "family":
        return ("红" if j0 == "matched" else f"不红（{j0}）"), "point / range 照现行"
    shape = match.same_shape_hits(fb, buys)
    outside = sorted({d for i in shape for d in buys.hits[i].buy_days if not fb["start"] <= d <= fb["end"]})
    left = [d for d in outside if d not in set(allow)]
    if left:
        return "红", f"同一次形状上范围外买点 {outside}，放行后还剩 {left}"
    if outside:
        return "不红（unmatched，放行）", f"同一次形状上范围外买点 {outside} 全在放行清单里"
    return (f"不红（{j0}）" if j0 != "matched" else "红"), f"同一次形状上没有范围外买点；照现行 {j0}"


def main():
    rp, picked = load()
    ab = {s: AppBuys.from_dict({**b, "dates": rp["dates"][s]}) for s, b in rp["buys"]["v3"].items()}
    rows = []
    q = picked["f-pc-92"]
    allow = ["2025-05-08", "2025-05-09"]
    r, why = judge(q, ab["QBTS"], allow)
    rows.append(("1", "QBTS f-pc-92", allow, "不红", r, why, match.feedback_status(q, ab["QBTS"])))

    b = ab["QBTS"]
    step = next(h.spans for i, h in enumerate(b.hits) if i in match.same_shape_hits(q, b))
    fam = next(s for s, h in zip(rp["hit_starts"]["v3"]["QBTS"], b.hits) if h.spans == step and h.buy_days)
    fams = {k: tuple(v) for k, v in b.families.items()}
    fams[fam] = tuple(sorted(set(fams.get(fam, ())) | {"2025-03-28"}))
    b2 = replace(b, families=fams, hits=b.hits + (HitBuys(spans=step, buy_days=("2025-03-28",)),))
    r, why = judge(q, b2, allow)
    rows.append(("2", "QBTS f-pc-92（加一个 hit：阶跃 03-11～03-17，买 2025-03-28）", allow, "红", r, why,
                 match.feedback_status(q, b2)))

    for fid in ("f-pc-74", "f-pc-90", "f-pc-95"):
        fb = picked[fid]
        r, why = judge(fb, ab[fb["symbol"]], [])
        j0 = match.feedback_status(fb, ab[fb["symbol"]])
        rows.append(("3", f"{fb['symbol']} {fid}", [], "红" if j0 == "matched" else f"不红（{j0}）", r, why, j0))

    L = ["# 方案乙第 2 稿判红法：第 3 版三例", "", "由 `repro/whitelist_rule.py` 生成。", "",
         "| 例 | 反馈 | 放行清单 | 应为 | 算得 | 依据 | 现行 J0 |", "|---|---|---|---|---|---|---|"]
    for ex, name, al, want, got, why, j0 in rows:
        ok = "✓" if got.startswith(want.split("（")[0]) and (want == got or "（" not in want or want == got) else "✗"
        L.append(f"| {ex} | {name} | {', '.join(al) or '空'} | {want} | {got} {ok} | {why} | {j0} |")
    (HERE / "whitelist_rule.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
