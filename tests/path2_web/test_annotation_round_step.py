"""一轮走到哪一步(path2_web/annotation/round_step.py)与它的会话侧命令(scripts/round_step.py)。

- 四步:没有开着的轮、没记开轮是第 1 步;记了开轮还没定格、定格了没记过别的是第 2 步;记了 asked 是第 3 步;answered、
  revised 是第 4 步;交还记录(新流程)或改版报告(旧流程)存下后回到第 1 步。
- 开轮记号不算开着的轮(之后还要合工具修改、定格);三个出口:定格写下 round 文件、定格没做成提前结束、他改主意。
- 一轮的记号只往前记:重记同一个什么也不做,往回记拒,可以跳过;round 文件不在、不是定格写的、已交还拒;写坏了不覆盖。
- 开着的轮只认一处:挪出去、定格拦「没走完的一轮」、合工具修改都照它,只有交还记录的一轮(照常交还、提前结束)算走完。
- GET /progress 只读投影每个 pattern 的步。
"""
from __future__ import annotations

import datetime as dt
import importlib.util
import json
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from path2_web.annotation import move_out as MO
from path2_web.annotation import revision
from path2_web.annotation import round_step as S
from path2_web.annotation import tool_fixes as TF
from path2_web.app import create_app
from tests.path2_web.conftest import data_cfg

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
    """开轮记号不算开着的轮(合工具修改、定格照常放行);定格写下 round 文件时去掉;定格没做成、提前结束时去掉;他改主意
    时去掉。有开着的轮时不另记开轮。"""
    S.mark_opened(rounds, P, machine="pc")
    assert TF.open_rounds(rounds) == [] and revision._unfinished_rounds(rounds / P, P) == []
    assert S.open_rounds(rounds) == []
    # 定格没做成(round 文件不在),这一轮提前结束:记号去掉,回到第 1 步
    gone = rounds / P / "2026-12-14-1.json"
    MO.end_early(gone, MO.Problem(step="第 2 步", reason="定格没做成", errors=("Traceback",)),
                 say="定格没做成，已经开修。", machine="pc")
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
    """合工具修改、挪出去、定格拦「没走完的一轮」都照同一个认法:只有交还记录的一轮(照常交还或提前结束都只存它)算
    走完;没交还的一轮三处都认作开着。"""
    R = _round(rounds, "2026-12-14-1")
    assert TF.open_rounds(rounds) == [f"{P}/2026-12-14-1.json"]
    assert revision._unfinished_rounds(rounds / P, P) == ["2026-12-14-1.json"]
    assert MO._open_round(R)[1] == P
    _hand_back(R)
    assert TF.open_rounds(rounds) == [] and revision._unfinished_rounds(rounds / P, P) == []
    with pytest.raises(MO.Refused, match="交还那几句 2026-12-14-1.handback.md 已存下"):
        MO._open_round(R)
    old = _round(rounds, "2026-11-16-1")
    _hand_back(old, S.REPORT_SUFFIX)
    with pytest.raises(MO.Refused, match="改版报告 2026-11-16-1.report.md 已存下"):
        MO._open_round(old)
    assert TF.open_rounds(rounds) == []


# ───────────────────────── 命令行外壳 ─────────────────────────

def _script():
    path = Path(__file__).resolve().parents[2] / ".claude" / "skills" / "annotation-round" / "scripts" / "round_step.py"
    spec = importlib.util.spec_from_file_location("_ars_round_step", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_cli_records_and_shows(rounds, monkeypatch, capsys):
    import path2_web.config as config
    cli = _script()
    monkeypatch.setattr(config, "load_config", lambda: {**config.DEFAULT_CONFIG, "machine": "pc",
                                                       "rounds_dir": str(rounds)})
    assert cli.main(["opened", P]) == 0
    assert capsys.readouterr().out.startswith(f"记下：{P} 开轮,第 2 步,共 4 步(出题中,该你)")
    assert cli.main(["show", P]) == 0
    assert capsys.readouterr().out.startswith(f"{P}:记了开轮、还没定格;第 2 步,共 4 步(出题中,该你);这一轮的记号 没有")
    assert cli.main(["cancel", P]) == 0
    assert capsys.readouterr().out.startswith(f"去掉了开轮记号：{P},第 1 步,共 4 步(看图,该他)")
    R = _round(rounds, "2026-12-14-1")
    assert cli.main(["opened", P]) == 1
    assert "没记：\n- p 有开着的轮(2026-12-14-1.json):续跑那一轮,不另开" in capsys.readouterr().out
    assert cli.main(["asked", str(R)]) == 0
    out = capsys.readouterr().out
    assert out.startswith("记下：2026-12-14-1 asked,第 3 步,共 4 步(答题,该他)") and out.rstrip().endswith(cli.REREAD)
    assert cli.main(["asked", str(R)]) == 0
    assert capsys.readouterr().out.startswith("已经记过：2026-12-14-1 asked")
    assert cli.main(["answered", str(R)]) == 0 and cli.main(["asked", str(R)]) == 1
    assert "没记：\n- 这一轮已经记到 answered(第 4 步),不往回记 asked" in capsys.readouterr().out
    assert yaml.safe_load(S.steps_path(R).read_text(encoding="utf-8"))["marks"][0]["machine"] == "pc"
    _hand_back(R)
    assert cli.main(["show", P, "--rounds-dir", str(rounds)]) == 0
    assert capsys.readouterr().out.startswith(f"{P}:没有开着的轮;第 1 步,共 4 步(看图,该他)")


# ───────────────────────── 页面后端 ─────────────────────────

def test_progress_route_projects_steps(tmp_path, rounds):
    """GET /progress:每个 pattern 的步;problems 是中文、problems_bi 两版(同一处文字);轮次目录不在就一个也没有;
    接口不写文件。"""
    adir = tmp_path / "annotations"
    adir.mkdir()
    cfg = {**data_cfg(tmp_path), "annotation_dir": str(adir), "machine": "pc", "rounds_dir": str(rounds)}
    client = TestClient(create_app(config_override=cfg, outputs_root=str(tmp_path / "outputs")))
    assert client.get("/progress").json() == {"patterns": {}}
    R = _round(rounds, "2026-12-14-1")
    S.record(R, S.ASKED, machine="pc")
    S.mark_opened(rounds, "q", machine="pc")
    before = sorted(p.name for p in (rounds / P).iterdir())
    body = client.get("/progress").json()
    assert body == {"patterns": {
        P: {"step": 3, "round": "2026-12-14-1", "last": "asked", "problems": [], "problems_bi": []},
        "q": {"step": 2, "round": None, "last": None, "problems": [], "problems_bi": []}}}
    S.steps_path(R).write_text("marks: [", encoding="utf-8")
    got = client.get("/progress").json()["patterns"][P]
    assert got["step"] == 2 and got["problems"] == [p["zh"] for p in got["problems_bi"]]
    assert got["problems_bi"][0]["en"].startswith("the record 2026-12-14-1.steps.yaml cannot be read")
    assert sorted(p.name for p in (rounds / P).iterdir()) == before
