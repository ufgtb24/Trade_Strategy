"""行首挂的 node 的块字段:例子文件 fixtures/head_block_examples.json 的后端那一半。

块字段(见到的段、对应的基准 event 起止、来源)只读每个 hit 的四样——起点日期、买点日、基准 event 起止、各 node 的
事件起止。前端 path2_web_ui/src/annotate/lineHeads.ts 的 hitShapes 从单股预览的结果换出这四样;后端由
path2_web/app_run.py 的 app_buys(nodes=True) 给(HitBuys 的 buy_days、spans、nodes,起点取 res.hits 的 start_idx)。
这一处当前版不买时,见到的段先退到没成买点的候选:前端 candidateShapes、后端 candidate_buys 给每个候选的同样四样。
这里核两边对同一份例子换出的一样(例子里写好的 hit_shapes、cand_shapes;前端那一半见
path2_web_ui/tests/annotate.head-block-examples.spec.ts),取法本身照例子文件的 cases 写的答案。
几个 node 共用一条流时(B18 的 pk:事件的 node_id 记成 bo、绑在 hit 的键 pk 下),按键归 pk、不归 bo。
"""
from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest

from path2_web.app_run import app_buys, candidate_buys, candidate_events

DOC = json.loads((Path(__file__).parent / "fixtures" / "head_block_examples.json").read_text(encoding="utf-8"))


class _Ev:
    """假事件:起止下标、node_id,和按槽名给 child 的 child_slots()(app_buys 只用这些);iid 是例子里的事件编号。"""

    def __init__(self, iid, node_id, s, e):
        self.iid, self.node_id, self.start_idx, self.end_idx = iid, node_id, s, e
        self._slots: dict = {}

    def child_slots(self):
        return self._slots


def _run():
    """把例子文件里序列化形状的结果还原成 app_buys 认的假结果:(res, win)。"""
    a = DOC["analysis"]
    evs = {e["instance_id"]: _Ev(e["instance_id"], e["node_id"], e["start_idx"], e["end_idx"]) for e in a["events"]}
    for e in a["events"]:
        evs[e["instance_id"]]._slots = {k: tuple(evs[i] for i in ids) for k, ids in (e.get("child_refs") or {}).items()}
    hits = [SimpleNamespace(start_idx=h["start_idx"], node_index={k: evs[i] for k, i in h["node_index"].items()})
            for h in a["hits"]]
    names = sorted({e["node_id"] for e in a["events"]} | {k for h in a["hits"] for k in h["node_index"]})
    res = SimpleNamespace(hits=hits, events=tuple(evs[i] for i in a["top"]),
                          spec=SimpleNamespace(nodes=[SimpleNamespace(node_id=n) for n in names]))
    return res, pd.DataFrame({"date": pd.to_datetime(DOC["days"])})


@pytest.mark.parametrize("hid", sorted(DOC["hit_shapes"]))
def test_app_buys_gives_the_same_four_things_per_hit(hid):
    res, win = _run()
    buys = app_buys(res, win, DOC["end_node"], reference=DOC["reference"], nodes=True)
    i = [h["hit_id"] for h in DOC["analysis"]["hits"]].index(hid)
    hb = buys.hits[i]
    got = {"start": buys.dates[res.hits[i].start_idx], "buys": list(hb.buy_days),
           "refs": [list(sp) for sp in hb.spans],
           "nodes": {k: [list(sp) for sp in v] for k, v in hb.nodes.items()}}
    assert got == DOC["hit_shapes"][hid]


def _four(buys, start_idx, hb) -> dict:
    return {"start": buys.dates[start_idx], "buys": list(hb.buy_days), "refs": [list(sp) for sp in hb.spans],
            "nodes": {k: [list(sp) for sp in v] for k, v in hb.nodes.items()}}


def test_candidate_buys_gives_the_same_four_things_per_candidate():
    """没成买点的候选:没被任何 hit 绑着的复合事件,按事件的先后;每个的四样与例子文件的 cand_shapes 一致。"""
    res, win = _run()
    cands = candidate_events(res, DOC["end_node"])
    buys = candidate_buys(res, win, DOC["end_node"], reference=DOC["reference"])
    assert [e.iid for e in cands] == list(DOC["cand_shapes"])
    assert len(buys.hits) == len(cands)
    for e, hb in zip(cands, buys.hits):
        assert _four(buys, e.start_idx, hb) == DOC["cand_shapes"][e.iid], e.iid


def test_candidates_skip_composites_with_an_empty_buy_slot():
    """买点那个槽是空的复合事件(一个买点日都没有)不算候选;不带槽的 end_node 取那个 node 本身的事件。"""
    res, _ = _run()
    e = next(x for x in res.events if x.iid == "plat_20_26#0")
    kept = e._slots
    e._slots = {**kept, "today": ()}
    try:
        assert "plat_20_26#0" not in [x.iid for x in candidate_events(res, DOC["end_node"])]
    finally:
        e._slots = kept
    assert [x.iid for x in candidate_events(res, "plat")] == list(DOC["cand_shapes"])
