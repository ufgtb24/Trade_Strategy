"""反馈状态判法、样本 match 的 Python 版、app 版本指纹与「跑 app 取买点日」(spec 6.13「状态判法」「检查·判法」、
`app_ver` 条)。

钉住的要求:
- 样本 match:sample_match 逐例给出 fixtures/match_examples.json 里写好的答案(前端 compareRead.ts 的 matchOf
  过同一份文件,见 path2_web_ui/tests/annotate.match-examples.spec.ts);距离按 K 线根数算,样本日不是交易日 → unmatched;
- 反馈状态:point 当天有买点 matched、只有前后一天有 unmatched;range 边界内外;family 按基准 node 认同一次形状:
  决策票 16「拦什么、放什么」表逐行一例;用户的逐天判断(还算 upheld / 不算 cleared)按决策票 17 的表逐行、
  坏的拦住与正常的放过两面各一例(同一次形状上没评过的日子 unjudged、还算的朱红、不算的不计、第三态里还算的
  朱红、范围里记不算);一天、一段的反馈存了形状起止就和整族反馈一个规矩(决策票 17 结论 5:没评过的 unjudged、
  认不出 lost),没存的只按范围判、不进第三态;连同一条反馈收进来的 hit(feedback_hits)、按天拆开的买点日
  (feedback_check)和新建整族、一天、一段的反馈要存的基准 event 起止,都照 fixtures/reference_examples.json 写好的
  答案(前端 annotate/feedback.ts 过同一份
  文件,见 path2_web_ui/tests/annotate.reference-examples.spec.ts);例子文件里的日子只写四组,用户正样本日那一组
  (match.POS_SAMPLE)没写的当空;朱红 = matched 且没挂「定义改过」;
- 用户自己的正样本日(pos_days):范围外、同一次形状上、还没评的那天归正样本日一组、不计(全被吃掉、形状还认得出
  记 unmatched,不是 lost);范围里的、说过还算的、说过不算的照旧;不传与传空逐字一样;样本删掉(不再传)那天回到
  unjudged;一天、一段的反馈没存基准 event 起止时这一组恒空;反馈收进来的 hit 同样扣掉正样本日(例子文件里写
  「正样本日」的几例,前端 feedbackHits 过同一批);
- app_ver:改 `.py`、改默认参数文件、增删 `.py` 会变;改 mapping.yaml、另存的参数文件、增删 __pycache__ 不变;
- app_buys:买点日 = 每个 hit 的买点事件跨度里的每一根(与前端 buyDaysOf 同口径,含 'node.slot' 的写法),
  族按 hit 起点分;每个 hit 的基准 event 取 hit 绑定的事件及其直接子段里基准 node 的,全部基准 event 不论档位、
  不论在不在 hit 里(与前端读序列化结果取到的一致);没声明基准 node 时这两样为空;能 JSON 往返,旧 round 文件
  (没有这两样)读得出;参与求解的 node(solving_nodes)含与它共用一条流、记在兄弟名下的;
- run_app:读的行情不晚于训练段末日;读不到行情时抛的异常分得清目录缺、股票缺、代码不合格。
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from path2_web import app_run
from path2_web.annotation import match as m
from path2_web.app_run import AppBuys, HitBuys, app_buys, run_app, solving_nodes
from path2_web.app_version import app_ver
from tests.path2_web.conftest import TRAIN_END, data_cfg

FIXTURES = Path(__file__).parent / "fixtures"
EXAMPLES = json.loads((FIXTURES / "match_examples.json").read_text(encoding="utf-8"))
DAYS = EXAMPLES["days"]
TOL = EXAMPLES["params"]


# ───────────────────────── 样本 match:例子文件 ─────────────────────────
def _example_args(c: dict):
    date = DAYS[c["day"]] if "day" in c else c["date"]
    buy_days = [DAYS[i] for h in c["hits"] for i in h]
    return date, c["judgment"], buy_days


@pytest.mark.parametrize("case", EXAMPLES["cases"], ids=[c["name"] for c in EXAMPLES["cases"]])
def test_sample_match_examples(case):
    date, judgment, buy_days = _example_args(case)
    assert m.sample_match(date, judgment, buy_days, DAYS, tol=TOL) == case["expect"], case["why"]


def test_examples_cover_both_judgments_both_answers_and_non_trading_day():
    cases = EXAMPLES["cases"]
    assert len({c["name"] for c in cases}) == len(cases)
    assert {(c["judgment"], c["expect"]) for c in cases} == {
        ("pos", "matched"), ("pos", "unmatched"), ("neg", "matched"), ("neg", "unmatched")}
    assert any("date" in c and c["date"] not in DAYS for c in cases)


def test_sample_match_default_tolerance_is_module_constants():
    """省略 tol 时用本模块的 POS_TOL / NEG_TOL。"""
    days = DAYS[:20]
    for judgment, lim in (("pos", m.POS_TOL), ("neg", m.NEG_TOL)):
        assert m.sample_match(days[5], judgment, [days[5 + lim]], days) == "matched"
        assert m.sample_match(days[5], judgment, [days[5 + lim + 1]], days) == "unmatched"
    with pytest.raises(ValueError):
        m.sample_match(days[5], "maybe", [days[5]], days)


# ───────────────────────── 反馈状态 ─────────────────────────
D = pd.bdate_range("2025-01-02", periods=30).strftime("%Y-%m-%d").tolist()
#                 族起点   → 买点日
BUYS = AppBuys(families={D[0]: (D[6], D[7]),          # 一族在买:第 6、7 根
                         D[12]: ()},                   # 一族有 hit、但一天都不买
               dates=tuple(D))


def _fb(target, start, end, family_start=None):
    v = {"id": "f-pc-1", "target": target, "start": start, "end": end}
    if family_start is not None:
        v["family_start"] = family_start
    return v


def test_point_on_buy_day_matched_neighbours_unmatched():
    assert m.feedback_status(_fb("point", D[6], D[6]), BUYS, None) == "matched"
    assert m.feedback_status(_fb("point", D[5], D[5]), BUYS, None) == "unmatched"   # 买点前一天
    assert m.feedback_status(_fb("point", D[8], D[8]), BUYS, None) == "unmatched"   # 买点后一天


def test_range_boundaries():
    assert m.feedback_status(_fb("range", D[7], D[10]), BUYS, None) == "matched"    # 起点正好是买点
    assert m.feedback_status(_fb("range", D[2], D[6]), BUYS, None) == "matched"     # 终点正好是买点
    assert m.feedback_status(_fb("range", D[8], D[15]), BUYS, None) == "unmatched"  # 紧挨着买点之后
    assert m.feedback_status(_fb("range", D[1], D[5]), BUYS, None) == "unmatched"   # 紧挨着买点之前


def test_family_in_range_and_without_reference():
    # 只看日期:范围里有买点就 matched,不管是不是这一族的、存没存基准 event 起止
    assert m.feedback_status(_fb("family", D[4], D[6], family_start=D[3]), BUYS, None) == "matched"
    # 范围外起点相同的那一族还在买,但这条没存基准 event 起止(BUYS 也没取基准 event)→ lost,不退回按起点对
    assert m.feedback_status(_fb("family", D[9], D[11], family_start=D[0]), BUYS, None) == "lost"


def test_feedback_status_bad_input():
    with pytest.raises(ValueError):
        m.feedback_status(_fb("week", D[1], D[2]), BUYS, None)


# ───────────────────────── 整族反馈按基准 node:例子文件 ─────────────────────────
REF = json.loads((FIXTURES / "reference_examples.json").read_text(encoding="utf-8"))


class _Ev:
    """假事件:起止下标、node_id,和按槽名给 child 的 child_slots()(_resolve_end_events、reference_events 只用这些)。"""

    def __init__(self, node_id, s, e, slots=None):
        self.node_id, self.start_idx, self.end_idx = node_id, s, e
        self._slots = slots or {}

    def child_slots(self):
        return self._slots


def _ref_run():
    """把例子文件里序列化形状的结果还原成 app_buys 认的假结果:(res, win)。top 里的是各条流的事件(res.events),
    child_refs 还原成 child_slots。"""
    a = REF["analysis"]
    evs = {e["instance_id"]: _Ev(e["node_id"], e["start_idx"], e["end_idx"]) for e in a["events"]}
    for e in a["events"]:
        evs[e["instance_id"]]._slots = {k: tuple(evs[i] for i in ids) for k, ids in (e.get("child_refs") or {}).items()}
    hits = [SimpleNamespace(start_idx=h["start_idx"], node_index={k: evs[i] for k, i in h["node_index"].items()})
            for h in a["hits"]]
    res = SimpleNamespace(hits=hits, events=tuple(evs[i] for i in a["top"]))
    return res, pd.DataFrame({"date": pd.to_datetime(REF["days"])})


@pytest.mark.parametrize("case", REF["cases"], ids=[c["name"] for c in REF["cases"]])
def test_reference_examples(case):
    res, win = _ref_run()
    buys = app_buys(res, win, REF["end_node"], reference=case["declared"])
    fb = {"id": "f-pc-1", **case["feedback"]}
    verdict, pos, cuts = case.get("verdict"), case.get("pos_days"), case.get("cuts")
    status, days = m.feedback_check(fb, buys, verdict, pos_days=pos, cuts=cuts)
    assert status == case["expect"]["status"], case["why"]
    assert m.feedback_status(fb, buys, verdict, pos_days=pos, cuts=cuts) == status
    if "days" in case["expect"]:
        assert days == {m.POS_SAMPLE: [], **case["expect"]["days"]}, case["why"]
    ids = [h["hit_id"] for h in REF["analysis"]["hits"]]
    assert [ids[i] for i in m.feedback_hits(fb, buys, verdict, pos_days=pos, cuts=cuts)] == case["expect"]["hits"], \
        case["why"]
    # 收进来的 hit = 有一个买点日落在 in_range / upheld / unjudged 里的(颜色由它们定,牵出的也是它们)
    counted = set(days["in_range"]) | set(days["upheld"]) | set(days["unjudged"])
    assert bool(case["expect"]["hits"]) == bool(counted), case["why"]


@pytest.mark.parametrize("fam", REF["families"], ids=[str(f["start"]) for f in REF["families"]])
def test_reference_spans_of_a_family(fam):
    """后端各 hit 的基准 event 起止,按族合起来(去重、不合并)= 前端新建整族反馈时存下的。"""
    res, win = _ref_run()
    buys = app_buys(res, win, REF["end_node"], reference=REF["reference"])
    starts = [h["start_idx"] for h in REF["analysis"]["hits"]]
    got = sorted({tuple(sp) for h, st in zip(buys.hits, starts) if st == fam["start"] for sp in h.spans})
    assert [list(sp) for sp in got] == fam["spans"]


@pytest.mark.parametrize("rng", REF["ranges"], ids=[f"{r['start']}~{r['end']}" for r in REF["ranges"]])
def test_reference_spans_of_a_day_or_range(rng):
    """后端买点日落在 [start, end] 里的那些 hit 的基准 event 起止,合起来(去重、不合并)= 前端新建一天、一段的反馈
    (和拖边改起止)时存下的。"""
    res, win = _ref_run()
    buys = app_buys(res, win, REF["end_node"], reference=REF["reference"])
    got = sorted({tuple(sp) for h in buys.hits if any(rng["start"] <= d <= rng["end"] for d in h.buy_days)
                  for sp in h.spans})
    assert [list(sp) for sp in got] == rng["spans"], rng["why"]


def test_reference_examples_cover_the_table():
    """票 16「拦什么、放什么」表里判法管的每一行都有例子;三态都有,收进来的 hit 有空有不空。"""
    rows = {c["row"] for c in REF["cases"]}
    assert {"QBTS f-pc-92", "IXHL f-pc-90", "CRNC f-pc-74、LUMN f-pc-95 / 现行规则不变", "起点碰巧同一天",
            "单根阶跃挪开", "reference 从 step 改成别的", "票 18 补存之前的那 4 条", "存了两段",
            "切成两段(V16-1 兜底)", "同起点不同终点"} <= rows
    assert {c["expect"]["status"] for c in REF["cases"]} == {"matched", "unjudged", "unmatched", "lost"}
    assert len({c["name"] for c in REF["cases"]}) == len(REF["cases"])


def test_verdict_examples_cover_the_table():
    """决策票 17「拦什么、放什么」表里关于状态、归本票的各行都有例子,坏的拦住与正常的放过两面都有;
    一天的反馈也有逐天判断的例子;按天拆开的四组日子各在某个例子里出现过。"""
    rows = {c["row"] for c in REF["cases"]}
    assert {"票17 QBTS 两天记还算", "票17 同上没有记录", "票17 两天记不算", "票17 多出一天不在记录里",
            "票17 范围里记不算", "票17 范围里在买没有记录", "票17 第三态记还算"} <= rows
    by_row: dict = {}
    for c in REF["cases"]:
        by_row.setdefault(c["row"], set()).add(c["expect"]["status"])
    assert {"matched", "unmatched"} <= by_row["票17 范围里记不算"]          # 记不算的那几天不计,其余照旧朱红
    assert {"matched", "lost"} <= by_row["票17 第三态记还算"]               # 记还算且在买朱红,不买照旧 lost
    assert any(c["feedback"]["target"] == "point" and "verdict" in c for c in REF["cases"])
    for k in ("in_range", "upheld", "unjudged", "cleared"):
        assert any(c["expect"].get("days", {}).get(k) for c in REF["cases"]), k


def test_pos_day_examples_cover_the_four_cases():
    """例子文件里正样本日的几例:范围外未评、范围里、说过还算、说过不算、没存形状起止各有;正样本日一组出现过;
    只剩正样本日(和不算)的那几例状态 unmatched、收进来的 hit 为空(前端 feedbackHits 过同一批)。"""
    pos = [c for c in REF["cases"] if "pos_days" in c]
    assert {c["row"] for c in pos} == {"正样本日 范围外未评", "正样本日 范围里", "正样本日 说过还算",
                                       "正样本日 说过不算", "正样本日 一天一段只按范围"}
    assert any(c["expect"]["days"]["pos_sample"] for c in pos)
    eaten = [c for c in pos if c["expect"]["status"] == "unmatched" and c["expect"]["days"]["pos_sample"]]
    assert eaten and all(c["expect"]["hits"] == [] for c in eaten)
    assert {c["expect"]["status"] for c in pos} >= {"matched", "unjudged", "unmatched"}


def test_point_range_reference_examples_cover_the_table():
    """决策票 17 结论 5:一天、一段的反馈存了形状起止就和整族反馈一个规矩(表里点一天的 CAPR 那行,另有一段、跨两次
    形状、认不出记 lost),没存的只按范围判、不进第三态(表里「还没补存」那行)。两种 target 都有、带与不带都有。"""
    pr = [c for c in REF["cases"] if c["feedback"]["target"] in ("point", "range")]
    by_row: dict = {}
    for c in pr:
        by_row.setdefault(c["row"], set()).add(c["expect"]["status"])
    assert {"unjudged", "unmatched"} <= by_row["票21 点一天的 CAPR"]          # 没记录等用户判,记不算就改好了
    assert {"unjudged", "matched"} <= by_row["票21 一段存了形状起止"]
    assert {"unmatched", "lost"} <= by_row["票21 存了形状起止的一天一段"]     # 认得出不买 / 认不出交会话
    assert "票21 跨两次形状" in by_row
    with_ref = {(c["feedback"]["target"], c["expect"]["status"]) for c in pr if "reference" in c["feedback"]}
    assert {"point", "range"} == {t for t, _ in with_ref} and "lost" in {s for _, s in with_ref}
    # 没存的只按范围判:不进第三态,范围外同一次形状在买也不进 unjudged
    without = {c["expect"]["status"] for c in pr if "reference" not in c["feedback"]}
    assert without <= {"matched", "unmatched"} and "unmatched" in without
    assert len(REF["ranges"]) >= 3 and any(len(r["spans"]) > 1 for r in REF["ranges"]) \
        and any(not r["spans"] for r in REF["ranges"])


def test_cut_examples_cover_the_ticket_13_rows():
    """实施票 13 的几例(并上切法记录)都在:只和切法记录共用 K 线的还没评、并上不是替换、另一次形状的记录不并、
    认得出就不进第三态(全记不算是 unmatched,不是 lost)、否认 / 补认 / 别的 node 上的不并。"""
    by_row: dict = {}
    for c in REF["cases"]:
        if "cuts" in c:
            by_row.setdefault(c["row"], set()).add(c["expect"]["status"])
    assert by_row == {"票13 只和切法记录共用 K 线": {"unjudged"}, "票13 并上不是替换": {"unjudged"},
                      "票13 另一次形状的切法记录": {"unjudged"}, "票13 认得出就不进第三态": {"unmatched", "unjudged"},
                      "票13 只并基准 node 上拨过或认可过的": {"lost"}}


@pytest.mark.parametrize("case", [c for c in REF["cases"] if "cuts" in c], ids=lambda c: c["name"])
def test_cuts_change_only_what_the_union_adds(case):
    """不带切法记录时,这几例照旧按现行规则判(各自 why 里写的「不并上时」);带上也不改反馈存下的起止。"""
    res, win = _ref_run()
    buys = app_buys(res, win, REF["end_node"], reference=case["declared"])
    fb = {"id": "f-pc-1", **json.loads(json.dumps(case["feedback"]))}
    before = json.dumps(fb, sort_keys=True)
    plain = m.feedback_check(fb, buys, case.get("verdict"))
    with_cuts = m.feedback_check(fb, buys, case.get("verdict"), cuts=case["cuts"])
    assert json.dumps(fb, sort_keys=True) == before                      # 切法记录不写进存下的起止
    assert m.feedback_check(fb, buys, case.get("verdict"), cuts=[]) == plain
    assert m.feedback_check(fb, buys, case.get("verdict"), cuts=None) == plain
    want_plain = {"票13 只和切法记录共用 K 线": "unmatched", "票13 并上不是替换": "unjudged",
                  "票13 另一次形状的切法记录": "unjudged", "票13 只并基准 node 上拨过或认可过的": "lost"}
    if case["row"] in want_plain:
        assert plain[0] == want_plain[case["row"]], case["why"]
    else:                                                                 # 认得出就不进第三态:不并上是 lost
        assert plain[0] == "lost" and with_cuts[0] in ("unmatched", "unjudged"), case["why"]


def test_shape_spans_add_only_linked_reference_cuts():
    """认同一次形状用的起止 = 存下的起止 + 这一次形状上基准 node 拨过或认可过的切法的用户那段;认不了存下的起止
    (没存、或基准 node 换了)时为 None,不因切法记录而认出。"""
    res, win = _ref_run()
    buys = app_buys(res, win, REF["end_node"], reference="step")
    fb = {"id": "f-pc-1", "target": "family", "start": "2025-03-07", "end": "2025-03-07", "family_start": "2025-02-27",
          "reference": {"node": "step", "spans": [["2025-02-28", "2025-03-04"]]}}
    mine = {"id": "c-pc-1", "pattern": "p", "app_id": "a", "app_ver": "v", "node": "step",
            "seen": [["2025-02-28", "2025-03-04"]], "end": "2025-03-06"}
    spans = m.reference_spans_with_cuts
    assert spans(fb, buys, [mine]) == [["2025-02-28", "2025-03-04"], ("2025-02-28", "2025-03-06")]
    moved_away = {**mine, "start": "2025-03-20", "end": "2025-03-21", "ref": ["2025-02-28", "2025-03-04"]}
    assert spans(fb, buys, [moved_away])[1:] == [("2025-03-20", "2025-03-21")]   # 靠 ref / seen 认出是这一次
    assert spans({**fb, "reference": {"node": "plat", "spans": fb["reference"]["spans"]}}, buys, [mine]) is None
    no_ref = {k: v for k, v in fb.items() if k != "reference"}
    assert spans(no_ref, buys, [mine]) is None
    assert m.feedback_check({**no_ref, "target": "range"}, buys, None, cuts=[mine])[0] == "unmatched"   # 只按范围判


def test_pattern_cuts_groups_by_symbol_and_pattern():
    """重放状态里这个 pattern 的切法记录按股票分;别的 pattern 的、没有切法记录的股票不出现。"""
    cut = {"id": "c-pc-1", "pattern": "p", "app_id": "a", "app_ver": "v", "node": "step", "seen": [], "add": True}
    state = {"charts": [{"symbol": "AAA", "boxes": [], "samples": [], "annotated_cuts": [cut, {**cut, "id": "c-pc-2",
                                                                                              "pattern": "q"}]},
                        {"symbol": "BBB", "boxes": [], "samples": []},
                        {"symbol": "CCC", "boxes": [], "samples": [], "annotated_cuts": [{**cut, "pattern": "q"}]}]}
    assert m.pattern_cuts(state, "p") == {"AAA": [cut]}
    assert m.pattern_cuts(state, "z") == {}


def test_verdict_cleared_wins_over_upheld_on_the_same_day():
    """同一天两样都记了(mapping 的形状检查本来不让)时「不算」优先,状态、拆开的日子与收进来的 hit 说法一致。"""
    res, win = _ref_run()
    buys = app_buys(res, win, REF["end_node"], reference="step")
    fb = {"id": "f-pc-1", "target": "point", "start": "2025-01-29", "end": "2025-01-29"}
    both = {"upheld": ["2025-01-30"], "cleared": ["2025-01-30"]}
    assert m.feedback_check(fb, buys, both) == ("unmatched", {"in_range": [], "upheld": [], "unjudged": [],
                                                              "cleared": ["2025-01-30"], m.POS_SAMPLE: []})
    assert m.feedback_hits(fb, buys, both) == []


# ───────────────────────── 用户自己的正样本日 ─────────────────────────
# 一族:基准 event 在第 2 根,买点日第 10~13 根(同一次形状);另有一个不在这一族的 hit 在第 20 根买
PD = pd.bdate_range("2025-03-03", periods=30).strftime("%Y-%m-%d").tolist()
PBUYS = AppBuys(families={PD[2]: (PD[10], PD[11], PD[12], PD[13]), PD[18]: (PD[20],)}, dates=tuple(PD),
                hits=(HitBuys(spans=((PD[2], PD[2]),), buy_days=(PD[10], PD[11], PD[12], PD[13])),
                      HitBuys(spans=((PD[18], PD[18]),), buy_days=(PD[20],))),
                ref_spans=((PD[2], PD[2]), (PD[18], PD[18])), reference="step")


def _pfb(start, end, target="range", ref=True):
    """一条反馈;ref 为 True 时存下同一次形状(基准 node step,第 2 根那一段)。"""
    v = {"id": "f-pc-1", "target": target, "start": start, "end": end}
    if target == "family":
        v["family_start"] = PD[2]
    if ref:
        v["reference"] = {"node": "step", "spans": [[PD[2], PD[2]]]}
    return v


def _days(in_range=(), upheld=(), unjudged=(), cleared=(), pos=()):
    return {"in_range": list(in_range), "upheld": list(upheld), "unjudged": list(unjudged),
            "cleared": list(cleared), m.POS_SAMPLE: list(pos)}


def test_pos_days_out_of_range_unjudged_go_to_their_own_group():
    """范围外、同一次形状上、还没评、又是正样本日的日子归正样本日一组、不计;别的没评的日子照旧 unjudged。
    不在这一次形状上的正样本日(第 20 根那个 hit)与没买的正样本日不进任何一组。"""
    fb = _pfb(PD[10], PD[10])
    got = m.feedback_check(fb, PBUYS, None, pos_days=[PD[12], PD[20], PD[25]])
    assert got == ("matched", _days(in_range=[PD[10]], unjudged=[PD[11], PD[13]], pos=[PD[12]]))
    # 范围里不买时:剩下还没评的日子定状态
    fb = _pfb(PD[5], PD[6])
    assert m.feedback_check(fb, PBUYS, None, pos_days=[PD[12]]) == \
        ("unjudged", _days(unjudged=[PD[10], PD[11], PD[13]], pos=[PD[12]]))


def test_pos_days_and_not_counted_eat_all_open_days_unmatched_not_lost():
    """同一次形状上在买的日子全被「不算」和正样本日吃掉:形状还认得出 → unmatched(不是 lost),和全被「不算」吃掉
    一个规矩;整族、一段两种反馈都这样。"""
    for target in ("family", "range"):
        fb = _pfb(PD[5], PD[6], target=target)
        got = m.feedback_check(fb, PBUYS, {"cleared": [PD[10], PD[11]]}, pos_days=[PD[12], PD[13]])
        assert got == ("unmatched", _days(cleared=[PD[10], PD[11]], pos=[PD[12], PD[13]])), target
        assert m.feedback_status(fb, PBUYS, {"cleared": [PD[10], PD[11]]}, pos_days=[PD[12], PD[13]]) == "unmatched"


def test_pos_day_in_range_stays_in_range():
    """正样本落在反馈范围里:照旧计「范围里在买」(那是用户自己的两句话在打架,由会话出题问),不进正样本日一组。"""
    fb = _pfb(PD[11], PD[12])
    assert m.feedback_check(fb, PBUYS, None, pos_days=[PD[12]]) == \
        ("matched", _days(in_range=[PD[11], PD[12]], unjudged=[PD[10], PD[13]]))


def test_pos_day_said_still_counts_stays_upheld():
    """用户对那天说过「还算」:以他明说的为准,照旧计还算、朱红,正样本不覆盖它。"""
    fb = _pfb(PD[5], PD[6])
    verdict = {"upheld": [PD[12]]}
    got = m.feedback_check(fb, PBUYS, verdict, pos_days=[PD[12], PD[13]])
    assert got == ("matched", _days(upheld=[PD[12]], unjudged=[PD[10], PD[11]], pos=[PD[13]]))
    assert m.is_red(got[0], None)


def test_pos_day_said_not_counted_stays_cleared():
    """用户对那天说过「不算」:照旧计「不算」,不重复进正样本日一组。"""
    fb = _pfb(PD[5], PD[6])
    got = m.feedback_check(fb, PBUYS, {"cleared": [PD[12]]}, pos_days=[PD[12]])
    assert got == ("unjudged", _days(unjudged=[PD[10], PD[11], PD[13]], cleared=[PD[12]]))


def test_without_pos_days_nothing_changes_and_removed_sample_reopens_the_day():
    """不传、传 None、传空逐字一样:状态和原四组不变,正样本日一组为空;样本删掉(不再传那天)那天回到 unjudged。"""
    fb = _pfb(PD[5], PD[6])
    plain = m.feedback_check(fb, PBUYS, None)
    assert plain == ("unjudged", _days(unjudged=[PD[10], PD[11], PD[12], PD[13]]))
    assert m.feedback_check(fb, PBUYS, None, pos_days=None) == plain
    assert m.feedback_check(fb, PBUYS, None, pos_days=()) == plain
    assert m.feedback_check(fb, PBUYS, None, pos_days=[PD[12]])[1][m.POS_SAMPLE] == [PD[12]]
    assert m.feedback_check(fb, PBUYS, None, pos_days=[PD[13]]) == \
        ("unjudged", _days(unjudged=[PD[10], PD[11], PD[12]], pos=[PD[13]]))   # 样本挪到 13:12 回到还没评


def test_pos_days_need_a_stored_shape():
    """一天、一段的反馈没存基准 event 起止:只按范围判,没有同一次形状,正样本日一组恒空。"""
    fb = _pfb(PD[5], PD[6], ref=False)
    assert m.feedback_check(fb, PBUYS, None, pos_days=[PD[10], PD[12]]) == ("unmatched", _days())


def test_feedback_hits_subtract_pos_days_like_the_color():
    """反馈收进来的 hit 和颜色同一口径:只剩正样本日在买的 hit 不收;范围里、说过还算的正样本日照收;不传正样本时照旧。"""
    fb = _pfb(PD[5], PD[6])
    rest = {"cleared": [PD[10], PD[11], PD[13]]}
    assert m.feedback_check(fb, PBUYS, rest, pos_days=[PD[12]])[0] == "unmatched"
    assert m.feedback_hits(fb, PBUYS, rest, pos_days=[PD[12]]) == []
    assert m.feedback_hits(fb, PBUYS, rest) == [0]                                       # 样本删掉:回到还没评,照收
    assert m.feedback_hits(fb, PBUYS, {"upheld": [PD[12]], **rest}, pos_days=[PD[12]]) == [0]   # 说过还算
    assert m.feedback_hits(_pfb(PD[12], PD[12]), PBUYS, rest, pos_days=[PD[12]]) == [0]          # 范围里


def test_is_red():
    assert m.is_red("matched", None)
    assert m.is_red("matched", "for_tuning")
    assert not m.is_red("matched", m.TAG_REDEFINED)
    assert not m.is_red("unmatched", None)
    assert not m.is_red("lost", None)
    # 页面上显示的:lost 并进 unmatched;标签只在 matched 或 lost 时挂
    assert not m.is_red("unjudged", None)
    assert [m.shown_status(x) for x in ("matched", "unjudged", "unmatched", "lost", None)] == \
        ["matched", "unjudged", "unmatched", "unmatched", None]
    # unjudged 不挂原因标签:它等的是用户的判断,不是会话的原因
    assert [m.shown_tag(x, "for_tuning") for x in ("matched", "lost", "unjudged", "unmatched", None)] == \
        ["for_tuning", "for_tuning", None, None, None]
    assert m.shown_tag("lost", None) is None
    assert not m.is_red(None, None)       # 行情读不到的股票


# ───────────────────────── app_ver ─────────────────────────
def _mk_app(root: Path):
    app = root / "fake_app"
    (app / "sub").mkdir(parents=True)
    (app / "__init__.py").write_text("", encoding="utf-8")
    (app / "dag_spec.py").write_text("X = 1\n", encoding="utf-8")
    (app / "sub" / "helper.py").write_text("Y = 2\n", encoding="utf-8")
    (app / "params.yaml").write_text("a: 1\n", encoding="utf-8")
    (app / "mapping.yaml").write_text("pattern: p\n", encoding="utf-8")
    (app / "params_tuned.yaml").write_text("a: 2\n", encoding="utf-8")
    mod = SimpleNamespace(__file__=str(app / "dag_spec.py"), DEFAULT_YAML_PATH=app / "params.yaml")
    return app, mod


def test_app_ver_changes_with_code_and_default_params(tmp_path):
    app, mod = _mk_app(tmp_path)
    base = app_ver(mod)
    assert re.fullmatch(r"[0-9a-f]{16}", base)
    assert app_ver(mod) == base

    helper = app / "sub" / "helper.py"      # 子目录里的 .py 也算
    helper.write_text("Y = 3\n", encoding="utf-8")
    assert app_ver(mod) != base
    helper.write_text("Y = 2\n", encoding="utf-8")
    assert app_ver(mod) == base

    (app / "params.yaml").write_text("a: 9\n", encoding="utf-8")
    assert app_ver(mod) != base
    (app / "params.yaml").write_text("a: 1\n", encoding="utf-8")
    assert app_ver(mod) == base

    (app / "extra.py").write_text("", encoding="utf-8")   # 增一个 .py
    assert app_ver(mod) != base
    (app / "extra.py").unlink()
    assert app_ver(mod) == base


def test_app_ver_ignores_mapping_saved_params_and_pycache(tmp_path):
    app, mod = _mk_app(tmp_path)
    base = app_ver(mod)
    (app / "mapping.yaml").write_text("pattern: p\nsession: {tags: {f-pc-1: for_tuning}}\n", encoding="utf-8")
    (app / "params_tuned.yaml").write_text("a: 3\n", encoding="utf-8")
    (app / "params_new.yaml").write_text("a: 4\n", encoding="utf-8")
    cache = app / "__pycache__"
    cache.mkdir()
    (cache / "dag_spec.cpython-312.pyc").write_bytes(b"\x00\x01")
    (cache / "stray.py").write_text("Z = 1\n", encoding="utf-8")
    (app / "sub" / "__pycache__").mkdir()
    (app / "sub" / "__pycache__" / "helper.py").write_text("W = 1\n", encoding="utf-8")
    assert app_ver(mod) == base


def test_app_ver_reads_default_params_from_params_submodule(tmp_path):
    """DEFAULT_YAML_PATH 不在 dag_spec 上、在它的 params 子模块上时照样取到(同 _params_dir 的取法)。"""
    app, mod = _mk_app(tmp_path)
    alt = SimpleNamespace(__file__=mod.__file__, params=SimpleNamespace(DEFAULT_YAML_PATH=mod.DEFAULT_YAML_PATH))
    assert app_ver(alt) == app_ver(mod)
    bare = SimpleNamespace(__file__=mod.__file__)      # 没有默认参数文件:只认 .py
    assert app_ver(bare) != app_ver(mod)


def test_app_ver_of_real_app_is_stable():
    import path2_apps.bo_only.dag_spec as bo_only
    v = app_ver(bo_only)
    assert re.fullmatch(r"[0-9a-f]{16}", v) and app_ver(bo_only) == v


# ───────────────────────── app_buys(假结果:'node.slot' 买点、族、基准 event) ─────────────────────────
def test_app_buys_slot_path_families_and_reference_events():
    win = pd.DataFrame({"date": pd.to_datetime(D[:15])})
    p1 = _Ev("plat", 0, 7, {"step": _Ev("step", 1, 2), "today": (_Ev("today", 5, 5),)})
    p1b = _Ev("plat", 0, 8, {"step": _Ev("step", 1, 3),                                # 同一族另一次 hit
                             "today": (_Ev("today", 6, 6), _Ev("today", 8, 9))})
    p2 = _Ev("plat", 3, 10, {"step": _Ev("step", 4, 4), "today": ()})                  # 一天都不买
    lone = _Ev("plat", 11, 13, {"step": _Ev("step", 12, 12), "today": ()})             # 没进 hit 的事件
    deep = _Ev("step", 13, 14)                                                          # 子段的子段:不下这一级
    other = _Ev("other", 2, 4, {"inner": (_Ev("wrap", 2, 3, {"x": deep}),)})
    hits = [SimpleNamespace(start_idx=0, node_index={"plat": p1}),
            SimpleNamespace(start_idx=0, node_index={"plat": p1b}),
            SimpleNamespace(start_idx=3, node_index={"plat": p2})]
    res = SimpleNamespace(hits=hits, events=(p1, p1b, p2, lone, other))

    b = app_buys(res, win, "plat.today", reference="step")
    assert b.families == {D[0]: (D[5], D[6], D[8], D[9]), D[3]: ()}
    assert b.buy_days == (D[5], D[6], D[8], D[9])
    assert b.dates == tuple(D[:15]) and b.reference == "step"
    assert [(h.spans, h.buy_days) for h in b.hits] == [
        (((D[1], D[2]),), (D[5],)), (((D[1], D[3]),), (D[6], D[8], D[9])), (((D[4], D[4]),), ())]
    assert b.ref_spans == ((D[1], D[2]), (D[1], D[3]), (D[4], D[4]), (D[12], D[12]))   # deep 不算

    again = AppBuys.from_dict(json.loads(json.dumps(b.to_dict())))
    assert again == b

    plain = app_buys(res, win, "plat.today")              # 没声明基准 node:各 hit 照样有买点日,基准 event 为空
    assert plain.reference is None and plain.ref_spans == ()
    assert [(h.spans, h.buy_days) for h in plain.hits] == [((), (D[5],)), ((), (D[6], D[8], D[9])), ((), ())]
    assert plain.families == b.families
    # 没声明时一条反馈收进来的仍是范围里买的 hit(与前端 feedbackHits 在没有基准 node 时同口径)
    assert m.feedback_hits({"target": "family", "start": D[6], "end": D[6], "reference": {"node": "step", "spans": [[D[1], D[1]]]}},
                           plain, None) == [1]
    assert m.same_shape_hits({"target": "family", "start": D[6], "end": D[6],
                              "reference": {"node": "step", "spans": [[D[1], D[1]]]}}, plain) == []

    with pytest.raises(KeyError):                        # hit 里没有买点 node:响亮失败
        app_buys(res, win, "nope")


def test_old_round_file_buys_still_read():
    """旧 round 文件里的买点(有 event_starts、没有基准 event 两样)读得出,按没声明基准 node 算。"""
    old = {"families": {D[0]: [D[5]]}, "event_starts": [D[0]], "dates": D[:10]}
    b = AppBuys.from_dict(old)
    assert b.families == {D[0]: (D[5],)} and b.reference is None and b.hits == () and b.ref_spans == ()


def test_solving_nodes_excludes_display_only_and_keeps_shared_stream():
    """只显示不求解的 node 不算;几个 node 共用一条流时,流里事件记在声明在前的兄弟名下,兄弟一并算上。"""
    import path2_apps.bo_only.dag_spec as bo_only
    from path2.atoms.breakout import BODetector
    from path2.dag.nodes import NodeSpec
    from path2.dag.spec import PatternSpec

    p = bo_only.load_params()
    assert solving_nodes(bo_only.build_pattern(p)) == {"bo"}          # pk 只显示

    det = BODetector(**p.bo_kwargs())
    spec = PatternSpec(pattern_id="shared", edges=(), nodes=(
        NodeSpec("a", det, produces_stream="bo", solve=False),         # 声明在前,事件记在它名下
        NodeSpec("b", det, produces_stream="bo"),
        NodeSpec("pk", det, produces_stream="pk", solve=False)))
    assert solving_nodes(spec) == {"a", "b"}


# ───────────────────────── run_app + app_buys(真 app,合成行情) ─────────────────────────
def _oscillating_bars() -> pd.DataFrame:
    """来回波动、慢慢抬升、每 37 根放一次量的合成股票(2024-06 ~ 2026-03),bo_only 跑得出好几次 hit。"""
    idx = pd.bdate_range("2024-06-03", "2026-03-31", name="date")
    n = len(idx)
    close = 10 + 1.5 * np.sin(np.arange(n) / 9.0) + np.random.default_rng(0).normal(0, 0.15, n) \
        + np.linspace(0, 4, n)
    vol = 1e6 * (1 + (np.arange(n) % 37 == 0) * 3)
    return pd.DataFrame({"open": close, "high": close + 0.3, "low": close - 0.3, "close": close,
                         "volume": vol}, index=idx)


def _front_buy_days(hit: dict, by_id: dict, end_node: str) -> set:
    """前端 render/fold.ts 的 buyDaysOf 照抄成 Python(只读序列化结果),作对照。"""
    node, _, slot = end_node.partition(".")
    parent = by_id.get(hit["node_index"].get(node))
    if parent is None:
        return set()
    evs = [by_id[i] for i in (parent.get("child_refs") or {}).get(slot, [])] if slot else [parent]
    return {i for e in evs for i in range(e["start_idx"], e["end_idx"] + 1)}


def test_run_app_and_app_buys_match_front_end_reading(tmp_path):
    import path2_apps.bo_only.dag_spec as bo_only
    from path2_web.serialize import serialize_analysis

    _oscillating_bars().to_pickle(tmp_path / "AAA.pkl")
    cfg = data_cfg(tmp_path)
    res, win, meta = run_app(bo_only, cfg, "AAA", "1900-01-01", "2026-06-30", bo_only.load_params(), 20)
    assert meta["end_date"] == TRAIN_END and meta["win_end"] <= TRAIN_END and meta["end_node"] == "bo"
    assert set(meta) == {"start_date", "end_date", "win_start", "win_end", "label_horizon", "end_node"}
    assert win["date"].max() <= pd.Timestamp(TRAIN_END)

    b = app_buys(res, win, meta["end_node"], reference="bo")
    assert b.dates == tuple(win["date"].dt.strftime("%Y-%m-%d"))
    assert max(b.dates) <= TRAIN_END and b.buy_days

    # 与前端读同一份序列化结果算出的买点日、族一致
    ser = serialize_analysis(res)
    by_id = {e["instance_id"]: e for e in ser["events"]}
    fam: dict = {}
    for h in ser["hits"]:
        fam.setdefault(b.dates[h["start_idx"]], set()).update(
            b.dates[i] for i in _front_buy_days(h, by_id, meta["end_node"]))
    assert b.families == {k: tuple(sorted(v)) for k, v in fam.items()}

    # 基准 event(bo):全部的 = 序列化结果里 node 是 bo 的那些(只显示的 pk 不进);每个 hit 的 = 它绑定的 bo
    spans = {n: {(b.dates[e["start_idx"]], b.dates[e["end_idx"]]) for e in ser["events"] if e["node_id"] == n}
             for n in ("bo", "pk")}
    assert set(b.ref_spans) == spans["bo"] and spans["pk"] - spans["bo"]
    assert len(b.hits) == len(ser["hits"])
    for hb, h in zip(b.hits, ser["hits"]):
        e = by_id[h["node_index"]["bo"]]
        assert hb.spans == ((b.dates[e["start_idx"]], b.dates[e["end_idx"]]),)


def test_run_app_bars_unavailable(tmp_path):
    import path2_apps.bo_only.dag_spec as bo_only
    p = bo_only.load_params()
    with pytest.raises(app_run.NoDataDir) as e:
        run_app(bo_only, data_cfg(tmp_path / "missing"), "AAA", "1900-01-01", TRAIN_END, p)
    assert isinstance(e.value, FileNotFoundError) and isinstance(e.value, app_run.BarsUnavailable)
    with pytest.raises(app_run.NoSymbol) as e:
        run_app(bo_only, data_cfg(tmp_path), "NOPE", "1900-01-01", TRAIN_END, p)
    assert isinstance(e.value, FileNotFoundError) and "pkl not found" in str(e.value)
    with pytest.raises(app_run.BadSymbol) as e:
        run_app(bo_only, data_cfg(tmp_path), "../x", "1900-01-01", TRAIN_END, p)
    assert isinstance(e.value, ValueError)
