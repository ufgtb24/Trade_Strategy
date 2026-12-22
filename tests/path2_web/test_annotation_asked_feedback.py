"""题问到的反馈后来改没改过(path2_web/annotation/asked_feedback.py)。

钉住的要求(他 2026-12-20 提:改了题问到的反馈,题上要自动标出来):
- 认题问的是哪几条反馈:题面写了股票、用「」照抄了一截原话的才算;只提到股票、只抄了短词、别的 pattern 的不算;省略号
  两边各算一截;一整行就是短词的算;逐天题照它的 feedback;起草题不认;
- 改了字、起止、挂的 node、现象时段的算改过,删掉的 now 为 None;只换存法、只多空白的不算;摆题之前改的不算,稿写好之后、
  摆之前改的算(题上引的是旧话);
- 答题那一刻(until)只比到那时;
- 会话侧命令:open 在题下写改前改后、末尾写怎么定还问不问;answers 只在答之前已经改过时写;写成稿时打印认出的反馈,几条
  的话不一样、题干先指后说时各提醒一句,都不拦。
"""
from __future__ import annotations

import datetime as dt

import pytest

from path2_web.annotation import asked_feedback as AF
from path2_web.annotation import store
from tests.path2_web.factcheck_helpers import cli_place
from tests.path2_web.test_annotation_questions import _cli, _reply

REF = {"node": "step", "spans": [["2023-01-17", "2023-01-17"]]}
PUT = "2026-12-16T03:41:51Z"                     # 摆题的时刻
BEFORE, AFTER = "20261201T080615.692Z", "20261221T072038.605Z"


def _fb(note="波动率一直很大没有真的稳定", symbol="CBUS", start="2023-01-20", end="2023-03-15", **extra) -> dict:
    return {"symbol": symbol, "pattern": "new_step", "app_id": "new_step", "app_ver": "v1", "start": start, "end": end,
            "target": "range", "source": "picked", "note": note, "reference": REF, **extra}


def _q(text="CBUS 2023-01-20～03-15 你写「波动率一直很大没有真的稳定」，还在买。差在哪？", **extra) -> dict:
    return {"type": "escalation", "pattern": "new_step", "created": PUT, "topic": "你标的「稳定」还在买", "text": text, **extra}


@pytest.mark.parametrize("text, note, hit", [
    ("CBUS 你写「波动率一直很大没有真的稳定」", "波动率一直很大没有真的稳定", True),
    ("CBUS 你写「持续阴跌，没有一个强势支撑……」", "持续阴跌，没有一个强势支撑。我觉得应该加判断", True),
    ("CBUS 你写『回吐比例太大』", "1. 持续阴跌 \n2. 相对于高点回吐比例太大", True),
    ("CBUS 你写「阴跌」", "阴跌", True),                                  # 短词,但就是它的一整行
    ("CBUS 你写「稳定」", "波动率一直很大没有真的稳定", False),             # 短词,只是其中一截
    ("CBUS 这天还在买", "波动率一直很大没有真的稳定", False),               # 没抄原话
    ("XCBUS 你写「波动率一直很大」", "波动率一直很大没有真的稳定", False),   # 不是这只股票
])
def test_asked_needs_symbol_and_quoted_words(text, note, hit):
    versions = {"f-pc-1": [(BEFORE, _fb(note))]}
    assert [f for f, _ in AF.asked(_q(text), versions)] == (["f-pc-1"] if hit else [])


def test_asked_by_chart_about_day_and_not_draft():
    """题贴在这只股票上就不必在题面里写股票,about 整句算一截;逐天题照 feedback;起草题、别的 pattern、盲看标记不认。"""
    versions = {"f-pc-1": [(BEFORE, _fb("放量不够大"))], "f-pc-2": [(BEFORE, _fb("别的话", symbol="AAA"))],
                "f-pc-3": [(BEFORE, {**_fb("放量不够大"), "pattern": "other"})],
                "f-pc-4": [(BEFORE, {**_fb("放量不够大"), "source": "random", "answer": "neg"})]}
    ids = lambda q: [f for f, _ in AF.asked(q, versions)]   # noqa: E731
    assert ids({"type": "buy", "pattern": "new_step", "created": PUT, "symbol": "CBUS", "about": "放量不够大"}) == ["f-pc-1"]
    assert ids({"type": "day", "pattern": "new_step", "created": PUT, "symbol": "AAA", "feedback": "f-pc-2"}) == ["f-pc-2"]
    assert ids({**_q("CBUS「放量不够大」"), "type": "draft"}) == []


LINES = [{"body": ["波动率一直很大没有真的", {"atom": "稳定"}], "nodes": [{"node": "new_plat", "seen": [["2023-01-18", "2023-01-20"]], "ver": "v1"}]}]


@pytest.mark.parametrize("now, differs", [
    (_fb("平台超涨"), True),
    (_fb(start="2023-02-01"), True),
    (None, True),
    (_fb(nodes=["new_plat"]), True),
    (_fb(lines=[{"body": ["波动率一直很大没有真的稳定"], "stretch": {"start": "2023-01-20", "end": "2023-01-31"}}]), True),
    (_fb("波动率一直很大  没有真的稳定 "), False),
    (_fb(app_ver="v2"), False),
])
def test_changed_compares_words_dates_and_heads(now, differs):
    got = AF.changed(_q(), {"f-pc-1": [(BEFORE, _fb()), (AFTER, now)]})
    assert bool(got) is differs
    if differs:
        x, = got
        assert (x["feedback"], x["symbol"], x["at"]) == ("f-pc-1", "CBUS", "2026-12-21T07:20:38Z")
        assert x["was"]["lines"] == [{"body": "波动率一直很大没有真的稳定"}] and (x["now"] is None) is (now is None)


def test_changed_ignores_the_way_it_is_stored():
    """旧写法(一段 note 加 nodes)换成一行一行的,字和挂的 node 都一样:不算改。"""
    assert AF.changed(_q(), {"f-pc-1": [(BEFORE, _fb(nodes=["new_plat"])), (AFTER, _fb(nodes=["new_plat"], lines=LINES))]}) == []


def test_changed_counts_from_the_version_the_question_quotes():
    """摆题之前改成题上引的那版:不算改;稿写好之后、摆之前改的:题上引的是旧话,算;摆题前就删掉的不认。"""
    old, new = _fb("平台应该更早结束"), _fb()
    assert AF.changed(_q(), {"f-pc-1": [("20261119T142810.177Z", old), (BEFORE, new)]}) == []
    assert AF.changed(_q(), {"f-pc-1": [(BEFORE, new), ("20261216T033000.000Z", old)]})[0]["now"]["lines"] == [{"body": "平台应该更早结束"}]
    assert AF.changed(_q(), {"f-pc-1": [(BEFORE, new), ("20261216T033000.000Z", None)]}) == []


def test_changed_until_the_moment_he_answered():
    versions = {"f-pc-1": [(BEFORE, _fb()), (AFTER, _fb("平台超涨"))]}
    assert AF.changed(_q(), versions, until="2026-12-20T15:00:00Z") == []
    assert AF.changed(_q(), versions, until="2026-12-21T07:20:38Z") and AF.changed(_q(), versions, until="2026-12-21")


def _write(cfg, oid, value, hh, base=None):
    store.append_batch(cfg, [{"kind": "feedback", "id": oid, "base": base, "value": value and {"id": oid, **value}}],
                       now=dt.datetime(2099, 1, 1, hh, tzinfo=dt.timezone.utc) if hh else dt.datetime(2026, 1, 1, tzinfo=dt.timezone.utc))


def test_cli_marks_questions_whose_feedback_changed(tmp_path, capsys):
    """真走一遍命令:写成稿时认出两条、话不一样要提醒、先指后说要提醒,照样摆得上;改了一条 → open 写改前改后与怎么办;
    之后答了 → answers 写「答之前他已改过」。"""
    from path2_web.config import load_config, machine_name
    cli, qid = _cli(), f"q-{machine_name(load_config())}-1"
    rounds, adir = tmp_path / "rounds", tmp_path / "annotations"
    adir.mkdir()
    base = ["--rounds-dir", str(rounds), "--annotation-dir", str(adir)]
    cfg = {"annotation_dir": str(adir), "machine": "pc"}
    _write(cfg, "f-pc-1", _fb(), 0)
    _write(cfg, "f-pc-2", _fb("下跌还没稳定", symbol="CYPH", start="2025-10-14", end="2025-10-14"), 0)
    text = "你写下这两条以后还在买：CBUS 2023-01-20 你写「波动率一直很大没有真的稳定」；CYPH 2025-10-14 你写「下跌还没稳定」。差在哪？"
    assert cli_place(cli.main, ["place", "new_step", "--type", "escalation", "--topic", "你标的「稳定」还在买", "--text", text,
                                "--option", "差在幅度", "--option", "差在天数", "--recommendation", "a", *base], rounds, tmp_path) == 0
    out = capsys.readouterr().out
    assert "f-pc-1 CBUS 2023-01-20、f-pc-2 CYPH 2025-10-14" in out and "分开各摆一道" in out and "题干先说「这两条」" in out
    assert cli.main(["open", "new_step", *base]) == 0
    assert "反馈改过" not in capsys.readouterr().out
    _write(cfg, "f-pc-1", _fb("平台超涨", start="2023-02-01"), 1, base=store.read_annotations(cfg)["revs"]["feedback"]["f-pc-1"])
    assert cli.main(["open", "new_step", *base]) == 0
    out = capsys.readouterr().out
    assert "反馈改过：f-pc-1 CBUS 2023-01-20～2023-03-15「波动率一直很大没有真的稳定」 → 2023-02-01～2023-03-15「平台超涨」" in out
    assert f"（{qid}）问到的反馈他改过" in out and "question_end.py superseded new_step" in out and "f-pc-2 CYPH" not in out
    store.append_batch(cfg, [_reply("r-pc-3", qid, "choice", option="a")], now=dt.datetime(2099, 1, 1, 2, tzinfo=dt.timezone.utc))
    assert cli.main(["answers", "new_step", *base]) == 0
    assert "答之前他已改过这条反馈：f-pc-1 CBUS" in capsys.readouterr().out


def test_cli_hold_says_when_no_feedback_is_recognised(tmp_path, capsys):
    adir = tmp_path / "annotations"
    adir.mkdir()
    assert _cli().main(["place", "new_step", "--symbol", "AAPL", "--date", "2024-03-08", "--hold", str(tmp_path / "h.json"),
                        "--rounds-dir", str(tmp_path / "rounds"), "--annotation-dir", str(adir)]) == 0
    assert "没认出问的是他哪条反馈" in capsys.readouterr().out
