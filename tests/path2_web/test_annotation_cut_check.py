"""切法记录的每版核对(path2_web/annotation/cut_check.py 的 check_cut;`.scratch/feedback-atom-concept/spec.md`
第 6 节「切法记录的每版核对」、Testing Decisions 第 2 条)。

钉住的要求(只报事实,只比日期、K 线根数和 node 名;容差 0 根,一律报差几根,差几根 = app 那天的交易日下标减
用户那天的,负数是 app 早):
- 归类各一例:一组且动过的头都对上(follows)、一头差 1 根(off)、一段盖住两组(split)、一段只是一组的一部分
  (merged)、这一次没了(not_found)、node 没了(node_gone);
- 跟着买点日走的那一头在几个 hit 里各是哪天、变不变,如实报出(不当成对上,也不被并成一个值);
- 否认:这一版不再认出 / 还认出(没越出那段)/ 被并进更大的同名事件,三种事实各一例;
- 认同一次形状:按存下的 ref 认,和用户那段不共用 K 线的也报得出差几根;认不出时退到这个 node 的事件与用户那段共用
  K 线的 hit;切的是基准 node 时两路一直都算(ref 只碰到前一段时,后一段照样算进来),别的 node 不并(相邻形状的
  复合事件本来就重叠,不把另一次形状的 hit 算进来);候选(不在任何 hit 里的事件)和用户那段共用 K 线的照样算组、
  算「切成几段」,但只在没有 hit 绑这个 node 时才拿来报各头是哪天;没用上的短候选不把「跟上」报成别的;
- 补认:带日期的照常比两头;不带日期的只看这次形状里有没有这个 node;认不出形状时核不了(kind 为 None);
- 取 AppBuys 时没带各 node 的事件 → 报错,不当成 node 没了;
- 输入能从 round 文件存下的 JSON 还原:AppBuys.to_dict / from_dict 往返后核对结果不变。
"""
from __future__ import annotations

import json

import pandas as pd
import pytest

from path2_web.annotation import cut_check as cc
from path2_web.app_run import AppBuys, HitBuys

D = pd.bdate_range("2025-01-02", periods=60).strftime("%Y-%m-%d").tolist()


def _sp(a, b):
    return (D[a], D[b])


# 合成的一版 app:node 是 plat(复合事件)、step(基准 node)、today(买点),另有一个只显示、从不进 hit 的 pk。
#   h0、h1:同一次阶跃 5～7,plat 终点跟着各自的买点日走(12、14);
#   h2、h3:阶跃被切成两段 20～21、23～25(各一个 hit);
#   h4:一段大阶跃 30～38;
#   不在任何 hit 里的:阶跃 6～6(落在 h0、h1 那段阶跃里)、27～28、40～41,pk 50～51。
BUYS = AppBuys(
    families={D[3]: (D[12], D[14]), D[19]: (D[27],), D[22]: (D[28],), D[29]: (D[39],)}, dates=tuple(D),
    reference="step",
    hits=(HitBuys(spans=(_sp(5, 7),), buy_days=(D[12],),
                  nodes={"plat": (_sp(3, 12),), "step": (_sp(5, 7),), "today": (_sp(12, 12),)}),
          HitBuys(spans=(_sp(5, 7),), buy_days=(D[14],),
                  nodes={"plat": (_sp(3, 14),), "step": (_sp(5, 7),), "today": (_sp(14, 14),)}),
          HitBuys(spans=(_sp(20, 21),), buy_days=(D[27],),
                  nodes={"plat": (_sp(19, 27),), "step": (_sp(20, 21),), "today": (_sp(27, 27),)}),
          HitBuys(spans=(_sp(23, 25),), buy_days=(D[28],),
                  nodes={"plat": (_sp(22, 28),), "step": (_sp(23, 25),), "today": (_sp(28, 28),)}),
          HitBuys(spans=(_sp(30, 38),), buy_days=(D[39],),
                  nodes={"plat": (_sp(29, 39),), "step": (_sp(30, 38),), "today": (_sp(39, 39),)})),
    ref_spans=(_sp(5, 7), _sp(6, 6), _sp(20, 21), _sp(23, 25), _sp(27, 28), _sp(30, 38), _sp(40, 41)),
    node_spans={"plat": (_sp(3, 12), _sp(3, 14), _sp(19, 27), _sp(22, 28), _sp(29, 39)),
                "step": (_sp(5, 7), _sp(6, 6), _sp(20, 21), _sp(23, 25), _sp(27, 28), _sp(30, 38), _sp(40, 41)),
                "today": (_sp(12, 12), _sp(14, 14), _sp(27, 27), _sp(28, 28), _sp(39, 39)),
                "pk": (_sp(50, 51),)},
    node_names=("plat", "step", "today", "pk"))


def _cut(node, seen, **kw):
    """一份切法记录(日期用 D 的下标写);ref 给下标对时存成这次形状的基准 event 起止。"""
    v = {"id": "c-pc-1", "pattern": "p", "app_id": "a", "app_ver": "v", "node": node,
         "seen": [[D[a], D[b]] for a, b in seen]}
    for k in ("start", "end"):
        if k in kw:
            v[k] = D[kw.pop(k)]
    if "ref" in kw:
        a, b = kw.pop("ref")
        v["ref"] = [D[a], D[b]]
    v.update(kw)
    return v


def _row(hit, day, diff):
    return {"hit": hit, "day": D[day], "diff": diff}


def test_follows_when_every_moved_end_matches_in_every_hit():
    """一组且动过的头都对上:两个 hit 绑的是同一段阶跃,并成一组,两头在两个 hit 里都和用户的同一天、差 0 根。
    那段里另有一个没用上的短候选 6～6:照样列进组里、算共用 K 线的一组,但各头是哪天只看 hit,不把「跟上」报成别的。"""
    got = cc.check_cut(_cut("step", [(5, 7)], start=5, end=7, ref=(5, 7)), BUYS)
    assert got["kind"] == cc.FOLLOWS and got["shape"] == "ref" and got["hits"] == [0, 1]
    assert got["groups"] == [{"spans": [[D[5], D[7]]], "hits": [0, 1]}, {"spans": [[D[6], D[6]]], "hits": []}]
    assert got["ends"] == {"start": {"user": D[5], "app": [_row(0, 5, 0), _row(1, 5, 0)], "varied": False},
                           "end": {"user": D[7], "app": [_row(0, 7, 0), _row(1, 7, 0)], "varied": False}}
    assert (got["overlaps"], got["inside"], got["deny"]) == (2, True, None)


def test_one_bar_off_is_reported_not_swallowed():
    """一头差 1 根:容差 0 根,照报差几根;JZ 那样两头都和 app 不同时两头各报(起点 app 早 1 根、终点 app 早 2 根)。"""
    got = cc.check_cut(_cut("step", [(5, 7)], end=8, ref=(5, 7)), BUYS)
    assert got["kind"] == cc.OFF
    assert got["ends"] == {"end": {"user": D[8], "app": [_row(0, 7, -1), _row(1, 7, -1)], "varied": False}}
    jz = cc.check_cut(_cut("step", [(5, 7)], start=6, end=9, ref=(5, 7)), BUYS)
    assert jz["kind"] == cc.OFF and jz["span"] == [D[6], D[9]]
    assert [r["diff"] for r in jz["ends"]["start"]["app"]] == [-1, -1]
    assert [r["diff"] for r in jz["ends"]["end"]["app"]] == [-2, -2]


def test_one_span_covering_two_groups_is_split():
    """一段盖住两组:用户的阶跃 20～25 在这一版被切成 20～21、23～25 两段(两个 hit),两组彼此不共用 K 线。存下的 ref
    (写下时那一版的阶跃 20～22)只碰到前一段;后一段的 hit 靠它的阶跃和用户那段共用 K 线照样算进来。各 hit 里
    起点一个对上、一个晚 3 根,如实各报。"""
    got = cc.check_cut(_cut("step", [(20, 22)], end=25, ref=(20, 22)), BUYS)
    assert got["kind"] == cc.SPLIT and got["shape"] == "ref" and got["hits"] == [2, 3]
    assert got["overlaps"] == 2 and not got["inside"]
    assert got["ends"]["end"] == {"user": D[25], "app": [_row(2, 21, -4), _row(3, 25, 0)], "varied": True}
    both = cc.check_cut(_cut("step", [(20, 25)], start=20, ref=(20, 25)), BUYS)
    assert both["kind"] == cc.SPLIT and both["hits"] == [2, 3]
    assert both["ends"]["start"] == {"user": D[20], "app": [_row(2, 20, 0), _row(3, 23, 3)], "varied": True}


def test_other_nodes_do_not_pull_in_the_neighbouring_shape():
    """切的不是基准 node 时只按 ref 认:plat 19～27(h2 那次阶跃)和下一次形状 h3 的 plat 22～28 重叠,也不把 h3 算进来;
    ref 认不出时才退到 plat 与用户那段共用 K 线的 hit。"""
    got = cc.check_cut(_cut("plat", [(19, 27)], end=27, ref=(20, 21)), BUYS)
    assert got["hits"] == [2] and got["shape"] == "ref" and got["kind"] == cc.FOLLOWS
    assert got["ends"] == {"end": {"user": D[27], "app": [_row(2, 27, 0)], "varied": False}}
    fallback = cc.check_cut(_cut("plat", [(19, 27)], end=27), BUYS)
    assert fallback["hits"] == [2, 3] and fallback["shape"] == "overlap"


def test_unused_candidate_inside_the_span_counts_as_a_piece():
    """GOVX 那种:用户的阶跃 27→38 里,这一版买点用的是 30～38 那段(h4),前面 27～28 是一段没进任何 hit 的候选。
    两段彼此不共用 K 线 → 一段被切成几段(split);各头是哪天只报 hit 的(终点对上),候选列在组里、hits 为空。"""
    got = cc.check_cut(_cut("step", [(27, 28)], end=38, ref=(27, 28)), BUYS)
    assert got["kind"] == cc.SPLIT and got["shape"] == "overlap" and got["hits"] == [4]
    assert got["groups"] == [{"spans": [[D[30], D[38]]], "hits": [4]}, {"spans": [[D[27], D[28]]], "hits": []}]
    assert got["ends"] == {"end": {"user": D[38], "app": [_row(4, 38, 0)], "varied": False}}


def test_one_span_inside_a_bigger_group_is_merged():
    """一段只是一组的一部分:用户的 32～34 整个落在这一版的大阶跃 30～38 里。"""
    got = cc.check_cut(_cut("step", [(32, 34)], start=32, ref=(32, 34)), BUYS)
    assert got["kind"] == cc.MERGED and got["inside"] and got["overlaps"] == 1
    assert got["ends"]["start"]["app"] == [_row(4, 30, -2)]


def test_this_occurrence_gone_and_node_gone():
    """这一次没了:存下的形状认不出、这个 node 也没有和用户那段共用 K 线的事件;node 没了:app 的 node 名里没有它
    (即使这一处有基准 event,也先报 node 没了)。"""
    gone = cc.check_cut(_cut("step", [(45, 46)], start=45, ref=(45, 46)), BUYS)
    assert (gone["kind"], gone["shape"], gone["hits"], gone["groups"]) == (cc.NOT_FOUND, None, [], [])
    assert gone["ends"] == {"start": {"user": D[45], "app": [], "varied": False}}      # 动过的头照列,app 那边没有可比的
    renamed = cc.check_cut(_cut("old_step", [(5, 7)], start=5, ref=(5, 7)), BUYS)
    assert renamed["kind"] == cc.NODE_GONE and renamed["shape"] == "ref" and renamed["groups"] == []


def test_end_following_buy_day_varies_across_hits():
    """跟着买点日走的那一头:用户认可 plat 终点 12(h0 的买点日),h1 的 plat 终点跟着它的买点日到 14。两个 hit
    各报各的(0 根、晚 2 根)、varied 为真;不当成对上(follows),也不当成「被并进更大的一段」(有一组正好是用户那段)。"""
    got = cc.check_cut(_cut("plat", [(3, 12)], end=12, ref=(5, 7)), BUYS)
    assert got["ends"] == {"end": {"user": D[12], "app": [_row(0, 12, 0), _row(1, 14, 2)], "varied": True}}
    assert got["groups"] == [{"spans": [[D[3], D[12]]], "hits": [0]}, {"spans": [[D[3], D[14]]], "hits": [1]}]
    assert got["kind"] == cc.OFF and got["overlaps"] == 2


def test_deny_three_facts():
    """否认三种事实:不再认出(没有和否认那段共用 K 线的事件)、还认出(有,没越出那段)、被并进更大的同名事件
    (有,越出那段)。查的是这个 node 的全部事件,不论在不在 hit 里。"""
    gone = cc.check_cut(_cut("step", [(45, 46)], deny=True), BUYS)
    assert gone["kind"] == cc.NOT_FOUND and gone["deny"] == {"events": [], "exceeded": False}
    still = cc.check_cut(_cut("step", [(40, 41)], deny=True), BUYS)            # 40～41 不在 hit 里,照样算认出
    assert still["kind"] == cc.OFF and still["deny"] == {"events": [[D[40], D[41]]], "exceeded": False}
    merged = cc.check_cut(_cut("step", [(32, 34)], deny=True), BUYS)
    assert merged["kind"] == cc.MERGED and merged["deny"] == {"events": [[D[30], D[38]]], "exceeded": True}
    assert merged["span"] == [D[32], D[34]] and merged["ends"] == {}
    assert cc.check_cut(_cut("old_step", [(32, 34)], deny=True), BUYS)["kind"] == cc.NODE_GONE


def test_shape_by_ref_reports_bars_even_without_shared_bars():
    """先按存下的 ref 认同一次形状:用户把阶跃挪到 1～2,和这一版的阶跃 5～7 不共用 K 线,也报得出两头各差几根。"""
    got = cc.check_cut(_cut("step", [(5, 7)], start=1, end=2, ref=(5, 7)), BUYS)
    assert got["shape"] == "ref" and got["overlaps"] == 0 and got["kind"] == cc.OFF
    assert [r["diff"] for r in got["ends"]["start"]["app"]] == [4, 4]
    assert [r["diff"] for r in got["ends"]["end"]["app"]] == [5, 5]


def test_fallback_to_node_events_then_candidates():
    """没存 ref 时只按这个 node 的事件与用户那段共用 K 线认 hit;同一次形状的 hit 都没绑这个 node 时,各头是哪天
    取候选(不在任何 hit 里的事件,hit 记 None)。用户把终点拨短 1 根,用户那段整个落在 app 那段里、
    那段比它大,照归类先后记 merged,差几根照报;拨长 1 根记 off。"""
    got = cc.check_cut(_cut("step", [(30, 38)], end=37), BUYS)
    assert got["shape"] == "overlap" and got["hits"] == [4] and got["kind"] == cc.MERGED
    assert got["ends"]["end"]["app"] == [_row(4, 38, 1)]
    longer = cc.check_cut(_cut("step", [(30, 38)], end=39), BUYS)
    assert longer["kind"] == cc.OFF and longer["ends"]["end"]["app"] == [_row(4, 38, -1)]
    pk = cc.check_cut(_cut("pk", [(50, 51)], end=52), BUYS)
    assert pk["shape"] == "overlap" and pk["hits"] == [] and pk["groups"] == [{"spans": [[D[50], D[51]]], "hits": []}]
    assert pk["ends"]["end"]["app"] == [_row(None, 51, -1)] and pk["kind"] == cc.OFF
    by_ref = cc.check_cut(_cut("pk", [(50, 51)], end=51, ref=(5, 7)), BUYS)   # 按 ref 认出,hit 没绑 pk,也取候选
    assert by_ref["shape"] == "ref" and by_ref["kind"] == cc.FOLLOWS


def test_add_with_and_without_dates():
    """补认带日期照常比两头;不带日期只看这次形状里有没有这个 node(有记 follows,没有记 not_found),
    认不出形状时核不了(kind 为 None)。"""
    dated = cc.check_cut(_cut("step", [], add=True, start=30, end=38), BUYS)
    assert dated["kind"] == cc.FOLLOWS and dated["shape"] == "overlap"
    missing = cc.check_cut(_cut("step", [], add=True, start=45, end=46), BUYS)
    assert missing["kind"] == cc.NOT_FOUND
    here = cc.check_cut(_cut("today", [], add=True, ref=(5, 7)), BUYS)
    assert here["span"] is None and here["kind"] == cc.FOLLOWS and here["ends"] == {}
    none_here = cc.check_cut(_cut("pk", [], add=True, ref=(5, 7)), BUYS)
    assert none_here["kind"] == cc.NOT_FOUND
    assert cc.check_cut(_cut("step", [], add=True), BUYS)["kind"] is None


def test_needs_node_events_and_survives_json_round_trip():
    """AppBuys 没带各 node 的事件(取时没用 nodes=True、或旧 round 文件)→ 报错;带了的经 to_dict / JSON /
    from_dict 往返后核对结果逐键相同(round 文件存下的就够核对)。没带时 to_dict 与旧格式逐键相同。"""
    from dataclasses import replace

    bare = replace(BUYS, hits=tuple(replace(h, nodes={}) for h in BUYS.hits), node_spans={}, node_names=())
    with pytest.raises(ValueError):
        cc.check_cut(_cut("step", [(5, 7)], end=8), bare)
    assert set(bare.to_dict()) == {"families", "dates", "reference", "hits", "ref_spans"}
    assert all(set(h) == {"spans", "buy_days"} for h in bare.to_dict()["hits"])
    back = AppBuys.from_dict(json.loads(json.dumps(BUYS.to_dict())))
    for cut in (_cut("plat", [(3, 12)], end=12, ref=(5, 7)), _cut("step", [(20, 25)], start=20, ref=(20, 25)),
                _cut("step", [(32, 34)], deny=True), _cut("pk", [(50, 51)], end=52)):
        assert cc.check_cut(cut, back) == cc.check_cut(cut, BUYS)
