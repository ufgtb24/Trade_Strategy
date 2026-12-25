"""题与回答(path2_web/annotation/questions.py)。

钉住的要求:
- 摆题:一题一个文件,放在 <轮次目录>/<pattern>/questions/ 下、文件名以日期打头;题号接在这台机器已有的最大号之后,
  两台机器各编各的;不在 pattern 那一层留 *.json(那一层是 round 文件);字段不合格的一个文件也不写,全部原因一起报;
  他没标过的买点的题带推荐被拒;
- 读题:按 rank、摆题时刻、题号排;读不出、题型或格式版本这份代码不认识、文件名与内容对不上的逐个报进 problems,
  不妨碍读其余题;读全部 pattern 时不进下划线打头的目录(毛病记录);
- 回答:页面写进标注的作答(asked 反馈、reply 回答记录)读成每道题一个现在的作答,带取值、范围、附的话、时刻(到秒)
  与机器名;两台机器各答一次的取时刻晚的、另一条列在 also;没作答的题就是还摆着的;
- 选择题(票 06):每种来源都摆得出、字段相同,可带图可不带;两三个不重复的选项、推荐必有且是其中一个、图要么带全
  要么不带、没有「该不该买」专有的字段;点了一个选项读回成 choice、带选项键与题里那个选项的原文;
- 会话侧命令:摆两种题、列没答的、读回作答(会话在对话里替他记下的作答也算答过,和页面上的取晚的);每种题型都有
  中文名;他改过答案的,读回时写出先前答的是什么、什么时候答的。
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import pytest

from path2_web.annotation import questions as Q
from path2_web.annotation import store
from tests.path2_web.draft_helpers import chat_answer, transcript
from tests.path2_web.factcheck_helpers import cli_place, placed

UTC = dt.timezone.utc
REF = {"node": "step", "spans": [["2024-02-26", "2024-02-27"]]}


def _at(hh: int, mm: int = 0, ss: int = 0) -> dt.datetime:
    return dt.datetime(2026, 12, 14, hh, mm, ss, tzinfo=UTC)


def _buy(**extra) -> dict:
    return {"symbol": "AAPL", "date": "2024-03-08", "unannotated": False, **extra}


def test_place_writes_one_file_per_question(tmp_path):
    """两道题两个文件,题号接着排;另一台机器的号自己从 1 起;pattern 那一层不多出 *.json;写下的题字段齐全。"""
    a = placed(tmp_path, "new_step", _buy(rank=2, text="新一版在这天新买了", round="2026-12-14-1"),
                machine="pc", now=_at(10, 20, 30))
    b = placed(tmp_path, "new_step", _buy(symbol="MSFT", unannotated=True), machine="pc", now=_at(10, 21))
    c = placed(tmp_path, "new_step", _buy(about="阶跃放量够不够", recommendation="no"), machine="upc", now=_at(10, 22))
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
        Q.place(tmp_path, "new_step", question, machine="pc")       # 字段不合格在事实核对之前就拒
    assert any(fragment in r for r in e.value.reasons), e.value.reasons
    assert not (tmp_path / "new_step").exists()


def _choice(type_="reading", **extra) -> dict:
    return {"type": type_, "topic": "你 11-17 说的「上方有前高」", "text": "前高按哪段看？",
            "options": ["按阶跃冲高时看", "按之前的下跌横盘里看"], "recommendation": "a", **extra}


@pytest.mark.parametrize("type_", Q.CHOICE_TYPES)
def test_place_each_choice_type(tmp_path, type_):
    """每种来源的选择题都摆得出、读得回,字段相同;不带图的只有题面,带图的多 symbol、date。"""
    bare = placed(tmp_path, "new_step", _choice(type_), machine="pc", now=_at(10))
    assert bare == {"schema": 3, "id": "q-pc-1", "pattern": "new_step", "type": type_,
                    "created": "2026-12-14T10:00:00Z", "machine": "pc", "rank": 1, "text": "前高按哪段看？",
                    "topic": "你 11-17 说的「上方有前高」", "options": ["按阶跃冲高时看", "按之前的下跌横盘里看"],
                    "recommendation": "a"}
    charted = placed(tmp_path, "new_step", _choice(type_, symbol="AAPL", date="2024-03-08", recommendation="c",
                                                     options=["甲", "乙", "丙"]), machine="pc", now=_at(10))
    assert (charted["symbol"], charted["date"], charted["options"]) == ("AAPL", "2024-03-08", ["甲", "乙", "丙"])
    r = Q.read(tmp_path, "new_step")
    assert r.problems == [] and [q["id"] for q in r.questions] == ["q-pc-1", "q-pc-2"]


@pytest.mark.parametrize("question, fragment", [
    (_choice(recommendation=None), "缺少 ['recommendation']"),
    ({k: v for k, v in _choice().items() if k != "text"}, "缺少 ['text']"),
    ({k: v for k, v in _choice().items() if k != "topic"}, "缺少 ['topic']"),
    (_choice(options=["只有一个"]), "options 应为 2～3 个非空字符串"),
    (_choice(options=["一", "二", "三", "四"]), "options 应为 2～3 个非空字符串"),
    (_choice(options=["一", " "]), "options 应为 2～3 个非空字符串"),
    (_choice(options="一,二"), "options 应为 2～3 个非空字符串"),
    (_choice(options=["一样", "一样 "]), "两个一样的选项"),
    (_choice(recommendation="c"), "recommendation 应为选项键 a / b 之一"),
    (_choice(recommendation="yes"), "recommendation 应为选项键 a / b 之一"),
    (_choice(symbol="AAPL"), "要么都带"),
    (_choice(symbol="AAPL", date="2026-01-05"), "晚于训练段末日"),
    (_choice(topic=" "), "topic 应为非空字符串"),
    (_choice(unannotated=False), "多出 ['unannotated']"),
    (_choice(about="阶跃放量够不够"), "多出 ['about']"),
])
def test_place_refuses_bad_choice_questions(tmp_path, question, fragment):
    question = {k: v for k, v in question.items() if v is not None}
    with pytest.raises(Q.Refused) as e:
        Q.place(tmp_path, "new_step", question, machine="pc")       # 字段不合格在事实核对之前就拒
    assert any(fragment in r for r in e.value.reasons), e.value.reasons
    assert not (tmp_path / "new_step").exists()


def test_read_sorts_and_reports_unreadable_files(tmp_path):
    """按 rank、摆题时刻、题号排;读不出、新题型、新格式版本、文件名与内容对不上的报进 problems,其余照读;
    读全部 pattern 时毛病记录目录不算 pattern。"""
    late = placed(tmp_path, "new_step", _buy(rank=1), machine="pc", now=_at(11))
    early = placed(tmp_path, "new_step", _buy(rank=1), machine="upc", now=_at(10))
    first = placed(tmp_path, "new_step", _buy(rank=3), machine="pc", now=_at(9))
    other = placed(tmp_path, "bb", _buy(), machine="pc", now=_at(9))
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


def test_choice_answer_reads_back_with_option_text(tmp_path):
    """选择题点了一个选项:读回成 choice、带选项键与附话;给了题就带上题里那个选项的原文,题里没有这个选项(或没给题)
    为 None;只有选择题的作答在 to_dict 里多出 option、option_text 两个键。"""
    adir = tmp_path / "annotations"
    adir.mkdir()
    cfg = {"annotation_dir": str(adir), "machine": "pc"}
    rounds = tmp_path / "rounds"
    q = placed(rounds, "new_step", _choice("supersession"), machine="pc", now=_at(9))
    q2 = placed(rounds, "new_step", _choice("cap"), machine="pc", now=_at(9))
    store.append_batch(cfg, [_reply("r-pc-1", q["id"], "choice", option="b", note="横盘里那个前高才算"),
                             _reply("r-pc-2", q2["id"], "choice", option="c")], now=_at(10, 1, 2))
    got = Q.answers(store.read_annotations(cfg), Q.read(rounds, "new_step").questions)
    assert got[("new_step", q["id"])].to_dict() == {
        "value": "choice", "record": "r-pc-1", "kind": "reply", "at": "2026-12-14T10:01:02Z", "machine": "pc",
        "note": "横盘里那个前高才算", "scope": None, "other": False, "symbol": None, "start": None, "end": None,
        "also": [], "option": "b", "option_text": "按之前的下跌横盘里看"}
    assert got[("new_step", q2["id"])].option_text is None                 # 两个选项的题没有 c
    assert Q.answers(store.read_annotations(cfg))[("new_step", q["id"])].option_text is None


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


def test_changed_answers_list_what_was_answered_before(tmp_path):
    """答过的题改了答案(同一条记录原地改;换成另一种记录时同一批删旧写新):answers 读到现在的,earlier_answers 按时刻
    列出先前答的几次;只改附话、没改过的不列。"""
    adir = tmp_path / "annotations"
    adir.mkdir()
    cfg = {"annotation_dir": str(adir), "machine": "pc"}
    rounds = tmp_path / "rounds"
    a = placed(rounds, "new_step", _choice("cap"), machine="pc", now=_at(9))
    b = placed(rounds, "new_step", _buy(), machine="pc", now=_at(9))
    c = placed(rounds, "new_step", _choice("reading"), machine="pc", now=_at(9))
    write = lambda ops, hh: store.append_batch(cfg, ops, now=_at(hh))   # noqa: E731
    base = lambda kind, oid: store.read_annotations(cfg)["revs"][kind][oid]   # noqa: E731
    write([_reply("r-pc-1", a["id"], "choice", option="a"), _reply("r-pc-2", c["id"], "choice", option="a")], 10)
    write([{**_reply("r-pc-1", a["id"], "choice", option="b"), "base": base("reply", "r-pc-1")}], 11)
    write([{**_reply("r-pc-2", c["id"], "choice", option="a", note="补一句"), "base": base("reply", "r-pc-2")}], 11)
    write([_asked("f-pc-3", b["id"])], 12)
    write([{"kind": "feedback", "id": "f-pc-3", "base": base("feedback", "f-pc-3"), "value": None},
           _reply("r-pc-4", b["id"], "later")], 13)
    r = store.read_annotations(cfg)
    assert r["violations"] == []
    qs = Q.read(rounds, "new_step").questions
    now = Q.current_answers(r, None, "new_step", qs)
    assert {k[1]: (x.value, x.option) for k, x in now.items()} == {
        a["id"]: ("choice", "b"), b["id"]: ("later", None), c["id"]: ("choice", "a")}
    was = Q.earlier_answers(store.answer_writes(cfg), None, "new_step", qs, now)
    assert {k[1]: [(x.value, x.option, x.at) for x in xs] for k, xs in was.items()} == {
        a["id"]: [("choice", "a", "2026-12-14T10:00:00Z")], b["id"]: [("no", None, "2026-12-14T12:00:00Z")]}


# ---------------------------------------------------------------- 会话侧命令(skill 脚本 questions.py)

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / ".claude" / "skills" / "annotation-round" / "scripts" / "questions.py"


def _script(name):
    import importlib.util
    spec = importlib.util.spec_from_file_location(f"_ars_{name}", SCRIPT.with_name(f"{name}.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _cli():
    return _script("questions")


def test_cli_place_open_answers(tmp_path, capsys):
    """摆两题 → open 列两题;页面写进一条「不是 · 这一族 · 附话」与一条「先放着」→ answers 读回两条(时刻到秒、
    机器名),open 不再列;不合格的题以 1 退出、打印「没摆：」。"""
    from path2_web.config import load_config, machine_name
    cli, me = _cli(), machine_name(load_config())
    rounds, adir = tmp_path / "rounds", tmp_path / "annotations"
    adir.mkdir()
    base = ["--rounds-dir", str(rounds), "--annotation-dir", str(adir)]
    assert cli_place(cli.main, ["place", "new_step", "--symbol", "AAPL", "--date", "2024-03-08", "--about", "阶跃放量够不够",
                     *base[:2]], rounds, tmp_path) == 0
    assert cli_place(cli.main, ["place", "new_step", "--symbol", "MSFT", "--date", "2024-05-02", "--unannotated", "--rank", "2",
                     *base[:2]], rounds, tmp_path) == 0
    out = capsys.readouterr().out
    assert f"摆好了：q-{me}-1  AAPL 2024-03-08" in out and f"摆好了：q-{me}-2  MSFT 2024-05-02  rank 2  没标过的买点" in out
    assert cli_place(cli.main, ["place", "new_step", "--symbol", "MSFT", "--date", "2024-05-02", "--unannotated",
                     "--recommendation", "yes", *base[:2]], rounds, tmp_path) == 1
    assert "没摆：" in capsys.readouterr().out
    for extra in (["--text", "新一版在这天新买了"], ["--about", "阶跃放量够不够"]):      # 没标过的买点:题面不带理由
        assert cli.main(["place", "new_step", "--symbol", "MSFT", "--date", "2024-05-02", "--unannotated", *extra,
                         "--hold", str(tmp_path / "x.json"), *base[:2]]) == 1
        assert "没摆：没标过的买点只给哪只、哪天" in capsys.readouterr().out and not (tmp_path / "x.json").exists()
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


def test_cli_answers_lists_what_he_answered_after_the_question_was_taken_down(tmp_path, capsys):
    """他正写着的题被换掉,页面留着让他存:撤下以后才答的 answers 照样列,写明由哪道接替;撤下以前答的、撤下以后没答的不列。"""
    rounds, adir = tmp_path / "rounds", tmp_path / "annotations"
    adir.mkdir()
    base = ["--rounds-dir", str(rounds), "--annotation-dir", str(adir)]
    q = {"type": "reading", "topic": "支撑不稳", "text": "按哪段看？", "options": ["按阶跃", "按平台"], "recommendation": "a",
         "symbol": "AAPL", "date": "2024-03-08"}
    a, b, c, new = (placed(rounds, "new_step", q, machine="pc", now=_at(9, k)) for k in range(4))
    cfg = {"annotation_dir": str(adir), "machine": "pc"}
    store.append_batch(cfg, [_reply("r-pc-1", b["id"], "choice", option="a", note="早就答了")], now=_at(9, 30))
    for old in (a, b, c):
        Q.end_question(rounds, "new_step", old["id"], Q.REPLACED, {"by": new["id"]}, machine="pc", now=_at(10, 0))
    store.append_batch(cfg, [_reply("r-pc-2", a["id"], "choice", option="b", note="写了一半")], now=_at(10, 5))
    assert _cli().main(["answers", "new_step", *base]) == 0
    out = capsys.readouterr().out
    assert "已答的题 1 道" in out and "附话「写了一半」" in out and "早就答了" not in out
    assert f"接替它的 {new['id']} 问的是同一件事、还没答" in out and f"question_end.py settled new_step {new['id']} --on {a['id']}" in out
    assert _cli().main(["answers", "new_step", "--json", *base]) == 0
    got = json.loads(capsys.readouterr().out)
    assert [(x["question"]["id"], x["ended"]["by"]) for x in got] == [(a["id"], new["id"])]
    assert _cli().main(["open", "new_step", "--json", *base]) == 0
    assert [x["id"] for x in json.loads(capsys.readouterr().out)] == [new["id"]]
    # 接替的那道又换过:写现在还摆着的;那道他也答了的,不再叫会话去记
    last = placed(rounds, "new_step", q, machine="pc", now=_at(10, 10))
    Q.end_question(rounds, "new_step", new["id"], Q.REPLACED, {"by": last["id"]}, machine="pc", now=_at(10, 11))
    assert _cli().main(["answers", "new_step", *base]) == 0
    assert f"接替它的 {last['id']} 照旧摆着（{last['id']} 是他在 {a['id']} 上答过以后才摆的）" in capsys.readouterr().out
    store.append_batch(cfg, [_reply("r-pc-3", last["id"], "choice", option="a")], now=_at(10, 12))
    assert _cli().main(["answers", "new_step", *base]) == 0
    assert f"它和 {last['id']} 问的是同一件事，他两道都答了" in capsys.readouterr().out


def test_a_question_settled_by_his_answer_on_the_one_it_replaced(tmp_path, capsys):
    """他正写着的题被换掉,他在旧题上存了、接替的那道也就定下了:接替的那道撤掉,旧题连同回答回到页面上(照样改得了,撤回就又是没答的);
    旧题以后又换图的照样撤得下。不收:他没在旧题上答过、撤下以前就答了、接替的那道是他答过以后才摆的、问的有旧题没问的一天或一条、
    那道他也答了、不是接替它的。"""
    rounds, adir = tmp_path / "rounds", tmp_path / "annotations"
    adir.mkdir()
    base, cfg = ["--rounds-dir", str(rounds), "--annotation-dir", str(adir)], {"annotation_dir": str(adir), "machine": "pc"}
    put = lambda q, m: placed(rounds, "new_step", q, machine="pc", now=_at(9, m))["id"]      # noqa: E731
    swap = lambda old, by, h, m=0: Q.end_question(rounds, "new_step", old, Q.REPLACED, {"by": by}, machine="pc", now=_at(h, m))      # noqa: E731
    read = lambda: Q.read(rounds, "new_step")      # noqa: E731
    q = lambda topic: {"type": "reading", "topic": topic, "text": "按哪段看？", "options": ["按阶跃", "按平台"], "recommendation": "a",      # noqa: E731
                       "symbol": "AAPL", "date": "2024-03-08"}
    buy = {"type": "buy", "symbol": "AAPL", "date": "2024-03-08", "unannotated": False}
    old, new = put(q("定下的"), 0), put(q("定下的"), 1)
    moved, moved2 = put(buy, 2), put({**buy, "date": "2024-05-20"}, 3)
    both, both2 = put(q("都答了"), 4), put(q("都答了"), 5)
    never, never2 = put(q("没答"), 6), put(q("没答"), 7)
    early, early2 = put(q("早答了"), 8), put(q("早答了"), 9)
    store.append_batch(cfg, [_reply("r-pc-9", early, "choice", option="b")], now=_at(9, 30))
    for a, b in ((old, new), (moved, moved2), (both, both2), (never, never2), (early, early2)):
        swap(a, b, 10)
    store.append_batch(cfg, [_reply("r-pc-1", old, "choice", option="b", note="写了一半"), _asked("f-pc-2", moved, "neg"),
                             _reply("r-pc-3", both, "choice", option="b"), _reply("r-pc-4", both2, "choice", option="a")], now=_at(10, 5))
    end = lambda qid, on: _script("question_end").main(["settled", "new_step", qid, "--on", on, *base])      # noqa: E731
    before = {x["id"] for x in read().questions}
    for qid, on, why in ((moved2, moved, "没问的"), (both2, both, "他也答了"), (never2, never, "没在"), (early2, early, "还没撤下"), (moved2, old, "不是接替")):
        assert end(qid, on) == 1 and why in capsys.readouterr().out
    assert {x["id"] for x in read().questions} == before
    assert _cli().main(["answers", "new_step", *base]) == 0
    out = capsys.readouterr().out
    assert f"question_end.py settled new_step {new} --on {old}" in out and f"接替它的 {moved2} 照旧摆着" in out and f"结束 {moved2}" not in out

    assert end(new, old) == 0
    assert {x["id"] for x in read().questions} == before - {new} | {old}
    capsys.readouterr()
    assert _cli().main(["answers", "new_step", *base]) == 0
    out = capsys.readouterr().out
    assert "附话「写了一半」" in out and new not in out
    # 接替的那道撤掉时他也正写着、存了:两道都答了,说一句
    store.append_batch(cfg, [_reply("r-pc-5", new, "choice", option="a")], now=dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=1))
    assert _cli().main(["answers", "new_step", *base]) == 0
    assert f"它和 {old} 问的是同一件事，他两道都答了" in capsys.readouterr().out
    # 旧题以后又换图
    later = placed(rounds, "new_step", q("定下的"), machine="pc", now=dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=2))["id"]
    Q.end_question(rounds, "new_step", old, Q.REPLACED, {"by": later}, machine="upc", now=dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=3))
    assert old not in {x["id"] for x in read().questions} and Q.successor(read(), old) == later


def test_what_he_says_about_a_day_the_page_asks_is_not_written_down(tmp_path, capsys):
    """题只在页面上答:页面上有逐天题问那天,他在对话里说「这天不算」不记进账本,说明里写是哪道题;答过的那道要改也在页面上改。"""
    rounds, adir, mp = tmp_path / "rounds", tmp_path / "annotations", tmp_path / "mapping.yaml"
    adir.mkdir()
    mp.write_text("pattern: new_step\nreference: step\n", encoding="utf-8")
    q = placed(rounds, "new_step", {"type": Q.DAY, "symbol": "AAPL", "date": "2024-03-08", "feedback": "f-pc-9", "marked": ["2024-03-04", "2024-03-05"],
                                    "lines": [{"body": "量不够"}]}, machine="pc", now=_at(9))
    talk = transcript(tmp_path / "talk.jsonl", [("2026-12-14", "AAPL 03-08 这天不算")])
    say = ["new_step", "--mapping", str(mp), "--rounds-dir", str(rounds), "--annotation-dir", str(adir), "say", "days", "f-pc-9", "2024-03-08",
           "--value", "cleared", "--quote", "这天不算", "--transcript", str(talk)]
    empty = mp.read_bytes()
    assert _script("ledger").main(say) == 1
    out = capsys.readouterr().out
    assert f"题 {q['id']}" in out and "题只在页面上答" in out and mp.read_bytes() == empty
    store.append_batch({"annotation_dir": str(adir), "machine": "pc"},
                       [_reply("r-pc-1", q["id"], "upheld", feedback="f-pc-9", date="2024-03-08")], now=_at(10))
    assert _script("ledger").main(say) == 1
    assert "请他在页面上改" in capsys.readouterr().out and mp.read_bytes() == empty


def test_cli_days_of_one_feedback_read_as_one_question(tmp_path, capsys):
    """同一条反馈的两天逐天题:open 说页面上是 1 道、下面仍一天一行;一起答的附话只列一遍。"""
    cli = _cli()
    rounds, adir = tmp_path / "rounds", tmp_path / "annotations"
    adir.mkdir()
    base = ["--rounds-dir", str(rounds), "--annotation-dir", str(adir)]
    qs = [Q.place(rounds, "new_step", {"type": Q.DAY, "rank": 5, "symbol": "AAPL", "date": d, "feedback": "f-pc-1",
                                       "marked": ["2024-03-07", "2024-03-07"], "lines": [{"body": "放量不够"}]}, machine="pc")
          for d in ("2024-03-08", "2024-03-11")]
    assert cli.main(["open", "new_step", *base]) == 0
    out = capsys.readouterr().out
    assert "还没答的题 1 道（逐天题同一条反馈的几天页面上并成一道" in out and all(q["id"] in out for q in qs)
    cfg = {"annotation_dir": str(adir), "machine": "pc"}
    store.append_batch(cfg, [_reply(f"r-pc-{i + 1}", q["id"], v, feedback="f-pc-1", date=q["date"], note="看着像")
                             for i, (q, v) in enumerate(zip(qs, ("upheld", "cleared")))], now=_at(10, 6))
    assert cli.main(["answers", "new_step", *base]) == 0
    out = capsys.readouterr().out
    assert out.count("附话「看着像」") == 1 and out.count(f"附话同 {qs[0]['id']}（") == 1


def test_cli_place_takes_the_open_round_by_default(tmp_path, capsys):
    """摆题不给 --round:有开着的一轮就记它,两轮之间不记;给了的照给的记。"""
    cli = _cli()
    rounds = tmp_path / "rounds"
    hold = tmp_path / "x.json"

    def rnd(*extra):
        assert cli.main(["place", "new_step", "--symbol", "AAPL", "--date", "2024-03-08", "--rounds-dir", str(rounds),
                         "--hold", str(hold), *extra]) == 0, capsys.readouterr().out
        return json.loads(hold.read_text(encoding="utf-8"))["content"].get("round")
    assert rnd() is None
    R = rounds / "new_step" / "2026-12-14-1.json"
    R.parent.mkdir(parents=True)
    R.write_text(json.dumps({"format": "path2_web.revision_round/1", "pattern": "new_step", "app_id": "new_step",
                             "snapshot": {"seen": {}, "samples": [], "at": "2026-12-14"}}), encoding="utf-8")
    assert rnd() == "2026-12-14-1" and rnd("--round", "2026-12-01-3") == "2026-12-01-3"
    R.with_name("2026-12-14-1.handback.md").write_text("改了 1 处。\n", encoding="utf-8")
    assert rnd() is None


def test_cli_choice_questions(tmp_path, capsys):
    """选择题:摆一道不带图的、一道带图的 → open 列出题型中文名、题面、选项与推荐;页面写进「选了 b」→ answers 读回
    选项键与原文;少了推荐以 1 退出;--unannotated 只给该不该买的题。每种题型命令里都有中文名。"""
    from path2_web.config import load_config, machine_name
    cli, me = _cli(), machine_name(load_config())
    assert set(cli._TYPE_NAME) == set(Q.TYPES)
    rounds, adir = tmp_path / "rounds", tmp_path / "annotations"
    adir.mkdir()
    base = ["--rounds-dir", str(rounds), "--annotation-dir", str(adir)]
    choice = ["--topic", "你 11-17 说的「上方有前高」", "--text", "前高按哪段看？",
              "--option", "按阶跃冲高时看", "--option", "按之前的下跌横盘里看"]
    assert cli_place(cli.main, ["place", "new_step", "--type", "reading", *choice, "--recommendation", "a", *base[:2]], rounds, tmp_path) == 0
    assert cli_place(cli.main, ["place", "new_step", "--type", "chat", *choice, "--text", "{asked} 的前高按哪段看？", "--recommendation", "b", "--items",
                     "[{chart: AAPL 2024-03-08}]", "--app", "{asked} 在买", "--rank", "2", *base], rounds, tmp_path) == 0
    out = capsys.readouterr().out
    assert f"摆好了：q-{me}-1  读法  不带图  rank 1  关于「你 11-17 说的「上方有前高」」  「前高按哪段看？」  " \
           "a「按阶跃冲高时看」（推荐）  b「按之前的下跌横盘里看」" in out
    assert f"摆好了：q-{me}-2  会话里问过没答的  AAPL 2024-03-08  rank 2" in out
    assert cli_place(cli.main, ["place", "new_step", "--type", "cap", *choice, *base[:2]], rounds, tmp_path) == 1
    assert cli_place(cli.main, ["place", "new_step", "--type", "cap", *choice, "--recommendation", "a", "--unannotated",
                     *base[:2]], rounds, tmp_path) == 1
    assert capsys.readouterr().out.count("没摆：") == 2
    store.append_batch({"annotation_dir": str(adir), "machine": "pc"},
                       [_reply("r-pc-1", f"q-{me}-1", "choice", option="b", note="横盘里")], now=_at(10, 5, 9))
    assert cli.main(["answers", "new_step", *base]) == 0
    assert f"q-{me}-1  读法  不带图  → 选了 b「按之前的下跌横盘里看」  附话「横盘里」  2026-12-14T10:05:09Z pc" \
        in capsys.readouterr().out
    assert cli.main(["open", "new_step", "--json", *base]) == 0
    assert [q["id"] for q in json.loads(capsys.readouterr().out)] == [f"q-{me}-2"]


def test_cli_open_and_answers_count_answers_said_in_chat(tmp_path, capsys):
    """账本里早先替他记下的、他在对话里的作答(answer <题号>)算答过:open 不再列,answers 读回(选择题带选项原文、他的原话、
    标「对话里说的」);页面上后来又答了同一道,读回取页面的(取晚的);账本写坏了只按页面上的作答算。"""
    from path2_web.annotation import ledger as L
    from path2_web.config import load_config, machine_name
    cli, me = _cli(), machine_name(load_config())
    rounds, adir = tmp_path / "rounds", tmp_path / "annotations"
    adir.mkdir()
    mp = tmp_path / "mapping.yaml"
    mp.write_text("pattern: new_step\nreference: step\n", encoding="utf-8")
    base = ["--rounds-dir", str(rounds), "--annotation-dir", str(adir)]
    led = ["--mapping", f"new_step={mp}"]
    choice = ["--topic", "前高按哪段看", "--text", "前高按哪段看？", "--option", "按阶跃冲高时看", "--option", "按横盘里看"]
    assert cli_place(cli.main, ["place", "new_step", "--symbol", "AAPL", "--date", "2024-03-08", *base[:2]],
                     rounds, tmp_path) == 0
    assert cli_place(cli.main, ["place", "new_step", "--type", "reading", *choice, "--recommendation", "a", *base[:2]],
                     rounds, tmp_path) == 0
    capsys.readouterr()
    chat_answer(mp, f"q-{me}-2", "b", "按横盘读吧", at="2026-12-14T10:00:00Z")
    assert cli.main(["open", "new_step", "--json", *base, *led]) == 0
    assert [q["id"] for q in json.loads(capsys.readouterr().out)] == [f"q-{me}-1"]
    assert cli.main(["answers", "new_step", *base, *led]) == 0
    assert f"q-{me}-2  读法  不带图  → 选了 b「按横盘里看」  附话「按横盘读吧」  2026-12-14T10:00:00Z  对话里说的（账本）" \
        in capsys.readouterr().out
    assert cli.main(["answers", "new_step", "--json", *base, *led]) == 0
    (row,) = json.loads(capsys.readouterr().out)
    assert row["answer"]["kind"] == "chat" and row["answer"]["option_text"] == "按横盘里看"
    store.append_batch({"annotation_dir": str(adir), "machine": "pc"},
                       [_reply("r-pc-1", f"q-{me}-2", "choice", option="a", note="还是冲高")], now=_at(10, 5, 9))
    assert cli.main(["answers", "new_step", *base, *led]) == 0
    out = capsys.readouterr().out
    assert f"q-{me}-2  读法  不带图  → 选了 a「按阶跃冲高时看」  附话「还是冲高」  2026-12-14T10:05:09Z pc  记录 r-pc-1" in out
    assert "改过答案，先前答的是 选了 b「按横盘里看」（2026-12-14T10:00:00Z）；" in out      # 对话里答的、页面上改掉的
    mp.write_text("pattern: new_step\nreference: step\nsession: {format: 99}\n", encoding="utf-8")
    assert cli.main(["open", "new_step", "--json", *base, *led]) == 0
    assert [q["id"] for q in json.loads(capsys.readouterr().out)] == [f"q-{me}-1"]   # 页面上的作答照算


def test_cli_place_refuses_internal_words(tmp_path, capsys):
    """题面(题干、题问的毛病、关于哪件事、选项)里查到内部词拒摆、一个文件也不写(票 10);词表里的词、node 名与
    pattern 名照摆。"""
    cli = _cli()
    rounds = tmp_path / "rounds"
    base = ["--rounds-dir", str(rounds)]
    choice = ["--type", "reading", "--topic", "你 11-17 说的「上方有前高」", "--recommendation", "a"]
    for bad in (["--text", "照 f-pc-92 那句看？", "--option", "甲", "--option", "乙"],
                ["--text", "前高按哪段看？", "--option", "改 plateau.no_dump", "--option", "乙"],
                ["--text", "照 ledger.py 记的看？", "--option", "甲", "--option", "乙"]):
        assert cli.main(["place", "new_step", *choice, *bad, *base]) == 1
        assert "没摆：题面里查到内部词：" in capsys.readouterr().out
    assert cli.main(["place", "new_step", "--symbol", "AAPL", "--date", "2024-03-08", "--about", "第 5 步说的",
                     *base]) == 1
    assert "「第 5 步」（步骤号）" in capsys.readouterr().out
    assert not (rounds / "new_step").exists()
    assert cli_place(cli.main, ["place", "new_step", *choice, "--text", "只看 new_plat、off_pattern 的那几天算不算？",
                     "--option", "算", "--option", "不算", *base], rounds, tmp_path) == 0
    assert cli_place(cli.main, ["place", "new_step", *choice, "--text", "new_step 里这种还算不算？",
                     "--option", "算", "--option", "不算", *base], rounds, tmp_path) == 0, capsys.readouterr().out
