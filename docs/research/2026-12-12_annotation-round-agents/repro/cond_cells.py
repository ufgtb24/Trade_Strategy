"""一次性实验(研究用,不入正式代码):「还没评的日子」里「译出的条件」两格能不能由脚本算出。

对几条反馈:范围里每天买没买、没买的卡在哪条 where(只看这条反馈译出的那几条),还没评的每天这几条 where 的实测值。
复用 look.py 的求值函数(走势无关,按谓词 meta 求值)。只读:跑现在的 app、读训练段副本。

    uv run python docs/research/2026-12-12_annotation-round-agents/repro/cond_cells.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / ".claude/skills/annotation-round/scripts"))
import look  # noqa: E402

from path2.eval import _resolve_end_events  # noqa: E402
from path2_web.annotation.revision import FIRST_DAY, LABEL_HORIZON  # noqa: E402
from path2_web.app_run import run_app, solving_nodes  # noqa: E402
from path2_web.config import load_config  # noqa: E402
from path2_web.data import TRAIN_END  # noqa: E402
from path2_web.discovery import PatternRegistry  # noqa: E402
import pandas as pd  # noqa: E402

CASES = [
    # (股票, 反馈范围起, 止, 译出的 where, 还没评的日子)
    ("CAPR", "2025-12-05", "2025-12-05", ["plateau.big_wait"],
     ["2025-12-10", "2025-12-15", "2025-12-17", "2025-12-18", "2025-12-22", "2025-12-24", "2025-12-26",
      "2025-12-29", "2025-12-31"]),
    ("CRNC", "2025-01-07", "2025-01-30", ["plateau.settled", "plateau.small_pullback"], ["2025-02-10"]),
    ("CYPH", "2025-10-23", "2025-10-28", ["plateau.small_pullback"], ["2025-10-14"]),
]


def leaf_text(fn, ev):
    leaves = look._leaves(getattr(fn, "meta", None), ev)
    passed = bool(fn(ev))
    if not leaves:
        return ("过" if passed else "✗"), passed
    return "；".join(f"{lab} {val} {rule}{'' if ok or ok is None else ' ✗'}" for lab, rule, val, ok in leaves), passed


def main():
    cfg = load_config()
    reg = PatternRegistry("path2_apps")
    mod = reg.get("new_step")
    params = mod.load_params()
    for sym, a, b, wheres, days in CASES:
        res, win, meta = run_app(mod, cfg, sym, FIRST_DAY, TRAIN_END, params, LABEL_HORIZON)
        spec, end_node = res.spec, meta["end_node"]
        day = pd.to_datetime(win["date"]).dt.strftime("%Y-%m-%d").tolist()
        by = {n.node_id: n for n in spec.nodes}
        fns = {f"{nid}.{cid}": (nid, fn) for nid in by for cid, fn in by[nid].where}
        hit_by_day = {}
        for h in res.hits:
            for ev in _resolve_end_events(h, end_node):
                for i in range(ev.start_idx, ev.end_idx + 1):
                    hit_by_day.setdefault(day[i], []).append(h)
        bound = {id(e) for h in res.hits for e in (h.node_index or {}).values()}
        solving = solving_nodes(spec)
        print(f"\n### {sym} 范围 {a}～{b}，译出的条件 {wheres}")
        print("在你标的那几天：")
        for d in [x for x in day if a <= x <= b]:
            if d in hit_by_day:
                h = hit_by_day[d][0]
                cells = [f"{w}: {leaf_text(fns[w][1], dict(h.node_index)[fns[w][0]])[0]}" for w in wheres
                         if fns[w][0] in dict(h.node_index)]
                print(f"  {d} 还在买（{'｜'.join(cells)}）")
                continue
            cands = [e for e in res.events if e.node_id in solving and id(e) not in bound and day[e.end_idx] == d]
            mine = [e for e in cands if e.node_id in {fns[w][0] for w in wheres}]
            if not cands:
                print(f"  {d} 没买：连候选都没切出来")
                continue
            blocked = []
            for e in mine:
                for w in wheres:
                    if fns[w][0] != e.node_id:
                        continue
                    txt, ok = leaf_text(fns[w][1], e)
                    if not ok:
                        blocked.append(f"{w}（{txt}）")
            others = []
            for e in cands:
                for cid, fn in by[e.node_id].where:
                    w = f"{e.node_id}.{cid}"
                    if w not in wheres and not fn(e):
                        others.append(w)
            print(f"  {d} 没买：候选 {len(cands)} 个；译出的条件挡的 {blocked or '无'}；别的条件没过 {sorted(set(others)) or '无'}")
        print("还没评的日子，译出的条件这天：")
        for d in days:
            hs = hit_by_day.get(d)
            if not hs:
                print(f"  {d} 这一版不买（不该出现在还没评里）")
                continue
            h = hs[0]
            ni = dict(h.node_index)
            cells = [f"{w}: {leaf_text(fns[w][1], ni[fns[w][0]])[0]}" for w in wheres if fns[w][0] in ni]
            print(f"  {d} 过了（{'｜'.join(cells)}）")


if __name__ == "__main__":
    main()
