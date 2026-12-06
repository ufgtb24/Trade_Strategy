"""摘要用的行首、原子、切法记录事实(path2_web/annotation/heads.py;原子反馈 spec 第 4 节、第 12 节「摘要多出的」)。

钉住的要求(都只做日期、K 线根数和 node 名的运算,不认事件类型):
- 范围:有切法记录的股票、有行首(挂 node 或现象时段)或切法记录的股票;只写字不挂行首的不算;别的 pattern 不算;
- 行首挂的 node 对着哪份切法记录:同一 node、用户那段或它见到的段的外包络和这一块见到的段相交;别的 node、不相交、
  这一块没有见到的段(none)都对不上;补认按形状(同一 node、两边的 ref 都有且相交)或样本日(这一行所在的样本的
  样本日就是补认记下的 sample_date)认,none 块、不带日期的补认都对得上,日期碰到块也不算;只有一边有 ref、或两边
  都没有,又不是说它的那个样本时对不上(同一只股票上两个 app 什么都没认出的正样本各补各的;拿掉重挂后块带上 ref,
  说它的那个样本照样认得回;同一次形状的两个正样本照旧共用一份);一块同时对着拨过的和补认时 block_cuts 两份都给、
  block_cut 取拨过的;record_day:样本是样本日,反馈没有;
- 「按你的切法」(hit_user_spans)只用拨过 / 认可的,补认、否认不算;
- 反馈的组(票 06):一行里接上了特征的每处引用(主动引用、自动匹配)进以特征编号为名的组(一行引用了两个特征就在两组);
  一处接上了特征的引用都没有的行(没有引用、只有退出的、只有没接上的主动引用)按行成组——共享的按共享标识、不共享的
  按「反馈编号/行号」;写着旧名的主动引用照名字历史认;旧反馈按 issue 值或反馈编号(里面的字对上特征名也照旧);
- 原话里的日期:YYYY-MM-DD、MM-DD(年份按这一处推)、两个日子用 → / 到 / ～ 连成一段;「3-5 天」「1.」不认;
- 两段的关系:重叠几根、相接、空档几根,起点终点各差几根;
- 现象时段的落点:截到当天、之后几根当天看不到、落在各 node 几根、各段之外的几根和那几天别的事件;整段在当天之后;
- 正样本冲突候选:正样本日落进切法记录的段或现象时段(到当天的按这一处的范围末日)。
"""
from __future__ import annotations

import pandas as pd

from path2_web.annotation import heads
from path2_web.app_run import HitBuys

D = pd.bdate_range("2025-07-01", "2025-09-30").strftime("%Y-%m-%d").tolist()
BARS = heads.Bars(D)


def _chart(symbol, samples=(), feedback=(), cuts=()):
    c = {"symbol": symbol, "boxes": [], "samples": list(samples)}
    if feedback:
        c["feedback"] = list(feedback)
    if cuts:
        c["annotated_cuts"] = list(cuts)
    return c


def _cut(node="step", seen=((D[0], D[4]),), pattern="p", **extra):
    return {"id": "c-pc-1", "pattern": pattern, "app_id": "a", "app_ver": "v", "node": node,
            "seen": [list(x) for x in seen], **extra}


def test_symbols_with_cuts_and_heads():
    head = {"pattern": "p", "lines": [{"body": ["x"], "nodes": [{"node": "step", "seen": [], "ver": "v"}]}]}
    stretch = {"pattern": "p", "lines": [{"body": [], "stretch": {"start": D[0], "end": D[1]}}]}
    text_only = {"pattern": "p", "lines": [{"body": ["只写字"]}]}
    state = {"charts": [_chart("AAA", feedback=[head]), _chart("BBB", samples=[stretch]), _chart("CCC", feedback=[text_only]),
                        _chart("DDD", cuts=[_cut()]), _chart("EEE", cuts=[_cut(pattern="q")]),
                        _chart("FFF", feedback=[{**head, "pattern": "q"}])]}
    assert heads.cut_symbols(state, "p") == {"DDD"}
    assert heads.head_symbols(state, "p") == {"AAA", "BBB", "DDD"}


def test_block_matches_cut_by_node_and_overlap():
    block = {"node": "step", "seen": [[D[0], D[4]]], "ver": "v"}
    assert heads.block_hits_cut(block, _cut(end=D[6]), None)                             # 见到的段相交
    assert heads.block_hits_cut(block, _cut(seen=((D[5], D[8]),), start=D[3]), None)     # 用户那段相交
    assert not heads.block_hits_cut(block, _cut(node="plat"), None)
    assert not heads.block_hits_cut(block, _cut(seen=((D[5], D[8]),)), None)
    assert not heads.block_hits_cut({**block, "seen": []}, _cut(), None)
    assert not heads.block_hits_cut({**block, "seen": []}, _cut(), D[2])                 # 样本日只管补认
    assert heads.block_cut(block, [_cut(node="plat"), {**_cut(), "id": "c-pc-2"}], None)["id"] == "c-pc-2"


def test_record_day_is_sample_date_only():
    assert heads.record_day({"id": "s-pc-1", "date": D[3], "judgment": "pos"}) == D[3]
    assert heads.record_day({"id": "f-pc-1", "start": D[3], "end": D[3], "target": "point"}) is None


def test_add_matches_block_by_shape_not_by_dates():
    ref = [D[1], D[2]]
    add = _cut(seen=(), add=True, ref=ref)
    none_block = {"node": "step", "seen": [], "ver": "v", "ref": [D[2], D[3]]}
    event_block = {"node": "step", "seen": [[D[10], D[12]]], "ver": "v", "ref": ref}
    assert heads.block_hits_cut(none_block, add, None)                                  # none 块:ref 相交
    assert heads.block_hits_cut(event_block, {**add, "start": D[20], "end": D[21]}, None)   # 带日期、日期在别处:照样是这一块的
    assert heads.block_hits_cut(event_block, add, None)                                 # 不带日期
    assert not heads.block_hits_cut({**event_block, "ref": [D[5], D[6]]}, add, None)    # 另一次形状
    assert not heads.block_hits_cut({**event_block, "node": "plat"}, add, None)
    assert not heads.block_hits_cut({"node": "step", "seen": [[D[1], D[2]]], "ver": "v"},
                                    {**add, "start": D[1], "end": D[2]}, None)          # 块没有 ref:日期碰上也不算
    bare = _cut(seen=(), add=True)
    assert not heads.block_hits_cut({"node": "step", "seen": [], "ver": "v"}, bare, D[3])   # 两边都没有 ref、又不带样本日
    assert not heads.block_hits_cut(none_block, bare, None)
    dialed = {**_cut(seen=((D[10], D[12]),), end=D[13]), "id": "c-pc-3"}
    assert heads.block_cut(event_block, [{**add, "id": "c-pc-2"}, dialed], None)["id"] == "c-pc-3"
    assert heads.block_cut(event_block, [{**add, "id": "c-pc-2"}], None)["id"] == "c-pc-2"
    both = heads.block_cuts(event_block, [{**add, "id": "c-pc-2"}, dialed], None)
    assert [c["id"] for c in both] == ["c-pc-3", "c-pc-2"]
    assert heads.block_cuts(event_block, [dialed], None) == (dialed, None)
    assert heads.block_cuts({**event_block, "node": "plat"}, [dialed], None) == (None, None)


def test_add_on_two_unrecognised_samples_stays_with_its_own_sample():
    """同一只股票、同一个 app,两个正样本(D[5]、D[9])这一天 app 什么都没认出(块没有 ref):第一个补的只认回第一个,
    第二个不认它;第二个自己补的一份(另一段日子)只认回第二个。"""
    none_block = {"node": "step", "seen": [], "ver": "v"}
    first = {**_cut(seen=(), add=True, start=D[2], end=D[4], sample_date=D[5]), "id": "c-pc-1"}
    second = {**_cut(seen=(), add=True, start=D[7], end=D[8], sample_date=D[9]), "id": "c-pc-2"}
    assert heads.block_hits_cut(none_block, first, D[5])
    assert not heads.block_hits_cut(none_block, first, D[9])
    assert heads.block_cuts(none_block, [first, second], D[5]) == (None, first)
    assert heads.block_cuts(none_block, [first, second], D[9]) == (None, second)
    assert heads.block_cuts(none_block, [first, second], None) == (None, None)     # 反馈:哪个样本都不是


def test_add_still_found_after_block_regains_ref():
    """拿掉重挂:说它的那个正样本上块按当前版重取、带上了基准 event 起止,补认(当时不带 ref)照样认得回;
    别的样本上同一次形状的块认不上它(补认没有 ref)。"""
    add = _cut(seen=(), add=True, start=D[2], end=D[4], sample_date=D[5])
    regained = {"node": "step", "seen": [[D[2], D[4]]], "ver": "v2", "ref": [D[1], D[4]], "seen_from": "hit"}
    assert heads.block_hits_cut(regained, add, D[5])
    assert not heads.block_hits_cut(regained, add, D[6])


def test_add_shared_by_samples_on_one_shape():
    """同一次形状(两边都有基准 event 起止且共用 K 线)的两个正样本照旧共用一份补认(补认记的是第一个的样本日)。"""
    add = _cut(seen=(), add=True, start=D[2], end=D[4], ref=[D[1], D[6]], sample_date=D[5])
    block = {"node": "step", "seen": [], "ver": "v", "ref": [D[3], D[8]]}
    assert heads.block_hits_cut(block, add, D[5])
    assert heads.block_hits_cut(block, add, D[9])
    assert not heads.block_hits_cut({**block, "ref": [D[20], D[22]]}, add, D[9])     # 另一次形状、不是说它的样本


def test_group_places_by_feature_shared_line_and_old_issue():
    features = [{"id": "w-pc-1", "name": "持续阴跌"}, {"id": "w-pc-2", "name": "回吐比例过大"},
                {"id": "w-pc-3", "name": "派发"}, {"id": "w-pc-4", "name": "企稳"}]
    picked = {
        "f-pc-1": {"lines": [{"body": [{"atom": "持续阴跌"}, "、", {"atom": "回吐比例过大"}, "，坐实派发"]},
                             {"body": ["没有引用"], "issue": "i-pc-9"}, {"body": ["也没有，不共享"]}]},
        "f-pc-2": {"lines": [{"body": ["没有引用"], "issue": "i-pc-9"}, {"body": [{"atom": "持续阴跌"}]}]},
        "f-pc-3": {"note": "旧的", "issue": "i-pc-1"}, "f-pc-4": {"note": "旧的", "issue": "i-pc-1"},
        "f-pc-5": {"note": "旧的，派发"},
        "f-pc-6": {"lines": [{"body": [{"atom": "没建的说法"}]}, {"body": ["后来", {"exit": "派发"}]},
                             {"body": [{"atom": "稳定"}, "了"]}]}}
    assert heads.group_places(picked, features, {"稳定": ["w-pc-4"]}) == [
        ("w-pc-1", [("f-pc-1", 1, 1), ("f-pc-2", 2, 1)]),
        ("w-pc-2", [("f-pc-1", 1, 2)]),
        ("w-pc-3", [("f-pc-1", 1, 3)]),                       # 「坐实派发」里的派发是自动匹配
        ("i-pc-9", [("f-pc-1", 2, None), ("f-pc-2", 1, None)]),
        ("f-pc-1/3", [("f-pc-1", 3, None)]),
        ("i-pc-1", [("f-pc-3", None, None), ("f-pc-4", None, None)]),
        ("f-pc-5", [("f-pc-5", None, None)]),                 # 旧写法照旧按 issue,不看里面的字
        ("f-pc-6/1", [("f-pc-6", 1, None)]),                  # 只有没接上的主动引用:按行成组
        ("f-pc-6/2", [("f-pc-6", 2, None)]),                  # 只有退出的:按行成组
        ("w-pc-4", [("f-pc-6", 3, 1)])]                       # 写着旧名的主动引用照名字历史认
    assert heads.group_places(picked, (), None)[0] == ("f-pc-1/1", [("f-pc-1", 1, None)])     # 没有特征:都按行成组


def test_text_dates_formats_and_years():
    near = ("2025-07-25", "2025-08-12")
    got = heads.text_dates("1. 阶跃终点不对\n2. 07-25 到 08-01 耗时较久，3-5 天；08-01 后阴跌；2023-01-05→2023-01-13；"
                           "day 2024-02-23；12-30～01-03；13-45", near)
    assert [(d["raw"], d["start"], d["end"], d["guessed"]) for d in got] == [
        ("07-25 到 08-01", "2025-07-25", "2025-08-01", True), ("08-01", "2025-08-01", "2025-08-01", True),
        ("2023-01-05→2023-01-13", "2023-01-05", "2023-01-13", False), ("2024-02-23", "2024-02-23", "2024-02-23", False),
        ("12-30～01-03", "2025-12-30", "2026-01-03", True)]   # 离这一处最近的那一年;终点早于起点取下一年
    # 给了图上最晚的一天:晚于它的年份不取
    (late,) = heads.text_dates("12-30", near, last="2025-12-31")
    assert late["start"] == "2025-12-30"
    (early,) = heads.text_dates("12-30", ("2025-12-01", "2025-12-31"), last="2025-12-20")
    assert early["start"] == "2024-12-30"


def test_odd_date_forms_listed_not_parsed():
    """「7月25日」「2025/07/25」「07/25」不按日期认,原样列出;「回吐 1/2」不算。"""
    assert heads.odd_dates("7月25日到8 月1号；2025/07/25；07/25；回吐 1/2") == ["7月25日", "8 月1号", "2025/07/25", "07/25"]
    assert heads.text_dates("7月25日；07/25", ("2025-07-01", "2025-07-31")) == []


def test_against_single_day_and_range():
    span = (D[5], D[9])
    assert heads.against({"start": D[7], "end": D[7]}, span, BARS) == {"inside": True, "before": 0, "after": 0}
    assert heads.against({"start": D[2], "end": D[2]}, span, BARS)["before"] == 3
    assert heads.against({"start": D[12], "end": D[12]}, span, BARS)["after"] == 3
    assert heads.against({"start": D[4], "end": D[7]}, span, BARS) == {"start_diff": -1, "end_diff": -2, "covers": 3,
                                                                         "total": 5}


def test_relation_overlap_adjoin_gap():
    assert heads.relation((D[0], D[5]), (D[3], D[9]), BARS) == {"kind": "overlap", "count": 3, "start_diff": 3,
                                                                 "end_diff": 4}
    assert heads.relation((D[0], D[5]), (D[6], D[9]), BARS)["kind"] == "adjoin"
    assert heads.relation((D[0], D[5]), (D[9], D[12]), BARS) == {"kind": "gap", "count": 3, "start_diff": 9,
                                                                  "end_diff": 7}


def test_shape_groups_by_hits_or_ref():
    a, b, c = ({**_cut(), "id": "c-pc-1", "ref": [D[0], D[0]]}, {**_cut(node="plat"), "id": "c-pc-2"},
               {**_cut(node="bo"), "id": "c-pc-3", "ref": [D[0], D[0]]})
    d = {**_cut(node="bo", seen=((D[40], D[41]),)), "id": "c-pc-4"}
    groups = heads.shape_groups([a, b, c, d], {"c-pc-1": {"hits": [0]}, "c-pc-2": {"hits": [0, 1]}})
    assert [[x["id"] for x in g] for g in groups] == [["c-pc-1", "c-pc-2", "c-pc-3"], ["c-pc-4"]]


def test_landing_clips_to_day_counts_nodes_and_outside():
    hit = HitBuys(spans=((D[0], D[0]),), buy_days=(D[12],),
                  nodes={"step": ((D[0], D[4]),), "plat": ((D[5], D[14]),)})
    node_spans = {"step": ((D[0], D[4]), (D[20], D[22])), "plat": ((D[5], D[14]),), "bo": ((D[18], D[18]),)}
    names = ("bo", "step", "plat")
    got = heads.landing((D[3], D[16]), D[12], hit, node_spans, names, BARS)
    assert got["visible"] == (D[3], D[12]) and got["after"] == 4
    assert got["nodes"] == [{"node": "step", "count": 2, "span": (D[3], D[4])}, {"node": "plat", "count": 8, "span": (D[5], D[12])}]
    assert got["outside"] == 0
    far = heads.landing((D[3], D[25]), D[25], hit, node_spans, names, BARS)
    assert far["outside"] == 11 and far["others"] == [{"node": "bo", "span": (D[18], D[18])},
                                                       {"node": "step", "span": (D[20], D[22])}]
    later = heads.landing((D[13], D[16]), D[12], hit, node_spans, names, BARS)
    assert later["visible"] is None and later["after"] == 4
    mine = heads.landing((D[3], D[12]), D[12], hit, node_spans, names, BARS, user={"step": (D[0], D[6])})
    assert mine["nodes"][0] == {"node": "step", "count": 4, "span": (D[3], D[6])}


def test_hit_user_spans_skips_adds_and_denies():
    """「按你的切法」只用拨过 / 认可的:补认说的是另一次,带日期、碰上这个 hit 里这个 node 的事件也不算,也顶不掉排在
    后面的拨过的那份;否认没有段,不算。"""
    hit = HitBuys(spans=((D[0], D[0]),), buy_days=(D[12],), nodes={"step": ((D[0], D[4]),), "plat": ((D[5], D[14]),)})
    add = {**_cut(seen=(), add=True, start=D[2], end=D[6]), "id": "c-pc-2"}
    dialed = _cut(end=D[6])
    deny = {**_cut(node="plat", seen=((D[5], D[14]),), deny=True), "id": "c-pc-3"}
    assert heads.hit_user_spans(hit, [add]) == {}
    assert heads.hit_user_spans(hit, [add, dialed, deny]) == {"step": (D[0], D[6])}


def test_pos_conflicts_in_cut_span_and_stretch():
    s1 = {"id": "s-pc-1", "date": D[3]}
    s2 = {"id": "s-pc-2", "date": D[30]}
    cuts = [_cut(end=D[5]), {**_cut(node="plat", seen=((D[20], D[25]),)), "id": "c-pc-2", "deny": True}]
    stretches = [("f-pc-1", 2, {"start": D[28], "to_day": True}, D[31])]
    got = heads.pos_conflicts([s2, s1], cuts, stretches)
    assert [(x["sample"]["id"], x["what"], x["span"]) for x in got] == [
        ("s-pc-1", "cut", (D[0], D[5])), ("s-pc-2", "stretch", (D[28], D[31]))]


def test_line_text_reads_exits_as_plain_words():
    """原话里行里的退出({exit: 字},存储模块说明「退出……」)的字照样算进这一行的字。"""
    line = {"body": ["持续", {"exit": "放量", "prior": "atom"}, "了", {"atom": "派发"}, {"exit": "企稳"}]}
    assert heads.line_text(line) == "持续放量了派发企稳"
