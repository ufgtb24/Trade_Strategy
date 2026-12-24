"""一轮走到哪一步(path2_web/annotation/round_step.py)与它的会话侧命令(scripts/round_step.py)。

- 四步:没有开着的轮、没记开轮是第 1 步;记了开轮还没定格、定格了没记过别的是第 2 步;记了 asked 是第 3 步;answered、
  revised 是第 4 步;交还记录(新流程)或改版报告(旧流程)存下后回到第 1 步。
- 开轮记号不算开着的轮(之后还要定格);三个出口:定格写下 round 文件、定格没做成提前结束、他改主意。
- 一轮的记号只往前记:重记同一个什么也不做,往回记拒,可以跳过;round 文件不在、不是定格写的、已交还拒;写坏了不覆盖。
- 开着的轮只认一处:挪出去、定格拦「没走完的一轮」都照它,只有交还记录的一轮(照常交还、提前结束)算走完。
- 第几轮与改了几处:round 文件从 1 数、旧流程的也算;有开着的轮是它排第几,没有是 round 文件
  个数 + 1;一轮的数按开着的那一轮或最后一轮算;改了几处只在那一轮由交还记录走完时读(0 和没存分开),读不出带原因;记录
  不碰认 round 文件、开着的轮的读法(还没更新代码的那台机器也只按这几样认)。交还时存它见
  test_annotation_backlog.py。
- GET /progress 只读投影每个 pattern 的步、第几轮与改了几处,和前端源文件几时改过。
- 开轮前问一次、答题完核一次:他因为工具毛病放下的事(path2_web/annotation/fix_window.py)。
"""
from __future__ import annotations

import datetime as dt
import importlib.util
import json
import os
import subprocess
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from path2_web.annotation import fix_launch as L
from path2_web.annotation import fix_window as F
from path2_web.annotation import move_out as MO
from path2_web.annotation import questions as Q
from path2_web.annotation import revision
from path2_web.annotation import round_step as S
from path2_web.annotation import store
from path2_web.annotation import tool_bugs as tb
from path2_web.app import create_app
from tests.path2_web import draft_helpers as H
from tests.path2_web.conftest import data_cfg
from tests.path2_web.factcheck_helpers import placed

P = "p"
T0 = dt.datetime(2026, 12, 14, 10, 20, 30, tzinfo=dt.timezone.utc)


def _round(rounds: Path, name: str, pattern: str = P) -> Path:
    """一份最小的 round 文件(只认它在、是定格写的格式、pattern 对得上)。"""
    R = rounds / pattern / f"{name}.json"
    R.parent.mkdir(parents=True, exist_ok=True)
    R.write_text(json.dumps({"format": revision.ROUND_FORMAT, "pattern": pattern}), encoding="utf-8")
    return R


def _hand_back(R: Path, suffix: str = S.HANDBACK_SUFFIX) -> None:
    R.with_name(R.stem + suffix).write_text("改了 1 处。\n", encoding="utf-8")


@pytest.fixture
def rounds(tmp_path):
    return tmp_path / "rounds"


def test_four_steps_from_disk(rounds):
    """没有轮次目录、没选 pattern、没开轮:第 1 步;记了开轮:第 2 步;定格(记号去掉):仍是第 2 步;asked:3;
    answered、revised:4;交还:1。"""
    assert S.status(rounds, P) == S.Status(step=1)
    assert S.status(rounds, None) == S.Status(step=1)
    assert S.mark_opened(rounds, P, machine="pc", now=T0) == {"schema": 1, "pattern": P, "at": "2026-12-14T10:20:30Z",
                                                              "machine": "pc"}
    assert S.status(rounds, P) == S.Status(step=2, opened_at="2026-12-14T10:20:30Z")
    assert S.mark_opened(rounds, P, machine="upc") is None                       # 记过了不重记
    R = _round(rounds, "2026-12-14-1")
    assert S.status(rounds, P) == S.Status(step=2, round="2026-12-14-1")         # 开着的轮优先于开轮记号
    for mark, k in ((S.ASKED, 3), (S.ANSWERED, 4), (S.REVISED, 4)):
        S.record(R, mark, machine="pc", now=T0)
        assert S.status(rounds, P) == S.Status(step=k, round="2026-12-14-1", last=mark)
    S.clear_opened(R.parent)
    _hand_back(R)
    assert S.status(rounds, P) == S.Status(step=1)
    assert S.statuses(rounds) == {P: S.Status(step=1)}
    with pytest.raises(S.Refused, match="不合格"):
        S.mark_opened(rounds, "_tool_bugs", machine="pc")


def test_opening_mark_is_not_an_open_round_and_has_three_exits(rounds, tmp_path):
    """开轮记号不算开着的轮(定格照常放行);定格写下 round 文件时去掉;定格没做成、提前结束时去掉;他改主意
    时去掉。有开着的轮时不另记开轮。"""
    S.mark_opened(rounds, P, machine="pc")
    assert S.open_rounds(rounds) == [] and revision._unfinished_rounds(rounds / P, P) == []
    # 定格没做成(round 文件不在),这一轮提前结束:记号去掉,回到第 1 步
    gone = rounds / P / "2026-12-14-1.json"
    MO.end_early(gone, MO.Problem(step="第 2 步", reason="定格没做成", errors=("Traceback",)),
                 say="定格没做成，先停在这里。", machine="pc")
    assert S.status(rounds, P) == S.Status(step=1) and not (rounds / P / S.OPENED_FILE).exists()
    # 他改主意
    S.mark_opened(rounds, P, machine="pc")
    assert S.clear_opened(rounds / P) and not S.clear_opened(rounds / P)
    assert S.status(rounds, P).step == 1
    # 有开着的轮:不另记
    R = _round(rounds, "2026-12-14-2")
    with pytest.raises(S.Refused, match="有开着的轮.*续跑那一轮"):
        S.mark_opened(rounds, P, machine="pc")
    assert not (rounds / P / S.OPENED_FILE).exists() and R.exists()


def test_stale_opening_mark_does_not_count(rounds):
    """出口漏了一处、记号早于最后一轮的交还:不作数(交还之后不跳回第 2 步);再记开轮就换成新的;交还之后才记的照算。"""
    S.mark_opened(rounds, P, machine="pc", now=T0)
    R = _round(rounds, "2026-12-14-1")                 # 手写的 round 文件:没经定格,记号没去掉
    _hand_back(R)
    assert S.status(rounds, P) == S.Status(step=1)
    later = dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=1)
    assert S.mark_opened(rounds, P, machine="pc", now=later)["at"] == later.strftime("%Y-%m-%dT%H:%M:%SZ")
    assert S.status(rounds, P).step == 2


def test_old_report_closes_a_round_and_other_patterns_are_apart(rounds):
    """旧流程只有改版报告的一轮也算走完;各 pattern 各算各的;毛病记录这类下划线目录不是 pattern。"""
    old = _round(rounds, "2026-11-16-1")
    _hand_back(old, S.REPORT_SUFFIX)
    _round(rounds, "2026-12-14-1", pattern="q")
    (rounds / "_tool_bugs").mkdir()
    assert S.open_rounds(rounds) == [rounds / "q" / "2026-12-14-1.json"]
    assert S.statuses(rounds) == {P: S.Status(step=1), "q": S.Status(step=2, round="2026-12-14-1")}
    assert S.closing(old) == old.with_name("2026-11-16-1.report.md")


def test_record_only_moves_forward(rounds):
    """重记同一个什么也不做;可以跳过;往回记拒;文件里按记的先后存,带时刻与机器名,不是 *.json。"""
    R = _round(rounds, "2026-12-14-1")
    assert S.record(R, S.ANSWERED, machine="upc", now=T0) == {"mark": "answered", "at": "2026-12-14T10:20:30Z",
                                                                 "machine": "upc"}
    assert S.record(R, S.ANSWERED, machine="pc") is None
    with pytest.raises(S.Refused, match="不往回记 asked"):
        S.record(R, S.ASKED, machine="pc")
    S.record(R, S.REVISED, machine="pc", now=T0 + dt.timedelta(hours=1))
    path = S.steps_path(R)
    assert path.name == "2026-12-14-1.steps.yaml" and not list(path.parent.glob(".*.tmp"))
    doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert doc == {"schema": 1, "pattern": P, "round": "2026-12-14-1",
                   "marks": [{"mark": "answered", "at": "2026-12-14T10:20:30Z", "machine": "upc"},
                             {"mark": "revised", "at": "2026-12-14T11:20:30Z", "machine": "pc"}]}
    assert [f.name for f in (rounds / P).glob("*.json")] == ["2026-12-14-1.json"]


def test_record_refusals(rounds):
    """round 文件不在、名字不对、不是定格写的、pattern 目录对不上、已交还、记号名不认识:拒,什么也不写。"""
    gone = rounds / P / "2026-12-14-1.json"
    with pytest.raises(S.Refused, match="round 文件不存在"):
        S.record(gone, S.ASKED, machine="pc")
    R = _round(rounds, "2026-12-14-1")
    with pytest.raises(S.Refused, match="不认识"):
        S.record(R, "look", machine="pc")
    odd = rounds / P / "r1.json"
    odd.write_text(R.read_text(encoding="utf-8"), encoding="utf-8")
    with pytest.raises(S.Refused, match="不是 round 文件的名字"):
        S.record(odd, S.ASKED, machine="pc")
    junk = rounds / P / "2026-12-14-2.json"
    junk.write_text("{}", encoding="utf-8")
    with pytest.raises(S.Refused, match="不是定格写的"):
        S.record(junk, S.ASKED, machine="pc")
    moved = _round(rounds, "2026-12-14-3", pattern="q")
    moved.rename(rounds / P / "2026-12-14-3.json")
    with pytest.raises(S.Refused, match="是 pattern 'q' 的"):
        S.record(rounds / P / "2026-12-14-3.json", S.ASKED, machine="pc")
    _hand_back(R)
    with pytest.raises(S.Refused, match="已经交还"):
        S.record(R, S.ASKED, machine="pc")
    with pytest.raises(ValueError, match="机器名"):
        S.record(R, S.ASKED, machine="p-c")
    assert not list((rounds / P).glob("*.steps.yaml"))


def test_broken_records_are_reported_not_overwritten(rounds):
    """记号文件写坏了:按没记过算、带上原因(中文全角标点,两版);记步拒,不覆盖它。开轮记号写坏同样。"""
    R = _round(rounds, "2026-12-14-1")
    S.steps_path(R).write_text("schema: 1\npattern: p\nround: 2026-12-14-1\nmarks: [{mark: look}]\n", encoding="utf-8")
    st = S.status(rounds, P)
    assert (st.step, st.last, st.unreadable[0]) == (2, None, "2026-12-14-1.steps.yaml")
    assert st.problems == ["记录 2026-12-14-1.steps.yaml 读不出（marks 里有一项形状不对：{'mark': 'look'}），按没记过算"]
    assert st.problems_bi[0]["en"].startswith("the record 2026-12-14-1.steps.yaml cannot be read (")
    with pytest.raises(S.Refused, match="不要手修"):
        S.record(R, S.ASKED, machine="pc")
    S.steps_path(R).write_text("marks: [", encoding="utf-8")
    assert S.status(rounds, P).unreadable[1] == "YAML 解析失败：ParserError"
    _hand_back(R)
    (rounds / P / S.OPENED_FILE).write_text("pattern: p\n", encoding="utf-8")
    st = S.status(rounds, P)
    assert (st.step, st.unreadable[0]) == (1, S.OPENED_FILE)
    with pytest.raises(S.Refused, match="开轮记号 opened.yaml 读不出"):
        S.mark_opened(rounds, P, machine="pc")


def test_several_open_rounds_count_the_last(rounds):
    _round(rounds, "2026-12-14-1")
    R2 = _round(rounds, "2026-12-14-2")
    S.record(R2, S.ASKED, machine="pc")
    st = S.status(rounds, P)
    assert (st.step, st.round, st.several) == (3, "2026-12-14-2", ("2026-12-14-1", "2026-12-14-2"))
    assert st.problems == ["不止一轮开着（2026-12-14-1、2026-12-14-2），按最后一轮算"]


def test_open_round_is_one_rule_everywhere(rounds):
    """挪出去、定格拦「没走完的一轮」都照同一个认法:只有交还记录的一轮(照常交还或提前结束都只存它)算
    走完;没交还的一轮几处都认作开着。"""
    R = _round(rounds, "2026-12-14-1")
    assert S.open_rounds(rounds) == [rounds / P / "2026-12-14-1.json"]
    assert revision._unfinished_rounds(rounds / P, P) == ["2026-12-14-1.json"]
    assert MO._open_round(R)[1] == P
    _hand_back(R)
    assert S.open_rounds(rounds) == [] and revision._unfinished_rounds(rounds / P, P) == []
    with pytest.raises(MO.Refused, match="交还那几句 2026-12-14-1.handback.md 已存下"):
        MO._open_round(R)
    old = _round(rounds, "2026-11-16-1")
    _hand_back(old, S.REPORT_SUFFIX)
    with pytest.raises(MO.Refused, match="改版报告 2026-11-16-1.report.md 已存下"):
        MO._open_round(old)
    assert S.open_rounds(rounds) == []


# ───────────────────────── 命令行外壳 ─────────────────────────

def _script():
    path = Path(__file__).resolve().parents[2] / ".claude" / "skills" / "annotation-round" / "scripts" / "round_step.py"
    spec = importlib.util.spec_from_file_location("_ars_round_step", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_cli_open_lists_every_open_round_and_waits(rounds, monkeypatch, capsys):
    """open:哪个 pattern 开着一轮都列出(记了开轮、还没定格的也算),以 1 退出;都交还了以 0 退出。--wait 等到都交还
    才返回。毛病记录的目录不算。"""
    cli = _script()
    (rounds / "_tool_bugs").mkdir(parents=True)
    assert cli.main(["open", "--rounds-dir", str(rounds)]) == 0
    assert capsys.readouterr().out == "没有开着的轮\n"
    R = _round(rounds, "2026-12-14-1")
    S.mark_opened(rounds, "q", machine="pc")
    assert cli.main(["open", "--rounds-dir", str(rounds)]) == 1
    assert capsys.readouterr().out == f"有开着的轮：{P} 2026-12-14-1、q 记了开轮、还没定格\n"
    slept = []

    def sleep(sec):                              # 第一次醒来只交还了一个,第二次都没了
        slept.append(sec)
        _hand_back(R) if len(slept) == 1 else S.clear_opened(rounds / "q")
    monkeypatch.setattr(cli.time, "sleep", sleep)
    assert cli.main(["open", "--wait", "--rounds-dir", str(rounds)]) == 0
    assert slept == [cli.POLL] * 2 and capsys.readouterr().out == "没有开着的轮\n"


@pytest.fixture
def repo(tmp_path, monkeypatch):
    """当主目录用的临时仓库:认哪条毛病修好了看它的提交。"""
    r = tmp_path / "main"
    r.mkdir()
    _commit(r, "init", first=True)
    monkeypatch.setattr(tb, "main_checkout", lambda start: r)
    return r


def _commit(repo: Path, *message: str, path: str = "a.txt", first: bool = False) -> None:
    git = ["git", "-C", str(repo), "-c", "user.email=t@example.invalid", "-c", "user.name=t", "-c", "commit.gpgsign=false"]
    if first:
        subprocess.run([*git, "init", "-q", "-b", "work"], check=True)
    f = repo / path
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(f"{message}\n", encoding="utf-8")
    subprocess.run([*git, "add", path], check=True)
    subprocess.run([*git, "commit", "-q", *(x for m in message for x in ("-m", m))], check=True)


def _cli_config(rounds, tmp_path, monkeypatch):
    """命令行读的配置换成临时的:轮次目录、标注目录都不碰仓库里的。"""
    import path2_web.config as config
    adir = tmp_path / "annotations"
    adir.mkdir()
    monkeypatch.setattr(config, "load_config", lambda: {**config.DEFAULT_CONFIG, "machine": "pc",
                                                       "rounds_dir": str(rounds), "annotation_dir": str(adir)})


def _asked(cli, capsys, R, task=None) -> str:
    """记一笔出题完,返回打印;task 给了就把这一轮改成只做那件事的一轮。"""
    if task:
        rnd = json.loads(R.read_text(encoding="utf-8"))
        R.write_text(json.dumps({**rnd, "backlog": {"single_task": task}}), encoding="utf-8")
    assert cli.main(["asked", str(R)]) == 0
    return capsys.readouterr().out


def test_asked_without_open_questions_does_not_wait_for_him(rounds, tmp_path, monkeypatch, capsys):
    """出题完,页面上一道没答的题都没有(平常的一轮、只改切法的一轮都一样):不叫等他。"""
    _cli_config(rounds, tmp_path, monkeypatch)
    cli = _script()
    for name, task in (("2026-12-14-1", None), ("2026-12-14-2", "cut")):
        R = _round(rounds, name)
        out = _asked(cli, capsys, R, task)
        assert "\n没有要他先答的题：不用等他，接着记 answered 往下做\n" in out and S.HIS_TURN not in out
        _hand_back(R)


def test_asked_in_a_cut_round_lists_a_draft_placed_between_rounds(rounds, tmp_path, monkeypatch, capsys):
    """只改切法的一轮,两轮之间摆的起草题问的正是这次切法(题上没记轮次):逐道列出题号和问的什么,说问这件事本身的先等他
    答,不说不用等他;逐天题只报道数。"""
    _cli_config(rounds, tmp_path, monkeypatch)
    cfg = {"annotation_dir": str(tmp_path / "annotations"), "machine": "pc"}
    store.append_batch(cfg, [{"kind": "pattern", "id": P, "base": None, "value": {"name": P, "definition": "阶跃后走平"}}])
    q = H.place(rounds, [H.part(cfg, "pattern", P, "阶跃后走平\n阶跃切到最高价那天", sources=["对话 2026-12-14「按最高价切」"])],
                pattern=P, topic="你 12-14 说的「按最高价切」写进定义")
    day = Q.place(rounds, P, {"type": Q.DAY, "rank": 5, "symbol": "AAPL", "date": "2024-03-08", "feedback": "f-pc-1",
                              "marked": ["2024-03-07", "2024-03-07"], "lines": [{"body": "放量不够"}]}, machine="pc")
    out = _asked(_script(), capsys, _round(rounds, "2026-12-14-1"), "cut")
    assert f"页面上还有 2 道没答：{q['id']}（「你 12-14 说的「按最高价切」写进定义」，起草题）、逐天题 1 道" in out
    assert "其中有问这件事本身的,先等他答;都不是才接着往下做" in out and "不用等他" not in out and day["id"] not in out
    assert f"\n要等他答时，{S.HIS_TURN}\n" in out
    Q.place(rounds, P, {"type": Q.DAY, "rank": 5, "symbol": "AAPL", "date": "2024-03-11", "feedback": "f-pc-1",
                        "marked": ["2024-03-07", "2024-03-07"], "lines": [{"body": "放量不够"}]}, machine="pc")
    again = _asked(_script(), capsys, rounds / P / "2026-12-14-1.json", "cut")
    assert "页面上还有 2 道没答" in again and "、逐天题 1 道（共 2 天）" in again      # 同一条反馈的两天,页面上是一道


def test_asked_in_a_cut_round_lists_a_question_held_before_the_freeze(rounds, tmp_path, monkeypatch, capsys):
    """只改切法的一轮,定格前写稿、定格后才摆的切法题(稿上没有轮次):同样列出来、叫先等他答;他答了就不用等。"""
    _cli_config(rounds, tmp_path, monkeypatch)
    cli = _script()
    hold = {"type": "reading", "topic": "AAPL 阶跃切到哪天", "text": "这一段收在哪天?", "options": ["最高价那天", "后一天"],
            "recommendation": "a", "symbol": "AAPL", "date": "2024-03-08"}
    R = _round(rounds, "2026-12-14-1")
    q = placed(rounds, P, hold, machine="pc")
    out = _asked(cli, capsys, R, "cut")
    assert f"页面上还有 1 道没答：{q['id']}（AAPL 2024-03-08 「AAPL 阶跃切到哪天」）" in out
    assert "先等他答" in out and "不用等他" not in out
    H.answer({"annotation_dir": str(tmp_path / "annotations"), "machine": "pc"}, q, "later")
    assert "没有要他先答的题：不用等他" in _asked(cli, capsys, R)


def test_cli_records_and_shows(rounds, tmp_path, monkeypatch, capsys):
    _cli_config(rounds, tmp_path, monkeypatch)
    cli = _script()
    assert cli.main(["opened", P]) == 0
    out = capsys.readouterr().out
    assert out.startswith(f"记下：{P} 开轮,第 2 步,共 4 步(出题中,该你)") and cli.RELOAD in out
    assert cli.main(["opened", P]) == 0              # 已经记过的(重新调过 skill 之后)不再叫它重新调
    assert cli.RELOAD not in capsys.readouterr().out
    assert cli.main(["show", P]) == 0
    assert capsys.readouterr().out.startswith(f"{P}:记了开轮、还没定格;第 2 步,共 4 步(出题中,该你);这一轮的记号 没有")
    assert cli.main(["cancel", P]) == 0
    assert capsys.readouterr().out.startswith(f"去掉了开轮记号：{P},第 1 步,共 4 步(看图,该他)")
    R = _round(rounds, "2026-12-14-1")
    placed(rounds, P, {"symbol": "AAPL", "date": "2024-03-08", "unannotated": False, "round": R.stem}, machine="pc")
    assert cli.main(["opened", P]) == 1
    assert "没记：\n- p 有开着的轮(2026-12-14-1.json):续跑那一轮,不另开" in capsys.readouterr().out
    assert cli.main(["asked", str(R)]) == 0
    out = capsys.readouterr().out
    assert out.startswith("记下：2026-12-14-1 asked,第 3 步,共 4 步(答题,该他)") and out.rstrip().endswith(cli.REREAD)
    assert f"\n{S.HIS_TURN}\n" in out and S.NEXT_ACTION[0] in S.HIS_TURN      # 轮到他:提醒会话在结尾写他该做什么
    assert f"\n{S.FIRST_READ}\n" in out                                       # 开轮那条消息发之前先派人当他读一遍
    assert "\n页面上摆着 1 道（这一轮新摆 1 道），全答完大约 0.1 小时" in out      # 开轮那条消息说的一共几道
    assert cli.main(["asked", str(R)]) == 0
    assert capsys.readouterr().out.startswith("已经记过：2026-12-14-1 asked")
    assert cli.main(["answered", str(R)]) == 0 and S.HIS_TURN not in capsys.readouterr().out      # 该会话:不提醒
    assert cli.main(["asked", str(R)]) == 1
    assert "没记：\n- 这一轮已经记到 answered(第 4 步),不往回记 asked" in capsys.readouterr().out
    assert yaml.safe_load(S.steps_path(R).read_text(encoding="utf-8"))["marks"][0]["machine"] == "pc"
    _hand_back(R)
    assert cli.main(["show", P, "--rounds-dir", str(rounds)]) == 0
    assert capsys.readouterr().out.startswith(f"{P}:没有开着的轮;第 1 步,共 4 步(看图,该他)")


# ───────────────────────── 开轮前问一次 ─────────────────────────

def _noted(rounds, summary, **kw):
    return tb.record_said(rounds, rnd=f"{P}/2026-12-13-1", step="两轮之间", quotes=["原话"], machine="pc", summary=summary, **kw)


def _in_window(rounds, e, **waits):
    tb.put(rounds, [e["id"]], window={"session": "s-fix", "machine": "pc", "at": "2026-12-14T01:00:00.000Z", **waits})


def _ask(cli, capsys, *more) -> str:
    """跑一次 opened,返回打印;它没记开轮时核对:以 1 退出、记号没写、这时改规则的修改照样合得进。"""
    code = cli.main(["opened", P, *more])
    out = capsys.readouterr().out
    if "记下：" not in out:
        assert code == 1 and cli.main(["open"]) == 0 and capsys.readouterr().out.startswith("没有开着的轮\n")
    return out


@pytest.fixture
def ask(rounds, tmp_path, monkeypatch, repo, capsys):
    """在临时的轮次目录、临时的主目录上跑 opened;活着的对话是 ask.live(缺省没有)。开轮不交给维修窗口:真交了的记在 ask.handed。弹客服换成
    什么也不做(它在 test_annotation_support_desk.py 里测)。"""
    _cli_config(rounds, tmp_path, monkeypatch)
    monkeypatch.setattr(tb, "rounds_dir_of", lambda main: rounds)
    cli = _script()

    def go(*more):
        return _ask(cli, capsys, *more)

    go.live, go.handed = {}, []
    monkeypatch.setattr(F, "agents", lambda: go.live)
    monkeypatch.setattr(L, "deliver", lambda *a, **kw: go.handed.append(a) or L.Sent())
    monkeypatch.setattr(L, "pop_desk", lambda *a: None)
    return go


def test_opening_with_nothing_left_just_opens(ask, rounds):
    """清单空着、标成修好的(在哪台标的都一样)、他说不要的、脚本数出来的:不问、不报、不交。"""
    tb.record_counted(rounds, rnd="p/开轮前", step="第 2 步", place="k", text="没答的题涨了", machine="pc")
    tb.update(rounds, _noted(rounds, "不要的")["id"], machine="pc", status=tb.UNFOUNDED, note="记错了")
    for machine in ("pc", "upc"):
        tb.update(rounds, _noted(rounds, "修好的")["id"], machine=machine, status=tb.FIXED)
    out = ask()
    assert out.startswith(f"记下：{P} 开轮") and ask.handed == []


def test_opening_says_nothing_about_the_rest(ask, rounds):
    """放下的事都弄好了、没有等他看的:不停下来问,也不报工具还有几件没修、不接没有人在改的——这些归客服。那几条一个字也没动。"""
    _noted(rounds, "没有人在改的")
    _in_window(rounds, _noted(rounds, "要他定的"), waits=tb.ANSWER)
    tb.put_aside(rounds, _noted(rounds, "攒着的")["id"])
    before = tb.read(rounds).entries
    out = ask()
    assert out.startswith("记下：") and not any(x in out for x in ("没有人在改", "要他定的", "攒着", "工具还有")) and ask.handed == []
    assert tb.read(rounds).entries == before


def test_opening_first_settles_what_he_put_aside(ask, rounds, repo):
    """他因此放下的事没弄好:停下来问,写明工具这处到哪了,给会话核的带上没写编号的提交;有绕法的写上。问过一次、照旧开了的不再问,
    工具改好以后(提交早于问他、之后才合进来的也算)再问一次;他说照现在存的走就了结,不再提。"""
    e = _noted(rounds, "拨到某一天变回 …", held="CBUS 的新平台结尾要的是 01-31")
    _noted(rounds, "不急的")
    _commit(repo, "页面:save 没改动时灰掉", path="path2_web_ui/src/a.ts")
    _commit(repo, "别处的提交", path="docs/a.md")
    _commit(repo, "写了编号的", "Tool-Bug: pc-20261214T000000.000Z", path="path2_web/a.py")
    out = ask()
    assert "开下一轮之前，有 1 件要先弄好：CBUS 的新平台结尾要的是 01-31（写明现在存的是什么），照现在的开会改错。工具这处还在改。\n" in out
    assert "\n- 先弄好再开（推荐）——改好会叫你，弄完回来说「新一轮」\n- 用绕法存好就开——" in out and "不急的" not in out.split("题面")[1]
    assert f"    {e['id']} CBUS 的新平台结尾要的是 01-31" in out and "--held-done" in out
    assert "save 没改动时灰掉" in out and "别处的提交" not in out and "写了编号的" not in out
    _commit(repo, "修", tb.trailer_line(e["id"]))                         # 在副本里先提交好,
    fixed = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    subprocess.run(["git", "-C", str(repo), "reset", "-q", "--hard", "HEAD~1"], check=True)
    assert ask("--go").startswith("记下：")                               # 再问他,他说直接开,
    S.clear_opened(rounds / P)
    assert ask().startswith("记下：")
    S.clear_opened(rounds / P)
    subprocess.run(["git", "-C", str(repo), "merge", "-q", "--ff-only", fixed], check=True)      # 之后才合进来
    out = ask()
    assert "工具已经改好换上了，刷新页面就能弄（弄不了的话，多半是这台还没更新代码" in out and f"\n- 先弄好再开（推荐）——弄完回来说「新一轮」\n- 直接开——照现在存的走 → 跑 {F.STEP} opened {P} --go\n" in out
    marked = _noted(rounds, "没写编号的", held="GOVX 要补一段")            # 提交没写编号、只把状态标成修好:一样算
    tb.update(rounds, marked["id"], machine="upc", status=tb.FIXED)
    out = ask()
    assert "有 2 件要先弄好：1）CBUS" in out and "；2）GOVX 要补一段" in out
    tb.update(rounds, marked["id"], machine="pc", held_done="弄好了")
    assert ask("--go").startswith("记下：")
    got = tb.get(rounds, e["id"])
    assert "held" not in got and got["history"][-1]["note"] == "他放下的事没弄,他说照现在存的走:CBUS 的新平台结尾要的是 01-31"
    S.clear_opened(rounds / P)
    assert ask().startswith("记下：")


def test_a_workaround_he_chose_is_not_asked_about_again(ask, rounds):
    """他选了「用绕法存好就开」:照打印的核过、关掉放下的事、带 --go,就开了。要核的带上全部有放下的事的那几条,修好了的也算:漏了
    它,--go 会替他记成「没弄」。"""
    e = _noted(rounds, "拨到某一天变回 …", held="CBUS 要拨到 01-31")
    fixed = _noted(rounds, "修好的", held="GOVX 要补一段")
    tb.update(rounds, fixed["id"], machine="pc", status=tb.FIXED)
    out = ask()
    line = next(x for x in out.splitlines() if x.startswith("- 用绕法存好就开"))
    assert line.index("--held-done") < line.index(f"opened {P} --go") and e["id"] in line and fixed["id"] in line
    for x in (e, fixed):
        tb.update(rounds, x["id"], machine="pc", held_done="弄好了")
    assert ask("--go").startswith("记下：")
    S.clear_opened(rounds / P)
    assert ask().startswith("记下：")


def test_opening_says_where_the_fix_he_is_held_up_by_is(ask, rounds):
    """放下的事旁边那半句照实写:改好了等他看、等他定、他说过不急的(选了先弄好就先交过去)。"""
    e = _noted(rounds, "拨到某一天变回 …", held="CBUS 要拨到 01-31")
    ask.live = {"s-fix": [{"status": "idle"}]}
    for waits, words in ((tb.LOOK, "工具这处改好了，在「维修窗口」等你看图。"),
                         (tb.ANSWER, "工具这处要你定一下，在「维修窗口」等你回。")):
        _in_window(rounds, e, waits=waits)
        out = ask()
        assert words in out and "用绕法存好就开" in out and "处改好了，等你看图：" not in out
    ask.live = {"s-talk": [{"status": "idle", "name": "随便聊聊"}]}                           # 停在没登记的对话里:他不回那边,没有人改
    tb.put(rounds, [e["id"]], window={"session": "s-talk", "machine": "pc", "at": "2026-12-19T00:00:00.000Z"})
    out = ask()
    assert "工具这处停在「随便聊聊」对话里，等你回话。" in out and "- 先弄好再开（推荐）——先去「随便聊聊」对话回一句，改好会叫你，" in out
    ask.live = {}
    tb.put_aside(rounds, e["id"])
    out = ask()
    assert "工具这处还没修，你说要修就修。" in out and ask.handed == []
    assert f"- 先弄好再开（推荐）——改好会叫你，弄完回来说「新一轮」 → 他选了就跑：{F.OPEN} {e['id']}\n" in out


def test_opening_does_not_call_a_big_one_fixed_by_its_first_ticket(ask, rounds, repo, monkeypatch):
    """他放下的事等着一件拆成票的大件:先合进来的票按规矩不写编号,不列出来问是不是它修好的——照着标,剩下的票就没人提了。"""
    e = _noted(rounds, "拨到某一天变回 …", held="CBUS 要拨到 01-31")
    tb.put(rounds, [e["id"]], tickets={"dir": ".scratch/x-implementation", "machine": "pc"})
    for n, state in enumerate(("done", "not-started"), 1):
        f = repo / f".scratch/x-implementation/issues/0{n}-x.md"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(f"# 0{n}: x\n\nStatus: ready-for-agent\nProgress: {state}\n", encoding="utf-8")
    _commit(repo, "票 01:先改后端一半", path="path2_web/a.py")
    out = ask()
    assert "先改后端一半" not in out and "工具这处拆成 2 张票，做完 1 张，停着。" in out
    first = "- 先弄好再开（推荐）——改好会叫你（拆成票的大件要等一阵），弄完回来说「新一轮」"       # 停着,选了要有人接着做
    assert f"{first} → 他选了就跑：{F.DISPATCH} {e['id']}\n" in out
    monkeypatch.setattr(F, "dispatching", lambda main, running: ".scratch/x-implementation")
    assert f"{first}\n" in ask()


def test_opening_does_not_ask_about_what_he_put_aside_himself(ask, rounds, repo):
    """他说了先放着的(写了缘由,如去走 wayfinder 了)开轮不问;他因此放下了事的才问,照实说工具这处先放着。"""
    e = _noted(rounds, "要先定方向的")
    tb.put_aside(rounds, e["id"], "在走 wayfinder")
    assert "（先放着：因为在走 wayfinder）" in "\n".join(F.list_lines(F.look(rounds, lambda: repo, "pc", {}), kind=tb.MARKING))
    assert ask().startswith("记下：")
    tb.put(rounds, [e["id"]], held="CBUS 要拨到 01-31")
    S.clear_opened(rounds / P)
    out = ask()
    assert "工具这处先放着（在走 wayfinder）。" in out and f"→ 他选了就跑：{F.OPEN} {e['id']}\n" in out


def test_opening_points_at_what_is_ready_for_him(ask, rounds):
    """有改好的在等他看:停下来问,推荐先看、等换上再开;没有要核的不打那半句。在另一台等他看的写明是哪台。直接开的那条
    写明它这一轮里换不换得上。他点过头的不问。"""
    e = _noted(rounds, "没改动也能点 save")
    _in_window(rounds, e, waits=tb.LOOK)
    ask.live = {"s-fix": [{"status": "busy"}]}                            # 窗口在改别的,照样认得出这件在等他
    out = ask()
    assert "开下一轮之前，「维修窗口」有 1 处改好了，等你看图：「没改动也能点 save」。\n- 先看再开（推荐）——去那边看图、回「好」，等它说换上了，再回来说「新一轮」" in out
    assert f"\n- 直接开——这一轮里你看过、说了好，它照样换上 → 跑 {F.STEP} opened {P} --go\n" in out and "先核" not in out
    assert ask("--go").startswith("记下：")
    S.clear_opened(rounds / P)
    _in_window(rounds, e, waits=tb.LOOK, beyond=True, machine="upc")
    out = ask()
    assert "等你看图：「没改动也能点 save」（在 upc 上）。\n" in out and "- 直接开——它改到出题的规矩，要等这一轮交完才换得上 → " in out
    other = _noted(rounds, "拨不到 1-31")
    _in_window(rounds, other, waits=tb.LOOK)
    assert "- 直接开——其中改到出题规矩的，要等这一轮交完才换得上 → " in ask()
    tb.update(rounds, other["id"], machine="pc", status=tb.FIXED)
    _in_window(rounds, e, waits=tb.OK)
    assert ask().startswith("记下：")


def test_opening_digs_up_what_was_never_written_down(ask, rounds, tmp_path, monkeypatch):
    """这段对话里像在说工具毛病的话:打印给会话,先停一次;只看上一次定格之后会话自己说的。都不用补记的带 --go 就开。"""
    R = _round(rounds, "2026-12-14-1")
    os.utime(R, (T0.timestamp(), T0.timestamp()))
    _hand_back(R)
    f = tmp_path / "home/.claude/projects/-x/s-mark.jsonl"
    f.parent.mkdir(parents=True)
    _noted_like = {"summary": "我就修这一处", "quotes": []}
    said = [("assistant", "2026-12-14T09:00:00.000Z", "定格之前：回「好」我就修 A"),
            ("assistant", "2026-12-14T11:00:00.000Z", "范围从 02-01 开始。\n拨不到是工具的毛病，回「好」我就修拨日期\n"
             "📝 **记下了，已经交给「维修窗口」**：记过的，也是工具的毛病。\n" + F.choice_lines([_noted_like], []) + "\n能加，就在 save 旁边。**要加吗？**"),
            ("user", "2026-12-14T11:01:00.000Z", "这也是工具的毛病？")]
    f.write_text("".join(json.dumps({"type": who, "timestamp": at, "message": {"content": [{"type": "text", "text": t}]}},
                                    ensure_ascii=False) + "\n" for who, at, t in said) + "{写了一半", encoding="utf-8")
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "s-mark")
    out = ask()
    assert "    12-14T11:00 拨不到是工具的毛病，回「好」我就修拨日期\n" in out and "没有要问他的" in out and f"：{F.SAY}\n" in out
    assert "我就修 A" not in out and "范围从" not in out and "这也是" not in out and "记过的" not in out
    assert "要加吗" in out and "我就修这一处" not in out                  # 三选一,问的那一刻就记下了
    assert ask("--rounds-dir", str(rounds)).startswith("记下：")           # 试跑不翻记录:页面测试就这样跑它
    S.clear_opened(rounds / P)
    assert ask("--go").startswith("记下：")


# ───────────────────────── 答完了时核放下的事 ─────────────────────────

def _answered(cli, capsys, R) -> list[str]:
    """记一笔答题完,返回打印的各行。"""
    assert cli.main(["answered", str(R)]) == 0
    return capsys.readouterr().out.splitlines()


def test_answered_lists_what_the_tool_stored_wrong_this_round(ask, rounds, capsys):
    """答题完:这一轮里新放下、还没了结的事列出来,写怎么核、核完怎么办;工具已经修好、先攒着的也列(他存的可能还是错的)。开轮前问过的、
    弄好了的、他说记错了的、不要修的、没放下事的都不列。再记一次照样打印。没有要发给谁的话。"""
    asked = _noted(rounds, "开轮前问过的", held="CAPR 要拨到 11-20")
    ask("--go")
    assert "raised" in tb.get(rounds, asked["id"])
    new = _noted(rounds, "拨到某一天变回 …", held="CBUS 要的是 01-31,现在存的是 02-01")
    fixed = _noted(rounds, "工具修好了的", held="GOVX 要补一段,现在没存上")
    tb.update(rounds, fixed["id"], machine="pc", status=tb.FIXED)
    piled = _noted(rounds, "攒着的", held="YYAI 要两段,现在存成一段", aside=True)
    tb.update(rounds, _noted(rounds, "弄好了的", held="不列一")["id"], machine="pc", held_done="弄好了")
    tb.update(rounds, _noted(rounds, "记错了的", held="不列二")["id"], machine="pc", status=tb.UNFOUNDED, note="记错了")
    tb.update(rounds, _noted(rounds, "不要修的", held="不列三")["id"], machine="pc", status=tb.DECLINED)
    _noted(rounds, "没放下事的")
    R, cli = _round(rounds, "2026-12-14-1"), _script()
    first, again = _answered(cli, capsys, R), _answered(cli, capsys, R)
    assert first[0].startswith("记下：2026-12-14-1 answered") and again[0].startswith("已经记过：2026-12-14-1 answered")
    assert first[1:] == again[1:] == [
        "这一轮里工具的毛病让他没存成要的（只给你看，写的是记的时候的样子）。改 app 之前逐条从标注里重新读出现在存的，看是不是他要的，不去问他：",
        f"    {new['id']} CBUS 要的是 01-31,现在存的是 02-01",
        f"    {fixed['id']} GOVX 要补一段,现在没存上",
        f"    {piled['id']} YYAI 要两段,现在存成一段",
        f"- 已经是了：跑 {F.BUG} update <编号> --held-done，照它打印的读那一处，照常改",
        "- 还不是：跟它有关的地方这一轮不改，照上一版；别处照改",
        S.heading(rounds, P), cli.REREAD]


def test_answered_without_anything_put_down_prints_nothing_more(ask, rounds, capsys):
    """这一轮没有新放下的事:还是原来那三行,一个字不多。"""
    _noted(rounds, "开轮前问过的", held="CAPR 要拨到 11-20")
    ask("--go")
    _noted(rounds, "没放下事的")
    R, cli = _round(rounds, "2026-12-14-1"), _script()
    assert _answered(cli, capsys, R) == ["记下：2026-12-14-1 answered,第 4 步,共 4 步(改版中,该你)", S.heading(rounds, P), cli.REREAD]


def test_open_also_lists_what_is_not_fixed(rounds, monkeypatch, repo, capsys):
    """改标注工具前跑的 open:一并列出没修的和编号怎么写进提交说明;开没开着轮、以几退出照旧。"""
    cli = _script()
    e = _noted(rounds, "没改动也能点 save")
    assert cli.main(["open", "--rounds-dir", str(rounds)]) == 0
    out = capsys.readouterr().out
    assert out.startswith("没有开着的轮\n清单里还没修的 1 条：\n") and e["id"] in out and "`Tool-Bug: <编号>`" in out
    _round(rounds, "2026-12-14-1")
    assert cli.main(["open", "--rounds-dir", str(rounds)]) == 1
    assert capsys.readouterr().out.startswith(f"有开着的轮：{P} 2026-12-14-1\n清单里还没修的 1 条")


# ───────────────────────── 第几轮与改了几处 ─────────────────────────

def test_numbers_count_rounds_and_name_the_round_the_panel_shows(rounds):
    """一个 round 文件都没有:第 1 轮,没有可算数的那一轮;记了开轮、第 2 步还没定格与第 1 步一样是 round 文件个数 + 1,
    数按最后一轮算;旧流程走完的轮也算、没有改了几处;定格之后是它排第几,数按它算;不止一轮开着按最后一轮。"""
    assert S.numbers(rounds, P) == S.Numbers(ordinal=1)
    S.mark_opened(rounds, P, machine="pc", now=T0)
    assert S.numbers(rounds, P) == S.Numbers(ordinal=1)
    S.clear_opened(rounds / P)
    for name in ("2026-11-16-1", "2026-11-16-2"):
        _hand_back(_round(rounds, name), S.REPORT_SUFFIX)
    old = S.Numbers(ordinal=3, round="2026-11-16-2", round_ordinal=2)
    assert S.numbers(rounds, P) == old                                    # 第 1 步
    S.mark_opened(rounds, P, machine="pc", now=dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=1))
    assert S.status(rounds, P).step == 2 and S.numbers(rounds, P) == old   # 第 2 步还没定格
    R = _round(rounds, "2026-12-14-1")
    assert S.numbers(rounds, P) == S.Numbers(ordinal=3, round="2026-12-14-1", round_ordinal=3)
    S.record(R, S.ANSWERED, machine="pc")
    assert S.numbers(rounds, P).ordinal == 3
    R2 = _round(rounds, "2026-12-14-2")
    assert S.numbers(rounds, P) == S.Numbers(ordinal=4, round="2026-12-14-2", round_ordinal=4)
    assert S.numbers(rounds, "q") == S.Numbers(ordinal=1)                 # 各 pattern 各数各的
    _hand_back(R2)
    assert S.numbers(rounds, P) == S.Numbers(ordinal=3, round="2026-12-14-1", round_ordinal=3)


def test_changed_is_read_only_after_the_handback(rounds):
    """改了几处:交还记录走完的一轮才读;交还前、交还了却没存(比不出上一版、提前结束、这份代码之前交还的)为 None;
    存了 0 就是 0;已有的再存换成新的;存了、交还那几句却没存下的一轮(还开着)不读。"""
    R = _round(rounds, "2026-12-14-1")
    assert S.save_changed(R, 2, machine="pc", now=T0) == {"schema": 1, "pattern": P, "round": "2026-12-14-1",
                                                          "changed": 2, "at": "2026-12-14T10:20:30Z", "machine": "pc"}
    assert S.changed_of(R) == 2 and S.numbers(rounds, P).changed is None     # 还开着
    S.changed_path(R).unlink()
    _hand_back(R)
    assert S.numbers(rounds, P) == S.Numbers(ordinal=2, round="2026-12-14-1", round_ordinal=1, changed=None)
    S.save_changed(R, 3, machine="pc")
    assert S.numbers(rounds, P).changed == 3
    S.save_changed(R, 0, machine="upc")
    assert S.numbers(rounds, P).changed == 0
    for bad in (-1, True, 1.0, "2"):
        with pytest.raises(ValueError, match="不小于 0 的整数"):
            S.save_changed(R, bad, machine="pc")
    with pytest.raises(ValueError, match="机器名"):
        S.save_changed(R, 1, machine="a-b")
    assert S.changed_of(R) == 0


def test_unreadable_changed_record_is_reported_not_counted(rounds):
    """改了几处的记录读不出、形状不对、格式版本不认识:为 None,带上原因(同读不出的记号那句,两版)。"""
    R = _round(rounds, "2026-12-14-1")
    _hand_back(R)
    S.changed_path(R).write_text("changed: [", encoding="utf-8")
    n = S.numbers(rounds, P)
    assert (n.changed, n.unreadable[0]) == (None, "2026-12-14-1.changed.yaml")
    assert n.problems == ["记录 2026-12-14-1.changed.yaml 读不出（YAML 解析失败：ParserError），按没记过算"]
    assert n.problems_bi[0]["en"].startswith("the record 2026-12-14-1.changed.yaml cannot be read")
    doc = {"schema": 1, "pattern": P, "round": "2026-12-14-1", "changed": 1, "at": "x", "machine": "pc"}
    for broken, why in (({**doc, "schema": 2}, "格式版本 2"), ({**doc, "round": "2026-12-14-2"}, "对不上"),
                        ({**doc, "changed": -1}, "不小于 0"), ({**doc, "extra": 1}, "不是 {")):
        S.changed_path(R).write_text(yaml.safe_dump(broken), encoding="utf-8")
        assert S.numbers(rounds, P).changed is None and why in S.numbers(rounds, P).problems[0], why


def test_changed_record_leaves_round_readers_alone(rounds):
    """改了几处的记录在 round 文件旁、以这一轮打头(重放拷前几轮时随「<这一轮>.」开头的文件一起拷),不是 .json、不在
    日期打头的子目录:认 round 文件、开着的轮、四步的读法照旧(还没更新代码的那台机器也只认这几样)。"""
    R = _round(rounds, "2026-12-14-1")
    _hand_back(R)
    R2 = _round(rounds, "2026-12-15-1")
    seen = (S.round_paths(rounds, P), S.open_rounds(rounds), S.statuses(rounds))
    S.save_changed(R, 1, machine="pc")
    S.save_changed(R2, 1, machine="pc")
    p = S.changed_path(R)
    assert p.parent == R.parent and p.name.startswith(R.stem + ".") and not p.name.endswith(".json")
    assert sorted(x.name for x in (rounds / P).iterdir() if x.is_dir()) == []
    assert (S.round_paths(rounds, P), S.open_rounds(rounds), S.statuses(rounds)) == seen


# ───────────────────────── 页面后端 ─────────────────────────

def test_progress_route_projects_steps(tmp_path, rounds):
    """GET /progress:每个 pattern 的步;problems 是中文、problems_bi 两版(同一处文字);轮次目录不在就一个也没有;
    接口不写文件。"""
    adir = tmp_path / "annotations"
    adir.mkdir()
    cfg = {**data_cfg(tmp_path), "annotation_dir": str(adir), "machine": "pc", "rounds_dir": str(rounds)}
    client = TestClient(create_app(config_override=cfg, outputs_root=str(tmp_path / "outputs")))
    assert client.get("/progress").json()["patterns"] == {}
    R = _round(rounds, "2026-12-14-1")
    S.record(R, S.ASKED, machine="pc")
    S.mark_opened(rounds, "q", machine="pc")
    before = sorted(p.name for p in (rounds / P).iterdir())
    body = client.get("/progress").json()
    assert body["patterns"] == {
        P: {"step": 3, "round": "2026-12-14-1", "last": "asked", "ordinal": 1,
            "numbers_round": "2026-12-14-1", "numbers_ordinal": 1, "changed": None, "problems": [], "problems_bi": []},
        "q": {"step": 2, "round": None, "last": None, "ordinal": 1, "numbers_round": None,
              "numbers_ordinal": None, "changed": None, "problems": [], "problems_bi": []}}
    S.steps_path(R).write_text("marks: [", encoding="utf-8")
    got = client.get("/progress").json()["patterns"][P]
    assert got["step"] == 2 and got["problems"] == [p["zh"] for p in got["problems_bi"]]
    assert got["problems_bi"][0]["en"].startswith("the record 2026-12-14-1.steps.yaml cannot be read")
    assert sorted(p.name for p in (rounds / P).iterdir()) == before


def _listing(*roots: Path) -> dict:
    """几个目录下每个文件与目录(含目录本身)的修改时刻(纳秒)与大小:接口写过、建过又删过临时文件都看得出。"""
    return {str(p): (p.stat().st_mtime_ns, p.stat().st_size if p.is_file() else None)
            for root in roots for p in (root, *root.rglob("*"))}


def test_progress_route_gives_round_numbers_and_changed(tmp_path, rounds):
    """GET /progress 的第几轮与改了几处:旧流程的两轮、交还了存了改了几处的一轮(第 1 步:第 4 轮、数按第 3 轮算)、
    别的 pattern 开着的一轮;记录读不出进 problems。跑一遍前后轮次目录与标注目录的文件清单、修改时刻不变。"""
    adir = tmp_path / "annotations"
    adir.mkdir()
    (adir / "pc-20261214T102030.000Z-1.json").write_text("{}", encoding="utf-8")
    cfg = {**data_cfg(tmp_path), "annotation_dir": str(adir), "machine": "pc", "rounds_dir": str(rounds)}
    client = TestClient(create_app(config_override=cfg, outputs_root=str(tmp_path / "outputs")))
    for name in ("2026-11-16-1", "2026-11-19-1"):
        _hand_back(_round(rounds, name), S.REPORT_SUFFIX)
    R = _round(rounds, "2026-12-14-1")
    _hand_back(R)
    S.save_changed(R, 2, machine="pc")
    S.record(_round(rounds, "2026-12-15-1", pattern="q"), S.ASKED, machine="pc")
    keys = ("step", "ordinal", "numbers_round", "numbers_ordinal", "changed")
    before = _listing(rounds, adir)
    body = client.get("/progress").json()["patterns"]
    assert {p: {k: v[k] for k in keys} for p, v in body.items()} == {
        P: {"step": 1, "ordinal": 4, "numbers_round": "2026-12-14-1", "numbers_ordinal": 3, "changed": 2},
        "q": {"step": 3, "ordinal": 1, "numbers_round": "2026-12-15-1", "numbers_ordinal": 1, "changed": None}}
    assert _listing(rounds, adir) == before
    S.changed_path(R).write_text("changed: [", encoding="utf-8")
    got = client.get("/progress").json()["patterns"][P]
    assert got["changed"] is None and got["problems"] == [p["zh"] for p in got["problems_bi"]]
    assert got["problems_bi"][0]["en"].startswith("the record 2026-12-14-1.changed.yaml cannot be read")


def test_when_the_page_files_last_changed(rounds, tmp_path, monkeypatch):
    """page_changed:前端源文件最新的修改时刻,页面拿它认载入以后换过新的;只删了一个文件也认得出;没有前端目录为 null。"""
    import path2_web.api as api
    from path2_web.app import create_app
    cfg = {**data_cfg(tmp_path), "annotation_dir": str(rounds.parent / "annotations"), "machine": "pc", "rounds_dir": str(rounds)}
    client = TestClient(create_app(config_override=cfg, outputs_root=str(tmp_path / "outputs")))
    monkeypatch.setattr(api, "__file__", str(tmp_path / "repo/path2_web/api.py"))

    def now():
        return client.get("/progress").json()["page_changed"]
    assert now() is None
    src = tmp_path / "repo/path2_web_ui/src"
    (src / "stores").mkdir(parents=True)
    for f, at in ((src / "stores/a.ts", 2000.5), (src / "stores/b.ts", 1000)):
        f.write_text("x", encoding="utf-8")
        os.utime(f, (at, at))
    for d in (src / "stores", src):
        os.utime(d, (1500, 1500))
    assert now() == 2000.5
    (src / "stores/b.ts").unlink()
    assert now() > 2000.5


# ───────────────────────── 给他的消息开头怎么写 ─────────────────────────

def test_heading_uses_the_names_on_the_page_header(rounds, monkeypatch, capsys):
    """两轮之间写 look、不带第几轮;在走的一轮写 round N · 步名(N 同页头);交还后回到 look。命令在倒数第二行打印它。"""
    import path2_web.config as config
    monkeypatch.setattr(config, "load_config", lambda: {**config.DEFAULT_CONFIG, "machine": "pc",
                                                       "rounds_dir": str(rounds)})
    cli = _script()

    def said(*argv) -> str:
        cli.main([str(a) for a in argv])
        return capsys.readouterr().out.rstrip().splitlines()[-2]

    before = _round(rounds, "2026-12-13-1")
    _hand_back(before)
    os.utime(S.closing(before), (T0.timestamp(), T0.timestamp()))      # 交还在开轮之前(记到秒)
    assert said("show", P).startswith("给他的消息开头写「（look：…）」")
    assert said("opened", P).startswith("给他的消息开头写「（round 2 · ask：…）」")
    R = _round(rounds, "2026-12-14-1")
    assert said("asked", R).startswith("给他的消息开头写「（round 2 · answer：…）」")
    assert said("answered", R).startswith("给他的消息开头写「（round 2 · revise：…）」")
    _hand_back(R)
    assert S.heading(rounds, P).startswith("给他的消息开头写「（look：…）」")
