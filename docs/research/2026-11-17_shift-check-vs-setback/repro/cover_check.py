"""只看新版能不能认出「同一次」（研究用，只读）：对范围里已经不买的反馈，新版里还在买的 hit 中，
有没有哪个 hit 的整段（hit 起点到它的买点日）盖住了反馈范围里的某一天；再对照它的阶跃和原阶跃（整族存下的 /
单点、范围现推的）是否共用 K 线。用来回答：判「同一次形状」是否必须拿着旧版现场。

hit 的整段 = [hit 起点, 买点日]（new_step 的 hit 从旧平台起到当天）；只取买点日在范围外的 hit。
用法（repo 根目录）：uv run python docs/research/2026-11-17_shift-check-vs-setback/repro/cover_check.py
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3]))
sys.path.insert(0, str(HERE))
from trajectory import load, ref_of, overlaps  # noqa: E402


def main():
    rp, picked = load()
    for ver in ("v2", "v3"):
        print(f"## {ver}")
        for fid, fb in sorted(picked.items(), key=lambda kv: (kv[1]["symbol"], kv[1]["start"])):
            b, starts = rp["buys"][ver][fb["symbol"]], rp["hit_starts"][ver][fb["symbol"]]
            if any(fb["start"] <= d <= fb["end"] for d in (x for h in b["hits"] for x in h["buy_days"])):
                continue
            ref, derived = ref_of(fb, rp)
            found = []
            for h, s in zip(b["hits"], starts):
                for d in h["buy_days"]:
                    if s <= fb["end"] and d >= fb["start"]:      # [s, d] 与范围有交集
                        same = any(overlaps(a, r) for a in h["spans"] for r in ref)
                        found.append((d, s, tuple(map(tuple, h["spans"])), same))
            print(f"- {fb['symbol']} {fid} {fb['target']} {fb['start']}～{fb['end']}：", end="")
            if not found:
                print("新版没有在买的 hit 盖住范围")
                continue
            print("; ".join(f"{d} 起于 {s} 阶跃 {sp} {'同原阶跃' if same else '别的阶跃'}"
                            + ("（原阶跃是推出的）" if derived else "") for d, s, sp, same in sorted(set(found))))


if __name__ == "__main__":
    main()
