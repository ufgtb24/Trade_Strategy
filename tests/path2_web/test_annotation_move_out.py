"""挪出去(path2_web/annotation/move_out.py)与它的命令(skill 脚本 move_out.py),连同交还前的检查里回来的那一处有没有
着落(backlog 第 9 项)、开轮时列回来的那几处(backlog.carried)、页面上挪出去的旁注(remarks 的 deferred)。

只用合成数据:标注、mapping、轮次目录都在临时目录(同 test_annotation_backlog 的 env),不碰真标注、真账本与主目录的
轮次目录(末尾一条测试核主目录的毛病记录目录没多文件)。

钉住的要求(票 16 验收,spec §5.1):
- 挪出去一处 → 毛病记录多一条(标挪出去了)、那一处贴上旁注、交还时计数加一;同一处这一轮重做不重记;
- 下一轮开头这一处列成要做的;旁注在下一轮定格后不再贴着;同一处再挪一次 → 不挪、不记、不贴,给出贴着那一处的
  deferral 题;回来了的那一处这一轮没有着落 → 交还前的检查拦,摆了那道题就过;
- 只做一件事的一轮按设计不碰回来的那一处,再下一轮接着列回来;
- 这一轮没开着、已交还、贴的地方不在 → 不挪,一个文件也不写;
- 提前结束:记整轮,存下告诉他的那一句当交还那几句;整轮不计数、不列回来;
- 检查不过时命令里没有「放行」的路:check.py 的提示只有补上重跑与挪出去,命令都没有放行开关。
"""
from __future__ import annotations

import argparse
import datetime as dt
import importlib.util
import json
from pathlib import Path

import pytest

from path2_web.annotation import backlog as B
from path2_web.annotation import ledger as L
from path2_web.annotation import move_out as MO
from path2_web.annotation import remarks as RA
from path2_web.annotation import store, tool_bugs
from tests.path2_web.test_annotation_backlog import (DAY, P, UTC, _check, _done, _freeze, _has, _mfile, _place,
                                                     _reading_q, _rounds, _setup)
from tests.path2_web.test_annotation_revision import D, _fb, _sample, _save, env  # noqa: F401  env 是 fixture

REPO = Path(__file__).resolve().parents[2]
SCRIPTS = REPO / ".claude" / "skills" / "annotation-round" / "scripts"
CHART = {"symbol": "AAA", "date": DAY}


def _script(name: str):
    spec = importlib.util.spec_from_file_location(f"_ar_{name}", SCRIPTS / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _move(env, R, pin, **kw):
    args = dict(step="第 4 步", reason="检查把这一处判错了", machine="pc", errors=["判成 still_buying"],
                read_result=store.read_annotations(env.cfg))
    return MO.move(R, pin, **{**args, **kw})


def _moves(env) -> list[dict]:
    return [e for e in tool_bugs.read(_rounds(env)).entries if e["source"] == tool_bugs.MOVED_OUT]


def _notes(env) -> RA.Reading:
    return RA.read(_rounds(env), P)


def _cli(env, *argv) -> tuple[int, str]:
    import contextlib
    import io
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = _script("move_out").main([str(a) for a in argv], cfg=env.cfg)
    return code, buf.getvalue()


# ───────────────────────── 挪一处 ─────────────────────────
def test_moving_a_feedback_records_a_bug_pins_a_note_and_counts(env):
    """挪出去一条反馈:毛病记录多一条 moved_out(那一处是反馈编号、轮次是「pattern/round 名」、带为什么挪),旁注贴在
    这条反馈旁(这一轮的),交还时「这一轮挪出去 1 处」;这条反馈有了去处(第 3 项不再要 orphan 题)。同一处这一轮重做:
    不重记、不重贴。"""
    _setup(env)
    _save(env, _fb("f-pc-1", "AAA", DAY))
    R, _ = _freeze(env, "2026-12-14-1")
    m = _move(env, R, {"feedback": "f-pc-1"})
    assert (m.place, m.count, m.already) == ("f-pc-1", 1, False)
    [bug] = _moves(env)
    assert (bug["round"], bug["place"], bug["moved_out"], bug["reason"]) == (f"{P}/{R.stem}", "f-pc-1", True,
                                                                              "检查把这一处判错了")
    [note] = _notes(env).remarks
    assert (note["kind"], note["feedback"], note["round"]) == ("deferred", "f-pc-1", R.stem) and note == m.note
    out = _check(env, R)
    assert out.numbers["moved_out"] == 1 and not _has(out.problems, "f-pc-1", "orphan")
    again = _move(env, R, {"feedback": "f-pc-1"})
    assert (again.already, again.bug, again.note, again.count) == (True, None, None, 1)
    assert len(_moves(env)) == 1 and len(_notes(env).remarks) == 1


def test_a_rerun_puts_back_a_missing_note_without_a_second_bug(env):
    """记下毛病之后旁注没写成(比如中途断了):同一处重做只补旁注,不重记毛病。"""
    _setup(env)
    R, _ = _freeze(env, "2026-12-14-1")
    tool_bugs.record_moved_out(_rounds(env), rnd=f"{P}/{R.stem}", step="第 4 步", place=f"AAA {DAY}",
                               reason="断了", errors=["报错"], machine="pc")
    m = _move(env, R, CHART)
    assert m.already and m.bug is None and m.note["symbol"] == "AAA" and len(_moves(env)) == 1


@pytest.mark.parametrize("case", ["no_round", "handed_back", "old_report", "not_his", "bad_chart"])
def test_nothing_is_written_when_the_move_is_refused(env, case):
    """这一轮没开着(round 文件不在)、已交还(交还那几句或旧流程的报告已存下)、贴的地方不在(不是他在这个 pattern 上的
    反馈)、形状不对(图的日子晚于训练段) → 不挪,毛病记录和旁注一个都不写。"""
    _setup(env)
    _save(env, _fb("f-pc-1", "AAA", DAY))
    R, _ = _freeze(env, "2026-12-14-1")
    pin = {"feedback": "f-pc-1"}
    if case == "no_round":
        R = R.with_name("2026-12-14-2.json")
    elif case == "handed_back":
        R.with_name(R.stem + B.HANDBACK_SUFFIX).write_text("改了 1 处。\n", encoding="utf-8")
    elif case == "old_report":
        _done(R)
    elif case == "not_his":
        pin = {"feedback": "f-pc-9"}
    else:
        pin = {"symbol": "AAA", "date": "2026-03-02"}
    with pytest.raises(MO.Refused) as e:
        _move(env, R, pin)
    assert e.value.reasons
    assert _moves(env) == [] and _notes(env).remarks == []


def test_a_round_file_without_backlog_still_moves(env):
    """round 文件里没有 backlog 键(旧流程定格的、手写的最小 round 文件):没有回来的那几处,照常挪。"""
    _setup(env)
    R, _ = _freeze(env, "2026-12-14-1")
    rnd = json.loads(R.read_text(encoding="utf-8"))
    rnd.pop("backlog")
    R.write_text(json.dumps(rnd), encoding="utf-8")
    assert _move(env, R, CHART).count == 1


# ───────────────────────── 下一轮回来、第二次 ─────────────────────────
def test_the_place_comes_back_next_round_and_a_second_move_becomes_a_question(env):
    """第 1 轮挪出去一张图 → 第 2 轮开轮列回来(round 文件 backlog.carried、定格打印);第 1 轮的旁注不再贴着(挪进
    expired);第 2 轮再挪同一处 → 不挪、不记、不贴,给出贴着那张图的 deferral 题;没着落时交还前的检查拦,摆了那道题
    就过。"""
    _setup(env)
    R1, _ = _freeze(env, "2026-12-14-1")
    assert _move(env, R1, CHART).count == 1
    _done(R1)
    R2, msg = _freeze(env, "2026-12-14-2")
    assert json.loads(R2.read_text(encoding="utf-8"))["backlog"]["carried"] == [f"AAA {DAY}"]
    assert f"上一轮挪出去的一处回来了:AAA {DAY}" in msg
    r = _notes(env)
    assert r.remarks == [] and [n["round"] for n in r.expired] == [R1.stem]
    with pytest.raises(MO.SecondTime) as e:
        _move(env, R2, CHART)
    assert e.value.chart == ("AAA", DAY) and "不挪第二次" in e.value.reasons[0]
    assert len(_moves(env)) == 1 and not _notes(env).remarks
    out = _check(env, R2)
    assert _has(out.problems, f"图 AAA {DAY}", "还没有着落", "deferral") and out.numbers["moved_out"] == 0
    _place(env, now=dt.datetime.now(UTC) + dt.timedelta(seconds=1),
           **_reading_q(type="deferral", symbol="AAA", date=DAY, round=R2.stem))
    assert not _has(_check(env, R2).problems, "还没有着落")


def test_an_earlier_move_of_the_same_place_is_not_a_second_time_once_it_was_done(env):
    """第 1 轮挪出去、第 2 轮照常做了(没再挪)、第 3 轮同一处又出毛病:不是「回来了又要挪」,照常挪出去。"""
    _setup(env)
    R1, _ = _freeze(env, "2026-12-14-1")
    _move(env, R1, CHART)
    _done(R1)
    R2, _ = _freeze(env, "2026-12-14-2")
    _done(R2)
    R3, _ = _freeze(env, "2026-12-14-3")
    assert json.loads(R3.read_text(encoding="utf-8"))["backlog"]["carried"] == []
    assert _move(env, R3, CHART).bug is not None


@pytest.mark.parametrize("how", ["question", "remark", "said_day", "skill_day"])
def test_a_returned_chart_lands_by_doing_it(env, how):
    """回来了的那张图照常做了就算有着落:贴着它摆了题;贴着它写了一条这一轮的说明;账本里那天有逐天判断(他说的或
    skill 判的)。"""
    _setup(env)
    _save(env, _fb("f-pc-1", "AAA", DAY))
    R1, _ = _freeze(env, "2026-12-14-1")
    _move(env, R1, CHART)
    _done(R1)
    R2, _ = _freeze(env, "2026-12-14-2")
    if how == "question":
        _place(env, now=dt.datetime.now(UTC) + dt.timedelta(seconds=1), symbol="AAA", date=DAY, unannotated=False)
    elif how == "remark":
        f = RA.facts(store.read_annotations(env.cfg), L.read_session(None), _rounds(env), P)
        RA.write(_rounds(env), P, {"round": R2.stem, "kind": "remark", "text": "这一天这一版照你的话判过了", **CHART}, f,
                 machine="pc")
    elif how == "said_day":
        L.say(_mfile(), [f"days f-pc-1 {DAY}"], "upheld", "这天还算")
    else:
        L.judge(_mfile(), "f-pc-1", [DAY], "cleared")
    assert not _has(_check(env, R2).problems, "还没有着落")


def test_a_returned_question_or_sample_lands_unless_it_vanished(env):
    """回来了的题:还在(摆着)就有着落,题文件丢了拦;回来了的样本:他删了这张样本就没有要做的了。"""
    _setup(env)
    _save(env, _sample("s-pc-1", "AAA", D[21]))
    q = _place(env, **_reading_q(symbol="AAA", date=DAY))
    R1, _ = _freeze(env, "2026-12-14-1")
    _move(env, R1, {"question": q["id"]})
    _move(env, R1, {"sample": "s-pc-1"})
    _done(R1)
    _save(env, {"kind": "sample", "id": "s-pc-1", "base": "pc-x", "value": None})
    R2, _ = _freeze(env, "2026-12-14-2")
    assert sorted(json.loads(R2.read_text(encoding="utf-8"))["backlog"]["carried"]) == sorted([q["id"], "s-pc-1"])
    assert not _has(_check(env, R2).problems, "还没有着落")
    next(Path(_rounds(env), P, "questions").glob(f"*-{q['id']}.json")).unlink()
    assert _has(_check(env, R2).problems, f"上一轮挪出去的题 {q['id']}", "既不在页面上")


def test_an_only_round_carries_the_place_on(env):
    """只做一件事的一轮按设计不碰回来的那一处:那一轮不查它的着落,再下一轮开轮接着把它列回来。"""
    _setup(env)
    R1, _ = _freeze(env, "2026-12-14-1")
    _move(env, R1, CHART)
    _done(R1)
    R2, _ = _freeze(env, "2026-12-14-2", only="freeze")
    assert not _has(_check(env, R2).problems, "还没有着落")
    _done(R2)
    R3, _ = _freeze(env, "2026-12-14-3")
    assert json.loads(R3.read_text(encoding="utf-8"))["backlog"]["carried"] == [f"AAA {DAY}"]
    assert _has(_check(env, R3).problems, f"图 AAA {DAY}", "还没有着落")


# ───────────────────────── 提前结束 ─────────────────────────
def test_ending_early_records_the_whole_round_and_closes_it(env):
    """提前结束:记一条整轮的毛病,告诉他的那一句存成交还那几句(这一轮就此交还,不能再挪);整轮不计进「几处挪到下一
    轮」,下一轮不列回来。定格失败(round 文件不在)只记毛病。那一句里有内部词 → 不记、不存。"""
    _setup(env)
    R, _ = _freeze(env, "2026-12-14-1")
    with pytest.raises(MO.Refused, match="内部词"):
        MO.end_early(R, step="第 4 步", reason="改过的 app 处处跑崩", say="f-pc-1 跑崩了", machine="pc",
                     errors=["Traceback"])
    assert _moves(env) == []
    e = MO.end_early(R, step="第 4 步", reason="改过的 app 处处跑崩", say="这一轮工具出了毛病，先停在这里，已经开修。",
                     machine="pc", errors=["Traceback"])
    assert e.bug["place"] == MO.WHOLE_ROUND and e.saved.read_text(encoding="utf-8").startswith("这一轮工具出了毛病")
    assert MO.places_moved(tool_bugs.read(_rounds(env)), P, R.stem) == []
    with pytest.raises(MO.Refused, match="已经交还"):
        _move(env, R, CHART)
    _done(R)
    R2, _ = _freeze(env, "2026-12-14-2")
    assert json.loads(R2.read_text(encoding="utf-8"))["backlog"]["carried"] == []
    gone = R2.with_name("2026-12-14-3.json")
    e2 = MO.end_early(gone, step="第 2 步", reason="定格失败", say="定格没做成，已经开修。", machine="pc",
                      errors=["定格没做成"])
    assert e2.saved is None and e2.bug["round"] == f"{P}/2026-12-14-3"


# ───────────────────────── 命令 ─────────────────────────
def test_the_command_moves_reports_and_turns_a_second_time_into_a_question(env):
    """命令:挪出去打印毛病编号、旁注编号与这一轮的处数;下一轮再挪同一处以 1 退出,打印一条贴着那张图的 deferral
    摆题命令;提前结束要带告诉他的那一句。"""
    _setup(env)
    _save(env, _fb("f-pc-1", "AAA", DAY))
    R1, _ = _freeze(env, "2026-12-14-1")
    code, out = _cli(env, R1, "--step", "第 4 步", "--feedback", "f-pc-1", "--reason", "检查判错了", "--error", "报错")
    assert code == 0 and "挪出去：f-pc-1" in out and "这一轮挪出去 1 处" in out and "旁注" in out
    _done(R1)
    R2, _ = _freeze(env, "2026-12-14-2")
    code, out = _cli(env, R2, "--step", "第 4 步", "--feedback", "f-pc-1", "--reason", "又判错了", "--error", "报错")
    assert code == 1 and out.startswith("没挪：") and "--type deferral" in out
    assert f"--symbol AAA --date {DAY}" in out and f"--round {R2.stem}" in out
    code, out = _cli(env, R2, "--step", "第 4 步", "--whole-round", "--reason", "跑崩", "--error", "报错")
    assert code == 1 and "--say" in out
    code, out = _cli(env, R2, "--step", "第 4 步", "--chart", "AAA", DAY, "--say", "一句", "--reason", "x",
                     "--error", "报错")
    assert code == 1 and "只和 --whole-round" in out


def _options(parser: argparse.ArgumentParser) -> set:
    out = set()
    for act in parser._actions:
        out.update(act.option_strings)
        if isinstance(act, argparse._SubParsersAction):
            for sub in act.choices.values():
                out |= _options(sub)
    return out


def test_failing_checks_offer_no_way_to_let_it_through():
    """检查不过时只有两条路:补上重跑、挪出去。check.py 的提示都指向挪出去、不再说停下等修;检查与挪出去的命令都
    没有放行开关。"""
    check = _script("check")
    for stop in (check.STOP, check.STOP_HANDBACK):
        assert "move_out.py" in stop and "补上" in stop and "停下告诉用户" not in stop
    words = ("force", "skip", "allow", "override", "pass", "ignore", "accept", "anyway")
    for name in ("check", "move_out", "question_end"):
        opts = _options(_script(name)._parser())
        assert not [o for o in opts if any(w in o for w in words)], name


def test_nothing_lands_in_the_main_checkout(env):
    """挪出去只写 round 文件所在的轮次目录:主目录的毛病记录目录不多文件。"""
    main = tool_bugs.bug_dir(tool_bugs.rounds_dir_of(tool_bugs.main_checkout(REPO)))
    before = sorted(p.name for p in main.iterdir()) if main.is_dir() else []
    _setup(env)
    R, _ = _freeze(env, "2026-12-14-1")
    _cli(env, R, "--step", "第 4 步", "--chart", "AAA", DAY, "--reason", "x", "--error", "报错")
    assert len(_moves(env)) == 1
    assert (sorted(p.name for p in main.iterdir()) if main.is_dir() else []) == before


# ───────────────────────── 旁注 ─────────────────────────
def test_deferred_notes_are_not_revoked_nor_counted_as_notes(env):
    """挪出去的旁注:没有「不对」可撤(就算有人点了也不进撤回清单);上一轮贴的说明条数不算它(它另计在挪出去的处数
    里)。"""
    _setup(env)
    R1, _ = _freeze(env, "2026-12-14-1")
    note = _move(env, R1, CHART).note
    marks = {(P, note["id"]): RA.Mark("r-pc-1", "2026-12-14T10:00:00Z", "pc")}
    assert RA.to_revoke(_notes(env), marks, P) == []
    _done(R1)
    R2, _ = _freeze(env, "2026-12-14-2")
    counts = json.loads(R2.read_text(encoding="utf-8"))["backlog"]["counts"]
    assert (counts["notes"], counts["moved_out"]) == (0, 1)
