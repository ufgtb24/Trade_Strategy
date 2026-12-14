"""题与回答(path2_web/annotation/questions.py)。

钉住的要求:
- 摆题:一题一个文件,放在 <轮次目录>/<pattern>/questions/ 下、文件名以日期打头;题号接在这台机器已有的最大号之后,
  两台机器各编各的;不在 pattern 那一层留 *.json(那一层是 round 文件);字段不合格的一个文件也不写,全部原因一起报;
  他没标过的买点的题带推荐被拒;
- 读题:按 rank、摆题时刻、题号排;读不出、题型或格式版本这份代码不认识、文件名与内容对不上的逐个报进 problems,
  不妨碍读其余题;读全部 pattern 时不进下划线打头的目录(毛病记录);
- 回答:页面写进标注的作答(asked 反馈、reply 回答记录)读成每道题一个现在的作答,带取值、范围、附的话、时刻(到秒)
  与机器名;两台机器各答一次的取时刻晚的、另一条列在 also;没作答的题就是还摆着的。
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import pytest

from path2_web.annotation import questions as Q
from path2_web.annotation import store

UTC = dt.timezone.utc
REF = {"node": "step", "spans": [["2024-02-26", "2024-02-27"]]}


def _at(hh: int, mm: int = 0, ss: int = 0) -> dt.datetime:
    return dt.datetime(2026, 12, 14, hh, mm, ss, tzinfo=UTC)


def _buy(**extra) -> dict:
    return {"symbol": "AAPL", "date": "2024-03-08", "unannotated": False, **extra}


def test_place_writes_one_file_per_question(tmp_path):
    """两道题两个文件,题号接着排;另一台机器的号自己从 1 起;pattern 那一层不多出 *.json;写下的题字段齐全。"""
    a = Q.place(tmp_path, "new_step", _buy(rank=2, text="新一版在这天新买了", round="2026-12-14-1"),
                machine="pc", now=_at(10, 20, 30))
    b = Q.place(tmp_path, "new_step", _buy(symbol="MSFT", unannotated=True), machine="pc", now=_at(10, 21))
    c = Q.place(tmp_path, "new_step", _buy(about="阶跃放量够不够", recommendation="no"), machine="upc", now=_at(10, 22))
    assert [a["id"], b["id"], c["id"]] == ["q-pc-1", "q-pc-2", "q-upc-1"]
    assert a == {"schema": 1, "id": "q-pc-1", "pattern": "new_step", "type": "buy", "created": "2026-12-14T10:20:30Z",
                 "machine": "pc", "rank": 2, "round": "2026-12-14-1", "text": "新一版在这天新买了",
                 "symbol": "AAPL", "date": "2024-03-08", "unannotated": False}
    folder = tmp_path / "new_step" / "questions"
    day = _at(10).astimezone().date().isoformat()
    assert sorted(f.name for f in folder.iterdir()) == [f"{day}-q-pc-1.json", f"{day}-q-pc-2.json", f"{day}-q-upc-1.json"]
    assert json.loads((folder / f"{day}-q-pc-1.json").read_text(encoding="utf-8")) == a
    assert list((tmp_path / "new_step").glob("*.json")) == []


@pytest.mark.parametrize("question, fragment", [
    (_buy(unannotated=True, recommendation="yes"), "不带推荐"),
    (_buy(symbol="../x"), "非法代码"),
    (_buy(date="2026-01-05"), "晚于训练段末日"),
    (_buy(rank=0), "rank 应为不小于 1 的整数"),
    (_buy(recommendation="maybe"), "recommendation 应为 yes / no"),
    (_buy(text=" "), "text 应为非空字符串"),
    (_buy(type="choice"), "题型 'choice' 这份代码不认识"),
    (_buy(color="red"), "多出 ['color']"),
    ({"symbol": "AAPL", "date": "2024-03-08"}, "缺少 ['unannotated']"),
    (_buy(id="q-pc-9"), "由摆题的脚本填"),
])
def test_place_refuses_bad_questions(tmp_path, question, fragment):
    with pytest.raises(Q.Refused) as e:
        Q.place(tmp_path, "new_step", question, machine="pc")
    assert any(fragment in r for r in e.value.reasons), e.value.reasons
    assert not (tmp_path / "new_step").exists()


def test_read_sorts_and_reports_unreadable_files(tmp_path):
    """按 rank、摆题时刻、题号排;读不出、新题型、新格式版本、文件名与内容对不上的报进 problems,其余照读;
    读全部 pattern 时毛病记录目录不算 pattern。"""
    late = Q.place(tmp_path, "new_step", _buy(rank=1), machine="pc", now=_at(11))
    early = Q.place(tmp_path, "new_step", _buy(rank=1), machine="upc", now=_at(10))
    first = Q.place(tmp_path, "new_step", _buy(rank=3), machine="pc", now=_at(9))
    other = Q.place(tmp_path, "bb", _buy(), machine="pc", now=_at(9))
    folder = tmp_path / "new_step" / "questions"
    (folder / "2026-12-14-q-pc-7.json").write_text("{", encoding="utf-8")
    newer = {**late, "id": "q-pc-8", "type": "choice"}
    (folder / "2026-12-14-q-pc-8.json").write_text(json.dumps(newer), encoding="utf-8")
    (folder / "2026-12-14-q-pc-9.json").write_text(json.dumps({**late, "id": "q-pc-9", "schema": 2}), encoding="utf-8")
    (folder / "2026-12-14-q-pc-10.json").write_text(json.dumps(late), encoding="utf-8")     # 内容是 q-pc-1
    (folder / ".2026-12-14-q-pc-11.json.123.tmp").write_text("{", encoding="utf-8")        # 写了一半的临时文件不管
    (tmp_path / "_tool_bugs").mkdir()
    r = Q.read(tmp_path, "new_step")
    assert [q["id"] for q in r.questions] == [early["id"], late["id"], first["id"]]
    assert len(r.problems) == 4 and all(p.startswith("new_step/questions/2026-12-14-q-pc-") for p in r.problems)
    assert any("这份代码不认识" in p for p in r.problems) and any("格式版本" in p for p in r.problems)
    everything = Q.read(tmp_path)
    assert [q["id"] for q in everything.questions] == [other["id"], early["id"], late["id"], first["id"]]
    assert Q.read(tmp_path / "nowhere").questions == []


def _asked(oid, question, answer="neg", **extra):
    v = {"id": oid, "symbol": "AAPL", "pattern": "new_step", "app_id": "new_step", "app_ver": "v1",
         "start": "2024-03-08", "end": "2024-03-08", "target": "point", "source": "asked", "answer": answer,
         "reference": REF, "question": question, **extra}
    return {"kind": "feedback", "id": oid, "base": None, "value": v}


def _reply(oid, question, value, **extra):
    return {"kind": "reply", "id": oid, "base": None,
            "value": {"id": oid, "pattern": "new_step", "question": question, "value": value, **extra}}


def test_answers_read_back_from_annotations(tmp_path):
    """是、不是(这一族、附话、别的毛病)、先放着、不问了各读成一个作答:取值、范围、附的话、时刻到秒、机器名;
    没作答的题就是还摆着的。"""
    adir = tmp_path / "annotations"
    adir.mkdir()
    cfg = {"annotation_dir": str(adir), "machine": "pc"}
    store.append_batch(cfg, [_asked("f-pc-1", "q-pc-1", answer="pos", note="放量够了")], now=_at(10, 1, 2))
    store.append_batch(cfg, [_asked("f-pc-2", "q-pc-2", target="family", family_start="2024-02-20",
                                    start="2024-03-06", end="2024-03-12", note="是派发", other=True),
                             _reply("r-pc-3", "q-pc-3", "later", note="等改切法"),
                             _reply("r-pc-4", "q-pc-4", "drop")], now=_at(10, 5, 9))
    got = Q.answers(store.read_annotations(cfg))
    assert {k: v.to_dict() for k, v in got.items()} == {
        ("new_step", "q-pc-1"): {"value": "yes", "record": "f-pc-1", "kind": "feedback", "at": "2026-12-14T10:01:02Z",
                                 "machine": "pc", "note": "放量够了", "scope": None, "other": False, "symbol": "AAPL",
                                 "start": "2024-03-08", "end": "2024-03-08", "also": []},
        ("new_step", "q-pc-2"): {"value": "no", "record": "f-pc-2", "kind": "feedback", "at": "2026-12-14T10:05:09Z",
                                 "machine": "pc", "note": "是派发", "scope": "family", "other": True, "symbol": "AAPL",
                                 "start": "2024-03-06", "end": "2024-03-12", "also": []},
        ("new_step", "q-pc-3"): {"value": "later", "record": "r-pc-3", "kind": "reply", "at": "2026-12-14T10:05:09Z",
                                 "machine": "pc", "note": "等改切法", "scope": None, "other": False, "symbol": None,
                                 "start": None, "end": None, "also": []},
        ("new_step", "q-pc-4"): {"value": "drop", "record": "r-pc-4", "kind": "reply", "at": "2026-12-14T10:05:09Z",
                                 "machine": "pc", "note": None, "scope": None, "other": False, "symbol": None,
                                 "start": None, "end": None, "also": []},
    }
    qs = [{"pattern": "new_step", "id": f"q-pc-{n}"} for n in (1, 5, 3)]
    assert Q.unanswered(qs, got) == [{"pattern": "new_step", "id": "q-pc-5"}]


def test_two_machines_answering_once_each_keeps_the_later(tmp_path):
    """两台机器同步前各答一次:取时刻晚的,另一条编号在 also。"""
    adir = tmp_path / "annotations"
    adir.mkdir()
    store.append_batch({"annotation_dir": str(adir), "machine": "pc"}, [_reply("r-pc-1", "q-pc-1", "later")],
                       now=_at(10))
    doc = {"schema": store.SCHEMA, "data_fingerprint": None,
           "ops": [{"ts": "20261214T110000.000Z", "machine": "upc", **_asked("f-upc-2", "q-pc-1", note="不该买")}]}
    (adir / "upc-20261214T110000.000Z-1.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    got = Q.answers(store.read_annotations({"annotation_dir": str(adir), "machine": "pc"}))
    a = got[("new_step", "q-pc-1")]
    assert (a.value, a.record, a.machine, a.at, a.also) == ("no", "f-upc-2", "upc", "2026-12-14T11:00:00Z", ("r-pc-1",))


# ---------------------------------------------------------------- 会话侧命令(skill 脚本 questions.py)

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / ".claude" / "skills" / "annotation-round" / "scripts" / "questions.py"


def _cli():
    import importlib.util
    spec = importlib.util.spec_from_file_location("_ars_questions", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_cli_place_open_answers(tmp_path, capsys):
    """摆两题 → open 列两题;页面写进一条「不是 · 这一族 · 附话」与一条「先放着」→ answers 读回两条(时刻到秒、
    机器名),open 不再列;不合格的题以 1 退出、打印「没摆：」。"""
    from path2_web.config import load_config, machine_name
    cli, me = _cli(), machine_name(load_config())
    rounds, adir = tmp_path / "rounds", tmp_path / "annotations"
    adir.mkdir()
    base = ["--rounds-dir", str(rounds), "--annotation-dir", str(adir)]
    assert cli.main(["place", "new_step", "--symbol", "AAPL", "--date", "2024-03-08", "--about", "阶跃放量够不够",
                     *base[:2]]) == 0
    assert cli.main(["place", "new_step", "--symbol", "MSFT", "--date", "2024-05-02", "--unannotated", "--rank", "2",
                     *base[:2]]) == 0
    out = capsys.readouterr().out
    assert f"摆好了：q-{me}-1  AAPL 2024-03-08" in out and f"摆好了：q-{me}-2  MSFT 2024-05-02  rank 2  没标过的买点" in out
    assert cli.main(["place", "new_step", "--symbol", "MSFT", "--date", "2024-05-02", "--unannotated",
                     "--recommendation", "yes", *base[:2]]) == 1
    assert "没摆：" in capsys.readouterr().out
    assert cli.main(["open", "new_step", "--json", *base]) == 0
    assert [q["id"] for q in json.loads(capsys.readouterr().out)] == [f"q-{me}-1", f"q-{me}-2"]
    cfg = {"annotation_dir": str(adir), "machine": "pc"}
    store.append_batch(cfg, [_asked("f-pc-1", f"q-{me}-1", target="family", family_start="2024-02-20",
                                    start="2024-03-06", end="2024-03-12", note="派发了")], now=_at(10, 5, 9))
    store.append_batch(cfg, [_reply("r-pc-2", f"q-{me}-2", "later")], now=_at(10, 6))
    assert cli.main(["answers", "new_step", *base]) == 0
    out = capsys.readouterr().out
    assert f"q-{me}-1  AAPL 2024-03-08  → 不是（不该买）（这一族 2024-03-06～2024-03-12）  附话「派发了」  " \
           "2026-12-14T10:05:09Z pc" in out
    assert f"q-{me}-2  MSFT 2024-05-02  → 先放着  2026-12-14T10:06:00Z pc" in out
    assert cli.main(["open", "new_step", *base]) == 0
    assert "还没答的题 0 道" in capsys.readouterr().out
