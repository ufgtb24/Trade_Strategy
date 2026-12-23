"""贴在页面上的说明(path2_web/annotation/remarks.py):「读成 X」说明、其余说明,与它们的「不对」(store.py 回答记录
value wrong)。

钉住的要求(spec §4.4,票 10 验收第 1 条):
- 省:恰好复述他所选选项的原文、恰在那一处(题贴着的图上他标的那几条、那一天)的,不写;
- 写:碰到别的股票、别的反馈或样本(条件的出处也算)、定义(条件读的定义句、出自的特征也算),或推出通用的读法,
  都写;读成的那句不是选项原文、账本里记的读法不是选项原文、贴在反馈上、他没点选项的,也写;
- 问:新读法和他自己标过的日子对不上(正样本、答过的该不该买、盲看标记、他标的反馈那段、他说过的还算 / 不算),
  同一轮里同一条反馈上两句处理互相打架(同一行读法读成两样、读的不一样却改同一条条件、同一天判成相反),改成题、
  不写成说明;写的命令拒写,
  没有放行开关;
- 写的时候:指着的账本读法与条件必须已在账本里;read、change 里有内部词拒写;编号按机器各编各的;
- 「不对」:回答记录 value wrong、question 是说明编号;不是哪道题的作答(题读回仍是原来的作答);一条说明只留一个;
  点了不对、还没撤回的列进要撤回的,撤回「不对」或写了撤回记录就不再列;
- 读:写坏的、格式版本新的文件逐个报出,不妨碍其余;撤回了的不再算贴着。
"""
from __future__ import annotations

import datetime as dt
import json

import pytest

from path2_web.annotation import ledger as L
from path2_web.annotation import questions as Q
from path2_web.annotation import remarks as RA
from path2_web.annotation import store
from tests.path2_web.factcheck_helpers import cli_post, placed, written

UTC = dt.timezone.utc
P = "new_step"
R = "2026-12-14-1"
OPT_A = "按阶跃冲高时看：这几天不再买"
OPT_B = "按之前的下跌横盘里看：照旧买"


def _at(hh: int, mm: int = 0, ss: int = 0) -> dt.datetime:
    return dt.datetime(2026, 12, 14, hh, mm, ss, tzinfo=UTC)


def _fb(fid, symbol="AAPL", start="2024-03-04", end="2024-03-12", **extra):
    return {"id": fid, "symbol": symbol, "pattern": P, "start": start, "end": end, "target": "range",
            "source": "picked", "note": "上方有前高", **extra}


def _answer(value="choice", option="a", option_text=OPT_A, kind="reply", record="r-pc-9"):
    return Q.Answer(value=value, record=record, kind=kind, at="2026-12-14T10:00:00Z", machine="pc",
                    option=option if value == "choice" else None, option_text=option_text if value == "choice" else None)


def _facts(**over) -> RA.Facts:
    """AAPL 一道贴着 2024-03-08 的读法题,他点了 a;他在 AAPL 03-04～03-12 有一条反馈 f-pc-1,在 MSFT 有 f-pc-2;
    账本里 f-pc-1 第 1 行的读法就是 a 的原文,一条条件只出自 f-pc-1,一条还出自 f-pc-2,一条读定义句。"""
    q = {"id": "q-pc-1", "pattern": P, "type": "reading", "symbol": "AAPL", "date": "2024-03-08",
         "options": [OPT_A, OPT_B], "recommendation": "a", "topic": "t", "text": "t？"}
    base = dict(
        pattern=P,
        feedback={"f-pc-1": _fb("f-pc-1"), "f-pc-2": _fb("f-pc-2", symbol="MSFT", start="2023-05-01",
                                                          end="2023-05-03")},
        samples={"s-pc-1": {"id": "s-pc-1", "symbol": "AAPL", "date": "2024-02-01", "judgment": "pos"}},
        questions={"q-pc-1": q},
        answers={"q-pc-1": _answer()},
        conditions={"plateau.high": {"from": ["f-pc-1"], "lines": ["f-pc-1/1"]},
                    "plateau.wide": {"from": ["f-pc-1", "f-pc-2"]},
                    "plateau.dump": {"from": ["f-pc-1"], "reads": [{"pattern": "冲高后几天之内把阶跃涨幅吃掉大半"}]},
                    "plateau.dist": {"from": ["f-pc-1"], "sources": ["w-pc-115"]}},
        readings={"f-pc-1/1": {"mark": "1", "text": OPT_A, "at": "2026-12-14T09:00:00Z"},
                  "f-pc-2/1": {"mark": "2", "text": "别的读法", "at": "2026-12-14T09:00:00Z"}},
    )
    base.update(over)
    return RA.Facts(**base)


def _draft(**over) -> dict:
    d = {"round": R, "kind": "read_as", "question": "q-pc-1", "read": OPT_A, "change": "这几天不再买",
         "readings": ["f-pc-1/1"], "conditions": ["plateau.high"]}
    d.update(over)
    return {k: v for k, v in d.items() if v is not None}


# ---------------------------------------------------------------- 省 / 写

def test_exact_restatement_in_that_place_is_skipped():
    """读成的就是他点的选项原文、账本里记的也是、碰到的只有那张图上他标的那条反馈:省。"""
    dec = RA.decide(_draft(), _facts(), recorded=True)
    assert dec.outcome == RA.SKIP, dec.reasons
    assert RA.decide(_draft(read=f"  {OPT_A} "), _facts()).outcome == RA.SKIP


@pytest.mark.parametrize("over, fact_over, fragment", [
    ({"read": "按阶跃冲高时看，当天收盘回到前高下面不算被压"}, {}, "不是他点的那个选项的原文"),
    ({"stocks": ["MSFT"]}, {}, "碰到别的股票"),
    ({"other_feedback": ["f-pc-2"]}, {}, "碰到别的反馈"),
    ({"conditions": ["plateau.wide"]}, {}, "碰到别的反馈"),                 # 别的条件的出处
    ({"readings": ["f-pc-2/1"]}, {}, "碰到别的反馈"),
    ({"definitions": ["派发"]}, {}, "碰到定义"),
    ({"conditions": ["plateau.dump"]}, {}, "碰到定义"),                     # 条件读的定义句
    ({"conditions": ["plateau.dist"]}, {}, "碰到定义"),                     # 条件出自的特征
    ({"general": True}, {}, "通用的读法"),
    ({"days": [{"symbol": "AAPL", "date": "2024-03-13", "value": "upheld"}]}, {}, "题问的那天以外的日子"),
    ({"question": None, "feedback": "f-pc-1"}, {}, "没贴在题上"),
    ({"question": None, "sample": "s-pc-1"}, {}, "没贴在题上"),
    ({}, {"answers": {}}, "还没答"),
    ({}, {"answers": {"q-pc-1": _answer(value="later")}}, "没点选择题的选项"),
])
def test_anything_beyond_the_option_in_that_place_is_written(over, fact_over, fragment):
    dec = RA.decide(_draft(**over), _facts(**fact_over))
    assert dec.outcome == RA.WRITE, dec
    assert any(fragment in r for r in dec.reasons), dec.reasons


def test_ledger_reading_differing_from_the_option_is_written_when_recorded():
    """read 是选项原文,但账本里那一行记的读法不是(写的时候才拿账本比):写。"""
    f = _facts(readings={"f-pc-1/1": {"mark": "1", "text": "按阶跃最高价看", "at": "2026-12-14T09:00:00Z"}})
    assert RA.decide(_draft(), f).outcome == RA.SKIP
    dec = RA.decide(_draft(), f, recorded=True)
    assert dec.outcome == RA.WRITE and any("账本里 f-pc-1/1" in r for r in dec.reasons)


def test_question_without_chart_skips_only_when_it_touches_nothing():
    """不带图的选择题:那一处没有股票、没有他的记录;复述选项、什么都没碰才省,碰到任何记录就写。"""
    q = {"id": "q-pc-1", "pattern": P, "type": "cap", "options": [OPT_A, OPT_B], "recommendation": "a",
         "topic": "t", "text": "t？"}
    f = _facts(questions={"q-pc-1": q})
    assert RA.decide(_draft(readings=None, conditions=None), f).outcome == RA.SKIP
    assert RA.decide(_draft(), f).outcome == RA.WRITE


# ---------------------------------------------------------------- 问

@pytest.mark.parametrize("day, fact_over, fragment", [
    ({"symbol": "AAPL", "date": "2024-02-01", "value": "upheld"}, {}, "放了正样本"),
    ({"symbol": "AAPL", "date": "2024-03-06", "value": "cleared", "feedback": "f-pc-1"}, {}, "他标的反馈 f-pc-1 那段里"),
    ({"symbol": "AAPL", "date": "2024-03-06", "value": "cleared"}, {}, "他标的反馈 f-pc-1 那段里"),
    ({"symbol": "AAPL", "date": "2024-04-01", "value": "cleared", "feedback": "f-pc-1"},
     {"said_days": {("f-pc-1", "2024-04-01"): "upheld"}}, "他说过这天还算"),
    ({"symbol": "AAPL", "date": "2024-04-01", "value": "upheld", "feedback": "f-pc-1"},
     {"said_days": {("f-pc-1", "2024-04-01"): "cleared"}}, "他说过这天不算"),
    ({"symbol": "AAPL", "date": "2024-04-02", "value": "upheld"}, "buy_yes", "他答过这天该买"),
    ({"symbol": "AAPL", "date": "2024-04-03", "value": "upheld"},
     {"blind": [{"symbol": "AAPL", "start": "2024-04-03", "end": "2024-04-03", "answer": "pos"}]}, "盲看时标了这天该买"),
])
def test_reading_against_his_own_marked_days_becomes_a_question(day, fact_over, fragment):
    if fact_over == "buy_yes":
        f = _facts()
        f.questions["q-pc-2"] = {"id": "q-pc-2", "pattern": P, "type": "buy", "symbol": "AAPL", "date": "2024-04-02"}
        f.answers["q-pc-2"] = _answer(value="yes", kind="feedback", record="f-pc-7")
    else:
        f = _facts(**fact_over)
    dec = RA.decide(_draft(read="另一种读法", days=[day]), f)
    assert dec.outcome == RA.ASK, dec
    assert any(fragment in r for r in dec.reasons), dec.reasons


def test_days_agreeing_with_his_marks_do_not_ask():
    """判下的日子和他标的不冲突(判不带、落在他反馈那段外,或落在那段里而他说过这天不算、这条不再作数;判带着、那天他
    没放正样本):照常写。"""
    dec = RA.decide(_draft(read="另一种读法", days=[{"symbol": "AAPL", "date": "2024-03-20", "value": "cleared",
                                                     "feedback": "f-pc-1"},
                                                    {"symbol": "AAPL", "date": "2024-03-08", "value": "upheld"}]),
                    _facts())
    assert dec.outcome == RA.WRITE
    said = _facts(said_days={("f-pc-1", "2024-03-10"): "cleared"})   # 他那段里的一天,他自己说过不算
    for fid in ("f-pc-1", None):
        x = {"symbol": "AAPL", "date": "2024-03-10", "value": "cleared", **({"feedback": fid} if fid else {})}
        assert RA.decide(_draft(read="另一种读法", days=[x]), said).outcome == RA.WRITE
        assert RA.decide(_draft(read="另一种读法", days=[x]), _facts()).outcome == RA.ASK
        assert RA.decide(_draft(read="另一种读法", days=[x]), _facts(retired=frozenset({"f-pc-1"}))).outcome == RA.WRITE


def _note(nid, **over):
    d = {"schema": 1, "id": nid, "pattern": P, "created": "2026-12-14T10:00:00Z", "machine": "pc", **_draft(**over)}
    return {k: v for k, v in d.items() if v is not None}


@pytest.mark.parametrize("other, mine, fragment", [
    ({"read": "按阶跃最高价看"}, {"read": "按阶跃收盘价看"}, "f-pc-1/1：这一轮另一句说明读成「按阶跃最高价看」"),
    ({"question": None, "feedback": "f-pc-1", "read": "甲", "readings": None, "conditions": None,
      "days": [{"symbol": "AAPL", "date": "2024-03-20", "value": "upheld", "feedback": "f-pc-1"}]},
     {"question": None, "feedback": "f-pc-1", "read": "乙", "readings": None, "conditions": None,
      "days": [{"symbol": "AAPL", "date": "2024-03-20", "value": "cleared", "feedback": "f-pc-1"}]},
     "AAPL 2024-03-20：这一轮另一句说明判成 upheld"),
    ({"read": "按阶跃最高价看", "readings": None}, {"read": "按阶跃收盘价看", "readings": None},
     "条件 plateau.high：这一轮另一句说明（读成「按阶跃最高价看」）也改了它，两句都碰到 f-pc-1"),
])
def test_two_handlings_on_one_feedback_in_a_round_become_a_question(other, mine, fragment):
    f = _facts(remarks=[_note("x-pc-1", **other)])
    dec = RA.decide(_draft(**mine), f)
    assert dec.outcome == RA.ASK, dec
    assert any(fragment in r for r in dec.reasons), dec.reasons
    f.remarks[0]["round"] = "2026-12-11-1"                        # 上一轮的那句不算这一轮打架
    assert RA.decide(_draft(**mine), f).outcome == RA.WRITE


# ---------------------------------------------------------------- 写下来

def test_write_files_each_note_and_refuses_skip_ask_and_internal_words(tmp_path):
    f = _facts()
    a = written(tmp_path, P, _draft(read="按阶跃冲高时看，当天收盘回到前高下面不算被压"), f, machine="pc", now=_at(10))
    b = written(tmp_path, P, _draft(feedback="f-pc-1", question=None, read="说的是新平台那段",
                                    readings=None, conditions=None), f, machine="pc", now=_at(10, 1))
    c = written(tmp_path, P, _draft(read="乙读法", stocks=["MSFT"]), f, machine="upc", now=_at(10, 2))
    assert [a["id"], b["id"], c["id"]] == ["x-pc-1", "x-pc-2", "x-upc-1"]
    assert a == {"schema": 1, "id": "x-pc-1", "pattern": P, "created": "2026-12-14T10:00:00Z", "machine": "pc",
                 "round": R, "kind": "read_as", "question": "q-pc-1", "read": "按阶跃冲高时看，当天收盘回到前高下面不算被压",
                 "change": "这几天不再买", "readings": ["f-pc-1/1"], "conditions": ["plateau.high"]}
    day = _at(10).astimezone().date().isoformat()
    folder = tmp_path / P / "remarks"
    assert json.loads((folder / f"{day}-x-pc-1.json").read_text(encoding="utf-8")) == a
    assert [n["id"] for n in RA.read(tmp_path, P).remarks] == ["x-pc-1", "x-pc-2", "x-upc-1"]
    for draft, fragment in [
        (_draft(), "省掉，不写"),
        (_draft(read="另一种", days=[{"symbol": "AAPL", "date": "2024-02-01", "value": "upheld"}]), "改成题"),
        (_draft(read="照 f-pc-2 那句读"), "查到内部词：「f-pc-2」（反馈编号）"),
        (_draft(read="另一种", change="改了 plateau.high 的门槛"), "「plateau.high」（内部字段名）"),
        (_draft(read="另一种", readings=["f-pc-1/2"]), "账本里没有 f-pc-1/2 的读法"),
        (_draft(read="另一种", conditions=["plateau.none"]), "账本里没有条件 plateau.none"),
        (_draft(read="另一种", feedback="f-pc-1"), "恰好给一样"),
        (_draft(read="另一种", round="R1"), "round 应为"),
        (_draft(read="另一种", question="q-pc-9"), "没有题 q-pc-9"),
        (_draft(read="另一种", feedback="f-pc-9", question=None), "不是他在这个 pattern 上的反馈"),
        ({**_draft(read="另一种"), "id": "x-pc-9"}, "由写说明的脚本填"),
    ]:
        with pytest.raises(RA.Refused) as e:
            RA.write(tmp_path, P, draft, f, machine="pc", now=_at(11))
        assert any(fragment in r for r in e.value.reasons), (fragment, e.value.reasons)
    assert len(list(folder.iterdir())) == 3


def test_other_remarks_pin_anywhere_and_are_not_judged(tmp_path):
    """其余说明(两种对不上、辅证没够线这类)不判写不写:贴在题、反馈、样本、一张图旁都写得下;查形状、贴的地方、内部词。"""
    f = _facts()
    pins = [{"question": "q-pc-1"}, {"feedback": "f-pc-1"}, {"sample": "s-pc-1"},
            {"symbol": "MSFT", "date": "2023-05-02"}]
    made = [written(tmp_path, P, {"round": R, "kind": "remark", "text": "你这张正样本说到放量，框里没有放量", **pin}, f,
                     machine="pc", now=_at(10)) for pin in pins]
    assert [n["id"] for n in made] == ["x-pc-1", "x-pc-2", "x-pc-3", "x-pc-4"]
    assert made[3] == {"schema": 1, "id": "x-pc-4", "pattern": P, "created": "2026-12-14T10:00:00Z", "machine": "pc",
                       "round": R, "kind": "remark", "symbol": "MSFT", "date": "2023-05-02",
                       "text": "你这张正样本说到放量，框里没有放量"}
    for draft, fragment in [
        ({"round": R, "kind": "remark", "text": "见 s-pc-1", "sample": "s-pc-1"}, "样本编号"),
        ({"round": R, "kind": "remark", "text": "甲", "sample": "s-pc-9"}, "不是这个 pattern 的样本"),
        ({"round": R, "kind": "remark", "text": "甲", "symbol": "MSFT"}, "恰好给一样"),
        ({"round": R, "kind": "remark", "text": "甲", "feedback": "f-pc-1", "sample": "s-pc-1"}, "恰好给一样"),
        ({"round": R, "kind": "remark", "text": "甲", "question": "q-pc-1", "read": "乙"}, "多出 ['read']"),
        ({"round": R, "kind": "note", "text": "甲", "question": "q-pc-1"}, "kind 应为"),
    ]:
        with pytest.raises(RA.Refused) as e:
            RA.write(tmp_path, P, draft, f, machine="pc")
        assert any(fragment in r for r in e.value.reasons), (fragment, e.value.reasons)
    with pytest.raises(RA.Refused, match="只有「读成 X」"):
        RA.decide({"round": R, "kind": "remark", "text": "甲", "question": "q-pc-1"}, f)


def test_chart_and_sample_pins_have_their_own_place():
    """贴在样本、一张图旁的「读成 X」:那一处是那只股票那一天、图上他标的那几条;碰到别的照样算多推。"""
    f = _facts()
    d = _draft(question=None, sample="s-pc-1", read="这张正样本说的放量是阶跃那天的", readings=None, conditions=None)
    assert RA.place_of(d, f) == ({"AAPL"}, {"s-pc-1"}, {("AAPL", "2024-02-01")})
    d = _draft(question=None, symbol="AAPL", date="2024-03-06", read="甲", readings=None, conditions=None)
    assert RA.place_of(d, f) == ({"AAPL"}, {"f-pc-1"}, {("AAPL", "2024-03-06")})
    assert RA.decide({**d, "other_feedback": ["f-pc-2"]}, f).reasons[1].startswith("碰到别的股票：MSFT")


def test_node_names_are_not_internal_words(tmp_path):
    f = _facts(node_names=("new_plat",))
    n = written(tmp_path, P, _draft(read="只看 new_plat 这一段", change="off_pattern 的不算"), f, machine="pc")
    assert n["read"] == "只看 new_plat 这一段"


def test_read_reports_bad_files_and_drops_revoked(tmp_path):
    f = _facts()
    a = written(tmp_path, P, _draft(read="甲"), f, machine="pc", now=_at(10))
    written(tmp_path, P, _draft(read="乙", stocks=["MSFT"]), f, machine="pc", now=_at(10, 1))
    folder = tmp_path / P / "remarks"
    (folder / "2026-12-14-x-pc-7.json").write_text(json.dumps({**a, "id": "x-pc-7", "schema": 2}), encoding="utf-8")
    (folder / "2026-12-14-x-pc-8.json").write_text("{", encoding="utf-8")
    (folder / "notes.txt").write_text("", encoding="utf-8")
    RA.revoke(tmp_path, P, a["id"], machine="pc", reply="r-pc-3", round="2026-12-15-1", now=_at(12))
    r = RA.read(tmp_path, P)
    assert [n["id"] for n in r.remarks] == ["x-pc-2"]
    assert [(n["id"], e["reply"]) for n, e in r.revoked] == [("x-pc-1", "r-pc-3")]
    assert len(r.problems) == 3 and any("格式版本" in p for p in r.problems)
    with pytest.raises(RA.Refused, match="已经撤回过"):
        RA.revoke(tmp_path, P, a["id"], machine="pc", quote="这句不对", now=_at(13))
    with pytest.raises(RA.Refused, match="恰好带一个"):
        RA.revoke(tmp_path, P, "x-pc-2", machine="pc", now=_at(13))
    assert RA.read(tmp_path / "nowhere").remarks == []


# ---------------------------------------------------------------- 「不对」

def _reply(oid, question, value, **extra):
    return {"kind": "reply", "id": oid, "base": None,
            "value": {"id": oid, "pattern": P, "question": question, "value": value, **extra}}


def test_wrong_marks_are_not_question_answers_and_feed_the_revoke_list(tmp_path):
    """题答了、它旁边的说明点了不对:题读回仍是原来的作答;不对读成一个 Mark;一条说明只留一个不对;点了不对、还没撤回
    的列进要撤回的,删掉不对(撤回不对)或写了撤回记录就不再列。"""
    adir = tmp_path / "annotations"
    adir.mkdir()
    cfg = {"annotation_dir": str(adir), "machine": "pc"}
    rounds = tmp_path / "rounds"
    q = placed(rounds, P, {"type": "reading", "topic": "t", "text": "t？", "options": [OPT_A, OPT_B],
                            "recommendation": "a"}, machine="pc", now=_at(9))
    store.append_batch(cfg, [_reply("r-pc-1", q["id"], "choice", option="b")], now=_at(10))
    f = _facts(questions={q["id"]: q}, answers={q["id"]: _answer(option="b", option_text=OPT_B)})
    n = written(rounds, P, _draft(question=q["id"], read="甲读法", readings=None, conditions=None), f,
                 machine="pc", now=_at(10, 30))
    store.append_batch(cfg, [_reply("r-pc-2", n["id"], "wrong")], now=_at(11, 0, 5))
    rr = store.read_annotations(cfg)
    got = Q.answers(rr, Q.read(rounds, P).questions)
    assert list(got) == [(P, q["id"])] and got[(P, q["id"])].option == "b"
    marks = RA.wrong_marks(rr)
    assert marks == {(P, n["id"]): RA.Mark("r-pc-2", "2026-12-14T11:00:05Z", "pc")}
    assert [x[0]["id"] for x in RA.to_revoke(RA.read(rounds, P), marks)] == [n["id"]]
    with pytest.raises(store.BatchRejected) as e:
        store.append_batch(cfg, [_reply("r-pc-3", n["id"], "wrong")], now=_at(11, 1))
    assert "question_answered" in str(e.value.reasons)
    store.append_batch(cfg, [{"kind": "reply", "id": "r-pc-2", "base": rr["revs"]["reply"]["r-pc-2"], "value": None}],
                       now=_at(11, 2))
    assert RA.to_revoke(RA.read(rounds, P), RA.wrong_marks(store.read_annotations(cfg))) == []
    store.append_batch(cfg, [_reply("r-pc-4", n["id"], "wrong")], now=_at(11, 3))
    RA.revoke(rounds, P, n["id"], machine="pc", reply="r-pc-4", now=_at(12))
    assert RA.to_revoke(RA.read(rounds, P), RA.wrong_marks(store.read_annotations(cfg))) == []


@pytest.mark.parametrize("question, value", [("q-pc-1", "wrong"), ("x-pc-1", "drop"), ("x-pc-1", "choice")])
def test_wrong_goes_only_with_a_remark_number(tmp_path, question, value):
    adir = tmp_path / "annotations"
    adir.mkdir()
    extra = {"option": "a"} if value == "choice" else {}
    with pytest.raises(store.BatchRejected) as e:
        store.append_batch({"annotation_dir": str(adir), "machine": "pc"}, [_reply("r-pc-1", question, value, **extra)])
    assert "x-<机器名>-<序号>" in str(e.value)


# ---------------------------------------------------------------- 从标注、账本、轮次目录读出

def test_facts_reads_his_marks_ledger_and_answers(tmp_path):
    """facts():他的反馈(picked、答「不是」的)、样本、盲看标记、题与作答、他说过的逐天、账本里的条件与读法、贴着的说明、
    他说过不再作数的反馈。"""
    adir = tmp_path / "annotations"
    adir.mkdir()
    cfg = {"annotation_dir": str(adir), "machine": "pc"}
    rounds = tmp_path / "rounds"
    q = placed(rounds, P, {"type": "reading", "topic": "t", "text": "t？", "options": [OPT_A, OPT_B],
                            "recommendation": "a", "symbol": "AAPL", "date": "2024-03-08"}, machine="pc", now=_at(9))
    ref = {"node": "step", "spans": [["2024-02-26", "2024-02-27"]]}
    fb = {"id": "f-pc-1", "symbol": "AAPL", "pattern": P, "app_id": P, "app_ver": "v1", "start": "2024-03-04",
          "end": "2024-03-12", "target": "range", "source": "picked", "note": "上方有前高", "reference": ref}
    sample = {"id": "s-pc-2", "symbol": "AAPL", "date": "2024-02-01", "pattern": P, "judgment": "pos", "members": []}
    store.append_batch(cfg, [{"kind": "feedback", "id": "f-pc-1", "base": None, "value": fb},
                             {"kind": "sample", "id": "s-pc-2", "base": None, "value": sample},
                             _reply("r-pc-3", q["id"], "choice", option="a")], now=_at(10))
    led = L.read_session({"format": 2,
                          "by_session": {"readings": {"f-pc-1/1": {"mark": "123456", "text": OPT_A,
                                                                   "at": "2026-12-14T09:00:00Z"}}},
                          "user": {"places": {"days f-pc-1 2024-04-01": {"value": "upheld", "quote": "还算",
                                                                         "at": "2026-12-14T09:00:00Z"},
                                              "counts f-pc-1": {"value": "no", "quote": "这条不算了",
                                                                "at": "2026-12-14T09:30:00Z"}}}})
    f = RA.facts(store.read_annotations(cfg), led, rounds, P, ("new_plat",))
    assert list(f.feedback) == ["f-pc-1"] and f.feedback["f-pc-1"]["symbol"] == "AAPL"
    assert list(f.samples) == ["s-pc-2"] and f.blind == []
    assert f.answers[q["id"]].option_text == OPT_A
    assert f.said_days == {("f-pc-1", "2024-04-01"): "upheld"}
    assert list(f.readings) == ["f-pc-1/1"] and f.node_names == ("new_plat",) and f.retired == {"f-pc-1"}
    d = {"round": R, "kind": "read_as", "question": q["id"], "read": OPT_A, "change": "照改",
         "readings": ["f-pc-1/1"]}
    assert RA.decide(d, f, recorded=True).outcome == RA.SKIP


# ---------------------------------------------------------------- 会话侧命令(skill 脚本 remarks.py)

def _cli():
    import importlib.util
    from pathlib import Path
    path = Path(__file__).resolve().parents[2] / ".claude" / "skills" / "annotation-round" / "scripts" / "remarks.py"
    spec = importlib.util.spec_from_file_location("_ars_remarks", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_cli_check_write_list_revoke(tmp_path, capsys):
    """check 判省 / 写 / 改成题(改成题以 1 退出、不写文件);write 写下;list 列贴着的;他点了不对 → revoke-list
    列出要改回去的几处 → revoke 记下之后不再列、不再贴着。"""
    from path2_web.config import load_config, machine_name
    cli, me = _cli(), machine_name(load_config())
    adir, rounds = tmp_path / "annotations", tmp_path / "rounds"
    adir.mkdir()
    cfg = {"annotation_dir": str(adir), "machine": "pc"}
    mapping = tmp_path / "mapping.yaml"
    mapping.write_text("pattern: new_step\nsession:\n  format: 2\n  by_session:\n    conditions:\n"
                       "      plateau.high: {from: [f-pc-1], why: 照他的话, at: '2026-12-14T09:00:00Z'}\n",
                       encoding="utf-8")
    q = placed(rounds, P, {"type": "reading", "topic": "t", "text": "t？", "options": [OPT_A, OPT_B],
                            "recommendation": "a", "symbol": "AAPL", "date": "2024-03-08"}, machine="pc", now=_at(9))
    ref = {"node": "step", "spans": [["2024-02-26", "2024-02-27"]]}
    fb = {"id": "f-pc-1", "symbol": "AAPL", "pattern": P, "app_id": P, "app_ver": "v1", "start": "2024-03-04",
          "end": "2024-03-12", "target": "range", "source": "picked", "note": "上方有前高", "reference": ref}
    sample = {"id": "s-pc-2", "symbol": "AAPL", "date": "2024-02-01", "pattern": P, "judgment": "pos", "members": []}
    store.append_batch(cfg, [{"kind": "feedback", "id": "f-pc-1", "base": None, "value": fb},
                             {"kind": "sample", "id": "s-pc-2", "base": None, "value": sample},
                             _reply("r-pc-3", q["id"], "choice", option="a")], now=_at(10))
    base = [P, "--rounds-dir", str(rounds), "--annotation-dir", str(adir), "--mapping", str(mapping)]
    on = ["--round", R, "--question", q["id"]]

    assert cli.main(["check", *base, *on, "--read", OPT_A, "--change", "这几天不再买"]) == 0
    out = capsys.readouterr().out
    assert "判定：省" in out and "接着：照改，不写说明" in out
    assert cli.main(["check", *base, *on, "--read", "按冲高看", "--change", "这几天不再买", "--stock", "MSFT",
                     "--condition", "plateau.high"]) == 0
    out = capsys.readouterr().out
    assert "判定：写" in out and "碰到别的股票：MSFT" in out
    assert cli.main(["check", *base, *on, "--read", "按冲高看", "--change", "不买", "--day", "AAPL", "2024-02-01",
                     "upheld"]) == 1
    out = capsys.readouterr().out
    assert "判定：改成题" in out and "接着：这一处这一轮不改" in out and not (rounds / P / "remarks").exists()
    hold = ["--hold", str(tmp_path / "稿.json")]
    assert cli.main(["write", *base, *on, "--read", OPT_A, "--change", "这几天不再买", *hold]) == 0
    assert "省掉，不写" in capsys.readouterr().out and not (tmp_path / "稿.json").exists()
    assert cli.main(["write", *base, *on, "--read", "按冲高看", "--change", "改 plateau.high", "--stock", "MSFT", *hold]) == 1
    assert "没写：查到内部词" in capsys.readouterr().out
    good = ["write", *base, *on, "--read", "按冲高看", "--change", "前高只看阶跃冲高那几天", "--condition", "plateau.high",
            "--stock", "MSFT"]
    assert cli.main(good) == 1                                       # 不带 --hold 不写:贴之前要过事实核对
    assert "没写：会话写的说明贴之前要过事实核对" in capsys.readouterr().out
    assert cli_post(cli.main, good, rounds, tmp_path, common=base[3:]) == 0
    assert f"写好了：x-{me}-1" in capsys.readouterr().out
    assert cli.main(["list", *base]) == 0
    assert f"x-{me}-1（{R}，贴在题 {q['id']} 旁）读成「按冲高看」" in capsys.readouterr().out

    assert cli.main(["revoke-list", *base]) == 0
    assert "没有要撤回的" in capsys.readouterr().out
    store.append_batch(cfg, [_reply("r-pc-4", f"x-{me}-1", "wrong")], now=_at(11))
    assert cli.main(["revoke-list", *base]) == 0
    out = capsys.readouterr().out
    assert "他点了不对:2026-12-14T11:00:00Z（pc，记录 r-pc-4）" in out
    assert "要改回去:账本条件 plateau.high" in out and "连带碰到的股票:MSFT" in out
    assert cli.main(["revoke", *base, f"x-{me}-1", "--reply", "r-pc-4", "--round", "2026-12-15-1"]) == 0
    assert cli.main(["revoke-list", *base]) == 0
    assert "没有要撤回的" in capsys.readouterr().out
    assert cli.main(["list", *base, "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == []
    assert cli.main(["revoke", *base, f"x-{me}-1", "--quote", "不对"]) == 1
    assert "没写：说明" in capsys.readouterr().out


def test_question_naming_its_feedback_counts_that_feedback_as_the_place():
    """题自己写着问的是哪条反馈(逐天题)时,判那条反馈的日子不算碰到别的反馈。"""
    f = _facts()
    f.questions["q-pc-3"] = {"id": "q-pc-3", "pattern": P, "type": "reading", "symbol": "MSFT", "date": "2023-06-01",
                             "feedback": "f-pc-2", "options": ["带着", "不带"], "recommendation": "a"}
    f.answers["q-pc-3"] = _answer(option="b", option_text="不带")
    d = _draft(question="q-pc-3", read="不带", readings=None, conditions=None,
               days=[{"symbol": "MSFT", "date": "2023-06-01", "value": "cleared", "feedback": "f-pc-2"}])
    assert RA.decide(d, f).outcome == RA.SKIP
